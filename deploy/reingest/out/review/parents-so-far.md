# Parents settled so far

Not applied to the live wiki. Events, programmes, and decisions are still being read.
`hub:data-lab` is a Hub root in General. The four roots are `isPartOf` it.

## Class and space locks

| Page | Class | Space | Parent |
|---|---|---|---|
| `hub:data-lab` | Hub | general | — |
| `hub:data-delivery` | Hub | data-lab | `hub:data-lab` |
| `hub:data-development` | Hub | data-lab | `hub:data-lab` |
| `hub:ai-automation` | Hub | data-lab | `hub:data-lab` |
| `hub:platforms-and-infrastructure` | Hub | data-lab | `hub:data-lab` |
| `hub:data-platforms` | Hub | data-lab | `hub:platforms-and-infrastructure` |
| `hub:dataset-release` | Hub | data-lab | `hub:data-delivery` |
| `service:static-dashboard` | Service | data-lab | `hub:data-platforms` |
| `service:dynamic-dashboard` | Service | data-lab | `hub:data-platforms` |
| `service:retriever` | Service | data-lab | `hub:data-platforms` |
| `programme:strategy-2030` | Project | general | `hub:data-lab` (provisional) |
| other `programme:*` labs, research-collaborations, systems-lab | Programme | general | `hub:data-lab` |

`service:cybersecurity` is proposed as a Hub under `hub:data-platforms` (the page calls itself an ops subhub and says it is not a fourth platform).

## Discard the page

- `project:push-and-pull-to-lake` (README copy)
- `proposal:2026-10-13-marek-handoff-collection-priority-list` (already the 13 Oct decision)
- `reference:2026-11-02-collection-priorities-and-descriptions` (generated registry dump)
- `reference:2026-11-18-rfyear-again-matteo-settled` (already the 18 Nov decision)
- `project:audit`, `project:optimal-portfolio`, `project:leonardo-davinci-consolidation`
- `project:database`, `project:frontend`, `project:iretriever`, `project:nginx` (folder READMEs)

## Merge into the named page

- `project:gvkey-matching`, `project:name-matching` → `project:company-matching`
- `project:simone-pipeline`, `project:bleeding-edge-experiments`, `project:predicted-company-name-pipeline`, `project:dataset-augmentation-pipeline`, `reference:retired-lake-consolidation` → `hub:lc-consolidation` (then class Project)
- `reference:lc-ingest` → `hub:dataset-release`
- `service:leonardo-utils` → `service:leonardo-data`
- `service:leonardo-caddy` → `service:caddy`

Byte-identical copies, one page: `decision:data-platforms-2026-08-13`, `decision:identity-off-intake-2026-08-13`, `decision:retriever-canonical-2026-08-13`.

## Doubts to answer before or just after the write

1. Megazord and the relational database. The pages' own tree line says Data Delivery. The accepted roots put both under Data Development. Held under Data Development until you say otherwise. The database page may be a Service (it is the live host) rather than a Project.
2. `project:strategy-2030` is Marina's Strategy Team board, not a Data Lab workstream. Parent `hub:data-lab` is only a place to hang it in General.
3. `project:industry-report` was parented to `hub:data-lab` because its tree is labs-discovery. Same space question as the labs.
4. `service:lian` and `service:lisa` were proposed as Person pages under `person:llohann`. They are agents.
5. `service:davinci` was proposed as a Project (finite Gen2 remainder). It can stay a Service if inference is standing infrastructure.
6. `project:data-architecture` was proposed as a Reference. Lake decisions hang under it, so a Reference may be the wrong parent.
7. `reference:labs-discovery` has no parent yet. It is the labs map, so General next to the programmes.
8. `person:walter-lerchner-llohann-dallagnol-speranca` is not a person. Caddy's owner field is the two names joined. Walter and Llohann stay separate. Caddy is co-owned; the schema owner is one person.
9. People with no page yet, to create under `hub:data-lab`: Marek Rei, Marina Gadkary, Matteo Burato, Maurizio Zollo, Walter Lerchner.
10. The live writer refuses `isPartOf` across spaces (`CROSS_SPACE_PARENT`). `hub:data-lab` is already a Hub in the Data Lab space, and `person:llohann` is there too. A General `hub:data-lab` cannot be the parent of the four Data Lab roots until that check allows a Hub in another space. The sidebar parent would stay in Data Lab; only the property would point at General.

## Events (kept)

Parent is the subject, not every hub that received a copy. `event:log` is dropped.

| Event | Parent |
|---|---|
| `event:2026-08-26-friendly-point-ju`, `event:mail-nina-irp-kpi` | `project:irp-2026` |
| `event:mail-kevin-data-infrastructure-framework-2026-11-19` | `project:data-architecture` |
| `event:sr-20260827-coverage-analysis`, `event:mail-data-infra-new-collections-2026-10-08`, `event:mail-sr-com-deliveries-2025-2026` | `hub:dataset-release` |
| `event:data-meeting-2026-10-22`, `event:data-meeting-2026-11-05`, `event:data-meeting-2026-11-19`, `event:meeting-spin-out-2026-11-10` | `hub:data-lab` |
| `event:ai-integration-brainstorming-2026-10-23`, both AI plan decks | `hub:ai-automation` |
| `event:mail-audition-web-platform` | `service:annotation-platform` |

Oct and Nov AI decks stay two pages. Nov says it supersedes the Oct action framing. The three data meetings stay separate.
