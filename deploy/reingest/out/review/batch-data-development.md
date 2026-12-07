# Batch: data development

Locked: `hub:data-development` is a root and `isPartOf` `hub:data-lab` (General). Company matching stays under data development. `project:megazord` and `project:sql-database` are cited as parents and left to their own batch. Decision pages are out of scope.

Every canonical file in `targets.jsonl` was read. None missing.

| id | verdict | class | parent | why | doubt |
|---|---|---|---|---|---|
| `project:audit` | discard | — | — | README echo of the provider-facing WRDS gvkey audit (`leonardo-core/src/leonardo_core/audit`). No wiki page links it. The runbook stays in that README. | Nearest subject is company matching. A single pointer sentence there is enough if one is wanted. |
| `project:catastrophe-recovery` | keep | Project | `hub:data-delivery` | Completed restore plan (DaVinci Gen2 code, iDrive lake, Box annotations last). Data inventory and the delivery tree already cite it. The page files itself on the data-delivery tree. | Repo score placed it on data development via `rivellino-gpu` and `leonardo-core`. The work ended 2026-08-13; the preview `actualEndDate` of 2026-12-01 is the re-ingest stamp. |
| `project:company-matching` | keep | Project | `hub:data-development` | Matcher algorithm: its own repo, Monday scope, and outcome. Consolidation code and LC ingest runs stay on their own pages. | The opening line lists LID and conml recall as leftover quality. The LID spec itself sits with `project:sql-database`. |
| `project:gvkey-matching` | merge-into:`project:company-matching` | — | `project:company-matching` | Report→gvkey matching is the company-matching subject. No page outside this folder links it. The eight-node DAG stays in `src/gvkey_matching/README.md`. | The wiki page is the opening paragraph. The README is a full pipeline. Operators still have that README and leonardo-nodes. |
| `project:name-matching` | merge-into:`project:company-matching` | — | `project:company-matching` | Probabilistic name matcher. The company-matching page already sends the agent to this README. No inbound wiki link. | It is a `leonardo-core` library (one-to-one through many-to-many). A caller outside LC matching could look it up. Nothing in the wiki does. |
| `project:optimal-portfolio` | discard | — | — | README echo of the genetic-algorithm package for the 2025 sustainability paper. No inbound link. Outside LC dataset product (matching and consolidation). | This is the only wiki pointer to that package. No page in this batch should absorb it. |
| `project:transferability` | keep | Project | `hub:data-delivery` | Open handoff: dataset documentation, masked-dataset docs, Lambda payloads, Box migration. The recovery page already treats those Monday items as a separate scope. | Same Monday board as catastrophe recovery. Repo score pointed at data development. Masked-dataset docs are data-sharing. |
| `service:leonardo-utils` | merge-into:`service:leonardo-data` | — | `service:leonardo-data` | Three lines: checkout archived 2026-10-05, GitHub repo still there, do not clone it onto leonardo.data. That sentence belongs on the host page. A retired tarball is a lookup, and Service is the wrong class. | `resume-on-leonardo-data` links `[[leonardo-utils]]`. The alias has to land on `service:leonardo-data`. |
| `hub:lc-consolidation` | keep | Project | `hub:data-development` | One subject: GOLDEN consolidation code in `leonardo-davinci-consolidation`. With the pipeline folders folded in, the page is that work. A Hub's job is to say what goes under it. | Leave the class as Hub if the four pipelines stay separate pages. On reclass, store `project:lc-consolidation` and keep `hub:lc-consolidation` as an alias. |
| `project:bleeding-edge-experiments` | merge-into:`hub:lc-consolidation` | — | `hub:lc-consolidation` | Riskier fork of the same roster graph. One paragraph. Only the consolidation pages link it. | Promoting a fork to the canonical roster would be a decision, not a standing page. |
| `project:dataset-augmentation-pipeline` | merge-into:`hub:lc-consolidation` | — | `hub:lc-consolidation` | Downstream attach of DaVinci counts and text. The artifact table and the `concatenate_text` rule become a section of the consolidation page. Dataset release already says to leave the retired lake scripts alone. | This is the one seam a release reader might open without the roster. `dataset-release` and `dataset-release-slice` link this id. |
| `project:leonardo-davinci-consolidation` | discard | — | — | Repo overview compiled from the root README. The consolidation page already owns the repo and names the pipelines. | Put alias `hub:leonardo-davinci-consolidation` on `hub:lc-consolidation`. |
| `project:predicted-company-name-pipeline` | merge-into:`hub:lc-consolidation` | — | `hub:lc-consolidation` | Predecessor name-only roster. The page tells the reader to prefer Simone unless asked. Stage list is a section. | Easy to confuse with `name-matching` in leonardo-core. This one is a consolidation DAG and joins lc-consolidation. |
| `project:simone-pipeline` | merge-into:`hub:lc-consolidation` | — | `hub:lc-consolidation` | Canonical roster. The stage list is a section. The run procedure is the skill `consolidation-simone-pipeline`. Dataset release already names the pipeline on Path 1. | Copy the 2026-08-10 run names and the `crawl_denoise_filter` TODO onto the consolidation page or they disappear. |
| `reference:lc-ingest` | merge-into:`hub:dataset-release` | — | `hub:dataset-release` | Both ingest paths are already the body of dataset release. The run belongs on that hub. Aliases `dataset-intake`, `json-to-parquet`, and `text-pipeline` move with the merge. | Keep a Reference only if those aliases cannot sit on the hub. Dataset release also has the purchase-order sentence this page lacks. |
| `reference:retired-lake-consolidation` | merge-into:`hub:lc-consolidation` | — | `hub:lc-consolidation` | The retired lake scripts and the 2026-09-21 `list.join` bug sit next to `concatenate_text`. Dataset release already carries the do-not-rerun warning. | `dataset-release-slice` links this id by name. |
| `reference:lid` | keep | Reference | `project:sql-database` | Identifier spec: Compustat GVKEY now; GLEIF and Refinitiv later; `mrg`, rename, M&A unit. The development tree pairs it with the relational database. Low priority, and it does not gate an ingest cycle. | Mention counts lean toward company matching because of conml recall. That item stays a sentence on the matching page. This batch does not move megazord or sql-database. |

## Discard / merge

**Discard**

- `project:audit` — provider WRDS audit README; runbook stays in git.
- `project:optimal-portfolio` — paper-support package README; no parent on this tree should absorb it.
- `project:leonardo-davinci-consolidation` — repo scaffold; alias onto `hub:lc-consolidation`.

**Merge**

- Into `project:company-matching`: `project:gvkey-matching`, `project:name-matching`.
- Into `hub:lc-consolidation` (class Project once these are sections): `project:simone-pipeline`, `project:bleeding-edge-experiments`, `project:predicted-company-name-pipeline`, `project:dataset-augmentation-pipeline`, `reference:retired-lake-consolidation`.
- Into `hub:dataset-release`: `reference:lc-ingest`.
- Into `service:leonardo-data`: `service:leonardo-utils`.

**Keep under `hub:data-development`**

- `project:company-matching`
- `hub:lc-consolidation` (reclass to Project)

`project:catastrophe-recovery` and `project:transferability` stay, under `hub:data-delivery`. `reference:lid` stays, under `project:sql-database`.
