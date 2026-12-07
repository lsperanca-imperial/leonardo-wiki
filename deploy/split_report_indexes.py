#!/usr/bin/env python3
"""Replace report link-indexes with a short parent and children that say what the files are.

A child keeps the Box paths. The parent only names the children.
"""

from __future__ import annotations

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
    "tool": "split_report_indexes",
    "host": "leonardo.data",
    "workspace": "/home/leonardo.data/leonardo/codebase/leonardo-wiki",
    "conversationId": "7a4cd7e9-495a-4b6c-9028-f291b095516a",
    "title": "split report indexes into children",
}
REQUEST = (
    "Report batch pages must not be unexplained link indexes. "
    "Each group of files is a child page that says what those files are."
)

# (child id suffix, title, about, path substring or None for the rest)
# First matching substring wins. None is the remainder.
Group = tuple[str, str, str, str | None]

SPLITS: dict[str, tuple[str, list[Group]]] = {
    "report-biodiversity-report": (
        "HSBC / Leonardo biodiversity report pack. The parent names the parts; file lists sit on the child that says what they are.",
        [
            (
                "published",
                "Published PDFs",
                "The two finished PDFs at the folder root: the English summary and the HSBC edition. These are the report to cite, not a draft.",
                None,
            ),
            (
                "charts",
                "Charts and universe data",
                "Spreadsheets and one slide deck of the graphs and universe statistics behind the biodiversity figures. Not the written report.",
                "/data/",
            ),
            (
                "feedback",
                "HSBC feedback and press drafts",
                "HSBC comments on drafts, press-release versions, a lessons-learnt note, and the November 2023 webinar note.",
                "/FEEDBACKS/",
            ),
            (
                "text",
                "Report text drafts",
                "Successive drafts of the report wording under Old versions/Text of the Report. Not the designed PDF.",
                "/Text of the Report/",
            ),
            (
                "social",
                "Social media assets",
                "Social posts and assets made to launch the biodiversity report.",
                "/Social media assets/",
            ),
            (
                "slides",
                "Slide decks",
                "Earlier slide decks of the biodiversity report, kept under Old versions.",
                "/Slide deck/",
            ),
            (
                "images",
                "Image ideas",
                "Image-idea files for the report design, not the report text.",
                "/Image ideas/",
            ),
            (
                "earlier",
                "Earlier designed drafts",
                "Numbered designed PDFs, COP15 decks, launch emails, and other files in Old versions that are not text, slides, social, or image ideas.",
                "/Old versions of report/",
            ),
        ],
    ),
    "report-decarbonising-plastics-methodology": (
        "Methodology pack for decarbonising plastics / chemical insetting. Children separate the finished white paper, the academic paper, and old drafts.",
        [
            (
                "academic",
                "Academic paper",
                "Files for the academic paper that sits beside the white paper, under Academic paper/.",
                "/Academic paper/",
            ),
            (
                "old",
                "Earlier methodology drafts",
                "Superseded methodology drafts under Old/. The finished white paper is the sibling page, not these.",
                "/Old/",
            ),
            (
                "final",
                "Finished white paper",
                "The final insetting white paper and its executive summary.",
                None,
            ),
        ],
    ),
    "report-decarbonising-plastics-market-model": (
        "Market-model pack: the white paper, the UNGA slides, and the roundtable notes. They are different artefacts.",
        [
            (
                "unga",
                "UNGA slides",
                "Slide decks shown around UNGA 2025 for the chemicals decarbonisation market model. Not the white paper PDF.",
                "UNGA slides",
            ),
            (
                "whitepaper",
                "Market model white papers",
                "PDF white papers of the chemicals decarbonisation market model, including the working draft and V3.",
                ".pdf",
            ),
            (
                "roundtable",
                "Roundtable notes",
                "Speaker notes, a syllabus, and a photo email from the carbon roundtable. Not the white paper.",
                None,
            ),
        ],
    ),
    "report-japan-impact-report": (
        "Japan impact report. One current PDF; the rest is the archive of earlier files.",
        [
            (
                "archive",
                "Archive",
                "Earlier Japan impact report files kept under Archive/. The current PDF is the sibling page.",
                "/Archive/",
            ),
            (
                "current",
                "Current PDF",
                "Impact-driven alpha in Japan, 30 Sep 2026 PDF. This is the report to cite.",
                None,
            ),
        ],
    ),
    "report-us-report": (
        "US impact report. One current PDF; the rest is the archive.",
        [
            (
                "archive",
                "Archive",
                "Earlier US impact report files kept under Archive/.",
                "/Archive/",
            ),
            (
                "current",
                "Current PDF",
                "Impact-driven alpha in the US, 30 Sep 2026 PDF. This is the report to cite.",
                None,
            ),
        ],
    ),
    "report-shareholder-returns": (
        "Shareholder-returns report. One final PDF; development versions are a separate child.",
        [
            (
                "dev",
                "Development versions",
                "Working versions of Corporate Sustainability and Shareholder Returns. The final PDF is the sibling page.",
                "/Development versions/",
            ),
            (
                "final",
                "Final PDF",
                "Corporate Sustainability and Shareholder Returns, final PDF. This is the report to cite.",
                None,
            ),
        ],
    ),
    "report-mindset-report": (
        "Impact mindset report drafts and the maturity matrix. They are different documents.",
        [
            (
                "matrix",
                "Maturity matrix",
                "The impact mindset and maturity matrix, and the levels-of-maturity note. Not the narrative report drafts.",
                "Maturity",
            ),
            (
                "drafts",
                "Report drafts",
                "Successive drafts of the Leonardo Impact Mindset report (October 2026 and numbered versions).",
                None,
            ),
        ],
    ),
    "report-other": (
        "Loose files under Research Reports/Other. Grouped by what they are, not dumped as one list.",
        [
            (
                "carbon",
                "Carbon emissions report drafts",
                "Draft structures and a template for a carbon-emissions report. Not a finished Leonardo insight.",
                "carbon",
            ),
            (
                "committee",
                "Insights editorial committee",
                "Expert-committee notes, editorial-board terms of reference, and Leonardo Insights report drafts with comments.",
                "Insights",
            ),
            (
                "questionnaire",
                "Questionnaires and interview guide",
                "Draft questionnaires (with and without CK notes).",
                "questionnaire",
            ),
            (
                "interview",
                "Interview guide",
                "Interview guide for Maurizio.",
                "Interview guide",
            ),
            (
                "rest",
                "Briefings, proposals, and planning",
                "Remaining Other-folder files: COP27 briefing, ESG article, proposals, biodiversity-finance guide, brainstorm, and planning notes.",
                None,
            ),
        ],
    ),
    "report-loose": (
        "Files sitting in the Research Reports root, not inside a named pack folder.",
        [
            (
                "links",
                "Download link notes",
                "Word notes that list download links for research reports. They point elsewhere; they are not a report.",
                "Download links",
            ),
            (
                "keynote",
                "Impact Insights keynote",
                "Impact Insights.key — a Keynote deck, not a written report.",
                "Impact Insights.key",
            ),
            (
                "whitepaper",
                "Chemicals white paper PDFs",
                "Two copies of White Paper 2 (market model for decarbonisation of chemicals) dropped in the reports root. The pack they belong with is Decarbonising Plastics.",
                "White Paper 2",
            ),
        ],
    ),
}

# Pages with few files: explain each file in prose. No child index.
PROSE = {
    "report-behavioural-revolution": """# Behavioural revolution

Two files, different jobs:

- `A_Behavioural_Revolution_Final.pdf` — the finished Behavioural Revolution report.
- `Leonardo_Centre_QRSlide_Impact_Finance  -  Read-Only.pptx` — a slide with a QR code pointing at Impact Finance. It is not the report.
""",
    "report-impact-finance-report-1": """# Impact Finance report 1

One file: `FinanceReport.pdf` under Leonardo insights / Impact Finance report 1. This is that report's PDF, not a draft folder.
""",
    "report-impact-finance-report-2": """# Impact Finance Report 2

One file: `FinanceReport_AW_11.09.25.pdf` (artwork dated 11 Sep 2025) under Leonardo insights / Impact Finance Report 2. This is that report's PDF.
""",
}


def page_id(sectio_id: str) -> str:
    return ing._db(
        "SELECT id::text FROM pages WHERE deleted_at IS NULL "
        f"AND properties->>'id' = '{sectio_id}' LIMIT 1;"
    ).strip()


def sectio(batch_id: str) -> str:
    return f"reference:{batch_id}"


def ref_md(sid: str, title: str, parent: str, about: str, paths: list[str]) -> str:
    lines = "\n".join(f"- `{p}`" for p in paths)
    return (
        f"---\n"
        f"type: Reference\n"
        f"id: {sid}\n"
        f"title: {title}\n"
        f"owner: person:llohann\n"
        f"isPartOf: {parent}\n"
        f"scope: own\n"
        f"---\n\n"
        f"# {title}\n\n"
        f"{about}\n\n"
        f"## Files\n\n{lines}\n"
    )


def parent_md(
    sid: str, title: str, parent: str, about: str, children: list[tuple[str, str]]
) -> str:
    body = "\n".join(f"- **{name}** — {blurb}" for name, blurb in children)
    return (
        f"---\n"
        f"type: Reference\n"
        f"id: {sid}\n"
        f"title: {title}\n"
        f"owner: person:llohann\n"
        f"isPartOf: {parent}\n"
        f"scope: own\n"
        f"---\n\n"
        f"# {title.removeprefix('Report — ').strip() or title}\n\n"
        f"{about}\n\n"
        f"## Parts\n\n{body}\n"
    )


def prose_md(sid: str, title: str, parent: str, body: str) -> str:
    return (
        f"---\n"
        f"type: Reference\n"
        f"id: {sid}\n"
        f"title: {title}\n"
        f"owner: person:llohann\n"
        f"isPartOf: {parent}\n"
        f"scope: own\n"
        f"---\n\n{body}"
    )


def assign(paths: list[str], groups: list[Group]) -> dict[str, list[str]]:
    buckets: dict[str, list[str]] = {g[0]: [] for g in groups}
    rest = next((g[0] for g in groups if g[3] is None), None)
    missed: list[str] = []
    for path in paths:
        hit = None
        for suffix, _title, _about, needle in groups:
            if needle and needle in path:
                hit = suffix
                break
        if hit is None:
            hit = rest
        if hit is None:
            missed.append(path)
            continue
        buckets[hit].append(path)
    if missed:
        raise SystemExit(f"unassigned: {missed[:5]}")
    return buckets


def ensure(
    mcp: ing.Mcp,
    dm: ing.Docmost,
    space_id: str,
    sid: str,
    title: str,
    markdown: str,
    parent_sid: str,
    move_n: list[int],
    also: str | None = None,
) -> None:
    parent = page_id(parent_sid)
    if not parent:
        raise SystemExit(f"{sid}: parent {parent_sid} missing")
    existing = page_id(sid) or (page_id(also) if also else "")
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
        print(f"updated {sid}")
        return
    result = mcp.call(
        "create_page",
        {
            "spaceId": space_id,
            "title": title,
            "markdown": markdown,
            "parentPageId": parent,
            "requested_by": "l.dallagnol-speranca@imperial.ac.uk",
            "request": REQUEST,
            "reason": f"split index: {sid}"[:200],
            "provenance": PROVENANCE,
        },
    )
    created = (result.get("structuredContent") or {}).get("pageId")
    if not created:
        raise SystemExit(f"{sid}: create failed: {result!r}"[:400])
    print(f"created {sid}")


def manifest(batch_id: str) -> list[str]:
    folder = WORK / "batches"
    hits = list(folder.glob(f"*-{batch_id}.txt"))
    if len(hits) != 1:
        raise SystemExit(f"manifest for {batch_id}: {hits}")
    return [ln.strip() for ln in hits[0].read_text().splitlines() if ln.strip()]


def batch_row(batch_id: str) -> tuple[str, str, str]:
    """Page uuid, current isPartOf, title. Accepts the old id or reference: id."""
    row = ing._db(
        "SELECT id::text || '|' || coalesce(properties->>'isPartOf','') || '|' || title "
        "FROM pages WHERE deleted_at IS NULL AND properties->>'id' IN "
        f"('{batch_id}', 'reference:{batch_id}') LIMIT 1;"
    ).strip()
    if not row or row.count("|") < 2:
        raise SystemExit(f"{batch_id} missing")
    page, parent, title = row.split("|", 2)
    return page, parent, title


def main() -> None:
    raise SystemExit(
        "Retired. Path-list children violate the durable-knowledge postulate. "
        "Use deploy/pilot_report_pages.py."
    )
    dm = ing.Docmost.admin()
    general = ing.space_by_slug(dm, "general")
    if not general:
        raise SystemExit("General missing")
    space_id, _ = general
    mcp = ing.Mcp(dm.s)
    move_n = [0]

    for batch_id, (about, groups) in SPLITS.items():
        paths = manifest(batch_id)
        buckets = assign(paths, groups)
        missing = [p for p in paths if not any(p in b for b in buckets.values())]
        if missing:
            raise SystemExit(f"{batch_id} unassigned {missing[:3]}")
        empty = [g[1] for g in groups if not buckets[g[0]]]
        if empty:
            raise SystemExit(f"{batch_id} empty groups {empty}")
        _page, parent_sid, title = batch_row(batch_id)
        parent_ref = sectio(batch_id)
        # Parent id must be prefix:stem before children can name it.
        ensure(
            mcp,
            dm,
            space_id,
            parent_ref,
            title,
            parent_md(parent_ref, title, parent_sid, about, []),
            parent_sid,
            move_n,
            also=batch_id,
        )
        blurbs = []
        for suffix, child_title, child_about, _needle in groups:
            cid = f"{parent_ref}-{suffix}"
            files = buckets[suffix]
            ensure(
                mcp,
                dm,
                space_id,
                cid,
                child_title,
                ref_md(cid, child_title, parent_ref, child_about, files),
                parent_ref,
                move_n,
            )
            blurbs.append((child_title, child_about))
        ensure(
            mcp,
            dm,
            space_id,
            parent_ref,
            title,
            parent_md(parent_ref, title, parent_sid, about, blurbs),
            parent_sid,
            move_n,
            also=batch_id,
        )

    for batch_id, body in PROSE.items():
        _page, parent_sid, title = batch_row(batch_id)
        parent_ref = sectio(batch_id)
        ensure(
            mcp,
            dm,
            space_id,
            parent_ref,
            title,
            prose_md(parent_ref, title, parent_sid, body),
            parent_sid,
            move_n,
            also=batch_id,
        )
    print("done")


if __name__ == "__main__":
    main()
