// LT4-Fork: eigenständige Implementierung (AGPL-3.0). Kein Docmost-Enterprise-Code.
// Werkzeuge der MCP-Schnittstelle. Leonardo overrides live in leonardo/mcp/.
import { Injectable, OnModuleInit } from '@nestjs/common';
import { ModuleRef } from '@nestjs/core';
import { z } from 'zod';
import { McpServer } from '@modelcontextprotocol/server';
import { User, Workspace } from '@docmost/db/types/entity.types';
import { SearchController } from '../../core/search/search.controller';
import { SpaceMemberService } from '../../core/space/services/space-member.service';
import { EnvironmentService } from '../../integrations/environment/environment.service';
import { PropertyService } from '../../leonardo/properties/property.service';
import { LeonardoMcpTools } from '../../leonardo/mcp/leonardo-mcp-tools';
import { propertyFilterListSchema } from '../../leonardo/properties/property-filter.schema';
import { errorFromUnknown, successText } from '../../leonardo/mcp/tool-result';
import { LT4_MCP_VERSION } from './mcp.constants';

export type McpCaller = {
  user: User;
  workspace: Workspace;
  canWrite: boolean;
};

@Injectable()
export class McpToolsService implements OnModuleInit {
  private search: SearchController;
  private spaceMembers: SpaceMemberService;
  private properties: PropertyService;
  private leonardoTools: LeonardoMcpTools;

  constructor(
    private readonly moduleRef: ModuleRef,
    private readonly environment: EnvironmentService,
  ) {}

  onModuleInit() {
    this.search = this.moduleRef.get(SearchController, { strict: false });
    this.spaceMembers = this.moduleRef.get(SpaceMemberService, {
      strict: false,
    });
    this.properties = this.moduleRef.get(PropertyService, { strict: false });
    this.leonardoTools = this.moduleRef.get(LeonardoMcpTools, {
      strict: false,
    });
  }

  /** Baut für genau eine Anfrage einen MCP-Server mit den Rechten des Aufrufers. */
  createServer(caller: McpCaller): McpServer {
    const server = new McpServer(
      { name: 'lt4-docs', version: LT4_MCP_VERSION },
      {
        instructions:
          'Leonardo Wiki (Docmost LT4). Pages carry Sectio frontmatter. ' +
          'Classes and relations: get_page reference:ontology-glossary (Ontology glossary). ' +
          'Use find to list a page and the tree under it. find is Linux find: path, shell globs, and depth (-maxdepth). ' +
          'Use search_pages for full text, get_page to read Markdown + envelope. ' +
          'Find the best place for the current project page — the narrowest Hub, Programme, Project, or Service it is about — and register that page in the repo AGENTS.md. ' +
          'Use that page for inter-session context, tasks, and anything else that should survive the chat. ' +
          'Each thing lives in one place. AGENTS.md holds the pointer. The page holds the content. ' +
          (caller.canWrite
            ? 'create_page, update_page, set_properties and verify_page require reason and provenance ' +
              '({tool, host, workspace, conversationId}). Only Hub may be a root. ' +
              'Owner must be a Person page. Task needs a Monday link in externalRefs.'
            : 'This connection is read-only.'),
      },
    );
    const { user, workspace } = caller;

    server.registerTool(
      'list_spaces',
      {
        title: 'List spaces',
        description: 'Lists the spaces the user is a member of.',
        annotations: { readOnlyHint: true },
      },
      async () =>
        this.run(async () => {
          const spaces = await this.userSpaces(user);
          if (!spaces.length) return 'No spaces.';
          return spaces
            .map(
              (s) =>
                `- ${s.name} (spaceId: ${s.id}, slug: ${s.slug})${s.description ? ` – ${s.description}` : ''}`,
            )
            .join('\n');
        }),
    );

    server.registerTool(
      'search_pages',
      {
        title: 'Search pages',
        description:
          'Full-text search over pages the user can read. Returns page ids, titles and matching snippets. ' +
          'Optional property filters and verification state. A list of filters is AND. A filter may be { any: [...] } or { not: [...] }. Supports limit + cursor pagination.',
        inputSchema: z.object({
          query: z.string().max(200).optional(),
          spaceId: z.string().uuid().optional(),
          titleOnly: z.boolean().optional(),
          limit: z.number().int().min(1).max(100).optional(),
          cursor: z.string().optional(),
          filters: propertyFilterListSchema.optional(),
          verification: z
            .enum(['verified', 'unverified', 'expired'])
            .optional(),
          includeSuperseded: z.boolean().optional(),
          includeEnded: z.boolean().optional(),
          kinds: z.array(z.enum(['page', 'decision', 'log'])).optional(),
          scopes: z.array(z.enum(['own', 'learned'])).optional(),
        }),
        annotations: { readOnlyHint: true },
      },
      async ({
        query,
        spaceId,
        titleOnly,
        filters,
        verification,
        includeSuperseded,
        includeEnded,
        kinds,
        scopes,
        limit,
        cursor,
      }) =>
        this.run(async () => {
          const pageLimit = limit ?? 20;
          const result: any = await this.search.pageSearch(
            {
              query: query ?? '',
              spaceId,
              titleOnly,
              filters,
              verification,
              includeSuperseded,
              includeEnded,
              kinds,
              scopes,
              cursor,
              limit: pageLimit,
            } as any,
            user,
            workspace,
          );
          const items: any[] = result?.items ?? [];
          const nextCursor = result?.nextCursor ?? result?.cursor ?? null;
          if (!items.length) {
            return successText(
              `No pages found${query ? ` for "${query}"` : ' for the given filters'}.`,
              { items: [], nextCursor: null },
            );
          }
          const slugs = await this.spaceSlugs(user);
          const text = items
            .map((p) => {
              const snippet = stripHtml(p.highlight ?? '').slice(0, 300);
              const url = this.pageUrl(
                slugs.get(p.spaceId ?? p.space?.id),
                p.slugId,
              );
              return `- ${p.title || 'Untitled'} (pageId: ${p.id}${url ? `, ${url}` : ''})${snippet ? `\n  ${snippet}` : ''}`;
            })
            .join('\n');
          return successText(text, {
            items: items.map((p) => ({
              pageId: p.id,
              title: p.title,
              slugId: p.slugId,
            })),
            nextCursor,
          });
        }),
    );

    server.registerTool(
      'get_properties',
      {
        title: 'Get page properties',
        description: 'Returns structured frontmatter properties for a page.',
        inputSchema: z.object({
          pageId: z.string().min(1).max(64),
        }),
        annotations: { readOnlyHint: true },
      },
      async ({ pageId }) =>
        this.run(async () => {
          const result = await this.properties.getProperties(user, pageId);
          return successText(JSON.stringify(result, null, 2), result as any);
        }),
    );

    server.registerTool(
      'list_property_definitions',
      {
        title: 'List property definitions',
        description:
          'Lists declared property keys for the workspace (admins define these).',
        inputSchema: z.object({}),
        annotations: { readOnlyHint: true },
      },
      async () =>
        this.run(async () => {
          const items = await this.properties.listDefinitions(workspace.id);
          return successText(JSON.stringify({ items }, null, 2), { items });
        }),
    );

    // Leonardo: get_page / create_page / update_page / set_properties
    this.leonardoTools.register(server, caller);

    return server;
  }

  private async run(
    fn: () => Promise<string | ReturnType<typeof successText>>,
  ) {
    try {
      const out = await fn();
      if (typeof out === 'string') return successText(out);
      return out;
    } catch (err: any) {
      return errorFromUnknown(err);
    }
  }

  private async userSpaces(user: User) {
    const result = await this.spaceMembers.getUserSpaces(user.id, {
      limit: 100,
    } as any);
    return result.items ?? [];
  }

  private async spaceSlugs(user: User): Promise<Map<string, string>> {
    const spaces = await this.userSpaces(user);
    return new Map(spaces.map((s) => [s.id, s.slug]));
  }

  private pageUrl(spaceSlug: string | undefined, slugId: string | undefined) {
    if (!spaceSlug || !slugId) return undefined;
    return `${this.environment.getAppUrl()}/s/${spaceSlug}/p/${slugId}`;
  }
}

function stripHtml(html: string): string {
  return html
    .replace(/<[^>]*>/g, '')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/\s+/g, ' ')
    .trim();
}
