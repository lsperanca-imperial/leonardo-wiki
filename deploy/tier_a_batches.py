#!/usr/bin/env python3
"""Split Box mirror tier A into subject batches for the General space.

A batch manifest is the Box inventory, not a wiki page of paths.
Wiki ingest (pilot: Research Reports, 2026-12-07) writes one Project:
why the work exists, who owns it, what to cite, how the work was done,
and one folder pointer. Scratch drafts, chatter, and live files stay in Box.
Nothing here copies file text. NDA paths are held out and not batched.

Default catalogue: /opt/leonardo-brain/ingest-v2/catalogue/catalogue.jsonl
Default output: /home/leonardo.data/work/tier-a-batches/
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

NDA_PREFIX = "Leonardo/03 Research/Data/NDAs - GOLDEN data/"
NDA_NAME = re.compile(r"(?<![a-z0-9])ndas?(?![a-z0-9])", re.IGNORECASE)
CATALOGUE = Path("/opt/leonardo-brain/ingest-v2/catalogue/catalogue.jsonl")
OUT = Path("/home/leonardo.data/work/tier-a-batches")

# Longest prefix wins. A trailing slash matches the folder. A missing slash
# still matches a file whose path equals the prefix without the slash.
PREFIXES: tuple[tuple[str, str, str], ...] = (
    (
        "Leonardo/01 Governance/Centre Monitoring Report/",
        "governance-monitoring",
        "Centre monitoring",
    ),
    ("Leonardo/02 Strategy/Strategy days/", "strategy-days", "Strategy days"),
    ("Leonardo/02 Strategy/IC strategy/", "strategy-ic", "Imperial strategy"),
    (
        "Leonardo/02 Strategy/Strategic Partnerships/",
        "strategy-partnerships",
        "Strategic partnerships",
    ),
    (
        "Leonardo/02 Strategy/Business Development Strategy/",
        "strategy-business-development",
        "Business development",
    ),
    ("Leonardo/02 Strategy/", "strategy-documents", "Strategy documents"),
    (
        "Leonardo/04 Communications/Design and Production/5 year Report (Agenda 2030)/",
        "five-year-report",
        "Five-year report",
    ),
    ("Leonardo/03 Research/Agenda/", "agenda", "Research agenda"),
    (
        "Leonardo/03 Research/Student Projects/",
        "student-projects",
        "Student projects",
    ),
    # Nested BIL under Business for Impact is the same lab — longest prefix wins.
    (
        "Leonardo/03 Research/LABS/Business for Impact/Business Impact Lab (BIL)/",
        "lab-business-impact",
        "Business Impact Lab",
    ),
    (
        "Leonardo/03 Research/LABS/Business for Impact/",
        "lab-business-for-impact",
        "Business for Impact",
    ),
    (
        "Leonardo/03 Research/LABS/Business Impact Lab (BIL)/",
        "lab-business-impact",
        "Business Impact Lab",
    ),
    ("Leonardo/03 Research/LABS/Data Lab/", "lab-data", "Data Lab (Box)"),
    (
        "Leonardo/03 Research/LABS/Market for Impact Labs/Social Impact Lab/",
        "lab-social-impact",
        "Social Impact Lab",
    ),
    (
        "Leonardo/03 Research/LABS/Market for Impact Labs/Modelling/4. Impact finance maturity/",
        "lab-impact-finance",
        "Impact Finance Lab",
    ),
    (
        "Leonardo/03 Research/LABS/Market for Impact Labs/",
        "lab-market-for-impact",
        "Market for Impact",
    ),
    (
        "Leonardo/03 Research/LABS/Leadership Lab/CSO project/",
        "leadership-cso",
        "Leadership — CSO",
    ),
    (
        "Leonardo/03 Research/LABS/Leadership Lab/CD&R/",
        "leadership-cdr",
        "Leadership — CD&R",
    ),
    (
        "Leonardo/03 Research/LABS/Leadership Lab/LYS pre-post test results/",
        "leadership-lys",
        "Leadership — LYS",
    ),
    (
        "Leonardo/03 Research/LABS/Leadership Lab/Test and Assessment Repository/",
        "leadership-assessments",
        "Leadership — assessments",
    ),
    (
        "Leonardo/03 Research/LABS/Leadership Lab/Literature/",
        "leadership-literature",
        "Leadership — literature",
    ),
    (
        "Leonardo/03 Research/LABS/Leadership Lab/Leonardo CEL partnership/",
        "leadership-cel",
        "Leadership — CEL",
    ),
    (
        "Leonardo/03 Research/LABS/Leadership Lab/LIASE/",
        "leadership-liase",
        "Leadership — LIASE",
    ),
    (
        "Leonardo/03 Research/LABS/Leadership Lab/",
        "leadership-other",
        "Leadership Lab",
    ),
    (
        "Leonardo/03 Research/LABS/System level/Evolution Modelling Lab/IRP-RCL-pipeline/Project A - Tingliang_Sun/",
        "rcl-project-a",
        "RCL — Project A",
    ),
    (
        "Leonardo/03 Research/LABS/System level/Evolution Modelling Lab/IRP-RCL-pipeline/Project B - Jiacheng_Zhao/",
        "rcl-project-b",
        "RCL — Project B",
    ),
    (
        "Leonardo/03 Research/LABS/System level/Evolution Modelling Lab/IRP-RCL-pipeline/Project C - Yueheng_Li/",
        "rcl-project-c",
        "RCL — Project C",
    ),
    (
        "Leonardo/03 Research/LABS/System level/Evolution Modelling Lab/IRP-RCL-pipeline/Project D - Elias_King/",
        "rcl-project-d",
        "RCL — Project D",
    ),
    (
        "Leonardo/03 Research/LABS/System level/Evolution Modelling Lab/IRP-RCL-pipeline/Project E - Jun_Wang/",
        "rcl-project-e",
        "RCL — Project E",
    ),
    (
        "Leonardo/03 Research/LABS/System level/Evolution Modelling Lab/IRP-RCL-pipeline/Project F - data validation/",
        "rcl-project-f",
        "RCL — Project F",
    ),
    (
        "Leonardo/03 Research/LABS/System level/Evolution Modelling Lab/IRP-RCL-pipeline/Project G - global analysis/",
        "rcl-project-g",
        "RCL — Project G",
    ),
    (
        "Leonardo/03 Research/LABS/System level/Evolution Modelling Lab/IRP-RCL-pipeline/RCL - Intro and Background/",
        "rcl-intro",
        "RCL — intro",
    ),
    (
        "Leonardo/03 Research/LABS/System level/Evolution Modelling Lab/IRP-RCL-pipeline/RCL Data and Code/",
        "rcl-data-code",
        "RCL — data and code",
    ),
    (
        "Leonardo/03 Research/LABS/System level/Evolution Modelling Lab/IRP-RCL-pipeline/",
        "rcl-notes",
        "RCL — pipeline notes",
    ),
    (
        "Leonardo/03 Research/Grants/ERC/2025 ERC/TRE application/",
        "erc-2025-tre",
        "ERC 2025 — TRE application",
    ),
    (
        "Leonardo/03 Research/Grants/ERC/2025 ERC/TRE Step 2 Interview/",
        "erc-2025-interview",
        "ERC 2025 — interview",
    ),
    (
        "Leonardo/03 Research/Grants/ERC/2025 ERC/Feedback/",
        "erc-2025-feedback",
        "ERC 2025 — feedback",
    ),
    ("Leonardo/03 Research/Grants/ERC/2026 ERC/", "erc-2026", "ERC 2026"),
    ("Leonardo/03 Research/Grants/ERC/", "erc-other", "ERC — other"),
    ("Leonardo/03 Research/Grants/BEST/", "grant-best", "BEST"),
    ("Leonardo/03 Research/Grants/ESRC/", "grant-esrc", "ESRC"),
    (
        "Leonardo/03 Research/Grants/Made Smarter/",
        "grant-made-smarter",
        "Made Smarter",
    ),
    ("Leonardo/03 Research/Grants/", "grants-other", "Other grants"),
    (
        'Leonardo/03 Research/Data/Digital dataset/"Clean" Sustainability Reports/',
        "data-sustainability-reports",
        "Clean sustainability reports",
    ),
    (
        "Leonardo/03 Research/Data/Digital dataset/Data sharing - Working folder for open research projects/",
        "data-sharing",
        "Data sharing",
    ),
    (
        "Leonardo/03 Research/Data/Digital dataset/",
        "data-digital",
        "Digital dataset",
    ),
    ("Leonardo/03 Research/Data/IRPs/", "data-irps", "IRPs"),
    (
        "Leonardo/03 Research/Data/Indices and Rankings/",
        "data-indices",
        "Indices and rankings",
    ),
    ("Leonardo/03 Research/Data/Dataplan/", "data-dataplan", "Dataplan"),
    (
        "Leonardo/03 Research/Data/Relational Database/",
        "data-relational-db",
        "Relational database",
    ),
    ("Leonardo/03 Research/Data/Reports/", "data-reports", "Data reports"),
    ("Leonardo/03 Research/Data/", "data-other", "Other data"),
    (
        "Leonardo/08 Output/Research Pipeline - Output Summaries/",
        "output-summaries",
        "Output summaries",
    ),
    (
        "Leonardo/08 Output/Non academic output/",
        "output-non-academic",
        "Non-academic output",
    ),
    (
        "Leonardo Data/Dataset development and Research/Annotations/",
        "annotations",
        "Annotation codebooks",
    ),
)

# Where the one information page for a batch sits. Narrower page wins.
PARENTS: dict[str, str] = {
    "governance-monitoring": "hub:governance",
    "strategy-days": "hub:centre-strategy",
    "strategy-ic": "hub:centre-strategy",
    "strategy-partnerships": "hub:centre-strategy",
    "strategy-business-development": "hub:centre-strategy",
    "strategy-documents": "hub:centre-strategy",
    "five-year-report": "hub:centre-strategy",
    "agenda": "hub:research",
    "student-projects": "hub:research-projects",
    "lab-business-for-impact": "programme:business-for-impact",
    "lab-business-impact": "programme:business-impact-lab",
    "lab-data": "programme:centre-data-lab",
    "lab-social-impact": "programme:social-impact-lab",
    "lab-impact-finance": "programme:impact-finance-lab",
    "lab-market-for-impact": "programme:market-for-impact",
    "leadership-cso": "programme:leadership-lab",
    "leadership-cdr": "programme:leadership-lab",
    "leadership-lys": "programme:leadership-lab",
    "leadership-assessments": "programme:leadership-lab",
    "leadership-literature": "programme:leadership-lab",
    "leadership-cel": "programme:leadership-lab",
    "leadership-liase": "programme:leadership-lab",
    "leadership-other": "programme:leadership-lab",
    "rcl-project-a": "project:rcl",
    "rcl-project-b": "project:rcl",
    "rcl-project-c": "project:rcl",
    "rcl-project-d": "project:rcl",
    "rcl-project-e": "project:rcl",
    "rcl-project-f": "project:rcl",
    "rcl-project-g": "project:rcl",
    "rcl-intro": "project:rcl",
    "rcl-data-code": "project:rcl",
    "rcl-notes": "project:rcl",
    "erc-2025-tre": "project:erc-2025",
    "erc-2025-interview": "project:erc-2025",
    "erc-2025-feedback": "project:erc-2025",
    "erc-2026": "project:erc-2026",
    "erc-other": "hub:grants",
    "grant-best": "hub:grants",
    "grant-esrc": "hub:grants",
    "grant-made-smarter": "hub:grants",
    "grants-other": "hub:grants",
    "data-sustainability-reports": "hub:digital-dataset",
    "data-sharing": "hub:digital-dataset",
    "data-digital": "hub:digital-dataset",
    "data-irps": "project:irps-data",
    "data-indices": "hub:research-data",
    "data-dataplan": "hub:research-data",
    "data-relational-db": "hub:research-data",
    "data-reports": "hub:research-data",
    "data-other": "hub:research-data",
    "output-loose": "hub:centre-output",
    "output-summaries": "hub:centre-output",
    "output-non-academic": "hub:centre-output",
    "annotations": "programme:centre-data-lab",
    "report-decarbonising-plastics-market-model": "project:decarbonising-plastics",
    "report-decarbonising-plastics-methodology": "project:decarbonising-plastics",
    # Every report pack is a Project under hub:reports (not a bare hub child).
    "report-behavioural-revolution": "project:behavioural-revolution",
    "report-biodiversity-report": "project:biodiversity-report",
    "report-impact-finance-report-1": "project:impact-finance-reports",
    "report-impact-finance-report-2": "project:impact-finance-reports",
    "report-japan-impact-report": "project:japan-impact-report",
    # Loose root files and Other/ are scratch. Not wiki projects.
    "report-loose": "hub:reports",
    "report-mindset-report": "project:mindset-report",
    "report-other": "hub:reports",
    "report-shareholder-returns": "project:shareholder-returns",
    "report-us-report": "project:us-report",
}
KIND_PARENT = {
    "project": "hub:research-projects",
    "paper": "hub:research-papers",
    # Auto report-* without an explicit PARENTS entry still needs a project
    # node created under hub:reports before ingest; do not hang batches on the hub.
    "report": "hub:reports",
    "publication": "hub:publications",
}

AUTO: tuple[tuple[str, str, str], ...] = (
    ("Leonardo/03 Research/PROJECTS/", "project", "Project"),
    ("Leonardo/03 Research/Papers/Papers under review/", "paper", "Paper"),
    ("Leonardo/03 Research/Papers/", "paper", "Paper"),
    (
        "Leonardo/08 Output/Research Reports/Leonardo insights/",
        "report",
        "Report",
    ),
    ("Leonardo/08 Output/Research Reports/", "report", "Report"),
    ("Leonardo/08 Output/Publications/", "publication", "Publication"),
)

TITLES = {bid: title for _prefix, bid, title in PREFIXES}
ORDER = [bid for _prefix, bid, _title in PREFIXES]


def slug(name: str) -> str:
    text = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return text[:48] or "item"


def parent_of(batch_id: str) -> str:
    if batch_id in PARENTS:
        return PARENTS[batch_id]
    kind = batch_id.split("-", 1)[0]
    if kind in KIND_PARENT:
        return KIND_PARENT[kind]
    raise SystemExit(f"no tree parent for batch {batch_id}")


def is_nda(path: str) -> bool:
    return path.startswith(NDA_PREFIX) or NDA_NAME.search(Path(path).name) is not None


def assign(path: str) -> tuple[str, str]:
    """Return (batch id, title). Longest prefix wins."""
    best: tuple[int, str, str] | None = None
    for prefix, bid, title in PREFIXES:
        if (path.startswith(prefix) or path == prefix.rstrip("/")) and (
            best is None or len(prefix) > best[0]
        ):
            best = (len(prefix), bid, title)
    if best:
        return best[1], best[2]
    for prefix, kind, label in AUTO:
        if not path.startswith(prefix):
            continue
        rest = path[len(prefix) :]
        if "/" not in rest:
            return f"{kind}-loose", f"{label} files"
        folder = rest.split("/", 1)[0]
        return f"{kind}-{slug(folder)}", f"{label} — {folder}"
    if path.startswith("Leonardo/08 Output/") and "/" not in path.removeprefix(
        "Leonardo/08 Output/"
    ):
        return "output-loose", "Other output"
    parent = str(Path(path).parent)
    return "unplaced-" + slug(parent), parent


def load_tier_a(catalogue: Path) -> tuple[list[str], list[str]]:
    keep: list[str] = []
    held: list[str] = []
    with catalogue.open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            path = str(row.get("path") or "")
            if str(row.get("tier") or "") != "A":
                continue
            if is_nda(path):
                held.append(path)
            else:
                keep.append(path)
    return keep, held


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalogue", type=Path, default=CATALOGUE)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    keep, held = load_tier_a(args.catalogue)
    groups: dict[str, list[str]] = defaultdict(list)
    titles: dict[str, str] = {}
    for path in keep:
        bid, title = assign(path)
        groups[bid].append(path)
        titles[bid] = TITLES.get(bid, title)
    # ORDER can list the same batch id twice when two prefixes share it.
    known = list(dict.fromkeys(bid for bid in ORDER if bid in groups))
    extra = sorted(set(groups) - set(known))
    sequence = known + extra
    batch_dir = args.out / "batches"
    batch_dir.mkdir(parents=True, exist_ok=True)
    for old in batch_dir.glob("*.txt"):
        old.unlink()
    index = []
    for number, bid in enumerate(sequence, start=1):
        paths = sorted(groups[bid])
        name = f"{number:02d}-{bid}.txt"
        (batch_dir / name).write_text("\n".join(paths) + "\n", encoding="utf-8")
        index.append(
            {
                "n": number,
                "id": bid,
                "title": titles[bid],
                "files": len(paths),
                "space": "general",
                "isPartOf": parent_of(bid),
                "page": "one information page; files are sources",
                "manifest": f"batches/{name}",
            }
        )
    payload = {
        "space": "general",
        "rule": "One page per batch in General, under the Centre tree. Do not create a page per file. Do not ingest into Data Lab.",
        "catalogue": str(args.catalogue),
        "batched": len(keep),
        "batches": len(index),
        "held_nda": sorted(held),
        "items": index,
    }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "index.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    print(f"batches {len(index)} files {len(keep)} held_nda {len(held)}")
    for item in index:
        print(f"{item['n']:02d} {item['files']:4}  {item['isPartOf']}  {item['title']}")


if __name__ == "__main__":
    main()
