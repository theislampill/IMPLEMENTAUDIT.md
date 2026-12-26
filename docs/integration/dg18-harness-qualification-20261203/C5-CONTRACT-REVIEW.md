# C5 contract assessment: independent bounded review

Report state: FINAL

**PASS for the bounded contract classification.** The source-capacity refusal and selected host-tuple mismatch in the received 17a job are consistent with the existing finite C5 contract. They do not establish an additional introduced source guard defect or a workflow-order regression. The required ordinary serial package gate has its own verdict; it does not depend on successful C5 admission through this observational step.

Current full-source C5 admission remains **unsupported and unqualified under the selected profile**. The actual received 17a job and its serial package step remain **failed**. This review does not qualify C5/native execution, declare the larger portable domain implemented, or close CP07 or any other census item itself.

## Exact packet, sources and scope

The reviewed author assessment is `package-recovery/c5-contract-assessment/C5-CONTRACT-ASSESSMENT.md`, 14,924 bytes, SHA256 `2c1a405b29c03327e6c25c7fa5c9214fc62893944d3bfa558731780e440839de`. Its seal is 7,478 bytes, SHA256 `7ccd8310720eeb6b4d8fdd750c092166795d4e67b278e459c8498f0f805c65f3`.

The reviewer independently rehashed all **34 indexed assessment files** and all **eight indexed files** of the original terminal-CI packet. The latter seal is SHA256 `01cb1eb5b43d3305e34901b6be71934eeb8375786c094968bb8680036fc0f877`; its complete raw job log is 86,579 bytes, SHA256 `6ae70a93d10da6b8fc02ddff47424901c224e9fec5ed23d60028302a62be2181`. Those exact received copies are retained here.

Twenty source/contract blobs were checked against actual immutable Git objects at candidate `17a384de51992b887d98ee5edbdc7e53dd7204db`, tree `e86b593fb26265caee36bae4b9407b7f0bc4306d`. They also match current source checkpoint `e2265d6818aea16b66183a08967a05a1e7807381`, tree `75660cea07fdbfa288791a10b97d35b7cff484cc`, and their live files. Eighteen are completely unchanged from baseline `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d`; the two changed files are the previously reviewed CP07 loader and setup source owners.

This assessment is limited to finite-domain refusal versus introduced defect, the host-tuple evidence, and independence of the serial gate's admission requirement. It is not a new full audit of every resource-catalog entry, a larger-domain implementation, an automatic-host workflow dispatch, or a native receiving run.

## 1. Completeness and finite admission are simultaneous requirements

The actual owners support the author's principal distinction:

| Requirement | Inspected owner evidence |
|---|---|
| Capture every selected input | `work-graph-c5-inputs.py::complete_source` calls `snapshot_tree` without exclusions and identifies its projection as all actual source/Git/hidden bytes, including empty directories |
| Refuse unsupported source size | `qualify-work-graph-prefix.py::SOURCE_BOUNDS` fixes 128 MiB per file, 256 MiB total, 4,096 files/directories and depth 40; `snapshot_tree` enforces those bounds during no-follow acquisition |
| Preserve the complete runtime union | The provider-input contract requires the complete runtime budget check and explicitly refuses omitted inputs or discounted copied-interpreter bytes |
| Keep the supported representation explicit | The selected route-ref execution fixture requires a full captured source pathname bind and forbids source projection, archive omission, substituted interpreter and mock provider |
| Avoid a universal admission promise | The portable-verifier contract states that the published limits describe the selected profile; the C5 input contract requires complete inputs within unchanged prefix bounds |

These requirements do not authorize dropping large files or Git metadata to fit the profile. They also do not promise that every future or current repository will fit it. The correct result for a complete input population outside those limits is refusal, with the unmet capability preserved.

The complete prefix source file, C5 source/provider/executor modules, selected host/execution fixtures, contract documents, workflow and ordinary registry/test wrappers are unchanged from baseline. Eight relevant setup functions are also byte-identical across baseline and current source: host-input receiving, the overall prerequisite observer, its Git operation/preparation, launcher provision/write/selection, and scoped policy provision. Their exact comparison is recorded in `source-comparison.json`.

V32 inherits the V31 fixed selection and overrides only the compiler pin to the reviewed current compiler. Its selected base/provider/execution tuple and source/runtime budgets are not broadened. The actual job receipt names the new 95,756-byte loader with SHA256 `84d4336ed07fe2de525fa58cb8d3593a7a34732c0e60a2633d8978a05b7a1f9c` and progresses to host and source receiving. Thus this occurrence is downstream of the original unsupported-current-compiler constructor defect repaired by CP07; it is not a repetition of that original refusal.

## 2. The baseline already exceeds the unchanged domain

The reviewer independently enumerated immutable Git blob metadata at all three commits. These are lower bounds on complete actual capture: they omit Git storage, untracked/ignored members and extra empty directories. They do not substitute a Git projection for an admitted source acquisition.

| Commit | Tracked ordinary files | Required tracked-path directories, including root | Minimum source members | Tracked file bytes |
|---|---:|---:|---:|---:|
| Baseline 28fd | 4,868 | 535 | 5,403 | 756,283,831 |
| Observed candidate 17a | 4,997 | 542 | 5,539 | 757,626,964 |
| Current checkpoint e226 | 5,038 | 542 | 5,580 | 758,339,979 |

Even the baseline's **files alone** exceed 4,096 entries and 268,435,456 total bytes. The branch did not introduce a transition from a fitting source into an oversized one. The largest tracked blob is 30,022,077 bytes, below the source per-file limit; actual Git storage is not included in this lower-bound calculation.

The actual 17a receipt records `REFUSED` with reason `source input byte/entry bound exceeded`. That shared diagnostic does not identify the first exceeded dimension or the exact member being visited. This review therefore does not invent a specific first trip point. The independent lower bounds are sufficient to establish that complete admission cannot succeed under the unchanged entry and aggregate byte ceilings.

The author's 5,539 source-member figure correctly includes **4,997 files plus 542 directories**, rather than 5,539 files. Several separately inspected downstream bounds also explain why changing just the first guard would be insufficient:

- `CapturedSourceStage` retains one descriptor for each source file and directory, plus ancestors/support. The tracked-member minimum already exceeds the 4,096 descriptor ceiling.
- The correspondence copy inventory independently limits tracked source to 4,096 files and 256 MiB.
- The original reproduction test retains two real clone/checkouts until cleanup. Their tracked bytes alone total at least **1,515,253,928 bytes** at 17a; one checkout already exceeds the selected 512 MiB private work allocation. The read-only source stage does not remove those two checkouts.

These are source-derived lower bounds and predictions, not executed failures of those later stages. No new full capture, provider acquisition, C5 image or reproduction was run. Any future larger domain would need a coherent end-to-end resource and host qualification, with complete inputs retained. The present occurrence warrants no isolated limit increase or omission workaround.

## 3. The cache mismatch is against a historical selected tuple

The actual job is run `47261722582`, job `144802526664`, submitted for 17a. It checked out merge commit `c5e5b5ebc23079a6c82f312c4466668bdff7e8c4`; the received source preparation binds the same 17a tree `e86b593fb26265caee36bae4b9407b7f0bc4306d` and records a clean, complete source clone.

The selected provider remains `package-r5-hosted-single-copy-image23-python312.json`. Its expected cache row exactly equals the row in the actual job receipt:

| Field | Selected tuple | Actual receiving observation |
|---|---|---|
| Path | `/etc/ld.so.cache` | `/etc/ld.so.cache` |
| Bytes | 38,836 | 38,396 |
| SHA256 | `b6068d0301c8b1c9b1cde616fe33aff858dd3fe4bd72ebf0d196a4b7be9312d3` | `e70987876889374de327e050a0fa554e5db6110271af39d19c84c1d4ce5e1f0b` |
| Mode/link | 0644, no link | 0644, no link |

The selected fixture describes prospective image `20261122.23.1` observations without complete runtime qualification. The actual runner reports image `20261129.29.1`. The other eleven explicitly compared startup/native pins match in this receipt, but `_startup` refuses the cache and does not complete the remaining provider startup/acquisition. That first refusal cannot prove all unvisited prerequisites would pass.

All selected input bookends agree during this receiving interval. The observed cache mtime and ctime date to November 29, before the December 4 job. More decisively, the complete retained log gives this order:

| UTC on December 4 | Actual event |
|---|---|
| 03:47:19.2388429 | Receipt already contains the cache mismatch and source-capacity refusal |
| 03:47:20.8113234 | Validation dependency installation begins |
| 03:47:34.5724352 | Ordinary `verify-package.sh` step begins |

Every selected numbered timing row was compared to the full original log. Its large receipt row was verified by exact line length/hash, timestamp and parsed complete JSON identity, rather than trusting a shortened excerpt.

The earlier offline launcher provision decodes the fixed vendored package and writes the exclusive `/usr/bin/bwrap` target; it does not run apt/dpkg or `ldconfig`. The scoped AppArmor provision has its own declared policy/receipt effect. The ordinary setup observation reaches an intentionally absent target, retaining child exit 1 and its bounded setup result; it does not admit full provider startup. There is no earlier entitled full-startup match in these records that is shown to become invalid.

The phrase `pin changed` is the source's diagnostic for a mismatch against its fixed expected tuple. It does not establish an observed same-job mutation after admission. The later dependency-installation step cannot cause a mismatch already recorded earlier. No workflow reordering or blind cache repin is warranted by these facts.

Only this job's tuple mismatch is established. Global unavailability of the selected historical environment is unproved. Obtaining an actually matching environment or qualifying a new complete tuple would be a separate portable obligation if full C5 admission is required.

## 4. The ordinary serial gate has its own applicable result

`receive_hosted_prerequisites` is an observer. It initializes authority to none, admission to unqualified, no provider acquisition/import and no original nineteen-event execution. Ordinary source/host refusals are caught and retained in typed result fields. A successful source snapshot would still have `runtime_complete=false`. The observer's numeric return distinguishes deadline or descriptor-restoration failure; it is not a blanket assertion that every prerequisite was admitted.

The workflow places this step under `if: always()` and `continue-on-error: true`. A separate required step later executes `bash scripts/verify-package.sh`, without a C5-admission condition or a failure-tolerant setting. The actual record reports the C5 observer step as successful while its JSON remains unqualified; it then reports the required serial package step as failed. The green observer label supplies no C5 success.

The ordinary registry directly invokes the reproduction test and verifier test family. When optional capture selection is absent, `repro_event` invokes the original command directly, and the test uses real clone/checkouts through its ordinary route. This workflow supplies no C5 correspondence or reproduction-event capture variable. The verifier-family wrapper clears its listed ambient retention/event-capture inputs and creates separate fixtures. This review does not claim that every conceivable environment variable is sanitized; the conclusion follows from the inspected explicit workflow and call paths.

The published contract retains serial execution without cached reuse until wider acquisition/currentness admission is qualified. Successful C5 admission is therefore **not an extra prerequisite imposed on the serial registry by this observation**. Other required workflow steps, such as scoped policy provision and ordinary continuity prerequisites, still apply. Independence of the C5 admission result does not mean that the job is free of host/toolchain prerequisites or that the serial registry must succeed.

The actual 17a serial result remains failure. No later e226 workflow outcome is inferred by this report. A complete applicable gate result must be received from its own terminal evidence; neither the package identity checks nor this contract classification substitutes for it.

## Review disposition and remaining boundaries

No source guard or workflow-order correction is required by the bounded evidence reviewed here. Preserve the source refusal, host mismatch and exact failed 17a serial occurrence. Keep current full-source C5 admission unsupported under the selected profile. The CP07 current-source pin repair retains its separately reviewed source scope; the downstream finite-domain refusal does not by itself create a new introduced compiler/source-admission defect.

If full current-repository C5 execution becomes an applicable acceptance requirement, complete larger-domain resource and host qualification remains portable engineering work. It is not implemented, not proven impossible, not reclassified as native-only and not erased by this PASS. This assessment does not select larger bounds, omit input populations, change historical tuples, create a provider, dispatch a host job or issue a native credential.

## Independence, currentness and actual commands

Reviewer `/root/independent_source_review` is the ordinary non-author receiver. Requested and actual model are GPT-6-Astra-Pro, self-report only. `authoring_context_reuse:no`; prior source-review context is retained; `other_reviewer_output_seen:yes`. The author assessment was read and checked against source, contracts and original received records. No blind-native or independent runtime model identity is claimed.

Separate STATE/ROADMAP reads and installed-governor verification/requirement established G0009: `refs/implementaudit/continuity-receipts/dg18-pro-recovery/G0009@816a7bdff0c72c112743fe8554ea0eb6230ab127`. Root alone owns controller and census transitions. No target source, root state, Git state or prior seal was modified.

The reviewer executed only `review_contract.py` using the installed Python runtime with `-I -B`, plus read-only Git/source inspections. No target module was imported or executed, no product tests ran, and no provider, credentials, protected host paths, inference or network request was used. Host facts were received from existing sealed records, not newly probed.

The first reviewer instrument run exited 1 because it assumed every selected log row contained a `text` field. The author correctly retained the large JSON row as a length/hash/timestamp descriptor. The original script, exact failure and run record are preserved in `reviewer-instrument-r1/`. The receiving logic was corrected to verify both explicit row shapes, including the full raw line and parsed JSON. The corrected read-only command exited 0 in **0.617564555 seconds** of tool wall time. This was a reviewer-instrument correction, not a product failure, guard bypass or rerun of the hosted qualification.

The complete independent evidence is in `receiving.json`, `source-comparison.json`, `source-populations.json`, `host-and-workflow-receiving.json`, the immutable Git listings, received author/terminal packets and the reviewer script. The bounded PASS supplies evidence to root and grants no publication, acceptance, native qualification or closure authority.
