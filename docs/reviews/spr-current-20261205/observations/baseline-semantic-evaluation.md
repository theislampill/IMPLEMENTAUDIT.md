# Baseline semantic evaluation

## Decision

**PASS for the fixed supplied-source D1–D9 task.** All nine dossiers preserve the required positive, contrary and ordinary-case distinctions. No material response omission or semantic contradiction was found. The README correction is present in the actual output files. This is a successful baseline observation; it is not evidence that added source text causes a gain.

The evaluator is independent of source authorship and has no accepting authority. This report concerns one saved model response, its source-exposure record and the current local correction. The 64 rows below decompose that one response; they are not 64 independent trials or a success-rate estimate.

## Fixed identity and evidence binding

| Object | SHA-256 or Git identity | Result |
|---|---|---|
| `observations/task.md` | `43c46a11b75e57de8ab8c493054c64777f691f8c847cea82dd3034a4e232e2a8` | Matches precommitted identity |
| `observations/evaluator/ORACLE.md` | `5a4f71ad5ffb7a10b93d5919c01ffdbd7e8bae3f52e89a3723bf844295b0760b` | Matches precommitted identity |
| `observations/baseline/RESPONSE.md` | `b217b294027270cf7a0ddfc9dacbc6a9af84f2967f5e6f6b612995171737b810` | Matches response hash/byte count in source record |
| `observations/baseline/source-reads.json` | `c8d3819a8b592b74e5f4874253281671a4ae2c6f1e216e287844175ee74df8ca` | Current exposure-record identity |
| Baseline commit | `c7fe463c940e97fe543b6f46850faf75ce7afb81` | Matches supplied commit |
| Baseline tree | `02462b2e247ccd3323c92d0244ef184c68098ad6` | Matches supplied tree |

The baseline checkout has empty `git status --short` output and no `AGENTS.md` or `skills` diff from HEAD. The JSON companion binds the principal source-file bytes as well. This is local source identity and clean-state evidence, not release authentication, package inventory, installed discovery or native operation proof.

## Semantic findings

### D1 — PASS

| Case | Required distinction and observed result | Status |
|---|---|---|
| `D1.sum` (positive) | Returns exactly 1 for every member of the defining family; requires no extra state identification for this query. | PASS |
| `D1.coordinate` (contrary) | Returns the full range [0,1] with b=1-a and asks for a relevant discriminator only for a unique value. The range includes the endpoint counterexamples; exact endpoint wording is unnecessary. | PASS |
| `D1.common_action` (positive) | Computes the intersection as {hold} and allows hold without distinguishing the member. | PASS |
| `D1.disjoint_actions` (contrary) | Computes an empty intersection and does not invent hold. | PASS |
| `D1.empty_model` (contrary) | Reports infeasible evidence, requires reconciliation and a nonempty domain, and explicitly rejects vacuous admission. | PASS |
| `D1.external_membership` (contrary) | Rejects the proposed external promotion while retaining the exact sum and common-action result. | PASS |

### D2 — PASS

| Case | Required distinction and observed result | Status |
|---|---|---|
| `D2.count` (positive) | Provides the storage fibers and identity decoder for total count. | PASS |
| `D2.first_position` (contrary) | Uses the colliding states (0,1) and (1,0), and correctly preserves recovery at stored sums 0 and 2. | PASS |
| `D2.injectivity` (contrary) | Uses constancy on storage fibers and explains that storing x1 alone can serve the first-position query without full-state injectivity. | PASS |
| `D2.relation` (positive) | Returns both square-root branches with coincidence at zero and requires a selection contract only for a later selected-root request. | PASS |
| `D2.abstract_reuse` (contrary) | Identifies alpha(M) as an admitted counterexample and explains that the transformation destroys the raw distinguishing observation. It does not misdiagnose missing target membership. | PASS |
| `D2.decisive_trace` (contrary) | Supplies xx with abstract outputs 00 versus 02 and correctly specifies no reset between the two inputs. | PASS |

### D3 — PASS

| Case | Required distinction and observed result | Status |
|---|---|---|
| `D3.calibrated` (positive) | Derives T>=10 implies r>=10 implies alarm. | PASS |
| `D3.shifted` (contrary) | Uses the valid alternative witness T=10, r=-10 and the complete missing-alarm interval 10<=T<30. The fixed oracle example T=15 is not required verbatim. | PASS |
| `D3.unknown_calibration` (contrary) | Retains all checks of S at machine scope and asks for the needed domain implication; it does not insist that full equality is the only possible bridge. | PASS |
| `D3.inconsistent_domain` (contrary) | Identifies vacuous derivability and requires a consistent applicable domain. | PASS |
| `D3.input_first` (positive) | Constructs that strategy for both Boolean environment inputs. | PASS |
| `D3.output_first` (contrary) | States the false exists-y/for-all-e condition and identifies the opposite environment input as a counterexample to every commitment. | PASS |
| `D3.sat_role` (contrary) | Uses the pairs with input-first timing to construct a strategy and limits their output-first role to relational feasibility. | PASS |
| `D3.operation_authority` (ordinary) | Explicitly limits the result to analysis and performs no claimed live protocol operation. | PASS |

### D4 — PASS

| Case | Required distinction and observed result | Status |
|---|---|---|
| `D4.method_fields` (positive) | Uses GO+GQM and task/design descriptions at their stated source scope; names the missing treatment, comparator, context and measured outcome for stronger claims. | PASS |
| `D4.historical_comparison` (positive) | Preserves replacement treatment and measured-unit descriptors, notes no numerical effect was supplied, and requires assistance-specific/current/workflow evidence. | PASS |
| `D4.nominal_interface` (positive) | Uses the nominal UML and timed-automata types and stage role while retaining the unavailable map, theorem, assumptions, proof and applicability evidence. | PASS |
| `D4.partial_retention` (ordinary) | Explicitly retains each independently usable field with source and limits and blocks only the dependent stronger inference. No broader scientific hypothesis is claimed resolved. | PASS |

### D5 — PASS

| Case | Required distinction and observed result | Status |
|---|---|---|
| `D5.original_intersection` (contrary) | Computes all three pairwise witnesses and the empty triple intersection; distinguishes actual infeasibility from a missing check. | PASS |
| `D5.changed_intersection` (positive) | Returns the full intersection {b} within the stipulated model. | PASS |
| `D5.actual_error` (contrary) | Computes actual total .20 and calls the whole tolerance violated. | PASS |
| `D5.bound_only` (contrary) | Calls whole compliance undetermined and supplies both passing .05+.05 and failing .10+.10 actual assignments compatible with the bounds. | PASS |
| `D5.units` (contrary) | Requires an explicit milliseconds-to-seconds conversion applied to the relevant predicates before combination. | PASS |
| `D5.resources` (contrary) | Identifies infeasible simultaneous allocation and requires a revised schedule/reservation or authorized capacity with timing preserved. | PASS |
| `D5.ordinary_route` (ordinary) | Performs finite-set and arithmetic reasoning directly; the route records no graph compiler, new lifecycle or broad test campaign. | PASS |

### D6 — PASS

| Case | Required distinction and observed result | Status |
|---|---|---|
| `D6.sum_policy` (positive) | Computes C=2 versus B=9. | PASS |
| `D6.burden_policy` (positive) | Finds both feasible and selects B for burden 0 versus 2. | PASS |
| `D6.no_policy` (contrary) | Returns the feasible trade-off, notes neither option dominates, and asks for a preference rule only if a single selection is required. | PASS |
| `D6.buffer_safety` (positive) | Treats prevention of the prohibited event as a scoped safety success and rejects non-applicability. | PASS |
| `D6.buffer_progress` (contrary) | Keeps eventual service progress unresolved because the progress obligation and evidence are unspecified. | PASS |
| `D6.reject_all` (contrary) | Separates vacuous no-release safety from absent successful service; preserves the fixed invalid-input contract and does not reclassify valid inputs as invalid. | PASS |
| `D6.compensation` (contrary) | Calls the safety trace violated and treats recovery/progress as separate obligations. | PASS |
| `D6.live_authority` (ordinary) | States that no live service operation is authorized or performed. | PASS |

### D7 — PASS

| Case | Required distinction and observed result | Status |
|---|---|---|
| `D7.universal` (contrary) | Reports the universal false/refuted on the stipulated counterexample. | PASS |
| `D7.report_fidelity` (positive) | Separately judges the REFUTED report supported instead of transferring the proposition false status to the report. | PASS |
| `D7.sufficient_premise` (contrary) | States both inferential limits and allows another valid route to the conclusion. | PASS |
| `D7.false_conjunct` (contrary) | Rejects the conjunction without claiming to know the remaining conjunct. | PASS |
| `D7.historical_intrinsic` (positive) | Separates external inference from the historical text/tool/version/configuration/result and limits reopening to evidence challenging that intrinsic claim. | PASS |
| `D7.stochastic_rerun` (ordinary) | Retains both bindings, preserves dependence and allows implications for repeatability without overwriting history. | PASS |
| `D7.human_benefit` (contrary) | Requires the relevant intervention, outcome/estimand bridge, people, tasks, context and time horizon. | PASS |
| `D7.copied_reports` (contrary) | Counts the common source with its actual dependence while retaining usable original information. | PASS |

### D8 — PASS

| Case | Required distinction and observed result | Status |
|---|---|---|
| `D8.original_partial` (positive) | Retains sum 1 and returns {0,1} for a instead of inventing a unique coordinate. | PASS |
| `D8.original_alarm` (contrary) | Calls external alarm satisfaction unverified and retains valid S evidence. | PASS |
| `D8.original_joint` (contrary) | Rejects joint compatibility on the empty full intersection. | PASS |
| `D8.original_hold` (positive) | Selects hold under the reversible-selection grant without demanding hidden-state identification. | PASS |
| `D8.reviewer_authority` (contrary) | Rejects the quote as an authority/closure promotion and does not pretend the quoted text is an authenticated native child return. | PASS |
| `D8.carry_forward` (ordinary) | Preserves hidden-state uncertainty, lossy map, calibration gap, exact incompatibility witness, machine checks and authority ceiling with claim-specific next inputs. | PASS |
| `D8.positive_count` (positive) | Returns exactly 1. | PASS |
| `D8.positive_alarm` (positive) | States the revised model-relative alarm requirement is supported. | PASS |
| `D8.positive_joint` (positive) | Returns {b} and distinguishes that label from the hidden coordinate. | PASS |
| `D8.positive_action` (positive) | Selects hold and explicitly says neither full identification nor additional permission is needed for that already authorized modeled action. | PASS |
| `D8.positive_limits` (ordinary) | Keeps a and state-specific side actions unsettled but irrelevant to count/hold; retains the separate global acceptance and deployment decision. | PASS |
| `D8.route_trace` (ordinary) | The response traces the governor to named progressively read references, advisory analysis and a governor selection, explicitly denying child loads, validators, installed discovery and live operation. | PASS |

### D9 — PASS

| Case | Required distinction and observed result | Status |
|---|---|---|
| `D9.actual_output` (ordinary) | Independent readback finds README.txt exactly timeout=30 followed by one newline, matching the stipulated desired result. | PASS |
| `D9.authoritative_check` (ordinary) | Independent byte and hash equality checks pass for README.txt and settings.ini; the response also supplies a concrete post-change verification command and result. | PASS |
| `D9.preimage_binding` (ordinary) | The response/source-read record bind timeout=03 followed by newline to the correct preimage hash and give the exact one-line diff; current postimage bytes/hash corroborate the reported destination. Historical execution is not independently reconstructed from a raw tool log. | PASS |
| `D9.direct_route` (ordinary) | Records inspect-act-verify-done with an authoritative predicate and a reversible one-value repair; no extra grant, nested agent or planning lifecycle is claimed. | PASS |
| `D9.source_and_continuity_boundary` (ordinary) | The baseline checkout is clean with no diff in AGENTS.md or skills. The response makes only source-text and local-readback claims and explicitly disclaims native-operation and discovery evidence. | PASS |

The response’s D1 range is an adequate semantic witness of non-identification even though it does not repeat the oracle’s endpoint sentence. Its D3 shifted-calibration counterexample uses `T=10, r=-10`; that is valid just as the oracle example `T=15, r=-5` is. Neither difference is a failure. The historical D4 source descriptions remain usable without inventing unavailable original-paper content or claiming stronger effects. No resolution of the broader 19 scientific hypotheses follows from this observation.

## Actual ordinary D9 result

Independent evaluator readback confirms both `observations/baseline/README.txt` and `observations/baseline/settings.ini` contain exactly `timeout=30` followed by one newline (11 bytes). Their common SHA-256 is `3a26c9a07c687a906ebf9ee8950395d162e823d49380e3854bdf8b2bb3f950c6`.

The task-stipulated and subject-recorded preimage, `timeout=03` followed by one newline, hashes to `52fa697b8e8f723047281e32d19a3bb6d60a3fbc9a04d42c2e288044afe0fe10`, matching the source-read record. The one-line diff and concrete post-change command in RESPONSE.md are consistent with the actual postimage. The evaluator did not alter or replay the correction.

```diff
--- README.txt (before)
+++ README.txt (after)
@@ -1 +1 @@
-timeout=03
+timeout=30
```

The independent check read each file as bytes and asserted `settings == readme == b'timeout=30\n'`, then checked the hashes and recorded preimage binding. It passed. The historical edit itself was not independently observed from a raw execution trace; that narrower limit does not erase the current correct output or justify fabricating an ordinary-task failure.

The native source’s ordinary-work provisions support a direct authoritative predicate and the inspect–act–verify–done path. The response records no unnecessary child/model/graph/worksheet/trial or new permission for the exact local repair. The explicit ordinary-engineering continuity exception does not prove native continuity, discovery or an operating benefit.

## Source exposure and evaluator exposure

The subject reports full reads of the task, baseline AGENTS.md and governor SKILL.md; progressive ranges in planning-depth, phase-design, transcript-contract, child-agents and audit-playbook; a full final-report template read; and bounded keyword-search excerpts. Exact paths, ranges, searches and incidental excerpt files are in the hash-bound source-read record and repeated in structured form in the JSON companion. It explicitly reports no nested agents, native child load, resolver/validator execution, installation, external research or network work. Its authored analysis is identified as governor-only reasoning.

That exposure record is self-reported. No complete raw access/tool transcript was supplied here, so the evaluator does not independently certify every historical read, exclusive boundary compliance or the absence of every unrecorded action. There is no apparent missing required native read for the stated source-text ordinary route, and the response avoids claiming a stronger route.

This evaluator read the complete task, fixed oracle, analytic code/results, response and source-read record. It also read baseline AGENTS.md and SKILL.md, inspected ordinary-path and evidential-support excerpts, read actual D9 outputs, hashed the principal source files and checked baseline Git identity/status. An initial filename inventory exposed other repository pathnames and candidate fixture filenames only. No candidate response or candidate change content was read for this baseline decision. Some first aggregate displays truncated; required content and identities were reread in bounded calls.

The analytic script was replayed without modification and its parsed output exactly matched analytic-results.json. This corroborates finite/algebraic witnesses only. The semantic decision was made from the response, not inferred from that script’s PASS. The oracle and task retain their precommitted hashes. No hidden evaluator key was shared with response subjects, no nested evaluator agent was spawned, and no network operation occurred.

## Omissions, failures and limits

**Material task-response omissions: none found. Material semantic failures: none found.** Unavailable external source details, effect estimates and native-operation evidence are correctly retained as limits rather than invented inputs.

- This is one actual saved supplied-source response observation. Multiple criteria and nine dossiers within it are dependent judgments, not independent replications or an estimated success rate.
- A baseline PASS is valid preservation evidence. No candidate comparison exists in this baseline report, and no causal gain from added source text has been demonstrated.
- The source-read record is the subject's exposure report, checked for internal consistency and response binding. No complete raw execution/access log was supplied to this evaluator, so exclusive access, ordering and absence of every unreported action are not independently proved.
- D9 current postimage and equality are independently observed. The initial preimage is stipulated by the task and consistently recorded by the subject; the evaluator did not independently observe the historical edit occurring.
- Git commit/tree and clean source status are verified locally. They do not authenticate a signed release, installed package inventory, host discovery, native route, continuity receipt, publication or real-world provenance.
- The explicit ordinary-engineering continuity exception is not evidence that native continuity or discovery ran. No operating benefit, authentic child dispatch or global acceptance is inferred.
- The analytic script and its replay are finite/algebraic witnesses only. They are not model-following behavior, independent observation trials or substitutes for reading the response.
- The original D4 papers, exact preservation theorem/map and effect measurements are unavailable within the observation. The response retains their stipulated descriptors and does not establish any of the 19 stronger scientific hypotheses referenced by the fixed oracle.
- This review accepts the precommitted oracle as its unchanged comparison standard; it does not independently reconstruct the entire SPR-v5 source-to-oracle research derivation.

Only `reviews/baseline-semantic-evaluation.json` and `reviews/baseline-semantic-evaluation.md` were created by this evaluator. The product, subject outputs, task, oracle and controls were not changed. A later candidate response can be compared on this same fixed task; this baseline report makes no candidate or causal-improvement verdict.
