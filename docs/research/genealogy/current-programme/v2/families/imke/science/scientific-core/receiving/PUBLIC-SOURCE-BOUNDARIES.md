# Public source boundaries for the corrected IMKE-S successor

**Status:** author preparation for a proposed, unpublished scientific edition. This record provides source correspondence and replay boundaries. It does not constitute either independent scientific qualification judgment, publication authorization, native implementation, or closure.

## 1. Preserve two exact identities when the source editions differ

The supplied public parent trees contain **489 files: A1 229, A2 112, A3 148**. They remain exact copies of the admitted public editions. Of files having the same relative path in both parent editions, 90 differ in bytes; the public trees also contain 13 edition-specific wrappers without same-path private originals. These are edition boundaries, not absent scientific operands.

The corrected author lanes actually reference **13 of the differing parent files**. `PUBLIC-SOURCE-DIGEST-ROUTES.json` records each private-original identity, its exact supplied public counterpart, the new artifacts that reference it, and the actual JSON or text differences. It distinguishes an exact private digest appearing in a correction from a route-only mention. A route mention alone does not prove that the private file was consumed.

In the public edition, `A1:`, `A2:`, and `A3:` resolve to `parents/A1`, `parents/A2`, and `parents/A3`. A retained `native_file_sha256` or source-receipt digest may identify the **private original actually consumed or preserved in the predecessor**. It must not be silently changed into a digest of the public file. The accompanying route table supplies the public digest and the equality claim actually checked. The current public manifest separately binds the bytes delivered in the public edition.

Two especially frequent cases illustrate the distinction:

| Source route | Historical private-original SHA-256 | Supplied public counterpart SHA-256 | Checked relationship |
|---|---|---|---|
| `A1:research/integration/CANONICAL-CLAIMS.json` | `4565bfa93809adcc3526c0a2bc2b4fb800de19cf9230726284897e3eef1da7b5` | `ccfbbffcbc6317ae02085549c0dcac19a51707be8ddb3cbb9b075138ba36206d` | Scientific object is equal after the public-only `public_evidence_boundary` field is excluded. |
| `A2:data/registry.json` | `7d0f6e162c9ee6fb576a5283802ccbb3b3c6d0dc164d981b24899a8e086e04fb` | `f403e9a0e03dfe0830127092d51a0e4552773a93e67aedd3dc197eb934b86532` | All ten scientific arrays are equal, including all 46 properties, 47 profiles and 45 cases; source-access and edition metadata differ. |

The preparation check compared **108 embedded native-record occurrences, representing 89 distinct native IDs**, with their complete public record bodies at their JSON pointers. Every body matched. This proves the stated record correspondence; it does not make unequal enclosing files byte-identical. The original public correspondence's broader 128-native-body preservation receipt remains inherited evidence and is not recast as a new constituent investigation.

## 2. Exact new field-level public projection

Only two newly extracted raw source-access fields require a public projection in the inspected correction records:

| New correction file | Exact JSON pointer removed from the public copy | Reason and retained content |
|---|---|---|
| `corrections/qf02/QF02-OPERANDS.json` | `/VIS-P03-E01/received_refs` | Eight raw tool reference IDs belong to the private access history. After removal, the entire remaining record equals the supplied public `A3:scientific/vis/transport-evidence.json#/records/0`. The source URL, experiment description, observed source scope, applicability, adverse limits and reentry scope remain. |
| `corrections/qf02/QF02-OPERANDS.json` | `/KM-P12-study/tool_refs` | Four raw tool reference IDs belong to the private access history. After removal, the entire remaining record equals public `A3:scientific/km/sources.json#/sources/19`, KM-S20. Bibliographic identity, DOI, version, received parts, claim-bound support and limitations remain. |

`PUBLIC-PROJECTION-DISPOSITIONS.json` binds both operand-file digests and records these exact pointers. No other operand field or value changes. No complete scientific file is withheld for these two fields. `db15_receiving.py` consumes neither field.

All **sixteen QF02 semantic checks** replay after the projection. The resulting `QF02-CHECK-RESULTS.json` differs only at `/operands_sha256`, which truthfully binds the projected public operand file. Its public correspondence disposition is **`PUBLIC_REPLAY_BINDING`**. `QF02-CONSTRUCTION.json`, including the `1/5` versus `1/3` construction and its limitations, remains identical. The exact projected working copies are under this preparation directory's `replay/qf02/`; the sealed private QF02 lane was not changed.

Keep the sealed `QF02-LANE-MANIFEST.json` and `QF02-DELIVERY-RECEIPT.json` as **historical private-lane receipts**. They correctly identify the consumed private correction package; they are not manifests of the projected public copy. The final public manifest must bind the public operands and the rebound public check result. The same distinction applies to historical baseline and handoff receipts elsewhere in the corrections.

## 3. Remaining differing source routes

| Source file or group | Actual edition difference | Public receiving consequence |
|---|---|---|
| A1 `research/integration/COMPOSITE-CLAIMS.json` | Public evidence-boundary field added. | Native scientific object remains equal after excluding that added wrapper. Retain both hashes. |
| A1 `research/database/Database-Systems-Research.md` | One authoring-utility reproduction route is replaced by a statement that authoring utilities are private. | Scientific DB-15 argument remains available; do not advertise the private authoring utility as public replay. |
| A2 `data/relations.json` | Thirteen history/receipt route fields point to public access-limit disclosure instead of private prior ZIPs. | Current directional science remains present. Historical private archive identities in author correction receipts remain historical references. |
| A2 reports 10, 11, 12 and 15 | Private assembly/proposal or prior-subject routes are replaced by public scientific registers and access-limit disclosures. | Use the actual public routes and retained finite outputs; do not imply delivery of the historical private build population or old review archive. |
| A3 `scientific/dsr/DSR-Research-Report.md` | Source-access wording changes from tool references to public source/passage routes. | W01/W03/W05 scientific content and receiving arguments remain available. |
| A3 `scientific/km/sources.json` | Private `tool_refs` removed from 26 source records. | Source, version, passages, support and limitations remain. The new KM-S20 extraction uses the same public boundary. |
| A3 `scientific/vis/transport-evidence.json` | E01's raw `received_refs` removed. | All substantive E01 receiving evidence remains; the new extraction uses this boundary. |
| A3 `scientific/vis/accessible-operation-evidence.json` | Raw `received_refs` removed. | This route occurs in a retained generator; its authored scientific operation remains public. No new operand copy of the removed field was found. |

The machine table contains the exact route-specific diffs and per-artifact reference receipts. It avoids a blanket claim that every differing file has only wrapper differences: A2 source-access and history fields are explicitly identified, and Markdown reproduction disclosures are preserved.

## 4. Private review dependency and public scientific evidence

The inspected new lanes contain author findings, corrected contracts, source operands, actual receiving results, counterexamples, causal population analyses, stopping grounds and preparation criticism. Those are scientific correction evidence and remain public at their reviewed and authored scopes. `QF02-BEFORE-CONTRACTS.json`, QF03's `baseline-receipt.json`, QF01's native records, and their before/after registers are not raw independent terminal judgments merely because they document a correction.

The new `read-scope`, `qualification-receipt`, and root `INPUT-RECEIPT` files record names, digests and scoped receipt of the private qualification packet. They do not contain the complete terminal judgments. Preserve these factual receipt metadata, with the clear statement that their historical private paths are not live public dependencies. Author descriptions of the received defects and authored receiving countermodels can remain; do not label them the independent reviewers' full original reasoning or infer independent acceptance of v2.

The complete private S-v1 qualification ZIP and raw independent qualification originals remain private dependencies. They are not supplied by the public proposed edition. A public reader can reproduce the new finite constructions and inspect the author's finding-by-finding dispositions; verification of the reviewers' complete original context requires authorized private access. This is a specific dependency limit, not a reason to suppress the corrected scientific evidence.

The **original six S-core withholds remain unchanged**:

1. `receiving/S-Scientific-Synthesis-Commission.md`
2. `receiving/S-ADMISSION-RECORD.json`
3. `receiving/EDITORIAL-PUBLICATION-FOLLOWUP.md`
4. `receiving/S-Input-Guide.md`
5. `receiving/S-Qualification-and-B-Receiving.md`
6. `studies/models_knowledge/A3-inherited-adversarial-discriminators.json`

The first five are private governing/admission originals. The sixth is the inherited raw independent-review fixture; its authored scientific derivation, exact action/triangle construction and inherited attribution remain available under the existing public disposition. The existing four public transformations—`data/CANDIDATE-HISTORY.json`, `data/CANONICAL-POPULATION.json`, `data/INPUT-LOCK.json`, and `data/SOURCE-OCCURRENCES.json`—retain their supplied v1 public status and counterparts. This preparation does not rewrite them or reopen either constituent admission or the two later A2 editorial obligations.

## 5. Supported finite replay and historical preparation code

`PUBLIC-SCRIPT-SUPPORT.json` separates live finite receiving from author assembly and private custody. The public successor's current `methods/replay_affected.py` is the intended aggregate entry point. Its inspected implementation uses disposable copies, resolves `parents/`, compares exact output bytes for this edition, and separately checks the corrected QF01 current generator against the current global register. Root must bind its final execution receipt to the actual public successor after projection.

This preparation independently reproduced the following new receiving results using public-compatible inputs:

| Current instrument | Input availability | Result |
|---|---|---|
| QF01 `constructive_receiving.py` | Three supplied A2 public result files and two unchanged authored S construction files, exposed through the script's declared predecessor-layout interface. | All three saved constructions match exactly. No private input file was needed. |
| QF02 `check_qf02.py` and `db15_receiving.py` | Projected operands, unchanged dispositions and saved affected reconciliation. | Sixteen checks pass; only the operand digest is rebound; construction unchanged. |
| QF03 `policy_receiving.py` | Supplied saved policy inputs and inherited observations. | Complete saved policy results match exactly. |
| Root `dependence_question.py` | Explicit marginals, authored joint completions and the actual supplied receiving criteria. | Exact current results match, including input-driven thresholds. |
| Root `currentness_receiving.py` | Saved diagnosis, migration and policy operands. | Exact current results match. |

The scripts that originally extracted the private dossier, reconstructed the predecessor's accounting, verified private native-file digests, patched the historical generator, or restored private ZIPs remain preparation or custody evidence. They are not promised as standalone public replay. Their failure without private inputs would not invalidate the public finite receiving route. In particular, preserve `prepare_qf02.py`, `patch_and_replay.py`, QF03 `verify_affected.py`, and QF01 `verify_receipts.py` with their truthful historical dependencies rather than making the public parent hashes impersonate the private ones.

The historical QF02 preparation criticism records the earlier root threshold-input issue. The current root script consumes the supplied criteria; this preparation replayed that corrected instrument and matched its exact results. Preserve the criticism as history and identify the current resolution; do not rewrite the sealed private criticism to erase the earlier issue.

## 6. Preparation receipt and integration instructions

`PUBLIC-PREPARATION-VERIFICATION.json` records eleven bounded preparation checks, the 108 complete native-body comparisons, exact public projection digests and finite replay receipts. No constituent program, unchanged S suite, new empirical trial or independent qualification was run.

For the final proposed public edition, copy the exact 489 parent files, retain the corrected scientific evidence, apply only the two-field operand projection, and use the rebound public QF02 check result. Preserve historical private hashes as historical identities and provide the actual public counterpart hashes alongside them. Keep the six prior withholds and raw private qualification dependencies explicitly disclosed. Generate the final public manifest after these dispositions, run the aggregate affected replay on that assembled public core, and bind the private/public correspondence to those exact bytes. None of these steps authorizes publication.
