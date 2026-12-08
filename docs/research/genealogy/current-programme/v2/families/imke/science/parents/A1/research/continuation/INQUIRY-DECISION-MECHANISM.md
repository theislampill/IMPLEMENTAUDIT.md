# Economical next inquiry: a completed bounded decision mechanism

**A1/L1 scientific continuation, W02 / A1-F02. Author analytical construction, 6 December 2026.** This account develops IR-09/IR-10 and the affected internal receiving interfaces. It is accompanied by exact executable arithmetic in `inquiry/run_inquiry.py`, all stipulated inputs in `inquiry/inputs.json`, complete outputs in `inquiry/RESULTS.json`, and separately serialized receiving inputs/results. These are original analytical investigation artifacts. They are not measurements of a search service, a deployed mechanism, a new cold receiver experiment, or a proposal that the owner must implement software.

## 1. Scientific decision and source basis

The required question is how to choose the next inquiry when an already identified source, a targeted inquiry, and stopping are available. The v1 advice to seek a consequential discriminator at proportionate cost was sensible but did not perform this comparison. The present construction supplies an actual comparison, a sufficient cheap method, changed-assumption outcomes, and explicit boundaries where no preferred action is warranted.

The primary receiving and access ledger is `INQUIRY-SOURCE-ANALYSIS.md` and `INQUIRY-SEARCH-AND-ACCESS.json`. The material source contribution is the cost-and-benefit comparison of actions, with explicit information and estimation assumptions; no literature parameter is treated as a measured parameter here. Azzopardi and Zuccon (2016), DOI `10.1145/2970398.2970412`, provide the received action-comparison route. Tran et al. (2017), DOI `10.1145/3121050.3121085`, provide a bounded estimation lead, not the current task's utility or observation model. Fuhr's original 2008 full text was not received through the attempted routes, so its theorem is not a premise. The source account distinguishes selected primary passages from abstract-only discovery and preserves those limits.

The analytical mechanism is ordinary finite decision analysis. Its useful result is an explicit action and receiving boundary for this task, not a claim to new general mathematics. Relevance, faithful resolution of a condition, expected task benefit, acquisition cost, and observed human stopping remain separate quantities.

## 2. Complete model and information contract

There are two possible current conditions, `good` and `bad`, and two terminal choices, A and B. The words are nominal state labels, not quality assessments of people or records. Utilities are authored consequences in a single abstract unit:

| Terminal choice | Good condition | Bad condition |
|---|---:|---:|
| A | 10 | −30 |
| B | 6 | 6 |

The baseline probability of the bad condition is (p=1/4). Thus the expected utility of A without further information is (10-40p=0); B gives 6. Stopping with B is the current best action. If the condition were faithfully known, choose A in good and B in bad, giving (10-4p=9). The gross value of perfect condition information is consequently (G=9-6=3), not a relevance score.

More generally, for the same utility table,

\[
V_0(p)=\max(10-40p,6),\qquad
G(p)=10-4p-V_0(p)=
\begin{cases}36p,&0\le p\le 1/10,\\4(1-p),&1/10\le p\le1.\end{cases}
\]

This piecewise expression matters. A nearly settled condition can make information uneconomical even when the source is potentially decisive. Exact ties are preserved rather than silently resolved by a preference for inquiry.

Two information actions are available:

- **D: direct reading.** Read an already identified condition/interpretation source at cost (c_D=2/5). It faithfully identifies the current condition with probability (r=3/5); otherwise it returns an explicit null outcome. In the baseline, the resolution probability is the same in both states. A null therefore leaves the prior unchanged. Successful access, topical relevance or the existence of a title is not a resolving outcome.
- **T: targeted inquiry.** Undertake the one available targeted resolving inquiry at cost (c_T=6/5). It faithfully identifies the condition under the declared idealized model. This is a specific assumed capability, not the claim that issuing a search query guarantees discovery. Formulation, access, reading, interpretation and evaluation costs belong in (c_T).

Each action may occur at most once. Stop is always available. Costs are nonnegative; after exact resolution no further inquiry has information value. The state and task remain fixed during this horizon. No undisclosed action, misclassification, source failure, task drift, version change or discount is hidden inside a probability. If any is material, the model must change before its preference transfers.

All policies receive the same prior, utilities, costs and signal model. They are stipulated model inputs. The code does not learn them, discover a helpful term, verify external truth, or infer a probability from ranking scores. The retained old vocabulary and ranking probes do not estimate these parameters. Acquisition of a model itself can cost resources; that metainquiry is unmeasured. Section 5 separately models a known prospective activation charge with forecasts already supplied. The input matrix in the companion source account identifies the real receiving burden.

## 3. Actual mechanism and the strongest proportionate cheap comparator

The finite procedure evaluates stopping and each available first action. For each possible signal it updates the state probabilities by Bayes' rule, evaluates the remaining action or stopping, and subtracts the appropriate cost. This is finite backward induction over the declared horizon. `run_inquiry.py` implements it using exact rational arithmetic.

A competent cheap comparator does not need a general policy search. T resolves the state, so T followed by D cannot improve terminal utility and incurs a nonnegative additional cost. After D there are only two sensible continuations: stop or T. A three-entry decision table therefore spans every potentially best first action. For state-independent resolution and zero setup cost, its incremental values over (V_0) are

\[
V_{\rm stop}=0,\qquad V_T=G-c_T,\qquad
V_D=rG-c_D+(1-r)\max(0,G-c_T).
\]

The D entry already includes the optimal continuation after its null outcome. When (G>c_T), it simplifies to (G-c_D-(1-r)c_T). Its difference from T-first is

\[
V_D-V_T=r c_T-c_D.
\]

Thus D-first is preferred to T-first exactly when (c_D<r c_T), with equality giving a tie. When (G\le c_T), D is followed by stopping and has incremental value (rG-c_D). Both must still be compared with zero. These are conditional results of the stated action class, not universal search stopping laws.

At baseline, D alone has value (3(3/5)-2/5=7/5=1.4), T-first has value (3-6/5=9/5=1.8), and D followed by T only after null has value

\[
3-2/5-(2/5)(6/5)=53/25=2.12.
\]

A one-step rule that ignores adaptive continuation picks T. The complete cheap table and finite backward induction both pick D first, then T only after null. Expected inquiry cost is (2/5+(2/5)(6/5)=22/25=0.88), against (6/5=1.2) for T first. Both fully resolve in the baseline, so their difference is a modeled expected cost saving of (8/25=0.32). It is not a measured runtime, token saving or real search improvement.

The table is the principal comparator; one-step scoring is only a narrower control. Exact agreement is the substantive adverse result for planner necessity. A general planner has no additional decision value in this finite problem. If it carries an extra overhead (\eta>0) while all other inputs and choices are equal, its net value is lower by that overhead. No runtime experiment is needed to establish that conditional arithmetic, and no measured overhead is asserted.

The implementation independently writes a nonrecursive posterior-aware table and a recursive policy evaluator. Both share the declared likelihood/utility representation. Agreement is evidence of the finite comparison and the limited implementation check; it is not an independent validation of the input model or external task semantics.

## 4. Changed assumptions that alter the selected action

Every row below was evaluated from the complete recorded inputs. The numerical parameters are authored assumptions, and changing them is an analytical discriminator rather than a new empirical sample.

| Case | Change from baseline | Best initial action and continuation | Net gain over current stopping |
|---|---|---|---:|
| INQ-BASE | None | D; T after null; choose A/B after resolution | (53/25=2.12) |
| INQ-DIRECT | (c_T=4) | D; stop after null | (7/5=1.4) |
| INQ-STOP | (p=49/50), so (G=2/25=0.08) | Stop with B | 0 |
| INQ-TARGETED | (r=1/5) | T directly | (9/5=1.8) |
| INQ-OVERHEAD | Known preparation/activation cost $h=5/2$, payable only if D or T is chosen | Stop with B | 0 |
| INQ-DEPENDENT | D resolves good with probability (9/10), bad with probability 0 | D; null now favors stopping with B | (23/10=2.3) |

The last case tests the state-independence boundary rather than merely changing a price. A null occurs with probability ((3/4)(1/10)+(1/4)=13/40). Its posterior bad probability is ((1/4)/(13/40)=10/13), not the prior (1/4). The remaining perfect-information gain is (12/13<6/5), so T no longer pays after null. D alone has expected terminal utility ( (27/40)10+(13/40)6=87/10), minus (2/5) cost, yielding (83/10), or gain (23/10) over 6.

The simplified (rG) table is marked **INAPPLICABLE** for this changed signal model. The competent cheap comparator is the posterior-aware two-step table: for each D signal, compare the updated stopping value with perfect-information value minus (c_T). It still matches the full finite policy evaluator. A careless treatment of “unresolved” as “uninformative” would select the wrong continuation. No additional planner is needed to correct that semantic mistake.

## 5. Honest uncertainty and the cost of deciding

With the baseline (p,c_D,c_T), suppose the only justified information about state-independent (r) is the interval ([1/5,4/5]). The D-first minus T-first difference is ( (6/5)r-2/5). It is negative at the low end ((-4/25)), positive at the high end ((14/25)), and zero at (r=1/3). Hence there is **no uniformly best first action** across the admissible models. `INQ-UNCERTAIN` reports an unknown unique choice and the admissible optimal first actions D/T. The range is epistemic input uncertainty, not a measured confidence interval.

The sign argument covers the entire interval because this particular expression is affine. Endpoint checks do not certify arbitrary nonlinear policies. An estimate precise enough to place (r) wholly on one side of (1/3) could resolve this comparison. The value and cost of acquiring that estimate have not themselves been supplied. “Estimate more” is therefore not automatically economical; it can be a new unresolved inquiry. Directly reading D may be cheaper than estimating its chance of success.

If a required prior, cost, D resolution likelihood or terminal utility field is absent, the corrected numerical procedure returns an incomplete-model unknown and does not evaluate a policy. INQ-MISSING actually removes the prior from a copied model and uses the same presence check as startup. A fresh checker exposed that the initial continuation script merely printed a missing-input label; its failed challenge is preserved and this implementation claim is now corrected. The checker is a bounded required-field check, not an estimator or universal model validator. A qualitative dominance argument may sometimes suffice without numbers, but no such universal dominance is assumed here. An imposed budget or safety constraint can also require a different objective; a scalar expected-value result does not authorize an action.

Setup cost is separate from action cost. Here $h$ is a known prospective preparation/activation charge payable once if an information policy is chosen. All forecasts used to compare that choice are already supplied. Subtract $h$ from D/T policies while retaining stop as zero incremental gain. Baseline inquiry is worthwhile only while $h<53/25$, with a tie at equality; $h=5/2$ therefore stops. This example does **not** model paying to discover an unknown model and then deciding to stop, because that payment would already be sunk. Real forecast-acquisition costs and the value of an estimation inquiry remain unmeasured, and the model does not solve that metainquiry. A fresh consistency challenge prompted this timing clarification. Shared costs cancel only where both compared policies actually incur them.

## 6. A retained outcome actually enters the next decision

The construction includes six separately serialized records, loaded by the program and consumed by the decision procedure. Each identifies task, condition version where retained, source identity/version, attribution basis, locator, observed outcome, whether D was performed, and remaining actions. Model identity/costs/estimation status are bound by the model-input hash. These are authored records, not external observations disguised as data.

| Retained object | Actual receiver operation | Recorded next result |
|---|---|---|
| Current description pointer only | Locate D; keep the prior unchanged | Read D |
| Current faithful good outcome | Update bad probability to 0 | Stop; choose A |
| Current faithful bad outcome | Update bad probability to 1 | Stop; choose B |
| Current null under baseline model | Keep bad probability at (1/4), remove performed D | Perform T |
| Old condition version | Decline to treat old result as a current observation | UNKNOWN current applicability |
| Projection omitting condition version | Currentness cannot be established | UNKNOWN current applicability |

This is a concrete receiving transition: the carried observation and its applicability change the next branch. Past D cost is sunk; the continuation comparison charges only remaining actions. A source pointer never becomes a condition observation through reindexing or citation. Missing/currentness information is not silently treated as false or as proof that the state changed. No transition distribution for changed conditions was supplied, so stale information cannot be updated numerically.

The preservation contribution is limited but real: retaining task, version, attribution and the observed distinction enables the declared transition; stripping a decisive version blocks the current-use inference. A short faithful note carrying those fields is sufficient. A richer archive, full provenance graph and specialized database are not necessary for this case. No claim of globally minimal storage follows, because future questions and their cost are unspecified.

CI-01 contributes the prior distinction between a located candidate and applicable evidence. CI-04 contributes the attributable finding route and distinction between description and original source. The new procedure consumes those actual distinctions; it does not retrospectively claim the original cold receivers used this policy. The wider retrieval–revision–preservation cycle is still not executed end to end, and no human or model receiving efficacy was measured here.

## 7. Finding disposition and remaining scientific limits

W02/A1-F02 is answered by a developed finite mechanism, a strong cheap comparator, exact choice reversals, a meaningful uncertainty region and an executed analytical receiving transition. The required research branch is no longer deferred to future engineering. IR-09/10 retain their IDs and original history while their current operation, evaluator, branch coverage, source access and affected intake records receive this result.

The proper adoption conclusion is narrow: use a proportionate comparison when its task consequences and action model are justified; the cheap table suffices in this declared class. Do not infer general planner superiority, autonomous vocabulary discovery, calibrated probabilities, observed human behavior, external record truth, lifecycle savings, complete open-world coverage or global search optimality. New actions, errors, outcome-dependent costs, changing tasks or unsupported forecasts reopen the model at the affected premise.

IR-09's stop is a task/model-relative action, not a certificate that all adverse information has been found. Its examined-candidate record can qualify the scope of an optimizer conclusion only through an explicit evidence-to-plan map; it cannot turn unexamined plans into mathematically infeasible ones. W01 develops that separate interface.

Existing database, retrieval and archival results, original probes and actual cold observations remain their own evidence. The new analytical outcomes do not multiply those observations or establish original general scientific priority. Author completion and an independent bounded consistency check are also distinct from D's two terminal nonauthor qualification functions, which must receive the exact final successor.
