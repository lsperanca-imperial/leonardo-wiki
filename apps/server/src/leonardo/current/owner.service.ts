// The effective owner is the page's own owner, or the nearest visible ancestor's.
// Owner is a workspace account UUID stored in properties.owner.
import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectKysely } from 'nestjs-kysely';
import { sql } from 'kysely';
import { KyselyDB } from '@docmost/db/types/kysely.types';
import { User } from '@docmost/db/types/entity.types';
import { PageRepo } from '@docmost/db/repos/page/page.repo';
import { PageAccessService } from '../../core/page/page-access/page-access.service';
import { inheritedOwner, OwnerLink } from './current-rules';

const UUID_RE =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const PERSON_REF_RE = /^person:[A-Za-z0-9_./:-]+$/i;

export type OwnerUserRef = {
  id: string;
  name: string;
  email: string | null;
  avatarUrl: string | null;
};

@Injectable()
export class OwnerService {
  constructor(
    @InjectKysely() private readonly db: KyselyDB,
    private readonly pages: PageRepo,
    private readonly access: PageAccessService,
  ) {}

  async getOwner(user: User, pageId: string) {
    const start = await this.pages.findById(pageId);
    if (!start || start.deletedAt) throw new NotFoundException('Page not found');
    await this.access.validateCanView(start, user);
    const chain: OwnerLink[] = [];
    const seen = new Set<string>();
    let current: any = start;
    while (current && !seen.has(current.id) && chain.length < 64) {
      seen.add(current.id);
      let canView = current.id === start.id;
      if (!canView) {
        try {
          await this.access.validateCanView(current, user);
          canView = true;
        } catch {
          canView = false;
        }
      }
      const owner = ownerOf(current);
      chain.push({
        id: current.id,
        owner: canView ? owner : undefined,
        canView,
      });
      if (!current.parentPageId) break;
      current = await this.pages.findById(current.parentPageId);
    }
    const effective = inheritedOwner(chain);
    const ownerUser = effective.owner
      ? await this.resolveOwnerUser(start.workspaceId, effective.owner)
      : null;
    return {
      owner: ownerUser,
      ownerId: ownerUser?.id ?? null,
      ownerInheritedFrom: effective.ownerInheritedFrom,
    };
  }

  /** System walk for the daily notice. Does not apply a caller's access. */
  async ownerUserId(workspaceId: string, pageId: string): Promise<string | null> {
    const seen = new Set<string>();
    let current: any = await this.pages.findById(pageId);
    while (current && !seen.has(current.id) && seen.size < 64) {
      seen.add(current.id);
      const owner = ownerOf(current);
      if (owner) {
        const resolved = await this.resolveOwnerUserId(workspaceId, owner);
        if (resolved) return resolved;
        return null;
      }
      if (!current.parentPageId) return null;
      current = await this.pages.findById(current.parentPageId);
    }
    return null;
  }

  /**
   * Active human workspace accounts for the owner picker.
   * Excludes deactivated users and active leonardo agents.
   */
  async candidates(
    user: User,
    pageId: string,
    query?: string,
  ): Promise<OwnerUserRef[]> {
    const page = await this.pages.findById(pageId);
    if (!page || page.deletedAt) throw new NotFoundException('Page not found');
    await this.access.validateCanView(page, user);

    let q = this.db
      .selectFrom('users')
      .select(['users.id', 'users.name', 'users.email', 'users.avatarUrl'])
      .where('users.workspaceId', '=', page.workspaceId)
      .where('users.deletedAt', 'is', null)
      .where('users.deactivatedAt', 'is', null)
      .where(({ not, exists, selectFrom }) =>
        not(
          exists(
            selectFrom('leonardoAgents')
              .select(sql`1`.as('ok'))
              .whereRef('leonardoAgents.userId', '=', 'users.id')
              .where('leonardoAgents.retiredAt', 'is', null),
          ),
        ),
      )
      .orderBy('users.name')
      .limit(200);

    const needle = query?.trim();
    if (needle) {
      const like = `%${needle.replace(/[%_]/g, '')}%`;
      q = q.where((eb) =>
        eb.or([
          eb('users.name', 'ilike', like),
          eb('users.email', 'ilike', like),
        ]),
      );
    }

    const rows = await q.execute();
    return rows.map((row) => ({
      id: row.id,
      name: row.name ?? row.email ?? row.id,
      email: row.email ?? null,
      avatarUrl: row.avatarUrl ?? null,
    }));
  }

  private async resolveOwnerUser(
    workspaceId: string,
    value: string,
  ): Promise<OwnerUserRef | null> {
    const userId = await this.resolveOwnerUserId(workspaceId, value);
    if (!userId) return null;
    const row = await this.db
      .selectFrom('users')
      .select(['id', 'name', 'email', 'avatarUrl'])
      .where('id', '=', userId)
      .executeTakeFirst();
    if (!row) return null;
    return {
      id: row.id,
      name: row.name ?? row.email ?? row.id,
      email: row.email ?? null,
      avatarUrl: row.avatarUrl ?? null,
    };
  }

  private async resolveOwnerUserId(
    workspaceId: string,
    value: string,
  ): Promise<string | null> {
    const trimmed = value.trim();
    if (!trimmed) return null;

    if (UUID_RE.test(trimmed)) {
      const byId = await this.db
        .selectFrom('users')
        .select('id')
        .where('workspaceId', '=', workspaceId)
        .where('id', '=', trimmed)
        .where('deletedAt', 'is', null)
        .executeTakeFirst();
      return byId?.id ?? null;
    }

    // Temporary read fallback for unmigrated person:* owners.
    if (PERSON_REF_RE.test(trimmed)) {
      const email = await this.personEmail(workspaceId, trimmed);
      if (!email) return null;
      const account = await this.db
        .selectFrom('users')
        .select('id')
        .where('workspaceId', '=', workspaceId)
        .where('deletedAt', 'is', null)
        .where(sql`lower(email)`, '=', email.toLowerCase())
        .executeTakeFirst();
      return account?.id ?? null;
    }

    return null;
  }

  private async personEmail(
    workspaceId: string,
    sectioId: string,
  ): Promise<string> {
    const row = await this.db
      .selectFrom('pages')
      .select('properties')
      .where('workspaceId', '=', workspaceId)
      .where('deletedAt', 'is', null)
      .where(sql`properties->>'id'`, '=', sectioId)
      .executeTakeFirst();
    const email = (row as any)?.properties?.email;
    return typeof email === 'string' ? email.trim() : '';
  }
}

function ownerOf(page: any): string {
  const value = page?.properties?.owner;
  if (typeof value === 'string') return value.trim();
  if (Array.isArray(value) && value[0]) return String(value[0]);
  return '';
}
