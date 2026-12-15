PARTIAL — GAP-REVISE for CP08 current-source admission; diagnostic controls PASS at their stated non-native scope

# Independent CP08 diagnosis and consumer inventory

## Finding and disposition

The current repository native archive JOIN reader rejects the actual current compiler before it can acquire a graph, inspect a host binding, create custody, or dispatch work. This is an established source integration defect at published C5, not an inferred platform limitation. The fixed digest guard correctly refuses bytes outside its declared identity; the current-source integration omitted this consumer when the compiler changed.

The actual unmodified constructor raised `ValueError: unqualified native compiler` at `scripts/native-join-completion.py` line 98. The same unchanged reader accepts the exact baseline compiler through that source-admission gate. Replacing only the compiler input with the current bytes reproduces the refusal in a reviewer-owned copy. No product repair is authored here, and no native JOIN success, host acceptance, inference, or DG18 closure follows from these results.

**CP08: GAP-REVISE.** A current-source repair in the existing reader and discriminating regressions is warranted. The original C5 source defect remains present. CP07 is a separate fixed C5 source selector defect; this report neither reviews nor qualifies its reconstructed successor.

## Exact source identity

Baseline is `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d`. The diagnostic subject is published C5 `feebef7d2513e5eaa204e7239defe990d11cdb02`, tree `ac57984cd828657362a65827baa38d56cdbd3a0d`. Actual HEAD and the three live inputs below were verified at execution. Their live hashes were unchanged after the controls. Concurrent CP07 work elsewhere in the checkout is not part of this immutable C5 inventory.

| Input | Baseline | C5 | Consequence |
|---|---|---|---|
| `scripts/native-join-completion.py` | 25,432 bytes; `63419d0e40f3ec28702f494db3c5fe5656d22b1a097afb6a8f34089317f46229` | Identical | Its constructor still requires the baseline compiler. |
| `skills/implementaudit/scripts/compile-work-graph.py` | 261,675 bytes; `4870ebd8f3b223af65962cf11c01f7264780f8d751845fa302b9dfd6f64f2265` | 261,835 bytes; `ece3ee8ba6f6c40ced9dd46f100fed9850d28507f55829c5c50c032fe14275a2` | The actual current file cannot satisfy the unchanged requirement. |
| `skills/implementaudit/scripts/host-session-binding.py` | 65,831 bytes; `f37015a4256d5d8eb45938b6b5ccf2a55a21750ae0f96010b100d4b23f6a1cdf` | Identical | The later `_host` helper pin still matches; it is not the cause of this refusal. |

The Git blob identities and full commands are recorded in `control-results.json`. `compiler-baseline-to-c5.diff` preserves the actual 2,080-byte diff: current dependency pins and an additive source profile changed the compiler's content identity. This report does not infer current native semantics from that diff alone.

## Cause and authority boundary

The constructor derives the compiler path from its own source location. It reads a bounded, ordinary, single-link file through `ordinary`, compares its SHA-256 against one literal baseline digest, and only then compiles the captured buffer. The stale check occurs before the constructor converts run/custody arguments or calls `_acquire` and `_host`. Therefore a missing host session, unavailable credential, unclaimed run, task namespace, or malformed operand cannot explain this observed failure.

The later native boundary is substantial and remains intact: run/repository binding, external custody, fresh manifest path, actual graph selection, actual host continuity, selected JOIN cohort, declared operand scopes, controlled completion and manifest readback. None of those guards was reached in the actual current RED. No bypass of them is required to diagnose the early source mismatch.

`IMPLICIT_STATES.md` distinguishes the native archive JOIN from constructed offline controls and assigns native campaign evidence to issue 209. This diagnosis changes no such authority. The current repository/test usability defect is separable from native campaign qualification.

## Independent controls

The exact command and cleared environment are retained in `run-status.json`. The run exited 0 in 0.29336674699993637 seconds; this exit means the diagnostic assertions matched their expected outcomes, not that the product passed. The raw terminal log is `controls.log`, SHA-256 `f9537965a2da234e0bd4e15c5093f719b441b09dfa8b65850361e1daeeb257ca`.

| Control | Actual result | What it establishes |
|---|---|---|
| Actual current unmodified constructor | `ValueError: unqualified native compiler` | Original RED on the live C5 reader/compiler pair. |
| Exact baseline reader/compiler | Reached an explicit `_acquire` stop probe | The old fixed compiler identity passes the source gate and imports. It is not full constructor or native acceptance. |
| Same reader, current compiler substituted alone | Same compiler refusal | The compiler identity difference is sufficient to cause the failure. |
| Same reader, one-byte drift in the old compiler | Same compiler refusal | The check is discriminating; arbitrary changed bytes are not admitted. |
| Same reader, unrelated valid Python compiler input | Same compiler refusal | Syntactic validity cannot substitute for the fixed identity. |
| Existing broad negative assertion shape | Assertion PASS while catching the compiler refusal | A generic exception plus absent custody can pass without testing unclaimed-run semantics. |

The baseline positive uses a subclass only to stop at `_acquire`, after the unchanged production compiler gate and import. It does not replace `ordinary`, hashing, `require`, source bytes, or the constructor. The actual current RED uses the real class without subclassing. No source acceptance predicate was patched in either case.

All source acquisition through local Git completed before a Python audit fence prohibited subprocess execution, fork/spawn, socket operations and dynamic native-library loading. No prohibited attempt occurred. The run used no HOME or credential/profile environment, disabled Git system/global configuration, and did not access a host store. No custody directory or manifest was created by any constructor. This is an observed code-path and audit-fence boundary, not a claim of operating-system network confinement.

The false-positive demonstration reproduces the two-assertion shape in `JoinCases.test_native_entry_refuses_unclaimed_run`: `assertRaises(Exception)` and absent custody. It does **not** claim execution of that registered method's `setUp` or of the full test bank. The registered `tests/native-work-graph.test.sh` does invoke `tests/native-join-completion-cases.py`, whose `OfflineReader` inherits the affected constructor. That caller relationship is statically verified; no full registry or offline bank was rerun in this diagnostic.

## Transitive source-consumer inventory

`inventory_consumers.py` starts with the exact twelve source/test/manifest members in the published engineering R1 manifest. It verifies their C5 bytes, obtains each baseline/current hash, searches all tracked C5 text for full SHA-256 literals, then recursively searches hashes of runtime consumers it discovers. Three rounds produce fifteen subjects and nine distinct runtime consumer files. The inventory contains 152 producer/version/consumer/line entries across code, fixtures and records; identical baseline/current hashes can generate two version-labelled entries. A separate filename-reference search covers 164 files. Raw matches, queries, contexts and all boundaries are retained in `consumer-inventory.json` and the companion text files.

| Runtime consumer | Binding observed at C5 | Disposition at this review scope |
|---|---|---|
| `scripts/native-join-completion.py` | Baseline compiler digest in `__init__` | CP08 actual RED established here. |
| `scripts/load-work-graph-c5-executor.py` | Baseline compiler digest in `R5_F_CURRENT_PINS`, inherited by later fixed selections | CP07 known separate current-source admission gap. The recovered public diagnosis is historical evidence; its new successor is not qualified here. |
| `scripts/qualify-work-graph-c5-setup.py` | Exact C5 loader digest in `HOSTED_R5_ROUTE_REF_LOADER_PIN` | Transitive outer-loader consumer. Its current C5 pin matches the unchanged C5 loader; a changed CP07 loader needs a separately qualified exact successor pin. |
| `skills/implementaudit/scripts/claim-run.sh` | Current rotation-helper digest | Static identity closure present. This does not qualify target-helper interpreter custody or native behavior in the recovered environment. |
| `scripts/work-graph-continuity-transport.py` | Both retained and additive current helper/core profiles | Historical and current domains are explicit; no stale single baseline pin was established by this inventory. No domain was rewritten or requalified here. |
| `scripts/operational-evidence.py` | Retained/current core, rotation and transport profiles | Static current entries exist; selected native behavior remains outside this diagnostic. |
| `skills/implementaudit/scripts/compile-work-graph.py` | Current operational/transport pins and retained/additive route profiles | Source graph member already included in the twelve-file packet; not an independently qualified native consumer here. |
| `source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py` | Corresponding operational/transport/route profiles | Distinct peer source identity is retained; do not substitute the F compiler's digest for this peer. |
| `source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py` | Retained/current helper/core profiles | Explicit profile domains; no new single stale-pin defect established by this scan. |

Supplementary path-owner inspection found current captured-byte readers and optional caller-supplied digest checks, including the portable completion consumer, operational graph projection and qualifier. These are not equivalent to an unchanged literal baseline pin. The README fixed receiver separately pins compiler `7e604e35…`, which matches neither baseline `4870ebd8…` nor C5 `ece3ee8b…`; that pre-existing fixed profile must not be silently migrated or labelled a newly introduced CP08 regression.

The later host-binding helper retains the same exact `f37015a4…` identity in baseline and C5; the native JOIN and stop interlock references agree with it. The retained native-runtime subtree is also exactly unchanged: `5bb85015eb69a8d2a7f65cb641987c7a00949f23` at both commits. `source-scope-bindings.json` records these and the caller/contract input hashes.

This is a complete literal-search inventory for the stated immutable source population, **not** a whole-program dynamic-dependency proof. Computed identities, runtime aliases, selected historical domains, package execution and host admission require their own receiving. The inventory identifies the two current compiler admission owners already known as CP07 and CP08; it grants no global transitive-closure PASS. Any subsequent CP07/CP08 source bytes require a new exact binding.

## Smallest warranted remedy and falsifiers

Update the existing current native JOIN reader to require the reviewed current compiler identity, preserving the physical source reader and every later custody/host/graph guard. Keep historical source contexts and reports bound to their original compiler. Do not admit a caller-supplied digest, compute an approval hash from whichever file is present, accept both old and current bytes indiscriminately, or substitute a baseline compiler into the actual current checkout.

The repair's positive must traverse the real current compiler gate. Adverse controls must continue to reject a one-byte drift, a foreign compiler and any unwanted old-current substitution. The unclaimed-run negative needs to establish that the intended run-acquisition boundary was reached, so an earlier compiler refusal cannot satisfy it. The registered offline JOIN controls should then qualify their constructed cohort, stale/duplicate/foreign completion, failed worker and manifest readback behavior. Native host/session/continuity validation remains a separate owner and may not be mocked into native acceptance credit.

Those are review recommendations and falsifiable acceptance conditions, not an authored implementation. No product file, census, controller, STATE/ROADMAP or Git object was changed by this lane.

## Continuity, independence and evidence limits

This is fresh receiving after loss of the old transient workspace. The original private CP07 packet, unfinished C6 and old review diagnostics are absent; remembered digests do not make those artifacts available. The fresh controller was G0001 during the diagnostic. Before sealing, STATE then ROADMAP were read separately, and the installed governor verified and required `refs/implementaudit/continuity-receipts/dg18-pro-recovery/G0002@1141ca7d1d19df05ef06a91016349d81090c89dd`. No stale G0014 authority is reused.

Requested model: inherited GPT-6 Astra Pro, without an override. Actual model: GPT-6 Astra Pro by session self-report; no independent runtime attestation. Reviewer is `/root/independent_source_review`, non-author of CP07 and of the product under diagnosis. authoring_context_reuse: no; prior review/diagnostic context: yes. Other visibility includes the root's recovery status and the previous author's static native JOIN pin/caller finding. The actual controls and immutable-source inventory in this packet were executed independently. This is not a blind native review.

No credentials, profiles, inference, provider, native binary, campaign dispatch, broad registry, or publication was used. No secret or prompt-injection instruction was encountered in the inspected inputs. The whole-registry frontier remains NO_FULL_VERDICT. Findings return to root as evidence and do not confer acceptance, publication or closure authority.
