# Economical next inquiry: primary receiving and scientific choice

**A1 author continuation, W02 / A1-F02, 6 December 2026.** This is new scientific development of IR-09/IR-10. It preserves the earlier field research and its controls. The companion `INQUIRY-DECISION-MECHANISM.md` supplies the complete finite construction, assumptions, derivation and executable arithmetic evidence. This account records why that construction was chosen, what the received research contributes, and why several stronger claims remain unwarranted.

## 1. Question reopened and sources actually received

The v1 programme said to pursue a consequential alternative at proportionate cost, but did not determine a next action when several available actions had different costs and information consequences. An instruction to seek counterevidence is not itself a decision mechanism. The owner’s continuation therefore reopens action choice and stopping, not the completed pooling, vocabulary or task-ranking investigations.

Two primary investigations were materially received. The exact URLs, editions, requested passages, observed access and web receipts are in `INQUIRY-SEARCH-AND-ACCESS.json` and the appended retrieval source records. No full third-party paper is redistributed with this work.

**SRC-IR-28 — Azzopardi and Zuccon (2016).** Their selected models compare benefit minus cost in common abstract units. For next-page, new-query and feedback actions, equations 10–12 include shared query/reading costs. With equal benefits, equation 13 favors requerying when \(c_q<c_d+Mc_m+c_c\); \(c_d\) is feedback-decision effort, \(M c_m\) marking effort and \(c_c\) clicking cost. Unequal benefits require a different comparison. Section 4.3 also charges suggestion inspection and fallback. Illustrative parameters are not measurements; estimation, risk and multiple objectives remain open. Received: introduction/ancestry, §§3.2–3.3, §4.3, §§5.1–5.3 and §6; selected surrounding passages. [Original repository PDF](https://strathprints.strath.ac.uk/58952/1/Azzopardi_Zuccon_ICTIR2016_An_analysis_of_the_cost_and_benefit_of_search_interactions.pdf).

**SRC-IR-29 — Tran, Maxwell, Fuhr and Azzopardi (2017).** The author manuscript estimates time to a relevant-document mark using logged-state transition frequencies and dwell times, with personalized estimation. Its ad-hoc-search data, reconstructed snippet events, capped document times and prediction variance constrain transfer. Action-specific guidance remains further work. Received: abstract, introduction, §§3–6 and model/data passages; not an empirical reproduction. [Author manuscript](https://eprints.gla.ac.uk/149219/1/149219.pdf).

Fuhr (2008), DOI `10.1007/s10791-008-9045-0`, remains **discovery/access-limited** here: a primary-paper search result was visible, but the selected institutional PDF route failed. Azzopardi and Zuccon’s 2015 three-theory comparison, DOI `10.1145/2808194.2809447`, was received only as publisher/repository abstract and metadata; the Glasgow page expressly lacked full text. Neither is a theorem premise. The 2016 paper supplies a sufficient primary action-comparison route; no count of papers or obligation to recover an inaccessible named theorem controls completion.

## 2. What follows for this investigation

The receiving distinction is between **topical relevance**, **the information an action could reveal**, and **the task value of acting on that information**. A paper can be relevant yet duplicate what is already known. An identified source can be task-decisive while lying outside the highest-ranked search results. A pointer can make a source findable without yet supplying its decisive contents. These are different outcomes and therefore need different entries in a decision model.

We adopt explicit action and consequence comparison, with shared costs canceled only when both alternatives really incur them. We do not import numerical parameter values or a behavioral rationality claim from the literature. The decision criterion in the companion construction is a declared normative objective for a finite analytical task. It is not an assertion that people behave that way, that scientific adequacy is always scalar, or that the owner has commissioned a learned search controller.

For the present task, the strongest proportionate competitor to an isolated next-action score is an adaptive two-step decision table. It considers the cheap identified source first and reserves a resolving inquiry for an unresolved result. A general finite planner can reproduce this table. Its greater generality has no demonstrated decision advantage in this small problem. This equality is an adverse result for any claim that elaborate planning machinery is necessary.

The research-derived comparison therefore changes an actual choice without claiming a new general theorem. It asks whether the prospective cost saved when an identified source succeeds is large enough to justify trying that source before a more expensive resolving inquiry. It also compares both with stopping. This is materially more specific than “search until enough is known.”

## 3. Decision mechanism and competent comparator

The companion model fixes two terminal methods, two possible conditions and a stated utility table. The existing evidence favors method B. Perfect condition information can improve expected utility by \(G\), where \(G\) is calculated from the terminal choices rather than equated with relevance. Action D reads an already identified source. With probability \(r\), it gives a faithful, current resolution of the condition; otherwise it explicitly leaves the condition unresolved. Action T is a more costly targeted inquiry stipulated to resolve that condition. Costs are in the same declared abstract units as the task utility. None is a measured IMKE forecast or operational expense.

The finite policy class permits at most one D and one T. After resolution there is no further information value. If D is unresolved, the conditional probability of the underlying state is unchanged **only because the model expressly assumes the probability of D resolving is independent of that state**. Without that assumption, the unresolved result itself can be informative; the calculation must update the state distribution before comparing continuation with stopping.

With no new information-policy activation charge, the competent cheap comparator is a handwritten two-step table with three initial choices:

\[
0,\qquad G-c_T,\qquad rG-c_D+(1-r)\max(0,G-c_T).
\]

These are, respectively, stop; T; and D followed, only when unresolved, by the better of T and stop. If starting either information policy requires the same known prospective preparation/activation cost h, subtract h from the two non-STOP initial entries; do not charge it for STOP or again after D. The forecasts are already available to this comparison. INQ-OVERHEAD examines that convention; it does not model an action that first acquires unknown forecasts and then decides whether further inquiry is worthwhile. The table uses the same declared forecasts as the finite planner. It incurs no need for a trained agent, a general indexing system or a new software platform. A one-step net-benefit rule is retained as a narrower comparator; it is not presented as the strongest cheap alternative.

When T remains worthwhile after D fails, direct comparison gives the condition

\[
c_D<r c_T
\]

for D-first to beat T-first. This comparison concerns the chance of avoiding a later inquiry cost. It does not say that D is more relevant, more authoritative or intrinsically better evidence. The threshold ceases to be the correct comparison if outcomes are not state-independent, costs differ by outcome, T fails, D sometimes misclassifies, resolution changes the task, or the policy class contains further material actions. Those are model changes with specific reentry conditions. The companion INQ-DEPENDENT case actually changes the failure dependence: D resolves with probability 9/10 when good and 0 when bad. Its unresolved outcome yields adverse-state probability 10/13 and stopping with B. The posterior-aware cheap table still matches the finite planner, while the simpler state-independent formula is marked inapplicable.

At the companion model’s baseline, one-step scoring chooses T while the adaptive table chooses D and T only after an unresolved result. Raising T’s cost makes D alone appropriate. A nearly settled state distribution makes stopping appropriate. Lowering D’s resolution probability or increasing its cost favors T first. An admitted range of resolution probabilities straddling the threshold yields no uniformly preferred first action. These are exact conditional comparisons, not measured discovery benefits or evidence that one procedure generally outperforms another.

The appropriate substantive disposition is thus **adopt the bounded comparison as scientific decision support; reject planner necessity and empirical-superiority inferences**. The simple table is sufficient here. Generalization is not needed to complete the commissioned scientific branch.

## 4. Epistemic inputs, source and acquisition cost

The finite derivation needs specified inputs. Their being printed in a fixture does not explain how a real investigator obtains them. The following account makes the transfer burden explicit.

| Required input | Source in the finite construction | What receiving it in an actual inquiry would require | Failure or cost boundary |
|---|---|---|---|
| Terminal alternatives and consequences | Stipulated A/B utility table | A task owner’s decision criterion, accepted alternatives and consequences; qualitative or multiple criteria may be necessary | An IR relevance score supplies neither utility nor authority to act. Elicitation and disagreement have costs. |
| Current state uncertainty | Stipulated probability of the adverse condition | Evidence appropriate to that condition, a stated estimation basis or an admitted set of possibilities | Confidence language, rank scores and corpus frequency are not calibrated probabilities. Without support, numerical ranking remains unresolved. |
| D’s resolution chance | Stipulated, state-independent \(r\) | A warranted account of access, currentness, interpretability and the probability of a decisive passage being available | Successful download is not successful interpretation. Estimating \(r\) can cost more than simply reading D. |
| D’s observed outcome | One of resolved-good, resolved-bad, unresolved | The actual received passage, its version and scope, plus an assessed relation to the condition | A description or source title cannot silently become a resolved observation. Ambiguous scope leaves unresolved. |
| T’s resolving ability | Stipulated complete resolution | A specific accessible measurement or source action capable of discriminating the condition, with its own error/failure model | “Search again” does not establish certain discovery. If T’s outcome model is missing, the finite optimum does not transfer. |
| Action costs | Already supplied common-unit D/T costs and, in INQ-OVERHEAD, a known prospective activation charge | Access, formulation, reading, verification, interpretation and waiting relevant to the task horizon; acquisition of missing forecasts would require a separate metainquiry | Tokens, seconds and task harms cannot be subtracted without an explicit acceptable conversion. Real estimation and decision effort remain unmeasured; h does not model acquiring unknown estimates. |
| Available actions and horizon | Declared finite policy class | A proportionate examination of material alternatives and any access/authority constraints | No exhaustive search of all conceivable inquiries is inferred. A materially different action reopens the comparison. |

This identifies an economically relevant estimation paradox: a complicated decision model can consume resources establishing parameters for a source that could simply be read. For that reason direct reading remains an affirmative comparator. If costs and consequences are already clear enough to establish dominance, numerical estimation is unnecessary. If a consequential choice depends on unavailable estimates, the output is the unresolved comparison and what evidence could resolve it. This identifies a real transfer burden, not a performed metainquiry experiment. The finite model starts with supplied forecasts and tests a known prospective activation charge. It does not establish the cost or value of obtaining missing estimates, or an optimal rule for deciding whether to acquire them.

The time-estimation lead is useful as a concrete example of the data such estimation might require. It does not supply the current task’s \(r\), utilities or T outcome distribution. No log-fitting campaign is commissioned merely to fill those cells. A new native efficacy claim would need evidence; this analytical mechanism does not make such a claim.

## 5. Preservation and description have exact receiving roles

The executed authored outcome packets in `inquiry/receiving-inputs.json` carry record/source identity and version, task and condition version, locator and assertion basis, resolved or unresolved observation, whether D has been performed, and remaining actions. The packets bind to `inquiry/inputs.json`, which supplies likelihood, utility and stipulated cost assumptions; they do not independently contain cost estimates. The program consumes the **observed state and residual uncertainty** to select its next branch. `receiving-results.json` records the locator→D, good→STOP/A, bad→STOP/B and unresolved→T transitions; stale or missing condition version yields UNKNOWN. This is the actual finite receiving operation, with authored records and no new external receiver experiment.

A preserved description can supply D’s locator. D’s receiving step must still inspect the source. If a location was already known, an elaborate description update adds no necessary information. If a locator is missing, a short attributed corrective note can restore the route, while the original record remains unchanged. If the source’s decisive condition is not preserved or intelligible, the packet carries unresolved status and T or stopping is assessed. Preservation does not improve the decision merely by adding bytes.

This is a bounded transition that can be composed with CI-01’s applicability distinction and CI-04’s attributed finding-route correction. It is not an executed end-to-end archival/search/deployment cycle, an independent corroborating source, or evidence of practical lifetime savings. The main continuation updates those composite interfaces separately.

## 6. Scientific scope, novelty and closure

The new result is a developed decision rule, an exact cheap equivalent, an assumption-sensitive choice, and a precise unresolved region. The residual unknown is now examined: missing or contested estimates can prevent a preferred action because the admissible values lead to different policies. It is not simply a promise to investigate action choice later.

The original observed pooling reversal, provided-vocabulary improvement and misleading expansion remain unchanged controls. They show how judgments, task endpoints and available query information affect a finite ranking comparison. They do not estimate D or T, discover the useful term, measure a next-question policy, or validate the new numerical assumptions. No experiment was repeated to inflate the evidence population.

IR-09 retains page/query/session and open-world boundaries. A task-relative STOP does not mean every candidate plan has been enumerated or every possible adverse source excluded. Its output to an optimizer can qualify the **examined scope** of a claim, but does not supply the optimizer’s mathematical domain, feasibility, metric composition or complete dominance proof. Those require a separate exact map in the affected receiving relation.

IR-10 now supports scoped adaptive action choice and honest nonadoption as well as the older qualitative counterevidence configuration. The construction is subsumed by elementary decision analysis and established cost-sensitive inquiry ideas. No original general scientific priority is established; no all-property or all-discipline necessity is asserted. In this finite case, the simple decision table fully captures the planner’s benefit. Source access limits and native efficacy remain explicit, and both scientific qualification functions remain outside this author contribution.
