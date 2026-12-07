// WordPress-like workspace options (invite copy, MCP instructions, …).
// Edit rows in place — no image rebuild required for copy changes.
import { Kysely, sql } from 'kysely';

export async function up(db: Kysely<any>): Promise<void> {
  await sql`
    CREATE TABLE IF NOT EXISTS workspace_options (
      workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
      option_key varchar(64) NOT NULL,
      option_value jsonb NOT NULL,
      updated_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (workspace_id, option_key)
    )
  `.execute(db);
}

export async function down(db: Kysely<any>): Promise<void> {
  await sql`DROP TABLE IF EXISTS workspace_options`.execute(db);
}
