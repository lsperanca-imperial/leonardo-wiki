#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Backfill properties.owner from person:* page refs to workspace user UUIDs.

Default is --dry-run. Pass --apply to write.

Mapping: properties.owner = 'person:…' → Person page email → users.id
(same workspace, deleted_at IS NULL). Already-UUID owners are left alone.
Unmapped owners are reported and skipped.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

DB_CONTAINER = "leonardo-wiki-db-1"
DB_USER = "leonardo_wiki"
DB_NAME = "leonardo_wiki"

UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE,
)
PERSON_RE = re.compile(r"^person:[A-Za-z0-9_./:-]+$", re.IGNORECASE)


def psql(sql: str) -> str:
    result = subprocess.run(
        [
            "docker",
            "exec",
            "-i",
            DB_CONTAINER,
            "psql",
            "-U",
            DB_USER,
            "-d",
            DB_NAME,
            "-v",
            "ON_ERROR_STOP=1",
            "-A",
            "-t",
            "-F",
            "\x1f",
        ],
        input=sql,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"psql failed: {result.stderr.strip()}")
    return result.stdout


def load_owner_rows() -> list[tuple[str, str, str, dict]]:
    sql = """
    SELECT p.id::text, p.workspace_id::text,
           coalesce(p.properties->>'id',''),
           coalesce(p.properties::text, '{}')
    FROM pages p
    WHERE p.deleted_at IS NULL
      AND coalesce(p.properties->>'owner','') <> '';
    """
    rows: list[tuple[str, str, str, dict]] = []
    for line in psql(sql).splitlines():
        if not line.strip():
            continue
        page_id, workspace_id, sectio_id, props_s = line.split("\x1f", 3)
        rows.append((page_id, workspace_id, sectio_id, json.loads(props_s)))
    return rows


def person_email_map(workspace_id: str) -> dict[str, str]:
    sql = f"""
    SELECT coalesce(p.properties->>'id',''),
           lower(trim(coalesce(p.properties->>'email','')))
    FROM pages p
    WHERE p.deleted_at IS NULL
      AND p.workspace_id = '{workspace_id}'::uuid
      AND p.properties->>'type' = 'Person'
      AND coalesce(p.properties->>'id','') <> ''
      AND coalesce(p.properties->>'email','') <> '';
    """
    out: dict[str, str] = {}
    for line in psql(sql).splitlines():
        if not line.strip():
            continue
        person_id, email = line.split("\x1f", 1)
        if person_id and email:
            out[person_id] = email
    return out


def user_id_by_email(workspace_id: str) -> dict[str, str]:
    sql = f"""
    SELECT lower(email), id::text
    FROM users
    WHERE workspace_id = '{workspace_id}'::uuid
      AND deleted_at IS NULL
      AND email IS NOT NULL;
    """
    out: dict[str, str] = {}
    for line in psql(sql).splitlines():
        if not line.strip():
            continue
        email, user_id = line.split("\x1f", 1)
        if email and user_id:
            out[email] = user_id
    return out


def escape_json(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "''")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "--apply",
        action="store_true",
        help="Write updates (default is dry-run)",
    )
    args = ap.parse_args()
    dry_run = not args.apply

    rows = load_owner_rows()
    if not rows:
        print("no pages with properties.owner")
        return 0

    by_ws: dict[str, list[tuple[str, str, dict]]] = {}
    for page_id, workspace_id, sectio_id, props in rows:
        by_ws.setdefault(workspace_id, []).append((page_id, sectio_id, props))

    planned: list[tuple[str, str, str, str]] = []
    already_uuid = 0
    unmapped: list[tuple[str, str, str]] = []

    for workspace_id, pages in by_ws.items():
        people = person_email_map(workspace_id)
        users = user_id_by_email(workspace_id)
        for page_id, sectio_id, props in pages:
            owner = props.get("owner")
            if isinstance(owner, list):
                owner = owner[0] if owner else ""
            owner_s = str(owner or "").strip()
            if not owner_s:
                continue
            if UUID_RE.match(owner_s):
                already_uuid += 1
                continue
            if not PERSON_RE.match(owner_s):
                unmapped.append((page_id, sectio_id, owner_s))
                continue
            email = people.get(owner_s)
            if not email:
                unmapped.append((page_id, sectio_id, owner_s))
                continue
            user_id = users.get(email)
            if not user_id:
                unmapped.append((page_id, sectio_id, f"{owner_s} ({email})"))
                continue
            planned.append((page_id, sectio_id, owner_s, user_id))

    print(
        f"pages with owner: {len(rows)}; already UUID: {already_uuid}; "
        f"to migrate: {len(planned)}; unmapped: {len(unmapped)}"
    )
    for page_id, sectio_id, owner_s, user_id in planned[:20]:
        print(f"  {sectio_id or page_id}: {owner_s} -> {user_id}")
    if len(planned) > 20:
        print(f"  … and {len(planned) - 20} more")
    if unmapped:
        print("unmapped:")
        for page_id, sectio_id, owner_s in unmapped[:30]:
            print(f"  {sectio_id or page_id}: {owner_s}")
        if len(unmapped) > 30:
            print(f"  … and {len(unmapped) - 30} more")

    if dry_run:
        print("dry-run only; re-run with --apply to write")
        return 0

    if not planned:
        print("nothing to apply")
        return 0

    stmts = ["BEGIN;"]
    for page_id, _sectio_id, _old, user_id in planned:
        stmts.append(
            "UPDATE pages SET properties = jsonb_set("
            "coalesce(properties, '{}'::jsonb), '{owner}', "
            f"to_jsonb('{escape_json(user_id)}'::text), true), "
            "updated_at = now() "
            f"WHERE id = '{page_id}'::uuid;"
        )
    stmts.append("COMMIT;")
    psql("\n".join(stmts))
    print(f"applied {len(planned)} owner updates")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as err:
        print(f"error: {err}", file=sys.stderr)
        raise SystemExit(1) from err
