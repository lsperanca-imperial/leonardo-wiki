#!/usr/bin/env python3
"""Create or update one Tier A batch page in General from federated markdown.

Reads leonardo-wiki/wiki/** for the batch id (Reference / Project / …),
places it under the live parent named in frontmatter isPartOf, and clears
nothing else. Box file bodies are not copied; the page already cites them.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("ing", HERE / "ingest-federated-wiki.py")
ing = importlib.util.module_from_spec(spec)
sys.modules["ing"] = ing
spec.loader.exec_module(ing)

REQUEST = (
    "Ingest one Box tier A batch as a single information page in General. "
    "Files remain sources; do not create a page per file."
)
PROVENANCE = {
    "tool": "ingest_tier_a_batch",
    "host": "leonardo.data",
    "workspace": "/home/leonardo.data/leonardo/codebase/leonardo-wiki",
    "conversationId": "7a4cd7e9-495a-4b6c-9028-f291b095516a",
    "title": "tier A batch ingest",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "batch_id",
        help="Batch / Sectio id, e.g. governance-monitoring",
    )
    args = parser.parse_args()
    docs = [
        d
        for d in ing.load_docs()
        if not d.skip
        and d.repo == "leonardo-wiki"
        and str(d.props.get("id") or "") == args.batch_id
    ]
    if not docs:
        raise SystemExit(f"no leonardo-wiki markdown with id={args.batch_id}")
    if len(docs) > 1:
        raise SystemExit(
            f"ambiguous id={args.batch_id}: {[d.rel.as_posix() for d in docs]}"
        )
    doc = docs[0]
    sid = str(doc.props.get("id") or "")
    parent_sid = str(doc.props.get("isPartOf") or "")
    if not parent_sid:
        raise SystemExit(f"{sid}: isPartOf is required for a batch page")

    dm = ing.Docmost.admin()
    general = ing.space_by_slug(dm, "general")
    if not general:
        raise SystemExit("General space is missing")
    space_id, _slug = general
    mcp = ing.Mcp(dm.s)

    def page_id(sectio_id: str) -> str:
        return ing._db(
            "SELECT id::text FROM pages WHERE deleted_at IS NULL "
            f"AND properties->>'id' = '{sectio_id}' LIMIT 1;"
        ).strip()

    def parent_of(page: str) -> str:
        return ing._db(
            "SELECT coalesce(parent_page_id::text,'') FROM pages "
            f"WHERE id = '{page}'::uuid AND deleted_at IS NULL;"
        ).strip()

    parent_page = page_id(parent_sid)
    if not parent_page:
        raise SystemExit(f"{sid}: parent {parent_sid} is not in the wiki yet")

    existing = page_id(sid)
    md = ing.emit_markdown(doc)
    if existing:
        ing.write_page(
            mcp,
            markdown=md,
            title=doc.title,
            space_id=space_id,
            page_id=existing,
            parent_page_id=None,
        )
        move_n = [0]
        if parent_of(existing) != parent_page:
            ing.move_page(dm, existing, parent_page, move_n)
            print(f"updated {sid} and moved under {parent_sid}")
        else:
            print(f"updated {sid} under {parent_sid}")
        return

    result = mcp.call(
        "create_page",
        {
            "spaceId": space_id,
            "title": doc.title,
            "markdown": md,
            "parentPageId": parent_page,
            "requested_by": "l.dallagnol-speranca@imperial.ac.uk",
            "request": REQUEST,
            "reason": f"ingest: tier A batch {sid}",
            "provenance": PROVENANCE,
        },
    )
    page = (result.get("structuredContent") or {}).get("pageId")
    if not page:
        raise SystemExit(f"{sid}: create returned no pageId: {result!r}"[:400])
    print(f"created {sid} pageId={page} under {parent_sid}")


if __name__ == "__main__":
    main()
