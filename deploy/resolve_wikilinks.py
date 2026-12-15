#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["requests"]
# ///
"""Resolve leftover [[old-id]] wikilinks on live wiki pages to internal links.

Patches ProseMirror JSON in place (no markdown round-trip). Use --dry-run first.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests

CFG = Path("/home/leonardo.data/leonardo/config/leonardo-wiki")
BASE = "http://127.0.0.1:3200"
DB_CONTAINER = "leonardo-wiki-db-1"
DB_USER = "leonardo_wiki"
DB_NAME = "leonardo_wiki"

# Captures target, optional #anchor, optional |label.
WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)(#[^\]|]*)?(?:\|([^\]]*))?\]\]")

ALIAS_TO_ID: dict[str, str] = {
    "leonardo-visualization-v1": "service:static-dashboard",
    "leonardo-dashboard-backend-fastapi": "service:static-dashboard",
    "skills-map": "hub:skills",
    "index": "hub:data-lab",
}

EXTERNAL_URLS: dict[str, str] = {
    "metadata_utils": (
        "https://github.com/ImperialCollegeLondon/leonardo-core/blob/main/"
        "src/leonardo_core/megazord/metadata_utils.py"
    ),
}

PLAIN_TEXT: dict[str, str] = {
    "members": "Leonardo Data/members_data.xlsx",
}

PROVENANCE = {
    "tool": "resolve-wikilinks",
    "host": "leonardo.data",
    "workspace": "/home/leonardo.data/leonardo/codebase/leonardo-wiki",
    "conversationId": "bf95c809-3979-4122-8563-7f34326df21a",
    "title": "resolve leftover wikilinks",
}


@dataclass(frozen=True)
class LivePage:
    page_id: str
    slug_id: str
    space_slug: str
    sid: str
    cls: str
    title: str

    @property
    def stem(self) -> str:
        if ":" in self.sid:
            return self.sid.split(":", 1)[1].lower()
        return self.sid.lower()

    def href(self, anchor: str = "") -> str:
        path = f"/s/{self.space_slug}/p/{self.slug_id}"
        return f"{path}{anchor}" if anchor else path


class Docmost:
    def __init__(self) -> None:
        self.s = requests.Session()
        key_path = CFG / "lian-api-key"
        if key_path.is_file():
            token = key_path.read_text().strip().split()[0]
            self.s.headers["Authorization"] = f"Bearer {token}"
            r = self.s.post(f"{BASE}/api/spaces", json={"query": ""}, timeout=60)
            if r.status_code < 400:
                return
        email = "admin@leonardocentre.local"
        password = (CFG / "admin-password").read_text().strip()
        r = self.s.post(
            f"{BASE}/api/auth/login",
            json={"email": email, "password": password},
            timeout=60,
        )
        r.raise_for_status()
        tok = r.cookies.get("authToken")
        if tok:
            self.s.cookies.set("authToken", tok, domain="127.0.0.1", path="/")
            self.s.headers["Authorization"] = f"Bearer {tok}"

    def call(self, method: str, path: str, **kw: Any) -> dict:
        for attempt in range(5):
            r = self.s.request(method, f"{BASE}/api/{path}", timeout=120, **kw)
            if r.status_code == 429:
                time.sleep(2 + attempt)
                continue
            if r.status_code >= 400:
                raise RuntimeError(
                    f"{method} {path} -> {r.status_code}: {r.text[:400]}"
                )
            data = r.json() if r.text.strip() else {}
            if (
                isinstance(data, dict)
                and "data" in data
                and ("success" in data or "status" in data)
            ):
                return data["data"]
            return data
        raise RuntimeError(f"{method} {path} rate limited")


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
            "-t",
            "-A",
            "-F",
            "\t",
        ],
        input=sql,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"psql failed: {result.stderr.strip()}")
    return result.stdout


def normalize_target(raw: str) -> str:
    t = raw.strip()
    while t.startswith(("../", "./")):
        t = t.split("/", 1)[1]
    if t.lower().endswith(".md"):
        t = t[: -len(".md")]
    return t


def load_live_pages() -> list[LivePage]:
    sql = """
    SELECT p.id, p.slug_id, s.slug, coalesce(p.properties->>'id',''),
           coalesce(p.properties->>'type',''), coalesce(p.title,'')
    FROM pages p
    JOIN spaces s ON s.id = p.space_id
    WHERE p.deleted_at IS NULL
      AND coalesce(p.properties->>'id','') <> '';
    """
    pages: list[LivePage] = []
    for line in psql(sql).splitlines():
        if not line.strip():
            continue
        page_id, slug_id, space_slug, sid, cls, title = line.split("\t", 5)
        pages.append(
            LivePage(
                page_id=page_id,
                slug_id=slug_id,
                space_slug=space_slug,
                sid=sid,
                cls=cls,
                title=title,
            )
        )
    return pages


def load_pages_with_wikilinks() -> list[tuple[str, str, str]]:
    """Return (page_id, sid, title) for live pages whose text_content has [[."""
    sql = """
    SELECT p.id, coalesce(p.properties->>'id',''), coalesce(p.title,'')
    FROM pages p
    WHERE p.deleted_at IS NULL AND p.text_content LIKE '%[[%';
    """
    rows: list[tuple[str, str, str]] = []
    for line in psql(sql).splitlines():
        if not line.strip():
            continue
        page_id, sid, title = line.split("\t", 2)
        rows.append((page_id, sid, title))
    return rows


def prefer_candidate(cands: list[LivePage]) -> LivePage | None:
    if len(cands) == 1:
        return cands[0]
    by_cls: dict[str, list[LivePage]] = defaultdict(list)
    for c in cands:
        by_cls[c.cls].append(c)
    # Only resolve when every class has a single page and the set is a known pair.
    if any(len(v) != 1 for v in by_cls.values()):
        return None
    classes = set(by_cls)
    pairs = [
        ("Hub", "Reference"),
        ("Person", "Service"),
        ("Decision", "Event"),
    ]
    for preferred, loser in pairs:
        if classes == {preferred, loser}:
            return by_cls[preferred][0]
    return None


@dataclass
class Resolution:
    kind: str  # internal | external | plain | leave
    page: LivePage | None = None
    href: str | None = None
    plain: str | None = None
    reason: str = ""


class Resolver:
    def __init__(self, pages: list[LivePage]) -> None:
        self.by_id: dict[str, LivePage] = {p.sid: p for p in pages}
        self.by_id_l: dict[str, LivePage] = {p.sid.lower(): p for p in pages}
        self.by_stem: dict[str, list[LivePage]] = defaultdict(list)
        for p in pages:
            self.by_stem[p.stem].append(p)
        self.ambiguous_picks: list[tuple[str, str, list[str]]] = []
        self.leftovers: Counter[str] = Counter()

    def resolve(self, raw_target: str) -> Resolution:
        target = normalize_target(raw_target)
        key = target.lower()

        if key in PLAIN_TEXT:
            return Resolution(kind="plain", plain=PLAIN_TEXT[key], reason="plain-alias")

        if key in EXTERNAL_URLS:
            return Resolution(
                kind="external",
                href=EXTERNAL_URLS[key],
                reason="external-alias",
            )

        alias_id = ALIAS_TO_ID.get(target) or next(
            (v for k, v in ALIAS_TO_ID.items() if k.lower() == key), None
        )
        if alias_id:
            page = self.by_id.get(alias_id)
            if page:
                return Resolution(kind="internal", page=page, reason="alias")

        if target in self.by_id:
            return Resolution(
                kind="internal", page=self.by_id[target], reason="exact-id"
            )
        if key in self.by_id_l:
            return Resolution(
                kind="internal", page=self.by_id_l[key], reason="exact-id"
            )

        cands = self.by_stem.get(key, [])
        if not cands:
            self.leftovers[raw_target] += 1
            return Resolution(kind="leave", reason="unmatched")

        if len(cands) == 1:
            return Resolution(kind="internal", page=cands[0], reason="unique-stem")

        picked = prefer_candidate(cands)
        if picked:
            self.ambiguous_picks.append(
                (raw_target, picked.sid, [c.sid for c in cands])
            )
            return Resolution(kind="internal", page=picked, reason="class-preference")

        self.leftovers[raw_target] += 1
        return Resolution(kind="leave", reason="ambiguous")


def link_mark(href: str, *, internal: bool) -> dict[str, Any]:
    return {
        "type": "link",
        "attrs": {
            "href": href,
            "target": "_blank",
            "rel": "noopener noreferrer nofollow",
            "class": None,
            "title": None,
            "internal": internal,
            "integrationProvider": None,
        },
    }


def has_code_mark(node: dict[str, Any]) -> bool:
    for mark in node.get("marks") or []:
        if isinstance(mark, dict) and mark.get("type") == "code":
            return True
    return False


def split_text_node(
    node: dict[str, Any],
    resolver: Resolver,
    stats: Counter[str],
) -> list[dict[str, Any]]:
    text = node.get("text") or ""
    if "[[" not in text:
        return [node]

    base_marks = [m for m in (node.get("marks") or []) if isinstance(m, dict)]
    out: list[dict[str, Any]] = []
    pos = 0
    for m in WIKILINK_RE.finditer(text):
        if m.start() > pos:
            chunk = text[pos : m.start()]
            if chunk:
                out.append(
                    {"type": "text", "text": chunk, "marks": copy.deepcopy(base_marks)}
                    if base_marks
                    else {"type": "text", "text": chunk}
                )
        raw_target, anchor, label = m.group(1), m.group(2) or "", m.group(3)
        res = resolver.resolve(raw_target)
        visible = label if label is not None and label != "" else raw_target.strip()
        if res.kind == "plain" and res.plain is not None:
            stats["plain"] += 1
            out.append(
                {"type": "text", "text": res.plain, "marks": copy.deepcopy(base_marks)}
                if base_marks
                else {"type": "text", "text": res.plain}
            )
        elif res.kind == "external" and res.href:
            stats["external"] += 1
            marks = copy.deepcopy(base_marks) + [link_mark(res.href, internal=False)]
            out.append({"type": "text", "text": visible, "marks": marks})
        elif res.kind == "internal" and res.page is not None:
            stats[res.reason] += 1
            href = res.page.href(anchor)
            marks = copy.deepcopy(base_marks) + [link_mark(href, internal=True)]
            out.append({"type": "text", "text": visible, "marks": marks})
        else:
            stats["left"] += 1
            # Keep the original [[...]] text.
            chunk = m.group(0)
            out.append(
                {"type": "text", "text": chunk, "marks": copy.deepcopy(base_marks)}
                if base_marks
                else {"type": "text", "text": chunk}
            )
        pos = m.end()
    if pos < len(text):
        chunk = text[pos:]
        if chunk:
            out.append(
                {"type": "text", "text": chunk, "marks": copy.deepcopy(base_marks)}
                if base_marks
                else {"type": "text", "text": chunk}
            )
    # Drop empty text nodes and normalize marks=None/[]
    cleaned: list[dict[str, Any]] = []
    for n in out:
        if not n.get("text"):
            continue
        if not n.get("marks"):
            n.pop("marks", None)
        cleaned.append(n)
    return cleaned or [node]


def walk_and_patch(
    node: Any,
    resolver: Resolver,
    stats: Counter[str],
    *,
    in_code_block: bool = False,
) -> Any:
    if not isinstance(node, dict):
        return node
    ntype = node.get("type")
    if ntype == "text":
        if in_code_block or has_code_mark(node):
            return node
        parts = split_text_node(node, resolver, stats)
        if len(parts) == 1 and parts[0] is node:
            return node
        # Caller replaces a single node with a list; handled at content-array level.
        return parts

    children = node.get("content")
    if not isinstance(children, list):
        return node

    child_in_code = in_code_block or ntype == "codeBlock"
    new_children: list[Any] = []
    changed = False
    for child in children:
        patched = walk_and_patch(child, resolver, stats, in_code_block=child_in_code)
        if isinstance(patched, list):
            new_children.extend(patched)
            changed = True
        else:
            if patched is not child:
                changed = True
            new_children.append(patched)
    if not changed:
        return node
    out = copy.copy(node)
    out["content"] = new_children
    return out


def get_page_json(dm: Docmost, page_id: str) -> dict[str, Any]:
    data = dm.call(
        "POST",
        "pages/info",
        json={"pageId": page_id, "includeContent": True, "format": "json"},
    )
    content = data.get("content")
    if not isinstance(content, dict):
        raise TypeError(f"page {page_id}: expected JSON content")
    return data


def update_page_json(dm: Docmost, page_id: str, content: dict[str, Any]) -> None:
    dm.call(
        "POST",
        "pages/update",
        json={
            "pageId": page_id,
            "content": content,
            "format": "json",
            "operation": "replace",
            "reason": "Resolve leftover [[wikilinks]] to internal page links",
            "provenance": PROVENANCE,
        },
    )


INTERNAL_HREF_RE = re.compile(r"^(?:https?://[^/]+)?(?:/s/[^/]+)?/p/([A-Za-z0-9-]+)/?$")


def extract_page_slug_id(token: str) -> str:
    """Match apps/server extractPageSlugId: last hyphen segment when present."""
    parts = token.split("-")
    return parts[-1] if len(parts) > 1 else token


def collect_internal_slug_ids(node: Any, out: set[str]) -> None:
    if not isinstance(node, dict):
        return
    if node.get("type") == "text":
        for mark in node.get("marks") or []:
            if not isinstance(mark, dict) or mark.get("type") != "link":
                continue
            attrs = mark.get("attrs") or {}
            if not attrs.get("internal"):
                continue
            href = str(attrs.get("href") or "").split("?", 1)[0].split("#", 1)[0]
            m = INTERNAL_HREF_RE.match(href)
            if m:
                out.add(extract_page_slug_id(m.group(1)))
    for child in node.get("content") or []:
        collect_internal_slug_ids(child, out)


def rebuild_backlinks(*, dry_run: bool) -> dict[str, Any]:
    """Sync backlinks from internal link marks. API history saves skip the queue."""
    sql = """
    SELECT p.id, p.workspace_id, p.slug_id, p.content::text
    FROM pages p
    WHERE p.deleted_at IS NULL;
    """
    rows = []
    for line in psql(sql).splitlines():
        if not line.strip():
            continue
        page_id, workspace_id, slug_id, content = line.split("\t", 3)
        rows.append((page_id, workspace_id, slug_id, content))

    slug_to_id = {slug_id: page_id for page_id, _ws, slug_id, _c in rows}
    desired: dict[str, set[str]] = {}
    for page_id, workspace_id, _slug, content in rows:
        doc = json.loads(content)
        slugs: set[str] = set()
        collect_internal_slug_ids(doc, slugs)
        targets = {
            slug_to_id[s] for s in slugs if s in slug_to_id and slug_to_id[s] != page_id
        }
        if targets:
            desired[page_id] = targets

    # Existing edges for sources we care about (plus all, to drop stale ones
    # only for sources that have internal links after this pass).
    existing_sql = """
    SELECT source_page_id, target_page_id FROM backlinks;
    """
    existing: dict[str, set[str]] = defaultdict(set)
    for line in psql(existing_sql).splitlines():
        if not line.strip():
            continue
        src, tgt = line.split("\t", 1)
        existing[src].add(tgt)

    to_add: list[tuple[str, str, str]] = []
    to_remove: list[tuple[str, str]] = []
    ws_by_page = {page_id: ws for page_id, ws, _s, _c in rows}

    for src, targets in desired.items():
        have = existing.get(src, set())
        for tgt in sorted(targets - have):
            to_add.append((src, tgt, ws_by_page[src]))
        for tgt in sorted(have - targets):
            to_remove.append((src, tgt))

    if dry_run:
        return {
            "sources_with_links": len(desired),
            "would_add": len(to_add),
            "would_remove": len(to_remove),
        }

    stmts: list[str] = ["BEGIN;"]
    for i in range(0, len(to_add), 200):
        chunk = to_add[i : i + 200]
        values = ",\n".join(f"('{src}', '{tgt}', '{ws}')" for src, tgt, ws in chunk)
        stmts.append(
            "INSERT INTO backlinks (source_page_id, target_page_id, workspace_id)\n"
            f"VALUES {values}\n"
            "ON CONFLICT (source_page_id, target_page_id) DO NOTHING;"
        )
    for i in range(0, len(to_remove), 200):
        chunk = to_remove[i : i + 200]
        pairs = ",\n".join(f"('{src}', '{tgt}')" for src, tgt in chunk)
        stmts.append(
            "DELETE FROM backlinks b\n"
            "USING (VALUES "
            f"{pairs}"
            ") AS v(source_page_id, target_page_id)\n"
            "WHERE b.source_page_id = v.source_page_id::uuid\n"
            "  AND b.target_page_id = v.target_page_id::uuid;"
        )
    stmts.append("COMMIT;")
    if len(stmts) > 2:
        psql("\n".join(stmts))
    return {
        "sources_with_links": len(desired),
        "added": len(to_add),
        "removed": len(to_remove),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="report only; do not write pages",
    )
    ap.add_argument(
        "--limit",
        type=int,
        default=0,
        help="process at most N pages (0 = all)",
    )
    ap.add_argument(
        "--rebuild-backlinks",
        action="store_true",
        help="sync backlinks table from internal link marks (run after apply)",
    )
    ap.add_argument(
        "--skip-resolve",
        action="store_true",
        help="skip wikilink rewriting (use with --rebuild-backlinks)",
    )
    args = ap.parse_args()

    report: dict[str, Any] = {"dry_run": args.dry_run}

    if not args.skip_resolve:
        pages = load_live_pages()
        resolver = Resolver(pages)
        candidates = load_pages_with_wikilinks()
        if args.limit:
            candidates = candidates[: args.limit]

        dm = Docmost()
        page_stats: list[dict[str, Any]] = []
        totals: Counter[str] = Counter()
        updated = 0
        skipped = 0

        for page_id, sid, title in candidates:
            info = get_page_json(dm, page_id)
            content = info["content"]
            stats: Counter[str] = Counter()
            new_content = walk_and_patch(content, resolver, stats)
            resolved = (
                stats["exact-id"]
                + stats["unique-stem"]
                + stats["class-preference"]
                + stats["alias"]
                + stats["external"]
                + stats["plain"]
            )
            left = stats["left"]
            entry = {
                "page_id": page_id,
                "sid": sid,
                "title": title,
                "resolved": resolved,
                "left": left,
                "stats": dict(stats),
                "changed": new_content is not content,
            }
            page_stats.append(entry)
            totals.update(stats)
            if not entry["changed"] or resolved == 0:
                skipped += 1
                continue
            if args.dry_run:
                updated += 1
                continue
            update_page_json(dm, page_id, new_content)
            updated += 1
            print(f"updated {sid or page_id}: resolved={resolved} left={left}")

        report.update(
            {
                "live_pages_indexed": len(pages),
                "pages_with_brackets": len(candidates),
                "pages_updated": updated,
                "pages_skipped": skipped,
                "totals": dict(totals),
                "ambiguous_picks": [
                    {"target": t, "picked": p, "candidates": c}
                    for t, p, c in resolver.ambiguous_picks
                ],
                "leftovers": dict(resolver.leftovers.most_common()),
                "pages": [
                    {
                        "sid": p["sid"],
                        "title": p["title"],
                        "resolved": p["resolved"],
                        "left": p["left"],
                        "stats": p["stats"],
                    }
                    for p in page_stats
                    if p["resolved"] or p["left"]
                ],
            }
        )

    if args.rebuild_backlinks or (not args.dry_run and not args.skip_resolve):
        # Always rebuild after a real apply; allow standalone with --rebuild-backlinks.
        bl = rebuild_backlinks(dry_run=args.dry_run)
        report["backlinks"] = bl
        print(f"backlinks: {bl}", file=sys.stderr)

    print(json.dumps(report, indent=2))
    out = CFG / "last-resolve-wikilinks-report.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
