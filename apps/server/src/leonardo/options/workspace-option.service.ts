import { Injectable } from '@nestjs/common';
import { InjectKysely } from 'nestjs-kysely';
import { KyselyDB } from '@docmost/db/types/kysely.types';
import {
  DEFAULT_INVITE_EMAIL,
  DEFAULT_MCP_INSTRUCTIONS_READ,
  DEFAULT_MCP_INSTRUCTIONS_WRITE,
  INVITE_EMAIL_KEY,
  InviteEmailOption,
  MCP_INSTRUCTIONS_KEY,
} from './workspace-option.defaults';

@Injectable()
export class WorkspaceOptionService {
  constructor(@InjectKysely() private readonly db: KyselyDB) {}

  async getInviteEmail(workspaceId: string): Promise<InviteEmailOption> {
    const raw = await this.read(workspaceId, INVITE_EMAIL_KEY);
    return normalizeInvite(raw) ?? DEFAULT_INVITE_EMAIL;
  }

  async setInviteEmail(
    workspaceId: string,
    value: InviteEmailOption,
  ): Promise<InviteEmailOption> {
    const normalized = normalizeInvite(value) ?? DEFAULT_INVITE_EMAIL;
    await this.write(workspaceId, INVITE_EMAIL_KEY, normalized);
    return normalized;
  }

  async getMcpInstructions(
    workspaceId: string,
    canWrite: boolean,
  ): Promise<string> {
    const raw = await this.read(workspaceId, MCP_INSTRUCTIONS_KEY);
    if (raw && typeof raw === 'object' && !Array.isArray(raw)) {
      const obj = raw as { write?: unknown; read?: unknown };
      const pick = canWrite ? obj.write : obj.read;
      if (typeof pick === 'string' && pick.trim()) return pick.trim();
    }
    if (typeof raw === 'string' && raw.trim()) {
      return canWrite
        ? raw.trim()
        : `${raw.trim()} This connection is read-only.`;
    }
    return canWrite
      ? DEFAULT_MCP_INSTRUCTIONS_WRITE
      : DEFAULT_MCP_INSTRUCTIONS_READ;
  }

  async setMcpInstructions(
    workspaceId: string,
    value: { write: string; read: string },
  ): Promise<{ write: string; read: string }> {
    const next = {
      write: value.write.trim() || DEFAULT_MCP_INSTRUCTIONS_WRITE,
      read: value.read.trim() || DEFAULT_MCP_INSTRUCTIONS_READ,
    };
    await this.write(workspaceId, MCP_INSTRUCTIONS_KEY, next);
    return next;
  }

  /** Ensure defaults are materialised so ops can edit without guessing keys. */
  async ensureDefaults(workspaceId: string): Promise<void> {
    const invite = await this.read(workspaceId, INVITE_EMAIL_KEY);
    if (!invite) {
      await this.write(workspaceId, INVITE_EMAIL_KEY, DEFAULT_INVITE_EMAIL);
    }
    const mcp = await this.read(workspaceId, MCP_INSTRUCTIONS_KEY);
    if (!mcp) {
      await this.write(workspaceId, MCP_INSTRUCTIONS_KEY, {
        write: DEFAULT_MCP_INSTRUCTIONS_WRITE,
        read: DEFAULT_MCP_INSTRUCTIONS_READ,
      });
    }
  }

  private async read(
    workspaceId: string,
    key: string,
  ): Promise<unknown | null> {
    const row = await this.db
      .selectFrom('workspaceOptions')
      .select('optionValue')
      .where('workspaceId', '=', workspaceId)
      .where('optionKey', '=', key)
      .executeTakeFirst();
    return row?.optionValue ?? null;
  }

  private async write(
    workspaceId: string,
    key: string,
    value: unknown,
  ): Promise<void> {
    await this.db
      .insertInto('workspaceOptions')
      .values({
        workspaceId,
        optionKey: key,
        optionValue: value as any,
        updatedAt: new Date(),
      })
      .onConflict((oc) =>
        oc.columns(['workspaceId', 'optionKey']).doUpdateSet({
          optionValue: value as any,
          updatedAt: new Date(),
        }),
      )
      .execute();
  }
}

function normalizeInvite(raw: unknown): InviteEmailOption | null {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null;
  const obj = raw as Partial<InviteEmailOption>;
  if (!Array.isArray(obj.paragraphs) || !obj.paragraphs.length) return null;
  const paragraphs = obj.paragraphs
    .filter((p): p is string => typeof p === 'string')
    .map((p) => p.trim())
    .filter(Boolean);
  if (!paragraphs.length) return null;
  return {
    subjectTemplate:
      typeof obj.subjectTemplate === 'string' && obj.subjectTemplate.trim()
        ? obj.subjectTemplate.trim()
        : DEFAULT_INVITE_EMAIL.subjectTemplate,
    paragraphs,
    acceptPrompt:
      typeof obj.acceptPrompt === 'string' && obj.acceptPrompt.trim()
        ? obj.acceptPrompt.trim()
        : DEFAULT_INVITE_EMAIL.acceptPrompt,
  };
}
