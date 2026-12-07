# Data Delivery — parent review

Canonical pages read in full. Routing stubs for ceo-letters, data-requests, data-sharing, davinci, dynamic-dashboard, megazord, and sql-database, plus the `relational-database` redirect, add no fact the canonical lacks. data-architecture, help-desk, industry-report, irp-2026, kpi-extraction, and tbl-platform have no stub.

Ties (megazord, sql-database, davinci, dynamic-dashboard) follow the page text. Lab programmes are already locked to `hub:data-lab`; that lock is used only where the page's own tree is labs-discovery.

| id | verdict | class | parent | why | doubt |
|---|---|---|---|---|---|
| project:ceo-letters | keep | Project | hub:data-delivery | Graph sets Tree: data-delivery, and the done line is the letters product (multi-letter files, precision/recall, scale, research handoff, IRP share), which the page says blocks irp-2026. | Next action says "Track on irp-2026" and the body is thin — keep this as the letters product beside IRP, or fold it into project:irp-2026 until 28 Aug 2026? |
| project:data-architecture | keep | Reference | hub:data-delivery | The page calls itself "the living host/account map — not a migration project" and sets Tree: data-delivery, listing iDrive, both Hetzner hosts, Linode, and the Imperial GPU. | The outline hangs lake-schema decisions under this page. If a Reference cannot be a parent, keep the class as Project? |
| project:data-sharing | keep | Project | hub:data-delivery | The open outcome is "document the product / policies" for the masked dataset, the graph sets tree data-delivery and labs-discovery, and the page sends each delivery to the requests workflow. | |
| project:industry-report | keep | Project | hub:data-lab | Frontmatter tree is labs-discovery, and the done line is the report (layout, graphs, optimal portfolio on real data, handed to editor/comms). | Lab programmes moved under hub:data-lab. If this report must stay in the Data Lab space, which of the four roots should hold it? |
| project:irp-2026 | keep | Project | hub:data-delivery | The page is this year's IRP students, deadline 28 Aug 2026, with graph trees data-delivery and labs-discovery, and the letters and KPI pages say to track the students here. | Move to hub:data-lab if this is lab coordination rather than the data project those extraction pages point at? |
| project:kpi-extraction | keep | Project | hub:data-delivery | Tree is data-delivery, the page blocks irp-2026, and the done line is a cheaper re-evaluated pipeline with the IRP GitHub working (2025 experiments already completed). | The line "Duplicate IRP 2026 parent" — student diary only on project:irp-2026, and this page kept for the pipeline? |
| project:megazord | keep | Project | hub:data-delivery | The graph sets Tree: data-delivery, and the page describes a programmatic ingest redesign that stays in progress and does not block dataset-release. | |
| project:sql-database | keep | Service | hub:data-delivery | The page defines the subject as the live Relational Database on Hetzner 135.181.112.51, sets Tree: data-delivery, and names 65.109.151.165 as the platforms host. | The opening also calls it "a new development item" — Project under hub:data-development if that phrase outweighs the live host and the tree line? |
| service:data-requests | keep | Service | hub:data-delivery | "This is the executable skill surface for sharing", tree data-delivery, with each request a recipe and a Box deliverable, and policies left on data-sharing. | |
| service:davinci | keep | Project | hub:data-delivery | The page sets Tree: data-delivery and defines the hub as "Gen2 model / inference / training (code)", with GOLDEN consolidation code named as lc-consolidation. | The done line is finite (inference remainder, QA, GPU export), so this is a Project. Keep Service if Gen2 inference is standing infrastructure for dataset-release? |
| service:dynamic-dashboard | keep | Service | hub:data-platforms | The page opens "One of three Data Lab platforms. Parent rollup: data-platforms." | |
| service:help-desk | keep | Project | hub:data-delivery | Next action is "Keep as outcome page only", the graph sets Tree: data-delivery, and the done line is a ticket system plus the leonardodata public API (Not Started). | The page also says "Do not build a product in this session" and has no Monday board — discard until the work starts? |
| service:tbl-platform | keep | Service | hub:platforms-and-infrastructure | Leonardo maintains the tbl.leonardocentre.org runtime on 65.109.151.165, and the page says the three Data Lab consumer platforms stay static-dashboard, dynamic-dashboard, and retriever. | The graph line still says Tree: data-delivery (host ops only). Keep that parent if host ops stay on the delivery root? |

## Discard / merge

None in this batch.

Pages that look thin stay separate:

- **project:ceo-letters** and **project:kpi-extraction** stay beside **project:irp-2026** (P2, P3). IRP is this year's student coordination and depends on the two products. Each product page has its own done line and repo. The student diary on IRP is a different subject from the pipeline.
- **service:data-requests** stays beside **project:data-sharing** (P3). The requests page is the delivery surface. The sharing page is the masked dataset and the policy. A policy reader and a delivery reader each need their own page.
- **service:davinci** stays its own page (P2). The page assigns consolidation code to lc-consolidation and keeps Gen2 model, inference, and training here.
- **service:dynamic-dashboard** stays a child of **hub:data-platforms** (P3, P4). The rollup names it as one of three first-class platforms, so a deploy reader can open it on its own.
- **service:tbl-platform** stays outside **hub:data-platforms** (P2). The page keeps the consumer platforms at three and treats TBL as host runtime on the same machine. data-platforms points at it, which earns the node (P4), under **hub:platforms-and-infrastructure**.
- **project:sql-database** stays outside **project:data-architecture** (P4). The architecture page points at the database as its own system.
- **service:help-desk** stays (P4). Its next action is to keep it as an outcome page, and the delivery tree points at it. It is not a folder scaffold.
