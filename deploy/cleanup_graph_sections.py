#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["requests"]
# ///
"""Clean up legacy `## Graph` sections across live Leonardo Wiki pages.

Rules:
- Only upstream `Depends on:` stays in the page body. If `Depends on: none`,
  remove the entire `## Graph` section.
- Remove `Blocks:`, `Tree:`, `Parent:`, `Child:`, `Children...`, `Ops subhub`,
  `Related:`, and `Repos:` lines from `## Graph`.
- Propagate any `Blocks:` edges onto the blocked page's `Depends on:` section.
- Move non-child repo/related references into the page's `isAbout` property
  using canonical live page ids (no downstream child links, no self-links).
- Patch ProseMirror JSON in place (preserving `internal: true` on links) and
  sync backlinks afterward.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess
import sys
import time
import uuid
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests

CFG = Path("/home/leonardo.data/leonardo/config/leonardo-wiki")
BASE = "http://127.0.0.1:3200"
DB_CONTAINER = "leonardo-wiki-db-1"
DB_USER = "leonardo_wiki"
DB_NAME = "leonardo_wiki"

PROVENANCE = {
    "tool": "cleanup-graph-sections",
    "host": "leonardo.data",
    "workspace": "/home/leonardo.data/leonardo/codebase/leonardo-wiki",
    "conversationId": "bf95c809-3979-4122-8563-7f34326df21a",
    "title": "clean up legacy Graph sections wiki-wide",
}

# Canonical repo name -> live wiki page id.
REPO_TO_PAGE: dict[str, str] = {
    "leonardo-nodes": "service:leonardo-nodes",
    "leonardo-internal": "service:leonardo-internal",
    "leonardo-visualizations": "service:dynamic-dashboard",
    "leonardo-visualization-v1": "service:static-dashboard",
    "leonardo-dashboard-backend": "service:static-dashboard",
    "leonardo-dashboard-backend-fastapi": "service:static-dashboard",
    "leonardo-golden-retriever": "service:retriever",
    "leonardo-llm-deployment": "service:embeddings",
    "leonardo-caddy": "service:caddy",
    "leonardo-social-impact": "programme:social-impact-lab",
    "leonardo-systems-lab": "programme:systems-lab",
    "rivellino-gpu": "service:davinci",
    "leo_pdf_parser": "service:davinci",
    "leonardo-core": "project:leonardo-core",
    "leonardo-data-lake": "project:dataset-release-slice",
    "leonardo-post-crawler-processing": "decision:archived-leonardo-repos-2026-12-15",
    "leonardo-IRP2025": "project:irp-2026",
    "leonardo-kpi-extraction": "project:kpi-extraction",
    "leonardo-ceo-letters": "project:ceo-letters",
    "leonardo-ceo-letters-2025": "project:ceo-letters",
    "leonardo-report-extraction": "project:irp-2026",
    "leonardo-eda": "service:data-requests",
}

# Extra non-downstream isAbout page ids extracted from prose in Repos:/Related:
# lines (checked against each page's own id and its children before adding).
EXTRA_IS_ABOUT: dict[str, list[str]] = {
    "project:dataset-release": [
        "service:external-gpu-inference",
        "decision:archived-leonardo-repos-2026-12-15",
        "project:lc-consolidation",
    ],
    "project:irp-2026": [
        "project:industry-report",
    ],
    "service:cybersecurity": [
        "service:static-dashboard",
        "reference:visualization-v1-production",
        "project:auth-unification",
        "reference:wp-user-roles",
    ],
}

INTERNAL_HREF_RE = re.compile(r"^(?:https?://[^/]+)?(?:/s/[^/]+)?/p/([A-Za-z0-9-]+)/?$")


@dataclass(frozen=True)
class LivePage:
    page_id: str
    workspace_id: str
    slug_id: str
    space_slug: str
    sid: str
    title: str
    parent_sid: str
    alt_labels: tuple[str, ...]
    properties: dict[str, Any]

    def href(self) -> str:
        return f"/s/{self.space_slug}/p/{self.slug_id}"

    @property
    def display_token(self) -> str:
        return self.sid.split(":", 1)[1] if ":" in self.sid else self.sid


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


def load_live_pages() -> list[LivePage]:
    sql = """
    SELECT p.id, p.workspace_id, p.slug_id, s.slug,
           coalesce(p.properties->>'id',''), coalesce(p.title,''),
           coalesce(p.properties->>'isPartOf',''),
           coalesce(p.properties,'{}'::jsonb)::text
    FROM pages p
    JOIN spaces s ON s.id = p.space_id
    WHERE p.deleted_at IS NULL
      AND coalesce(p.properties->>'id','') <> '';
    """
    out: list[LivePage] = []
    for line in psql(sql).splitlines():
        if not line.strip():
            continue
        pid, ws, slug, space, sid, title, parent_sid, props_s = line.split("\x1f", 7)
        props = json.loads(props_s)
        raw_alt = props.get("altLabel") or []
        if isinstance(raw_alt, str):
            raw_alt = [raw_alt]
        out.append(
            LivePage(
                page_id=pid,
                workspace_id=ws,
                slug_id=slug,
                space_slug=space,
                sid=sid,
                title=title,
                parent_sid=parent_sid,
                alt_labels=tuple(str(a) for a in raw_alt if a),
                properties=props,
            )
        )
    return out


def extract_page_slug_id(token: str) -> str:
    parts = token.split("-")
    return parts[-1] if len(parts) > 1 else token


def plain_text(node: Any) -> str:
    if not isinstance(node, dict):
        return ""
    if node.get("type") == "text":
        return str(node.get("text") or "")
    return "".join(plain_text(c) for c in (node.get("content") or []))


def collect_link_slugs(node: Any, out: list[str]) -> None:
    if not isinstance(node, dict):
        return
    if node.get("type") == "text":
        for mark in node.get("marks") or []:
            if isinstance(mark, dict) and mark.get("type") == "link":
                href = (
                    str((mark.get("attrs") or {}).get("href") or "")
                    .split("?", 1)[0]
                    .split("#", 1)[0]
                )
                m = INTERNAL_HREF_RE.match(href)
                if m:
                    out.append(extract_page_slug_id(m.group(1)))
    for child in node.get("content") or []:
        collect_link_slugs(child, out)


def link_mark(href: str) -> dict[str, Any]:
    return {
        "type": "link",
        "attrs": {
            "href": href,
            "target": "_blank",
            "rel": "noopener noreferrer nofollow",
            "class": None,
            "title": None,
            "internal": True,
            "integrationProvider": None,
        },
    }


def short_id() -> str:
    return uuid.uuid4().hex[:12]


def make_depends_on_list_item(dep_pages: list[LivePage]) -> dict[str, Any]:
    inline: list[dict[str, Any]] = [{"type": "text", "text": "Depends on: "}]
    for i, dp in enumerate(dep_pages):
        if i > 0:
            inline.append({"type": "text", "text": " "})
        inline.append(
            {
                "type": "text",
                "text": dp.display_token,
                "marks": [link_mark(dp.href())],
            }
        )
    return {
        "type": "listItem",
        "content": [
            {
                "type": "paragraph",
                "attrs": {"id": short_id(), "dir": "auto", "indent": 0},
                "content": inline,
            }
        ],
    }


def make_graph_section(dep_pages: list[LivePage]) -> list[dict[str, Any]]:
    return [
        {
            "type": "heading",
            "attrs": {"id": short_id(), "dir": "auto", "level": 2},
            "content": [{"type": "text", "text": "Graph"}],
        },
        {
            "type": "bulletList",
            "content": [make_depends_on_list_item(dep_pages)],
        },
    ]


def find_graph_section(doc: dict[str, Any]) -> tuple[int, int] | None:
    """Return (heading_idx, list_idx) for `## Graph` followed by a bulletList."""
    blocks = doc.get("content") or []
    for i, b in enumerate(blocks):
        if (
            isinstance(b, dict)
            and b.get("type") == "heading"
            and plain_text(b).strip().lower() == "graph"
            and i + 1 < len(blocks)
            and isinstance(blocks[i + 1], dict)
            and blocks[i + 1].get("type") == "bulletList"
        ):
            return i, i + 1
    return None


def parse_graph_list(
    bullet_list: dict[str, Any],
    by_slug: dict[str, LivePage],
) -> dict[str, Any]:
    depends_sids: list[str] = []
    blocks_sids: list[str] = []
    repos_found: list[str] = []
    depends_item_node: dict[str, Any] | None = None
    depends_is_none = False

    for li in bullet_list.get("content") or []:
        txt = plain_text(li).strip()
        slugs: list[str] = []
        collect_link_slugs(li, slugs)
        sids = [by_slug[s].sid for s in slugs if s in by_slug]

        if re.match(r"^Depends on\s*:", txt, re.IGNORECASE):
            rest = re.sub(r"^Depends on\s*:", "", txt, flags=re.IGNORECASE).strip()
            if not sids and re.match(r"^_?none_?$", rest, re.IGNORECASE):
                depends_is_none = True
            else:
                depends_item_node = li
                depends_sids.extend(sids)
        elif re.match(r"^Blocks\s*:", txt, re.IGNORECASE):
            blocks_sids.extend(sids)
        elif re.match(r"^Repos\s*:", txt, re.IGNORECASE):
            for repo_name in REPO_TO_PAGE:
                if re.search(
                    rf"(?<![A-Za-z0-9_-]){re.escape(repo_name)}(?![A-Za-z0-9_-])", txt
                ):
                    repos_found.append(repo_name)

    return {
        "depends_sids": list(dict.fromkeys(depends_sids)),
        "depends_is_none": depends_is_none,
        "depends_item_node": depends_item_node,
        "blocks_sids": list(dict.fromkeys(blocks_sids)),
        "repos_found": list(dict.fromkeys(repos_found)),
    }


def rebuild_backlinks(
    all_pages: list[LivePage],
    touched_page_ids: set[str],
    *,
    dry_run: bool,
) -> dict[str, Any]:
    sql = """
    SELECT p.id, p.workspace_id, p.slug_id, p.content::text
    FROM pages p
    WHERE p.deleted_at IS NULL;
    """
    rows: list[tuple[str, str, str, str]] = []
    for line in psql(sql).splitlines():
        if not line.strip():
            continue
        pid, ws, slug, content = line.split("\x1f", 3)
        rows.append((pid, ws, slug, content))

    slug_to_id = {slug: pid for pid, _ws, slug, _c in rows}
    ws_by_page = {pid: ws for pid, ws, _slug, _c in rows}

    desired: dict[str, set[str]] = {}
    for pid, _ws, _slug, content in rows:
        if pid not in touched_page_ids:
            continue
        doc = json.loads(content)
        slugs: list[str] = []
        collect_link_slugs(doc, slugs)
        desired[pid] = {
            slug_to_id[s] for s in slugs if s in slug_to_id and slug_to_id[s] != pid
        }

    existing_sql = "SELECT source_page_id, target_page_id FROM backlinks;"
    existing: dict[str, set[str]] = defaultdict(set)
    for line in psql(existing_sql).splitlines():
        if not line.strip():
            continue
        src, tgt = line.split("\x1f", 1)
        existing[src].add(tgt)

    to_add: list[tuple[str, str, str]] = []
    to_remove: list[tuple[str, str]] = []
    for src, targets in desired.items():
        have = existing.get(src, set())
        for tgt in sorted(targets - have):
            to_add.append((src, tgt, ws_by_page[src]))
        for tgt in sorted(have - targets):
            to_remove.append((src, tgt))

    if dry_run:
        return {"would_add": len(to_add), "would_remove": len(to_remove)}

    stmts: list[str] = ["BEGIN;"]
    for i in range(0, len(to_add), 200):
        chunk = to_add[i : i + 200]
        values = ",\n".join(f"('{s}', '{t}', '{w}')" for s, t, w in chunk)
        stmts.append(
            "INSERT INTO backlinks (source_page_id, target_page_id, workspace_id)\n"
            f"VALUES {values}\n"
            "ON CONFLICT (source_page_id, target_page_id) DO NOTHING;"
        )
    for i in range(0, len(to_remove), 200):
        chunk = to_remove[i : i + 200]
        pairs = ",\n".join(f"('{s}', '{t}')" for s, t in chunk)
        stmts.append(
            "DELETE FROM backlinks b\n"
            f"USING (VALUES {pairs}) AS v(source_page_id, target_page_id)\n"
            "WHERE b.source_page_id = v.source_page_id::uuid\n"
            "  AND b.target_page_id = v.target_page_id::uuid;"
        )
    stmts.append("COMMIT;")
    if len(stmts) > 2:
        psql("\n".join(stmts))
    return {"added": len(to_add), "removed": len(to_remove)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="plan only; do not write")
    args = ap.parse_args()

    pages = load_live_pages()
    by_id = {p.sid: p for p in pages}
    by_slug = {p.slug_id: p for p in pages}
    # Map altLabel -> canonical sid so we can deduplicate isAbout cleanly.
    canonical_of: dict[str, str] = {}
    for p in pages:
        canonical_of[p.sid] = p.sid
        for alt in p.alt_labels:
            canonical_of.setdefault(alt, p.sid)

    # Children per parent sid (for avoiding downstream links in isAbout).
    children_of: dict[str, set[str]] = defaultdict(set)
    for p in pages:
        if p.parent_sid:
            parent_canon = canonical_of.get(p.parent_sid, p.parent_sid)
            children_of[parent_canon].add(p.sid)

    dm = Docmost()

    # Pass 1: load every page that has a `## Graph` heading.
    sql = """
    SELECT p.id
    FROM pages p
    WHERE p.deleted_at IS NULL
      AND p.text_content ~* '(^|\\n)Graph(\\n|$)';
    """
    graph_page_ids = [line.strip() for line in psql(sql).splitlines() if line.strip()]
    by_pid = {p.page_id: p for p in pages}

    docs: dict[str, dict[str, Any]] = {}
    parsed: dict[str, dict[str, Any]] = {}
    extra_depends_for: dict[str, list[str]] = defaultdict(list)

    for pid in graph_page_ids:
        lp = by_pid.get(pid)
        if not lp:
            continue
        info = dm.call(
            "POST",
            "pages/info",
            json={"pageId": pid, "includeContent": True, "format": "json"},
        )
        doc = info.get("content")
        if not isinstance(doc, dict):
            continue
        loc = find_graph_section(doc)
        if not loc:
            continue
        h_idx, l_idx = loc
        info_parsed = parse_graph_list(doc["content"][l_idx], by_slug)
        info_parsed["h_idx"] = h_idx
        info_parsed["l_idx"] = l_idx
        docs[lp.sid] = doc
        parsed[lp.sid] = info_parsed

        # Invert Blocks: into upstream Depends on: on each blocked page.
        for blocked_sid in info_parsed["blocks_sids"]:
            if blocked_sid != lp.sid and blocked_sid in by_id:
                extra_depends_for[blocked_sid].append(lp.sid)

    # Ensure every blocked target page is also loaded even if it had no ## Graph.
    for blocked_sid in list(extra_depends_for):
        if blocked_sid not in docs and blocked_sid in by_id:
            lp = by_id[blocked_sid]
            info = dm.call(
                "POST",
                "pages/info",
                json={"pageId": lp.page_id, "includeContent": True, "format": "json"},
            )
            doc = info.get("content")
            if isinstance(doc, dict):
                docs[blocked_sid] = doc

    # Pass 2: compute body + isAbout updates per page.
    planned: list[dict[str, Any]] = []
    touched_pids: set[str] = set()

    for sid in sorted(docs):
        lp = by_id[sid]
        doc = docs[sid]
        pinfo = parsed.get(sid)
        added_deps = [
            d
            for d in dict.fromkeys(extra_depends_for.get(sid, []))
            if d != sid and d in by_id
        ]

        # Build updated Depends on list.
        existing_deps = pinfo["depends_sids"] if pinfo else []
        final_deps = list(dict.fromkeys([*existing_deps, *added_deps]))
        dep_pages = [by_id[d] for d in final_deps if d in by_id]

        # Patch ProseMirror JSON body.
        new_doc = copy.deepcopy(doc)
        blocks = list(new_doc.get("content") or [])
        body_action = "none"

        if pinfo is not None:
            h_idx, l_idx = pinfo["h_idx"], pinfo["l_idx"]
            if not dep_pages:
                # Depends on: none -> remove ## Graph heading and its bullet list.
                del blocks[h_idx : l_idx + 1]
                body_action = "remove-graph-section"
            else:
                blocks[l_idx] = {
                    "type": "bulletList",
                    "content": [make_depends_on_list_item(dep_pages)],
                }
                body_action = "keep-depends-on-only"
            new_doc["content"] = blocks
        elif dep_pages:
            # Page had no ## Graph yet, but another page's Blocks: named it.
            blocks.extend(make_graph_section(dep_pages))
            new_doc["content"] = blocks
            body_action = "add-depends-on-section"

        # Compute updated isAbout property.
        cur_about_raw = lp.properties.get("isAbout") or []
        if isinstance(cur_about_raw, str):
            cur_about_raw = [cur_about_raw]
        # Normalize existing entries to canonical live ids where possible.
        cur_about_canon = [canonical_of.get(str(x), str(x)) for x in cur_about_raw if x]
        # Candidate additions from Repos: + EXTRA_IS_ABOUT.
        candidates: list[str] = []
        if pinfo is not None:
            for repo_name in pinfo["repos_found"]:
                mapped = REPO_TO_PAGE.get(repo_name)
                if mapped:
                    candidates.append(mapped)
        candidates.extend(EXTRA_IS_ABOUT.get(sid, []))

        my_children = children_of.get(sid, set())
        new_about = list(dict.fromkeys(cur_about_canon))
        added_about: list[str] = []
        for cand in candidates:
            cand_canon = canonical_of.get(cand, cand)
            if cand_canon == sid:
                continue
            if cand_canon in my_children:
                # Do not record downstream children on a parent page.
                continue
            if cand_canon not in by_id:
                continue
            if cand_canon not in new_about:
                new_about.append(cand_canon)
                added_about.append(cand_canon)

        # Also drop any downstream child that was never supposed to be there? Keep
        # existing non-downstream entries; only write isAbout if it actually changed.
        orig_list = [str(x) for x in cur_about_raw if x]
        about_changed = new_about != orig_list and bool(new_about)

        planned.append(
            {
                "sid": sid,
                "page_id": lp.page_id,
                "title": lp.title,
                "body_action": body_action,
                "final_depends_on": final_deps,
                "added_depends_on": [d for d in added_deps if d not in existing_deps],
                "isAbout_before": orig_list,
                "isAbout_after": new_about if about_changed else orig_list,
                "isAbout_added": added_about,
                "about_changed": about_changed,
            }
        )

        if args.dry_run:
            continue

        if body_action != "none":
            dm.call(
                "POST",
                "pages/update",
                json={
                    "pageId": lp.page_id,
                    "content": new_doc,
                    "format": "json",
                    "operation": "replace",
                    "reason": (
                        "Clean up Graph section: keep upstream Depends on only, "
                        "drop Blocks/Tree/Repos"
                    ),
                    "provenance": PROVENANCE,
                },
            )
            touched_pids.add(lp.page_id)

        if about_changed:
            dm.call(
                "POST",
                "leonardo/properties/set",
                json={
                    "pageId": lp.page_id,
                    "properties": {"isAbout": new_about},
                    "merge": True,
                    "reason": "Move related repo pages from Graph Repos into isAbout",
                    "provenance": PROVENANCE,
                },
            )

        print(
            f"updated {sid}: body={body_action} deps={final_deps} "
            f"isAbout+={added_about}",
            file=sys.stderr,
        )

    bl = rebuild_backlinks(
        pages,
        {p["page_id"] for p in planned} if args.dry_run else touched_pids,
        dry_run=args.dry_run,
    )
    report = {
        "dry_run": args.dry_run,
        "pages_planned": len(planned),
        "backlinks": bl,
        "pages": planned,
    }
    print(json.dumps(report, indent=2))
    out = CFG / "last-cleanup-graph-report.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
