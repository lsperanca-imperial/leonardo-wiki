#!/usr/bin/env python3
"""Create Project nodes under hub:reports and ingest each report batch under them.

Does not write repo wiki/**/*.md. Creates live pages via MCP.
One information page per batch; Box files are sources only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import importlib.util

spec = importlib.util.spec_from_file_location("ing", HERE / "ingest-federated-wiki.py")
ing = importlib.util.module_from_spec(spec)
sys.modules["ing"] = ing
spec.loader.exec_module(ing)

WORK = Path("/home/leonardo.data/work/tier-a-batches")
PROVENANCE = {
    "tool": "ingest_report_projects",
    "host": "leonardo.data",
    "workspace": "/home/leonardo.data/leonardo/codebase/leonardo-wiki",
    "conversationId": "7a4cd7e9-495a-4b6c-9028-f291b095516a",
    "title": "report projects under hub:reports",
}
REQUEST = (
    "Each Research Report pack is a Project under Research Reports. "
    "Batch pages sit under their Project; Box files remain sources."
)

# Project nodes to create under hub:reports (Box folder names).
PROJECTS: list[tuple[str, str, str]] = [
    (
        "project:behavioural-revolution",
        "Behavioural revolution",
        "The Behavioural revolution report pack under Box Research Reports.",
    ),
    (
        "project:biodiversity-report",
        "Biodiversity Report",
        "The Biodiversity Report pack under Leonardo insights.",
    ),
    (
        "project:impact-finance-reports",
        "Impact Finance reports",
        "Impact Finance report 1 and Report 2 packs. Both batches are part of this page, not of Research Reports directly.",
    ),
    (
        "project:japan-impact-report",
        "Japan Impact Report",
        "The Japan Impact Report pack under Box Research Reports.",
    ),
    (
        "project:mindset-report",
        "Mindset report",
        "The Impact Mindset report drafts under Box Research Reports.",
    ),
    (
        "project:shareholder-returns",
        "Shareholder Returns",
        "Corporate Sustainability and Shareholder Returns report pack.",
    ),
    (
        "project:us-report",
        "US Report",
        "The US Impact Report pack under Box Research Reports.",
    ),
    (
        "project:reports-other",
        "Other",
        "Miscellaneous report drafts and briefings under Box Research Reports/Other.",
    ),
    (
        "project:reports-loose",
        "Report files",
        "Loose files at the Research Reports root (download links, keys, white-paper PDFs) that are not inside a named pack folder.",
    ),
]

# batch_id -> project id (must match tier_a_batches.PARENTS)
BATCH_PARENT = {
    "report-behavioural-revolution": "project:behavioural-revolution",
    "report-biodiversity-report": "project:biodiversity-report",
    "report-impact-finance-report-1": "project:impact-finance-reports",
    "report-impact-finance-report-2": "project:impact-finance-reports",
    "report-japan-impact-report": "project:japan-impact-report",
    "report-loose": "project:reports-loose",
    "report-mindset-report": "project:mindset-report",
    "report-other": "project:reports-other",
    "report-shareholder-returns": "project:shareholder-returns",
    "report-us-report": "project:us-report",
    "report-decarbonising-plastics-market-model": "project:decarbonising-plastics",
    "report-decarbonising-plastics-methodology": "project:decarbonising-plastics",
}


def page_id(sectio_id: str) -> str:
    return ing._db(
        "SELECT id::text FROM pages WHERE deleted_at IS NULL "
        f"AND properties->>'id' = '{sectio_id}' LIMIT 1;"
    ).strip()


def batch_markdown(batch_id: str, title: str, parent: str, paths: list[str]) -> str:
    body_title = title.removeprefix("Report — ").strip() or title
    # `sources` is not a declared Sectio property — keep Box paths in the body only.
    source_lines = "\n".join(
        f"- box · leonardo · unknown · `{p}` · unknown · 2026-12-07" for p in paths
    )
    return (
        f"---\n"
        f"type: Reference\n"
        f"id: {batch_id}\n"
        f"title: {title}\n"
        f"owner: person:llohann\n"
        f"isPartOf: {parent}\n"
        f"scope: own\n"
        f"---\n\n"
        f"# {body_title}\n\n"
        f"Tier A Box batch `{batch_id}`. "
        f"{len(paths)} file(s) are sources on this page; do not create a page per file.\n\n"
        f"## Sources\n\n{source_lines}\n"
    )


def project_markdown(sid: str, title: str, blurb: str) -> str:
    return (
        f"---\n"
        f"id: {sid}\n"
        f"type: Project\n"
        f"title: {title}\n"
        f"isPartOf: hub:reports\n"
        f"owner: person:llohann\n"
        f"---\n\n"
        f"# {title}\n\n"
        f"{blurb}\n"
    )


def ensure_page(
    mcp: ing.Mcp,
    *,
    space_id: str,
    sid: str,
    title: str,
    markdown: str,
    parent_sid: str,
    dm: ing.Docmost,
    move_n: list[int],
) -> str:
    parent = page_id(parent_sid)
    if not parent:
        raise SystemExit(f"{sid}: parent {parent_sid} missing")
    existing = page_id(sid)
    if existing:
        ing.write_page(
            mcp,
            markdown=markdown,
            title=title,
            space_id=space_id,
            page_id=existing,
            parent_page_id=None,
        )
        cur = ing._db(
            "SELECT coalesce(parent_page_id::text,'') FROM pages "
            f"WHERE id = '{existing}'::uuid AND deleted_at IS NULL;"
        ).strip()
        if cur != parent:
            ing.move_page(dm, existing, parent, move_n)
            print(f"updated {sid} and moved under {parent_sid}")
        else:
            print(f"updated {sid} under {parent_sid}")
        return existing
    result = mcp.call(
        "create_page",
        {
            "spaceId": space_id,
            "title": title,
            "markdown": markdown,
            "parentPageId": parent,
            "requested_by": "l.dallagnol-speranca@imperial.ac.uk",
            "request": REQUEST,
            "reason": f"ingest: report project/batch {sid}"[:200],
            "provenance": PROVENANCE,
        },
    )
    created = (result.get("structuredContent") or {}).get("pageId")
    if not created:
        raise SystemExit(f"{sid}: create failed: {result!r}"[:400])
    print(f"created {sid} pageId={created} under {parent_sid}")
    return created


def main() -> None:
    raise SystemExit(
        "Retired. Report ingest is the durable-knowledge pilot in "
        "deploy/pilot_report_pages.py, not a page of Box paths."
    )
    index = json.loads((WORK / "index.json").read_text(encoding="utf-8"))
    items = {it["id"]: it for it in index["items"]}
    dm = ing.Docmost.admin()
    general = ing.space_by_slug(dm, "general")
    if not general:
        raise SystemExit("General space missing")
    space_id, _ = general
    mcp = ing.Mcp(dm.s)
    move_n = [0]

    if not page_id("hub:reports"):
        raise SystemExit("hub:reports missing")
    if not page_id("project:decarbonising-plastics"):
        raise SystemExit("project:decarbonising-plastics missing")

    for sid, title, blurb in PROJECTS:
        ensure_page(
            mcp,
            space_id=space_id,
            sid=sid,
            title=title,
            markdown=project_markdown(sid, title, blurb),
            parent_sid="hub:reports",
            dm=dm,
            move_n=move_n,
        )

    for batch_id, parent in BATCH_PARENT.items():
        it = items.get(batch_id)
        if not it:
            print(f"skip missing batch {batch_id}")
            continue
        manifest = WORK / it["manifest"]
        paths = [
            line.strip()
            for line in manifest.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        ensure_page(
            mcp,
            space_id=space_id,
            sid=batch_id,
            title=it["title"],
            markdown=batch_markdown(batch_id, it["title"], parent, paths),
            parent_sid=parent,
            dm=dm,
            move_n=move_n,
        )

    # Refresh index isPartOf for report rows (in place).
    for it in index["items"]:
        if it["id"] in BATCH_PARENT:
            it["isPartOf"] = BATCH_PARENT[it["id"]]
    (WORK / "index.json").write_text(
        json.dumps(index, indent=2) + "\n", encoding="utf-8"
    )
    print("index.json report parents updated")


if __name__ == "__main__":
    main()
