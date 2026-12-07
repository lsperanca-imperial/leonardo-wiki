# Batch platforms — parent review

Locked, and left as locked:

- `hub:platforms-and-infrastructure` is a root and `isPartOf` `hub:data-lab` (General).
- `hub:data-platforms` stays a Hub under that root. `service:static-dashboard` stays `isPartOf` `hub:data-platforms`. No page named Leonardo Dashboard.

`service:dynamic-dashboard` was tied to `hub:data-delivery`. The page says it is one of the three Data Lab platforms and names parent rollup `data-platforms`. `tree: data-delivery` is the old fan-out tag (refresh after LC publish). Parent is `hub:data-platforms`.

## What those two pages contain

### service:cybersecurity

Ops-security subhub for the WordPress portal at `data.leonardocentre.org` on the platforms host (`65.109.151.165`), filed under `data-platforms`, and the page says this is not a fourth consumer platform.
Scope is Wordfence findings, plugin updates and deletes, known-file repairs, and exposed debug artifacts. Account and Box security stay on `data-architecture` and `data-inventory`.
The body is the 2026-11-17 disposition table: Formidable, WP Mail Logging, WP All Import, File Manager, Rest Routes, Duplicator, Profile Builder, known files, GP Premium deferred, Login Designer still open.
Next action on the page is the Login Designer keep-or-remove decision, holding GP Premium until the license or the contributor roster changes, and P2 upgrades only when asked.

### service:leonardo-data

Linux user `leonardo.data` on Hetzner `135.181.112.51` (same machine as `sql-database` and `leonardo-brain`), for Data Lab file ops, the codebase checkout, and rclone.
Box default is the local mirror (`~/box-mirror`, `/srv/box/mirror`); `BOX_DATA_PATH` is the mirror Data tree. Live FUSE (`~/Box`, `/srv/box/live`) is the `leonardo-brain` mount.
Also records Imperial OneDrive (`onedrive:`), the 2026-10-05 workstation transfer against the laptop, Lian IONOS mail, Monday MCP, and the WordPress user-admin MCP.
The page separates this login from the iDrive lake and from the `leonardo-brain` account.

## Same subject or not

- `service:caddy` and `service:leonardo-caddy` are the same subject. The edge page is the long one (shared Caddy on `135.181.112.51`, Walter's check, Leonardo sibling suite) and its aliases include `leonardo-caddy`. The entity page is the repo card and points at `[[caddy]]`.
- `service:retriever` and `project:iretriever` are the same product. Retriever is the GOLDEN Retriever platform. `iretriever` is the `src/iretriever` package README inside that repo (LanceDB connector, ingest, CLI), not a second service.

## Table

| id | verdict | class | parent | why | doubt |
|---|---|---|---|---|---|
| service:leonardo-brain | reparent | Service | hub:platforms-and-infrastructure | Box-mount owner on the same host as leonardo-data; the page's job is to keep that login distinct. | Host login, kept Service so it stays the same class as leonardo-data. |
| service:leonardo-nodes | keep | Service | hub:ai-automation | Auditable pipeline framework; the data-lab page places it under AI automation. The README compile is already folded into this id. | Canonical file is a routing stub plus a package README. The subject is the framework, so the page stays. |
| service:leonardo-wiki | keep | Service | hub:ai-automation | Running Docmost wiki; the page's parent line is the AI-automation knowledge lane. | — |
| service:lian | reclass | Person | person:llohann | Identity, IONOS mail, and the split from Lisa and from the desktop host. | Doubt: agent, not a human. Person is the closest allowed class. General, under llohann, because isPartOf stays in one space. |
| service:lisa | reclass | Person | person:llohann | Hermes PA identity and the desktop-host namesake split. | Same doubt as lian. |
| service:annotation-platform | keep | Service | hub:platforms-and-infrastructure | Audition web app on `135.181.112.51`. data-platforms names only three consumer platforms. | `tree: data-delivery` is the old fan-out tag. |
| service:leonardo-caddy | merge | Service | service:caddy | Same subject as the Caddy edge page (P2, P3). | — |
| service:caddy | reparent | Service | hub:platforms-and-infrastructure | Shared public edge for CML and the `*.leonardocentre.org` siblings. | data-platforms lists the repo as edge tests; the edge is wider than the three platforms. |
| service:leonardo-data | keep | Service | hub:platforms-and-infrastructure | Data-host login: mirror, codebase, rclone. | Host login rather than a product; same class as leonardo-brain. |
| service:cybersecurity | reclass | Hub | hub:data-platforms | The page calls itself an ops subhub and sets parent data-platforms. | Programme also fits ongoing ops. Service would read as another platform, which the page rules out. |
| service:embeddings | keep | Service | hub:data-platforms | TEI on the platforms host. Cycle refresh of vectors stays on the retriever path. | The hub's child list names three products; TEI is supporting infra on that host. |
| service:retriever | keep | Service | hub:data-platforms | One of the three platforms; the page names parent rollup data-platforms. | — |
| service:static-dashboard | keep | Service | hub:data-platforms | Human lock. One of the three; the page names that rollup. | — |
| service:dynamic-dashboard | reparent | Service | hub:data-platforms | One of the three; the page names parent rollup data-platforms. | The tie was `tree: data-delivery`, which records the post-publish refresh. |
| hub:data-platforms | keep | Hub | hub:platforms-and-infrastructure | Human lock. Rollup of the three platforms plus the security subhub. | The tree proposal called this a merge into the platforms root. That merge stays rejected. |
| project:auth-unification | keep | Project | hub:data-platforms | Time-bound single-issuer work across vis and retriever; readiness never. | — |
| project:database | discard | — | service:retriever | `database/README.md` compile: parquet, embeddings, BM25, LanceDB paths (P4). | — |
| project:frontend | discard | — | service:dynamic-dashboard | `frontend/README.md` is the Vite template in leonardo-visualizations (P4). | — |
| project:iretriever | discard | — | service:retriever | `src/iretriever/README.md` of the Retriever product (P2, P4). | — |
| project:nginx | discard | — | service:dynamic-dashboard | `deploy/nginx/README.md` for dviz; the live vhost is already on dviz-production-deploy (P4). | — |
| proposal:2026-11-20-bookstack-federated-wiki | reparent | Proposal | service:leonardo-wiki | Parked alternative for where the federated wiki lives. Docmost is the service that shipped. | The page's own parent line is ai-automation. The wiki service is the narrower place. |
| proposal:2026-12-01-conversation-export | keep | Proposal | service:leonardo-wiki | Open idea, stated as outside Package 3. | — |
| proposal:2026-12-01-organization-tree-general | keep | Proposal | service:leonardo-wiki | Open idea: Labs and People in General, Data Lab linked by isAbout. | The subject is the Centre tree. It stays a proposal on the wiki until that tree exists. |
| proposal:2026-12-01-package-3-human-classes | keep | Proposal | service:leonardo-wiki | The class and re-ingest plan for this wiki. | — |
| proposal:2026-12-01-skills-agents-wiki-sot | keep | Proposal | service:leonardo-wiki | Open idea; git remains the skill source of truth. | — |
| proposal:2026-12-01-tier-a-wiki-pages | keep | Proposal | service:leonardo-wiki | Box Tier A becomes wiki pages on this service. | Depends on box-transverse; the pages are the wiki's subject. |
| proposal:2026-12-01-top-hubs-vs-box | keep | Proposal | service:leonardo-wiki | Open choice: whether top hubs follow Box folders. | — |
| proposal:2026-12-01-uat-type-kind-ispartof | keep | Proposal | service:leonardo-wiki | Open UI findings (type label, kind badge, isPartOf vs folders). | — |
| proposal:2026-12-01-using-leonardo-docs | keep | Proposal | service:leonardo-wiki | "Using Leonardo" section of this wiki. | — |
| proposal:roadmap | keep | Proposal | service:leonardo-wiki | Build roadmap of the wiki service. | Parts have shipped. It stays its own page (P3): the ops hub is the running service, this is the release list. |
| proposal:2026-12-01-box-transverse | keep | Proposal | service:embeddings | Declared hub is embeddings; the run embeds through that TEI. Still a plan (open host and caller questions). | Operator and the mirror are on leonardo-data. The query face may publish on the platforms host. |
| reference:gastown-adoption-scope-2026-11-28 | keep | Reference | hub:ai-automation | Adopted ground-down of the agent runtime. The nodes rig is the pilot; the rules cover Monday, wiki logs, and MCP. | — |
| reference:imperial-onedrive | keep | Reference | service:leonardo-data | rclone remote `onedrive:` on that host, for personal Imperial files. | Distinct from Box. The host page already points here. |
| reference:monday-mcp-auth | keep | Reference | service:leonardo-data | Token file and `run.sh` live on that host. | The Monday account page is a Reference, so it cannot be the parent. |
| reference:wordpress-mcp-auth | reparent | Reference | service:static-dashboard | Operator MCP for users on the WordPress identity portal. | The `wp-mcp` process and Caddy vhost run on leonardo-data. The users they edit are the portal. |
| reference:auth-stores | keep | Reference | project:auth-unification | Live table of WP identity, the two JWT issuers, and leftover stores. | — |
| reference:auth-unification-plan-2026-10-23 | reclass | Proposal | project:auth-unification | Phased issuer plan; the project readiness is still never. | — |
| reference:data-inventory | reparent | Reference | project:data-architecture | Live-systems inventory. The page points at data-architecture for the architecture. | Spans the lake, both Hetzner hosts, and the Imperial GPU. The auth sentence is one corrected row. |
| reference:dviz-production-deploy | reparent | Reference | service:dynamic-dashboard | Production map of dviz (`dynamic-viz@65.109.151.165`). The dashboard page cites it. | — |
| reference:labs-discovery | reparent | Reference | unplaced | Labs and strategy opportunity map (fashion, chemical, finance, country, leadership, systems, social, business, collaborations). | Two mentions of data-platforms are leaves of that map. Labs are slated for the General org tree. No parent in this batch fits. |
| reference:visualization-v1-production | keep | Reference | service:static-dashboard | The page names that parent: WordPress portal plus FastAPI on the platforms host. | The 2026-10-23 security notes also sit on the cybersecurity hub. |
| reference:retriever-production-deploy | keep | Reference | service:retriever | 2026-09-21 production cutover of that service onto WordPress MySQL. | — |
| reference:hetzner-platforms-inventory | reparent | Reference | hub:data-platforms | Inventory of the whole platforms host: WP, dviz, retriever, TBL, TEI, nginx, reboot order. | TBL is on this host and is not a data-platforms child. The page is still the platforms-host reboot record. |
| reference:no-ssh-annotator-options-2026-10-26 | keep | Reference | service:annotation-platform | Scoping matrix for that service. The page says it is not a design lock. | — |
| reference:no-ssh-annotators-thread-2026-10-26 | reclass | Event | service:annotation-platform | Mail thread, 23–26 Oct 2026, with the acceptance criteria that the options brief evaluates. | — |
| reference:wordfence-triage-2026-11-17 | keep | Reference | service:cybersecurity | CVE ranking for that day's Wordfence pull. The hub holds dispositions and next actions. | P3 overlap with the hub's 2026-11-17 table. The ranking still has the CVE notes the hub does not copy. Fold only if those notes move onto the hub. |
| reference:wp-user-roles | reparent | Reference | service:static-dashboard | Live `implc_user_roles` catalog for the identity portal, including dviz, retriever, and TBL slugs. | Cybersecurity uses the contributor count. The catalog belongs with the portal. |

## Discard / merge

Discard into the parent service (P4 folder or package README; P2 where it is the same subject):

- `project:database` → `service:retriever`. Ingest and index files under `database/`.
- `project:iretriever` → `service:retriever`. Same product as GOLDEN Retriever; this page is `src/iretriever/README.md` (P2, P4).
- `project:frontend` → `service:dynamic-dashboard`. Vite template README, no product facts (P4).
- `project:nginx` → `service:dynamic-dashboard`. One vhost note already recorded on `reference:dviz-production-deploy` (P4).

Merge (P2, P3):

- `service:leonardo-caddy` → `service:caddy`. Same edge. The entity page repeats path, host, unit, and partners.

Held apart:

- `hub:data-platforms` stays beside the platforms root (human lock), including the three services and the security subhub. The tree proposal's merge of those two hubs stays rejected.
- `service:leonardo-brain` stays beside `service:leonardo-data`. The brain page defines a different login (mount owner).
- `reference:wordfence-triage-2026-11-17` stays under `service:cybersecurity` until the CVE ranking is on the hub page.
- The short wiki proposals (`conversation-export`, `organization-tree-general`, `skills-agents-wiki-sot`, `top-hubs-vs-box`) stay their own Proposals. Package 3 already summarizes them; each is a separate undecided subject (P2). `uat-type-kind-ispartof` is the findings source and stays.
