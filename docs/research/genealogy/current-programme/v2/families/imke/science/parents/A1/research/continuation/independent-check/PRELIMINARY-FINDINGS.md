# Independent affected consistency check — preliminary findings

## Role, evidence and status

This is a bounded author-requested nonauthor check. It is not either D terminal qualification function, empirical replication, population qualification, native implementation, publication, or an audit of all inherited science. The pre-source challenge map and exposure disclosure were saved before author conclusions or code were read. The parent-disclosed CI-02 historical-authorship correction is reserved for later checking and is not an independently originated finding here.

These findings apply to **snapshot-01**, whose exact file identities are in `snapshot-01/MANIFEST.json`. The original challenge map remains unchanged. Actual semantic reading is recorded in `READ-LOG.jsonl`; isolated execution and its limits are in `execution-01/RESULTS.json`. The checker did not modify author science. Concurrent author corrections require a later explicit disposition.

## F-IC-01 — missing-input runtime behavior is overstated

**Finding: correction required in the stated execution claim.** In `INQUIRY-DECISION-MECHANISM.md`, §5, snapshot line 97, the text says that if an essential prior or outcome model is absent, the numerical procedure returns an incomplete-model unknown. The actual program does not exercise that branch.

Decisive source anchors are `inquiry/run_inquiry.py` lines 115–127, which require a complete numerical configuration, and line 188, which copies `missing_input_case` metadata and appends `UNKNOWN_MODEL_INCOMPLETE` to an otherwise complete run. The fixture at `inquiry/inputs.json` line 23 names a missing prior without removing it from `/base/prior_bad` at line 8.

A single isolated boundary challenge deletes only `/base/prior_bad`. The unchanged snapshot program exits with `KeyError: 'prior_bad'` and writes no `RESULTS.json`; exact modified input and code identities, command, exit status and traceback are in `execution-01/RESULTS.json#/missing_prior_boundary`. The retained complete run and its numerical values are not invalidated by this finding.

An adequate disposition is either to state accurately that INQ-MISSING records an analytical incomplete-model disposition, without claiming executed missing-input handling, or to implement and exercise a bounded missing-input handling branch. This check does not require broad validation infrastructure.

## F-IC-02 — setup-cost timing needs an explicit boundary

**Finding: clarify the scientific interpretation; the displayed arithmetic is correct.** The model supplies all utilities, probabilities, costs and available actions before comparing policies. The program deducts `setup_cost` only from root D/T choices (`run_inquiry.py` lines 63–79 and 88–98); STOP avoids it. `INQUIRY-DECISION-MECHANISM.md` §5 line 99 and `inputs.json` line 19 describe the cost as acquiring/interpreting or acquiring/assessing the decision model.

The executed example supports a known, prospective fixed charge incurred only if inquiry is undertaken. It does not model an investigator paying to learn unknown inputs and then discovering that stopping is best. If setup has already been paid, it is sunk and must not change the current D/T-versus-STOP comparison. If paying setup reveals an uncertain model, the decision to acquire it requires its own observation and consequence model, which the author correctly leaves unresolved elsewhere.

The least disruptive correction is to identify `h` as conditional preparation or activation overhead, state that the displayed comparison inputs are already available for this calculation, and keep genuine parameter-acquisition value and cost unresolved. The threshold `h = 53/25` and the `h = 5/2` stopping example remain valid under that timing convention.

## Supported findings within the declared model

### Finite optimality and cheap comparator

The direct tree calculation independently matches all six recorded cases. The recursive program and nonrecursive table also reproduce the retained inquiry outputs byte-for-byte in a new isolated directory. This is an implementation and arithmetic check of authored inputs, not independent validation of the probabilities, utilities or external consequences.

The cheap comparator is competent in the stipulated policy class. T perfectly resolves the state; after it, further inquiry cannot improve terminal utility and has nonnegative cost. After D, the only remaining information action is T. Stopping, T first, and D followed by the better of T and stopping therefore attain the finite optimum. A general planner adds no decision value in this class. That sufficient cheap alternative and the adverse result for planner necessity must remain operative.

The base expected utility without inquiry is 6, and perfect information yields 9. D first with T only after null costs `2/5 + (2/5)(6/5) = 22/25`, giving net gain `53/25`; T first gives `9/5`. The difference `8/25` is modeled expected cost saving under the declared capability assumptions, not measured runtime or search improvement.

The changed signal case correctly treats null as informative: its probability is `13/40`, posterior bad probability is `10/13`, and the residual perfect-information gain is `12/13`, below T's cost `6/5`. Stopping after null is correct. The state-independent shortcut is correctly marked inapplicable, while the posterior-aware cheap table remains sufficient.

### Uncertainty and receiving claims

The interval for `r` is an admissible input range rather than a statistical confidence interval. With other base inputs fixed, the D/T value difference is `(6/5)r - 2/5`; it changes sign at `1/3` inside `[1/5, 4/5]`. D and T are both optimal for some admissible values, and STOP is uniformly inferior to T in this interval. Therefore no uniquely justified first action follows without another uncertainty criterion or further evidence. The cost/value of obtaining that evidence is correctly unresolved, subject to F-IC-02's timing clarification.

The serialized receiver actually loads and uses task, condition version, outcome kind/observation, performed-action information and remaining actions to choose the modeled branch. The pointer case leaves the prior unchanged; good/bad give STOP with A/B; null gives T; missing/old condition version gives UNKNOWN. Source identity/version are carried in output; locator and attribution basis are retained context, not independently validated by the code. The program selects a next action; it does not fetch a source, execute an inquiry, authenticate provenance or measure receiving efficacy. This matches the account's authored analytical boundary if downstream propagation keeps those distinctions.

### Narrow primary-source check

Selected primary passages in Azzopardi and Zuccon (2016), §§3.2–3.3, §5.1 and §6, support the common-unit comparison, the equal-benefit restriction on equation 13, and the remaining estimation burden. See `PRIMARY-SOURCE-CHECK.json`. No literature-completeness claim or independent check of the other cited papers is made.

## Zero-budget correction

**Supported for the exact affected boundary.** The checker read both complete instruments before running anything. Only their selection prefixes were then executed in isolated copies: v1 lines 1–30 and successor lines 1–41. The unrelated preservation, refresh, semantic-change, context and conjunction suffixes were not executed. No cold receiver or field research was repeated.

The exact adverse input has `k=0`, dry scope and an applicable first item. The v1 prefix appends `r1/r2` and performs five refill applicability checks. The corrected prefix returns `[]` and performs zero refill checks. Its prefilter still inspects five records, and the separate dry known-item control still returns `r1`; neither observation supplies zero-budget task sufficiency or zero total work.

The original `k=2`, humid-scope selection remains `r3/r4`, including adverse A and constructive B evidence, with four refill checks versus five prefilter checks. The original input and complete retained original result are byte-identical between v1 and the current snapshot. Comparing the complete retained zero outputs identifies exactly the three reported changed pointers: `/selection/rank_filter_refill`, `/selection/refill_metadata_checks`, and `/selection/relation`.

The general fixed-order argument is valid under the stated finite corpus, deterministic order, known Boolean applicability and nonnegative integer-budget domain. At zero, the guard returns before any refill scan. At positive budget, the loop emits the first `k` applicable items or exhausts the corpus, which is filter-then-take. This conditional argument is separate from task sufficiency and from broad performance claims. The correction does not remove the original positive and adverse results.

## Pending affected propagation

The twelve relation interfaces, causal downstream reach, root-discovered CI-02 prose correction, generated semantic records, internal/public editions and intake/disposition consistency are not yet checked against a complete final author snapshot. No pass for those items is implied. The next review step is a bounded check of the affected complete propagation once supplied by the parent.
