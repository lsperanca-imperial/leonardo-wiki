// Load one space and run Linux-style find. Restricted pages are dropped before the walk.
import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectKysely } from 'nestjs-kysely';
import { KyselyDB } from '@docmost/db/types/kysely.types';
import { PagePermissionRepo } from '@docmost/db/repos/page/page-permission.repo';
import { SpaceMemberRepo } from '@docmost/db/repos/space/space-member.repo';
import { User } from '@docmost/db/types/entity.types';
import { pageIsEnded } from '../current/current-rules';
import { asIdList } from '../supersede/supersede-rules';
import { findPages, FindHit, FindNode, splitFindPath } from './find-pages';

@Injectable()
export class FindService {
  constructor(
    @InjectKysely() private readonly db: KyselyDB,
    private readonly permissions: PagePermissionRepo,
    private readonly spaceMembers: SpaceMemberRepo,
  ) {}

  async find(
    user: User,
    input: {
      path: string;
      name?: string;
      depth?: number;
      includeSuperseded?: boolean;
      includeEnded?: boolean;
    },
  ): Promise<FindHit[]> {
    let spaceSlug = '';
    let segments: string[] = [];
    try {
      const split = splitFindPath(input.path);
      spaceSlug = split.space;
      segments = split.segments;
    } catch (err) {
      throw new NotFoundException(err instanceof Error ? err.message : 'No such path');
    }
    const spaces = await this.spaceMembers.getUserSpaces(user.id, { limit: 100 } as any);
    const space = (spaces.items ?? []).find((item) => item.slug === spaceSlug);
    if (!space || !user.workspaceId) throw new NotFoundException('No such path');

    const rows = await this.db
      .selectFrom('pages')
      .select(['id', 'title', 'parentPageId', 'position', 'properties'])
      .where('spaceId', '=', space.id)
      .where('workspaceId', '=', user.workspaceId)
      .where('deletedAt', 'is', null)
      .execute();
    const allowed = new Set(
      await this.permissions.filterAccessiblePageIds({
        pageIds: rows.map((row) => row.id),
        userId: user.id,
        spaceId: space.id,
      }),
    );
    const today = new Date().toISOString().slice(0, 10);
    const nodes: FindNode[] = [];
    for (const row of rows) {
      if (!allowed.has(row.id)) continue;
      const props = (row.properties ?? {}) as Record<string, unknown>;
      const superseded = asIdList(props.supersededBy).length > 0;
      const ended = pageIsEnded(props, today);
      nodes.push({
        pageId: row.id,
        title: row.title || 'Untitled',
        sectioId: typeof props.id === 'string' ? props.id : '',
        parentPageId: row.parentPageId,
        position: row.position ?? '',
        listed: (input.includeSuperseded || !superseded) && (input.includeEnded || !ended),
      });
    }
    try {
      return findPages({
        spaceSlug,
        nodes,
        segments,
        name: input.name,
        depth: input.depth,
      });
    } catch (err) {
      throw new NotFoundException(err instanceof Error ? err.message : 'No such path');
    }
  }
}
