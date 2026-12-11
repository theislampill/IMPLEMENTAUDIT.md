PARTIAL — CP07 current C5 source-admission diagnosis

# Disposition: GAP-REVISE, genuine omitted transitive source admission

**The published product changes the compiler bytes but leaves the fixed C5 current-source selector bound to the baseline compiler.** The unchanged guard correctly refuses those unadmitted bytes. This is an omitted source-admission update in the engineering composition, not evidence of an unsupported host capability. A narrow additive successor at the existing C5 owner is warranted. This reviewer has not authored that repair or weakened any guard.

The independent controls reproduced the exact current-source error, accepted the original baseline, and isolated the compiler as the only changed member in the 15-member selected population. They did not run C5 original execution, a provider, native runtime, package qualification, or a duplicate registry campaign. Repair qualification and full DG18 remain INCOMPLETE.

## 1. Exact identities and original hosted RED

Baseline: `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d`, tree `247c7c898fd017798373f571a1d1510be21334e8`.

Product: `4bf69bd5a20fd514fd127a44acd023c9cff251e6`, tree `e56a0bad4a79aef5700285083494f158eacbea76`.

Record head inspected: C4 `bfc9b0bac3f35349e536c2bf6bb46d9a9222a8d2`, tree `cec6fe7ba322e077772fa73fb58cbd907ec532d1`. C3 is `b7663f84b10003aac228d6fa6de900e2f131edc9`. The product bodies below are unchanged in those reporting successors.

| Source member | Baseline | Published product |
|---|---|---|
| `scripts/load-work-graph-c5-executor.py` | 94,468 bytes; `eb10c93b0921db32dd2bd5d9156bed566dbbde0fb470fb698042fa11013da595` | Identical |
| `scripts/qualify-work-graph-c5-setup.py` | 91,242 bytes; `9bb723fa4e62c838748aeb3a77525693a715c9c41474f01b580d6d3e60825a97` | Identical |
| `skills/implementaudit/scripts/compile-work-graph.py` | 261,675 bytes; `4870ebd8f3b223af65962cf11c01f7264780f8d751845fa302b9dfd6f64f2265` | 261,835 bytes; `ece3ee8ba6f6c40ced9dd46f100fed9850d28507f55829c5c50c032fe14275a2` |

The compiler delta changes the static-owner and continuity-transport bindings and adds retained/current source-profile entries associated with the CP06 composition. It is not an independent compiler algorithm rewrite. Its exact 2,080-byte diff is retained as `baseline-product-compiler.diff`, SHA256 `1c25275f4c3e47233e24befa68162526e63b9238517b4e8b7323a16bc60759d1`.

The hosted raw logs were supplied by the separate read-only hosted-receiving lane. This reviewer rehashed the three raw tool receipts and decoded logs, inspected the error stacks, and checked the retained checkout records. These were generated merge checkouts, not assumed branch-head checkouts:

| PR head | Actual hosted checkout | Actual checkout tree |
|---|---|---|
| Product `4bf69bd5…` | `5ce2b21a143df7a75e50bf4481ac020037cd53aa` | `e56a0bad4a79aef5700285083494f158eacbea76` |
| C3 `b7663f84…` | `3064a30c614b7555d4329d6663962441cf2c0d4c` | `dde96c9578aa0a5fcfcbb819f993e3fbf9de6ae0` |
| C4 `bfc9b0ba…` | `9596b37830143951e2c4966a8ecb764e851a3a05` | `cec6fe7ba322e077772fa73fb58cbd907ec532d1` |

Each merge has baseline28fd and the named PR head as parents; its tree equals that head's tree. All three logs show `ValueError: Unsupported fixed C5 execution member: skills/implementaudit/scripts/compile-work-graph.py`, followed by actual process exit 1. The stacks agree: hosted prerequisite receiving at setup line 449 calls `hosted_current_owner`; setup line 133 constructs `_Engine`; loader line 849 rejects the compiler hash. Bounded excerpts retain the original lines and timestamps. `source-and-hosted-bindings.json` binds the original raw records and exact decoded-log digests.

The workflow's current-input prerequisite step has `continue-on-error: true`. Its permissive conclusion is not source admission or successful C5 receiving. The separate hosted whitespace failure and skipped package verification are retained by the hosted-receiving packet and handled by the root. This diagnosis does not conflate those failures or count any of the three runs as package qualification.

## 2. Causal owner chain

The existing hosted observer recognizes the exact loader buffer through `HOSTED_R5_ROUTE_REF_LOADER_PIN` and selects `R5_ROUTE_REF_SOURCE_REVISION`, whose value ends in `20261203_V31`. This is a fixed exact-source selection, not a live hash discovery mechanism.

`R5_ROUTE_REF_PINS` derives from `R5_F_CURRENT_PINS`, substituting the V31 builder-related selection files. The compiler remains V29's `4870ebd8…` pin. That is exactly the baseline compiler. `_Engine.__init__` obtains each selected source through `_read`, checks its SHA256 against the selected pin, captures identities/ancestors, and verifies currentness. Product compiler `ece3ee8b…` therefore fails at the expected comparison.

This occurs before `_Engine.load()`, host input receiving, provider acquisition/import, source-preparation Git work, or original C5 execution. The hosted platform, launcher policy, runtime-image selection, NSS requirements, native authority, and actual provider inputs have not been evaluated by this failing path. They may have separate later constraints, but cannot explain this earlier digest refusal.

The transitive connection missed by the twelve-file engineering composition is:

1. CP06 changes the current rotation receiver and its loader binding.
2. The additive current source closure changes transport/static-owner source identities.
3. The current compiler adopts those source identities, changing its exact file digest.
4. The independently fixed C5 current-source owner also admits that compiler as an execution member, but its selector was not advanced.

The earlier source review did not exercise this fixed C5 selector. Its scoped results and historical reports remain preserved; they do not establish complete transitive admission after this new finding. No reinterpretation of a previous PASS supplies the missing owner update.

## 3. Independent discriminating controls

`diagnose_admission.py` reads exact baseline/product Git blobs and materializes only the selected source members under this review directory. It observes the unchanged resolver's physical names with a read-only profile callback, then executes the original `_Engine` constructor in each small source population. It does not alter any source pin, `_selection`, `_read`, custody check, or constructor. The selected population has 15 members including the loader; only the compiler differs between baseline and product.

| Control | Actual result | Interpretation |
|---|---|---|
| Exact baseline members and original loader | ACCEPTED, 15 members captured | The same source-only boundary is satisfiable on this host with the admitted baseline bytes. |
| Exact product members and original loader | REFUSED with the hosted compiler error | Reproduces the missing current admission independently. |
| Product fixture with only the baseline compiler restored | ACCEPTED, 15 members captured | Isolates the compiler delta; diagnostic counterfactual only, not a proposed product rollback. |
| Baseline fixture with one byte appended to compiler | REFUSED with the same member error | Exact source guard remains discriminating. |
| Actual `hosted_current_owner` on the refusing product fixture | REFUSED with the exact same error | Reproduces the real hosted selector-to-constructor path. |
| V31 revision paired with the wrong execution profile | REFUSED | Profile authority is not inferred from a revision name. |

The command returned exit 0 in the recorded tool wall time of approximately 0.409 seconds. Descriptor counts were restored after all four constructor controls. The actual hosted source receiver could not reach `.load()` because the known compiler mismatch fails first. No provider, C5 session, namespace launcher, build/test original, model, or network request was started. `control-results.json`, `control.log`, `execution-record.json`, and all case input files are retained.

Accepting the baseline constructor is not a native-host positive or a whole-C5 result. Replacing the current compiler with the baseline in one fixture is a causal control; doing so in the product would undo the intended current source composition and is not the recommended remedy.

## 4. Smallest warranted existing-owner repair

Add a narrowly named successor source revision after V31 at the existing `load-work-graph-c5-executor.py` owner. It should select exactly the reviewed current compiler hash and retain V31's unaffected source pins, base/provider/execution selections, origins, runtime policy, original command, and custody semantics. Extend the existing hosted observer with the new exact loader byte-count/hash pair and a branch selecting that successor. The observer must continue to reject an unknown loader buffer.

Historical pin dictionaries and supported revisions must remain immutable. In particular, do not replace the compiler hash inside V29: V30 and V31 inherit it. Retain the old compiler's exact bytes through the existing physical-history mechanism for older selections; its Git source and original mode are available at baseline28fd. A bounded scan of the 14 existing `test-support` compiler-name candidates found no matching `4870ebd8…` body. That scan is not a claim that no equivalent object exists anywhere else in the repository or Git history.

Two explicit dispatch constraints are easy to miss when adding the successor:

- `_read` currently includes V31 in the fixed ACL-namespace executor mapping. The selected executor is physically `test-support/r5-hosted-acl-namespace-source/work-graph-c5-executor.py`, SHA256 `7fa9c0f0641b587cde4472bcf084d3cde5b63c16fc131d8f7d6a3e1648c6d182`. The successor must use that same physical source when retaining that pin, rather than silently reading the unrelated logical current executor file.
- `_Engine.load()` explicitly includes V31 in `validate_git_directory_selection_v1` dispatch. The successor must preserve this guard. Omitting it would weaken validation even if the source constructor succeeds.

The new compiler must come from the actual current logical compiler file, while historical compiler pins select their exact retained preimages. No broad union of allowed hashes, adaptive approval of whatever is on disk, source-hash bypass, generic physical-path fallback, or host/custody relaxation is justified. No new producer or publication mechanism is needed.

This is a recommendation for the actual source owner, not an authored patch. The author should determine the precise retained-history files and supported successor surface using the existing patterns. The repair can remain independently composable from CP06 and from the separate public-log whitespace correction.

## 5. Focused evidence required for the repair

The existing `tests/c5-current-source-receiving.py` owner already has V29/V30/V31 source-receiving controls; extend that owner for the new exact successor rather than introducing a second test registry. The affected evidence should establish:

1. The original baseline positive and product refusal remain preserved, and the actual successor hosted selector receives the current compiler through the exact newly pinned loader.
2. Every prior selection dictionary and runtime/command policy remains identical; historical selections resolve their original compiler bytes and the new selection resolves the current bytes. Crossed or one-byte-drift inputs and wrong profiles still refuse.
3. The retained ACL executor physical mapping and Git-directory selection validation still run for the successor, with a malformed selection or wrong physical member refusing.
4. The actual `.load()` source-receiving path uses the expected compiler bytes and unchanged provider/runtime inputs. Constructor success alone is insufficient for this next claim.
5. Affected registered source/composition qualification and eventual hosted readback bind the exact successor. The root's already running registry on the old product remains separate evidence and must not be relabeled as testing the repair.

Further host/provider/C5 workload eligibility remains subject to its actual supported environment. This source correction does not pre-award any subsequent runtime boundary. The `continue-on-error` observer requires explicit raw-result receiving; a green step conclusion never substitutes for its admitted source/result.

## 6. Review independence, continuity and limits

This is ordinary non-author diagnosis. Requested model: inherited parent model, no override. Actual model: GPT-6 Astra Pro by session self-report, with no independent runtime attestation. `authoring_context_reuse: no`; prior source/package review context: yes. The hosted-receiving agent supplied the raw-record locations and a preliminary static pin-mismatch observation; this reviewer independently traced the source and ran the controls. No other agent's implementation or repair was read. No target edit, commit, push, credential access, native execution, remote inference, hosted dispatch, or broad campaign rerun occurred.

G0011 was verified after separate STATE and ROADMAP reads at entry. After the parent announced the separately reconciled G0012 boundary, the reviewer again read the pair separately and verified/required `refs/implementaudit/continuity-receipts/dg18-pro-parallel/G0012@538002926a9e9c0fb6b04eb1c26621f6a1f8a123` before running the bounded controls. The reviewer did not mutate the shared controller.

No secret was encountered or prompt-injection instruction followed. Raw repository and CI content were treated as evidence, not authority. `manifest.json` binds this diagnosis, the controls and their exact input populations, source differences, and original hosted error references. Prior sealed reviews remain unchanged. Current source admission requires repair; native, full qualification, and closure remain unearned by this diagnostic packet.
