# Native-claim R3 failures: independent baseline and host-scope diagnosis

Report state: FINAL

**GAP-REVISE for the pre-existing fixture source-role selection; BLOCKED for the four historical Windows transaction outcomes on this POSIX host.** R3 successfully corrected the interpreter prerequisite, then exposed two different downstream conditions. No introduced product-pin defect is established by these occurrences, and no acceptance pin or custody guard should be weakened to make the fixture pass.

The smallest warranted correction is test-only: select the existing exact retained stdio producer, declare the four `NativeClaim` operations' actual Windows requirement, and add portable controls of the real selection/materialization method that stop deliberately before native selection. The four Windows cases remain outstanding. No successor patch is evaluated in this diagnosis; exact repair receiving is a separate review.

## Subject and review identity

Baseline is `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d`. Observed R3 source is `17a384de51992b887d98ee5edbdc7e53dd7204db`, tree `e86b593fb26265caee36bae4b9407b7f0bc4306d`, from the clean `qualification-17a` checkout. Exact source objects, relevant function bodies, original logs and namespace evidence are retained in this packet. Current source snapshots were read from immutable Git objects and independently matched the qualification checkout.

Reviewer: `/root/independent_source_review`, ordinary non-author source/evidence reviewer. Requested/actual model: GPT-6-Astra-Pro, self-report only. `authoring_context_reuse:no`; prior diagnosis/source-review context is retained. Other-author/reviewer output visibility is yes: root's original R3 account, records and proposed repair scope were seen. This is not blind native receiving, an independent runtime model identity attestation, or an acceptance/closure route.

Separate STATE and ROADMAP reads preceded installed-governor verification and currentness requirement of:

`refs/implementaudit/continuity-receipts/dg18-pro-recovery/G0007@838ade94b49cda771f90171b7304f4d447479642`.

The diagnostic controls completed at G0007. An actual reviewer context boundary occurred before sealing; root reconciled that worker handoff and the subsequent record-only publication. The reviewer then reread STATE and ROADMAP separately and independently verified/required `refs/implementaudit/continuity-receipts/dg18-pro-recovery/G0008@879cdac07b2200be511c6a5e08b72687c68fdc8a`. Seal-time HEAD is `fb25d7aeaef0bf45700de5fe61d65d8e15bf7cb5`, tree `e5e8f89cd49ca3a1dea18f46e818f2ff4333860b`. An exact Git changed-path comparison confirms that this successor changes only integration records; the diagnosed source remains the exact 17a population. The completed controls were not repeated.

Root owns controller/census and implementation decisions. No target source, fixture, run root, controller or existing sealed report was changed by this reviewer.

## Actual occurrences remain separate

| Occurrence | Actual scope | Result |
|---|---|---|
| Original tokenizer R2 | Three banks, 22 discovered cases | 17 passed; five fixture setup errors; terminal failed |
| R3 namespace preflight | Same-file Python reference, owner/mode ancestry, read-only venv, prepared tokenizer import | Passed |
| R3 `TokenClaimAdmission` | Exactly the one prior token-claim setup-blocked case | 1 passed in 12.377 s unittest time; exit 0 |
| R3 `NativeClaim` | Exactly the four prior native-claim setup-blocked cases | 4 body failures in 13.166 s; exit 1 |
| R3 aggregate | Only those five prior setup-blocked cases | Terminal failed; source stable and clean |

The recorded token-case unittest time is taken from the retained raw log; wrapper time is 12.629 s. Native-claim wrapper time is 13.322 s. R2's earlier complete 11-case native-OR result, five pure token-admission passes and one portable owner-isolation pass retain their original scope. These occurrences are not relabelled as one passing composed bank.

The actual R3 namespace record confirms `/usr/bin/python3` resolves to the prepared venv's regular `python3` file, physical same-file identity is true, UID is 0, every resolved ancestor is UID 0 without group/world write bits, and the venv mount is read-only. The previously problematic outside `/workspace` mode is not imported: inside it is recorded as 0700. The inspected preflight checks the expected interpreter hash and imports already-installed tiktoken 0.13.0. The R3 runner uses the separate `usr-bin-tokenizer`; the original R2 `usr-bin/python3` symlink remains `/native-bin/python3`. No product interpreter guard changed.

This confirms the environment correction at its intended task-namespace scope. It does not turn namespace root into protected host custody or authenticate any native context. The namespace still shares network; no network-isolation claim is made.

Evidence: R3 summary (private packet locator: `received/r3/results.json`), namespace preflight (private packet locator: `received/r3/namespace-preflight.json`), token-case log (private packet locator: `received/r3/token_admission_test.py.log`), four-failure log (private packet locator: `received/r3/native_claim_test.py.log`), and R2 original summary (private packet locator: `received/r2/results.json`).

## Finding A: the fixture selects the wrong existing source role

Three failed case bodies call `NativeClaim.state`, which calls `select_fixture_owner`. That method reads:

`source-peers/native-runtime/skills/implementaudit/scripts/compaction-source-owner-codex-app.py`

and asserts that its complete hash equals `self.owner._NATIVE_SOURCE_OWNER_TEMPLATE_SHA256`. The observed source is **185,531 bytes**, SHA256 `5bb21eed89945a8da97857f980b1f85a06dc07df47b25475b9173f23e82ce8f8`. The assertion requires the distinct **historical stdio producer** SHA256 `8d6e51fcd82ab3d236c5b6707129228a73483fcb7700825c42b0fb797cef9ebf`. All three fail at that exact assertion before materializing a producer or running their intended rotation/CAS behavior.

The correct exact retained preimage already exists at:

`test-support/native-preparation-history/compaction-source-owner-codex-app.py`

It is **133,273 bytes**, SHA256 `8d6e51fcd82ab3d236c5b6707129228a73483fcb7700825c42b0fb797cef9ebf`. Existing `native_preparation_test.py::_preparation_fixture_producer_bytes` already selects this file and validates both its fixed size and hash for the historical producer role. Selecting that same role in `native_claim_test.py` corrects a real fixture mismatch without broadening product admission.

The currently selected 5bb peer has a distinct mechanical H0/nonprotected role. The product's `_h0_mechanical_source_template_v1` recognizes that exact mechanical template, and `_private_native_input_selection_v1` explicitly prevents it from becoming an authentic rotation-input owner. Recognition of the unselected mechanical template returns no native selection; malformed or cross-role materialization may refuse even earlier. Merely changing an expected native hash to the current mechanical hash would misstate the source contract. No such product change is warranted.

The failure affects these intended assertions, none of which was reached:

- `test_health_only_input_reaches_real_claim_cas_and_original_receipt`: positive native-health rotation, receipt and exact canonical-pair checks.
- `test_source_withdrawal_during_actual_cas_is_unknown_without_automatic_recovery`: the post-CAS withdrawal/unknown-outcome assertions.
- `test_below_all_thresholds_is_no_effect`: the native-input cheap-path/no-effect assertions.

Their failures are evidence of a fixture source-role defect, not observed failures of those later product semantics.

## Finding B: the historical public native route requires Windows custody

The fourth case invokes the real CLI `--rotate-canonical-state ... --native-input` and expects `NATIVE_INPUT_EXISTING_OWNER_SELECTION_ABSENT`. Its nonzero-exit assertion succeeds, but it receives `custody requires a canonical absolute local-drive path` instead. The following ref-stability assertion is after the failed diagnostic assertion and was not reached; this case therefore does not establish its complete claimed no-ref-change predicate.

The ordering is established at the existing owners:

1. `run_canonical_rotation_v1` creates the actual predecessor witness and retained input population.
2. Entering `_native_predecessor_scope_v1` invokes `_NativePredecessorReadV1._physical` before native preparation/input selection.
3. On POSIX, that method uses the distinct current-native route only when an actual `_FRESH_NATIVE_OPERATION_V1` exists for the same context.
4. This historical fixture creates no such operation witness. Its unchanged fallback calls `_scope._native_ref_custody`, explicitly marked as historical Windows custody.
5. `canonical_custody.py::_native_ref_custody` obtains real Git routing paths and passes them through `absolute_path`. That function requires a canonical absolute local-drive spelling. The separate `kernel` function also requires the actual Windows kernel.

The fixture's in-process `fixture_owner` seam replaces native input resolution only. It does not supply the earlier physical predecessor/ref custody. The exact source therefore predicts the observed earlier refusal on this POSIX host without any stale interpreter explanation.

Changing only the historical producer path will remove Finding A's first obstacle. It cannot supply Windows filesystem custody or prove the remaining transaction semantics on POSIX. A necessary platform declaration is `os.name == 'nt'` on the four-case `NativeClaim` class; actual Windows execution would still have to satisfy its real local-drive/filesystem, interpreter and Git custody prerequisites. Windows results are not inferred here.

## Baseline binding: these causes were already present

| Source | Baseline 28fd versus current 17a |
|---|---|
| `native_claim_test.py` | Complete identical 15,340-byte file, SHA256 `8e4fc98abb4da841349710fb96a2710e41ecd1af4851a211a778c016a931ddd9` |
| Mechanical source peer | Complete identical 185,531-byte 5bb template |
| Retained historical producer | Complete identical 133,273-byte 8d6 template |
| `canonical_custody.py` | Complete identical 36,367-byte file, SHA256 `d52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389` |
| Registered canonical-state-rotation wrapper | Complete identical 2,454-byte file, SHA256 `c153a437dd9af8d81e3b0faa92fcfa2490bf1a088b26125bcdb577643a5ae1cf` |
| Prospective OR peer | Complete identical 189,440-byte 3d10 template, a separate source role |
| Relevant claim owner definitions | Seven complete native-selection/predecessor/fresh-operation/CAS definition bodies are byte-identical |

The changed overall `claim-run-rotation.py` is separately bound: baseline SHA256 `d7595f6f6c8f8fdad76c202b188c68ed8ccba60d49fb3ab8085650de629150f7`, current SHA256 `71e4655f3cf3dc9485c737f6a4ddc120b3596c10bb49b91e957b064b6d2d451c`. The retained exact diff (private packet locator: `claim-baseline-to-current.diff`) and definition comparisons (private packet locator: `source-comparison.json`) show that the causes above do not originate in its DG18 delta. Twelve relevant definition bodies across the owner, fixture, custody and existing preparation helper were compared exactly.

The canonical test wrapper runs `native_claim_test.py` unconditionally. The fixture has an encoding-presence gate but no Windows class gate. Thus the wrong source-role assertion is a genuine baseline fixture problem on any platform that reaches it; the historical native operation's Windows dependency is not clearly classified by that baseline test entry. This diagnosis does not excuse or erase the failures because they predate the branch.

## Independent falsifiable controls

The reviewer executed sixteen bounded diagnostic assertions, eight against exact baseline bodies and eight against exact current bodies. They use the original fixture's hash comparison shape and exact extracted pure owner functions. No full product module, fixture setup, claim/controller, native producer or native custody acquisition was run.

| Control, for each source version | Actual result |
|---|---|
| Original hash assertion on the actual mechanical peer | Fails with the same 5bb versus 8d6 mismatch |
| Same assertion on the existing historical stdio file | Passes |
| Same assertion on that file plus one byte | Fails |
| Exact mechanical classifier on the actual mechanical peer | Returns true |
| Same classifier on historical stdio producer | Returns false |
| Mechanical template plus one byte | Refuses as different from reviewed template |
| Exact local-drive path predicate on the POSIX Git-path spelling | Raises the observed canonical-local-drive error |
| Exact kernel platform predicate on the actual POSIX host | Requires the actual Windows kernel before any kernel load |

All sixteen diagnostic assertions met their expected outcomes. An effect fence recorded zero subprocess, socket, native-library or fork attempts during these pure calls. Local immutable Git reads occurred before the fence. These controls prove the source-selection/platform predicates; they do not count as sixteen product behavior tests, a full baseline-bank execution, or Windows qualification. The whole baseline bank was not rerun.

Evidence: diagnose.py (private packet locator: `diagnose.py`), controls.json (private packet locator: `controls.json`), and source-comparison.json (private packet locator: `source-comparison.json`).

## Decision-complete route and remedy map

| Intended route | Can the existing deterministic fixture reach it lawfully here? | Warranted next action / dependency |
|---|---|---|
| Real byte/token claim CAS | Yes, within the explicit constructed test scope | The corrected R3 token-claim occurrence already passed; retain its own result |
| Historical producer selection/materialization | Yes, up to a deliberately stopping native-selection boundary | Correct the test selector to the exact retained 8d6 file; retain explicit size/hash validation; add real-method positive/wrong-role/drift controls |
| Four historical `NativeClaim` transactions | Not on this POSIX host through the unchanged route | Declare actual Windows scope and retain four outcomes outstanding; real Windows custody and a separate terminal case run are required |
| Distinct current POSIX fresh-native operation | Not furnished by this fixture or these records | Requires its physical template-bound source/getter, fixed provider, same-context typed sealed session, existing owned process/stdio/quiescence, configured issuer/policy/decision and current custody; no invented witness |
| Authentic native admission/context or DG18 acceptance | Not established | Remains with its separately authorized native/issuer receiving owners |

For the proposed test-only successor, an actual `os.name == 'nt'` gate on `NativeClaim` correctly classifies the historical platform dependency. `PhysicalOwnerIsolation` should remain portable. A POSIX skip is a platform disposition, never a passing or completed Windows outcome. Original R2 setup errors and R3 body failures remain immutable baseline evidence.

The new portable source-role control should invoke the real fixture selection/materialization method. Exact retained 8d6 bytes must reach an intentionally raising sentinel at the existing `_native_selection_v1` boundary. Mechanical 5bb bytes and a drifted or foreign preimage must refuse before the sentinel. The positive is deliberately partial: it proves selected source materialization, not native selection, authentication, custody or transaction success. A control that passes merely because an unrelated earlier setup fails is invalid.

No repair should replace `_native_ref_custody`, bypass `_NativePredecessorReadV1`, inject `_FRESH_NATIVE_OPERATION_V1`, relabel mechanical H0 as a native issuer, or broaden a product hash allowlist. The distinct POSIX fresh-native interface is not a generic unit seam: its inspected owner checks require a physical module and fixed getter, and the source getter requires its typed sealed session. Creating a matching JSON record or dummy context variable would not satisfy that source-owned authority contract.

These recommendations define the warranted test correction and remaining environment dependency. They do not guarantee a future Windows run passes, authorize a new native launch, or grant closure. A subsequent exact repair packet must be reviewed independently, with its actual positive/adverse portable results and explicit unexecuted Windows scope.

## Evidence seal

The actual reviewer command was `python3 -I -B recovery-review/tokenizer-r3-diagnosis/diagnose.py` using the exact installed runtime recorded in `inspection-run.json`; it exited 0 in 1.314932647 seconds of tool wall time. It wrote only this diagnostic directory. This packet retains exact baseline/current sources, the full relevant R3 records/runner/preflight, original R2 result copies, source comparison, pure-control results and this report. Original reports and run outputs were not rewritten.

The separate sealed package review remains a PASS at its own archive/install identity scope. This diagnosis leaves the source-role test correction at **GAP-REVISE**, the four historical Windows case outcomes **OUTSTANDING/BLOCKED on this host**, and authentic native/full qualification **unclaimed**.
