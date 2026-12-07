#!/usr/bin/env python3
"""Create the Leonardo Centre tree in General, before any Box tier A ingest.

Reads the hub pages already written under wiki/projects/. Does not ingest
Box files. Labs and People, which already exist, are moved under Leonardo Centre.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("ing", HERE / "ingest-federated-wiki.py")
ing = importlib.util.module_from_spec(spec)
sys.modules["ing"] = ing
spec.loader.exec_module(ing)

ORDER = (
    "projects/leonardo-centre.md",
    "projects/governance.md",
    "projects/research.md",
    "projects/centre-strategy.md",
    "projects/centre-output.md",
    "projects/publications.md",
    "projects/reports.md",
    "projects/decarbonising-plastics.md",
    "projects/research-projects.md",
    "projects/research-papers.md",
    "projects/grants.md",
    "projects/erc-2025.md",
    "projects/erc-2026.md",
    "projects/research-data.md",
    "projects/digital-dataset.md",
    "projects/irps-data.md",
    "projects/data-lab-general.md",
    "projects/business-for-impact.md",
    "projects/market-for-impact.md",
    "projects/rcl.md",
)
MOVES = (
    ("hub:labs", "hub:leonardo-centre"),
    ("hub:people", "hub:leonardo-centre"),
)
REQUEST = (
    "Develop the Leonardo Centre tree in General before ingesting Box tier A. "
    "Each new page says what sits under it and why that cannot sit under a page that already exists."
)


def main() -> None:
    docs = {
        d.rel.as_posix(): d
        for d in ing.load_docs()
        if d.repo == "leonardo-wiki" and d.rel.as_posix() in ORDER
    }
    missing = [rel for rel in ORDER if rel not in docs]
    if missing:
        raise SystemExit(f"missing markdown: {missing}")
    dm = ing.Docmost.admin()
    general = ing.space_by_slug(dm, "general")
    if not general:
        raise SystemExit("General space is missing")
    space_id, _slug = general
    mcp = ing.Mcp(dm.s)
    move_n = [0]
    created: list[str] = []
    moved: list[str] = []
    errors: list[str] = []

    def page_id(sectio_id: str) -> str:
        row = ing._db(
            "SELECT id::text FROM pages WHERE deleted_at IS NULL "
            f"AND properties->>'id' = '{sectio_id}' LIMIT 1;"
        ).strip()
        return row

    def parent_of(page: str) -> str:
        row = ing._db(
            "SELECT coalesce(parent_page_id::text,'') FROM pages "
            f"WHERE id = '{page}'::uuid AND deleted_at IS NULL;"
        ).strip()
        return row

    for rel in ORDER:
        doc = docs[rel]
        sid = str(doc.props.get("id") or "")
        parent_sid = str(doc.props.get("isPartOf") or "")
        parent_page = page_id(parent_sid) if parent_sid else ""
        if parent_sid and not parent_page:
            errors.append(f"{sid}: parent {parent_sid} is not in the wiki yet")
            continue
        existing = page_id(sid)
        try:
            if existing:
                ing.write_page(
                    mcp,
                    markdown=ing.emit_markdown(doc),
                    title=doc.title,
                    space_id=space_id,
                    page_id=existing,
                    parent_page_id=None,
                )
                if parent_page and parent_of(existing) != parent_page:
                    ing.move_page(dm, existing, parent_page, move_n)
                    moved.append(sid)
                continue
            args = {
                "spaceId": space_id,
                "title": doc.title,
                "markdown": ing.emit_markdown(doc),
                "requested_by": "l.dallagnol-speranca@imperial.ac.uk",
                "request": REQUEST,
                "reason": "ingest: Leonardo Centre tree in General",
                "provenance": ing.PROVENANCE,
            }
            if parent_page:
                args["parentPageId"] = parent_page
            result = mcp.call("create_page", args)
            if not (result.get("structuredContent") or {}).get("pageId"):
                errors.append(f"{sid}: create returned no pageId")
                continue
            created.append(sid)
        except RuntimeError as exc:
            errors.append(f"{sid}: {exc}")

    for sid, parent_sid in MOVES:
        child = page_id(sid)
        parent = page_id(parent_sid)
        if not child or not parent:
            errors.append(f"move {sid}: missing page")
            continue
        if parent_of(child) == parent:
            continue
        try:
            ing.move_page(dm, child, parent, move_n)
            moved.append(f"{sid} → {parent_sid}")
        except RuntimeError as exc:
            errors.append(f"move {sid}: {exc}")

    print("created", created)
    print("moved", moved)
    print("errors", errors)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
