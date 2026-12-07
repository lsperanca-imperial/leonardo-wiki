#!/usr/bin/env python3
"""Pilot for full Tier A ingest: Research Reports as durable Centre knowledge.

One Project per report. The page says why it exists, who owns it, what to
cite, how the work was done, and where the Box folder is. Scratch drafts,
archives, and loose files are not pages. This script trashes the path-list
pages created before the postulate and rewrites the eight projects.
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

PROVENANCE = {
    "tool": "pilot_report_pages",
    "host": "leonardo.data",
    "workspace": "/home/leonardo.data/leonardo/codebase/leonardo-wiki",
    "conversationId": "7a4cd7e9-495a-4b6c-9028-f291b095516a",
    "title": "research reports durable-knowledge pilot",
}
REASON = "Pilot: report page holds why, owner, citeable file, and method"

HUB = """---
id: hub:reports
type: Hub
title: Research Reports
altLabel:
  - page:reports
isPartOf: hub:centre-output
owner: person:llohann
---

# Research Reports

Centre research reports under Box `08 Output/Research Reports`, including Leonardo insights. Non-academic output and one-page research summaries stay on Output beside this page.

## How a report is filed

One Project per report. The page says why the work exists, who owns it, which file to cite, how the work was done, and the Box folder. Scratch drafts, archives, chatter, and loose files stay in Box. `Other/` and files sitting loose in the Research Reports root are not projects. This is the pilot for the rest of Tier A ingest.
"""

PROJECTS: dict[str, str] = {
    "project:decarbonising-plastics": """---
id: project:decarbonising-plastics
type: Project
title: Decarbonising Plastics
isPartOf: hub:reports
owner: person:llohann
---

# Decarbonising Plastics

A Research Reports pack on decarbonising plastics, filed as two finished white papers under Leonardo insights. It sits on Research Reports, not on a lab page. Owner of this wiki page is Llohann until a report owner is named on a Person page.

## What to cite

- Market model: `Leonardo/08 Output/Research Reports/Leonardo insights/Decarbonising Plastics - Market model/White Paper2 - Market Model V3.pdf`
- Methodology: `Leonardo/08 Output/Research Reports/Leonardo insights/Decarbonising Plastics - Methodology/White Paper - Insetting-Based Decarbonisation for the Chemical Industry - Final.pdf` and the executive summary beside it.

## How the work was done

Two tracks. The market-model folder holds the white paper (a September 2025 chemicals decarb PDF is also there). The methodology folder holds the insetting white paper. An academic-paper folder and an Old folder sit beside the methodology; UNGA slides and roundtable notes sit beside the market model. Those are working files. They stay in Box.

## Box

`Leonardo/08 Output/Research Reports/Leonardo insights/Decarbonising Plastics - Market model/` and `.../Decarbonising Plastics - Methodology/`.
""",
    "project:behavioural-revolution": """---
id: project:behavioural-revolution
type: Project
title: Behavioural revolution
isPartOf: hub:reports
owner: person:llohann
---

# Behavioural revolution

A finished Research Reports piece. Why it was commissioned is not stated in the folder, only the title and the final PDF. Owner of this wiki page is Llohann until a report owner is named.

## What to cite

`Leonardo/08 Output/Research Reports/Behavioural revolution/A_Behavioural_Revolution_Final.pdf`

## How the work was done

The folder holds that PDF. A second file is a read-only slide with a QR code pointing at Impact Finance. That slide is not the report.

## Box

`Leonardo/08 Output/Research Reports/Behavioural revolution/`
""",
    "project:biodiversity-report": """---
id: project:biodiversity-report
type: Project
title: Biodiversity Report
isPartOf: hub:reports
owner: person:llohann
---

# Biodiversity Report

An HSBC and Leonardo research report on corporate biodiversity, published as designed PDFs. It sits under Research Reports / Leonardo insights. Owner of this wiki page is Llohann until a report owner is named.

## What to cite

- `Leonardo/08 Output/Research Reports/Leonardo insights/Biodiversity Report/Leonardo_HSBC_Biodiversity_report.pdf`
- `Leonardo/08 Output/Research Reports/Leonardo insights/Biodiversity Report/Leonardo_BiodiversityFinal_ES.pdf` (English summary)

## How the work was done

The citeable files are the designed PDFs at the folder root. Figures were drawn from spreadsheets and a slide deck in `data/`. HSBC comments, press drafts, and a lessons note are in `FEEDBACKS/`. Earlier wording, designed drafts, slide decks, and launch assets are in `Old versions of report/`. Those working files stay in Box.

## Box

`Leonardo/08 Output/Research Reports/Leonardo insights/Biodiversity Report/`
""",
    "project:impact-finance-reports": """---
id: project:impact-finance-reports
type: Project
title: Impact Finance reports
isPartOf: hub:reports
owner: person:llohann
---

# Impact Finance reports

Two Leonardo insights PDFs, report 1 and report 2. The folders do not say who commissioned them or what was decided beyond the files themselves. Owner of this wiki page is Llohann until a report owner is named.

## What to cite

- Report 1: `Leonardo/08 Output/Research Reports/Leonardo insights/Impact Finance report 1/FinanceReport.pdf`
- Report 2: `Leonardo/08 Output/Research Reports/Leonardo insights/Impact Finance Report 2/FinanceReport_AW_11.09.25.pdf` (artwork file dated 11 Sep 2025)

## How the work was done

Each report is a single PDF in its own folder. No draft series is in these two folders.

## Box

`Leonardo/08 Output/Research Reports/Leonardo insights/Impact Finance report 1/` and `.../Impact Finance Report 2/`.
""",
    "project:japan-impact-report": """---
id: project:japan-impact-report
type: Project
title: Japan Impact Report
isPartOf: hub:reports
owner: person:llohann
---

# Japan Impact Report

The Japan edition of the impact-driven alpha report. It sits under Research Reports, paired in subject with the US edition, which is its own project. Owner of this wiki page is Llohann until a report owner is named.

## What to cite

`Leonardo/08 Output/Research Reports/Japan Impact Report/Impact-driven alpha inJapan_300926.pdf`

## How the work was done

The current file is that PDF, dated in the name 30 Sep 2026. Earlier files are in `Archive/` and stay in Box.

## Box

`Leonardo/08 Output/Research Reports/Japan Impact Report/`
""",
    "project:us-report": """---
id: project:us-report
type: Project
title: US Report
isPartOf: hub:reports
owner: person:llohann
---

# US Report

The US edition of the impact-driven alpha report. Same series as the Japan Impact Report, filed as its own project. Owner of this wiki page is Llohann until a report owner is named.

## What to cite

`Leonardo/08 Output/Research Reports/US Report/Impact-driven alpha in US_300926.pdf`

## How the work was done

The current file is that PDF, dated in the name 30 Sep 2026. Earlier files are in `Archive/` and stay in Box.

## Box

`Leonardo/08 Output/Research Reports/US Report/`
""",
    "project:shareholder-returns": """---
id: project:shareholder-returns
type: Project
title: Shareholder Returns
isPartOf: hub:reports
owner: person:llohann
---

# Shareholder Returns

A finished report on corporate sustainability and shareholder returns. Owner of this wiki page is Llohann until a report owner is named.

## What to cite

`Leonardo/08 Output/Research Reports/Shareholder Returns/Corporate_Sustainability_and_Shareholder_Returns Final.pdf`

## How the work was done

The citeable file is the PDF named Final. Earlier drafts are in `Development versions/` and stay in Box.

## Box

`Leonardo/08 Output/Research Reports/Shareholder Returns/`
""",
    "project:mindset-report": """---
id: project:mindset-report
type: Project
title: Mindset report
isPartOf: hub:reports
owner: person:llohann
---

# Mindset report

An impact-mindset report that is still in draft, plus a separate maturity matrix. There is no file named final. Owner of this wiki page is Llohann until a report owner is named.

## What to cite

Latest filename in the folder: `Leonardo/08 Output/Research Reports/Mindset report/Leonardo_Impact_Mindset_Report draft v16.docx`. It is a draft, not a published decision.

## How the work was done

Word drafts run through v10, v16, and an October 2026 draft with initials mz vb. Beside them: `Impact Mindset and Maturity Matrix vNov11.docx` and `Levels of Impact Maturity.docx`. The other drafts stay in Box.

## Box

`Leonardo/08 Output/Research Reports/Mindset report/`
""",
}


def page_uuid(sectio_id: str) -> str:
    return ing._db(
        "SELECT id::text FROM pages WHERE deleted_at IS NULL "
        f"AND properties->>'id' = '{sectio_id}' LIMIT 1;"
    ).strip()


def trash_ids() -> list[tuple[str, str]]:
    """Deepest first: path-list pages, then the scratch projects."""
    rows = ing._db(
        """
        WITH RECURSIVE tree AS (
          SELECT id, parent_page_id, properties->>'id' AS sid, 0 AS depth
          FROM pages
          WHERE deleted_at IS NULL
            AND properties->>'id' IN (
              'reference:report-decarbonising-plastics-market-model',
              'reference:report-decarbonising-plastics-methodology',
              'reference:report-behavioural-revolution',
              'reference:report-biodiversity-report',
              'reference:report-impact-finance-report-1',
              'reference:report-impact-finance-report-2',
              'reference:report-japan-impact-report',
              'reference:report-us-report',
              'reference:report-shareholder-returns',
              'reference:report-mindset-report',
              'reference:report-other',
              'reference:report-loose',
              'project:reports-other',
              'project:reports-loose'
            )
          UNION ALL
          SELECT p.id, p.parent_page_id, p.properties->>'id', tree.depth + 1
          FROM pages p
          JOIN tree ON p.parent_page_id = tree.id
          WHERE p.deleted_at IS NULL
        )
        SELECT depth::text || '|' || id::text || '|' || coalesce(sid, '')
        FROM tree
        ORDER BY depth DESC, sid;
        """
    )
    out = []
    for line in rows.splitlines():
        if not line.strip():
            continue
        _depth, uid, sid = line.split("|", 2)
        out.append((sid or uid, uid))
    return out


def main() -> None:
    dm = ing.Docmost.admin()
    mcp = ing.Mcp(dm.s)
    for sid, uid in trash_ids():
        mcp.call("trash_page", {"pageId": uid, "confirm": True})
        print(f"trashed {sid}")
    for sid, markdown in PROJECTS.items():
        uid = page_uuid(sid)
        if not uid:
            raise SystemExit(f"missing {sid}")
        title = markdown.split("title: ", 1)[1].split("\n", 1)[0].strip()
        mcp.call(
            "update_page",
            {
                "pageId": uid,
                "title": title,
                "markdown": markdown,
                "mode": "replace",
                "reason": REASON,
                "provenance": PROVENANCE,
            },
        )
        print(f"rewrote {sid}")
    hub = page_uuid("hub:reports")
    mcp.call(
        "update_page",
        {
            "pageId": hub,
            "title": "Reports",
            "markdown": HUB,
            "mode": "replace",
            "reason": REASON,
            "provenance": PROVENANCE,
        },
    )
    print("rewrote hub:reports")


if __name__ == "__main__":
    main()
