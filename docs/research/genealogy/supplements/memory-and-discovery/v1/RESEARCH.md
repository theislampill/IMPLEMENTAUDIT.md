# Memory, Procedural Learning and Representation Revision

## Critical receiving, analytical development and a bounded empirical synthesis

**Edition:** v1 publication candidate, prepared 6 December 2026.  
**Status:** original scientific synthesis prepared for publication; exact independent receiving is recorded in [REVIEW.md](REVIEW.md). This manuscript records received research, source inspections, previously executed observations and explicitly constructed analytical controls. It does not report a delivered learning capability or a new agent-performance experiment.

## Abstract

An agent's experience becomes useful knowledge only when it improves a subsequent decision under the conditions that actually hold. Storage, retrieval, successful execution and procedural generalization are different achievements. This synthesis critically receives an agent-memory survey, a categorical account of self-revising discovery, and Mamba's selective state-space architecture. It follows selected primary methods where they distinguish competing interpretations: experience-derived insights, executable skill reuse, task-relation-sensitive continual learning, program-library learning and abstraction from already correct programs.

The resulting argument has three parts. First, successful and failed trajectories can provide complementary evidence for a reusable procedure, but its applicability conditions and outcome warrant must survive abstraction. Second, a better representation can improve search or validation even when the original language already expresses the answer; additional expressive power is not a necessary condition for useful development. Third, neural selection and external context selection share a conceptual question about relevance while differing in substrate, observability and guarantees.

Two concrete analyses anchor these distinctions. Four checks of an unchanged scientific reporting function show that its model-comparison score does not discriminate the additional mechanism claimed in its narrative, and that a review disposition can coexist with an accepted candidate label. A received model-generated dispatch example supplies two correct algorithms and actual selective reuse by a fresh receiver. An elementary dominance argument explains the verifier's sufficient subset representation. A new two-case construction then shows how an added shared-resource constraint makes that representation insufficient, why a validity guard alone cannot recover a discarded solution, and how retaining the newly relevant state restores the optimum. These are bounded source and analytical findings. They motivate a precise comparison of learned procedures against competent retrieval, while leaving broad transfer, causal agent benefit and total lifecycle savings unresolved.

## 1. Research questions, source identity and method

This manuscript asks when accumulated experience can become useful procedural knowledge, how representations can change without erasing the meaning of earlier evidence, and which lessons about selection survive a change of computational substrate. The aim is a reusable scientific account. Application requirements, product descriptions and organizational decisions are separate documents.

### 1.1 Exact supplied sources

The three supplied PDFs were checked against their original manifest before receiving. Their versions govern the analysis; later publications or code revisions are identified separately. Original PDFs are not redistributed in this supplement. The machine-readable receipt is [supplied-papers.json](evidence/supplied-papers.json).

| Source | Received edition | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| Huang et al., *A Survey of Agent Memory in the Second Half: Towards Self-Evolving and Long-Horizon Agents* [P1] | arXiv:2602.06052v4; 90 pages; v4 dated 4 August 2026; PDF states TMLR 07/2026 | 16,504,342 | `497e95492cb4bd8a8b45f813afabbb1d202c98076fb5f091be316a9b271b46a6` |
| Fiona Y. Wang and Markus J. Buehler, *Self-Revising Discovery Systems for Science: A Categorical Framework for Agentic Artificial Intelligence* [P2] | arXiv:2606.01444v1, 31 May 2026; 36 pages including supplementary S1–S5 | 2,285,171 | `c5106018f348958cdc860869b4e0383083654190b72041deb3a459b355b4a470` |
| Albert Gu and Tri Dao, *Mamba: Linear-Time Sequence Modeling with Selective State Spaces* [P3] | arXiv:2312.00752v2, 31 May 2024; 36 pages | 1,168,615 | `adf70ed1803c85b1899dec3e21f3af0b124411439e8654b840ea65f7b9f52b2e` |

The survey's publication status above is its supplied statement; independent review reports were not received. Its principal taxonomy and lifecycle sections, evaluation material and future directions were read closely, with benchmark-coverage marks inspected visually. The discovery paper and supplement were received in full, including mathematical assumptions and mechanics demonstrations. The Mamba receiving concentrated on selection, compression, resetting, synthetic tasks and efficiency measurement. This is selective critical receiving, not a systematic review or meta-analysis of every cited work.

### 1.2 Evidence classes

Five evidence classes remain separate throughout the text. **Paper-reported results** describe experiments or arguments in an identified publication. **Source inspection** establishes what specified implementation paths contain. **Executed function checks** observe an unchanged function under declared inputs. **Received empirical episodes** preserve an earlier actor's inputs, work and independent outcome assessment without rerunning that episode. **Constructed analytical controls** test a deliberately specified relation; they do not estimate its natural frequency or an agent's ability to discover it.

The completed work included selective inspection of seventeen discovery-source files across two repositories, three ReasoningBank files and two Mamba-1 files. It also included the four-condition fiber-report check and the small representation assay described below. No model training, new agent trial, full platform replication or broad benchmark campaign was conducted for this synthesis. Previously completed actor episodes are attributed to their own source records. A successful local replay does not authenticate the original paper's runtime or establish a general scientific claim.

The source identities and high-level findings are indexed in [SOURCE_LOCK.json](SOURCE_LOCK.json) and [FINDINGS.json](FINDINGS.json). The executable evidence is organized under [fiber-report-checks](evidence/fiber-report-checks/README.md) and [representation-assay](evidence/representation-assay/README.md). The manuscript supplies the argument; those records bind its subjects and reproduction conditions.

## 2. Memory as evidence, context and procedure

### 2.1 Functional distinctions do not prescribe separate stores

The memory survey distinguishes substrate, cognitive function and the subject whose experience is represented. These axes answer different questions. A natural-language file can hold an event record, a present fact, a procedural recommendation or an instruction. Their shared encoding does not make their epistemic roles interchangeable. Conversely, a procedure can be represented as prose, executable code or a structured object without changing the basic question of when it is useful. [P1, §§3–4]

| Role | Scientific question | Characteristic failure |
| --- | --- | --- |
| Working context | What information is available to the current reasoning process? | A decisive low-frequency condition is omitted while familiar material remains. |
| Episodic evidence | What happened, under which conditions, with what observed outcome? | A generated explanation is treated as if it were the observed event. |
| Factual continuity | Which earlier facts remain applicable now? | A historical state is silently promoted into a present fact. |
| Semantic knowledge | Which propositions are supported beyond one episode? | Repeated assertions are mistaken for independent corroboration. |
| Procedural knowledge | Which action pattern or decision relation works, and under what conditions? | A successful sequence is replayed after its premises change. |
| Policy or entitlement | What conduct or information use is currently permitted? | A past successful action is treated as a continuing permission. |
| Internal model state | Which parameters or inference states carry information? | External text adaptation is described as weight learning or hidden-state control. |

These are analytical roles, not a requirement for seven services or files. The same underlying record can serve several roles when its interpretation is explicit. A historical trace may remain valid evidence while its recommendation becomes obsolete. An active view may discard details that remain preserved in an archive. An instruction can be binding without being an empirical discovery. This separation prevents an apparently coherent “memory” label from concealing different kinds of warrant.

The survey's assertion of a minimal complete cognitive classification is an organizing proposal, not a proof that a particular architecture is necessary. Likewise, negligible forgetting at the level of a retained external representation does not imply effective availability. Index changes, selection, compression, access restrictions and task mismatch can prevent correct use while the original bytes remain intact. Retention and usable knowledge are distinct properties. [P1, Table 1 and §§3.2–3.3]

### 2.2 The experience-to-reuse loop

A useful account must follow experience through admission, selection, interpretation, abstraction and later use. Admission asks whether an episode has enough supported outcome information and plausible future relevance to justify further work. An ordinary, inexpensive success may not. A rare successful diagnostic route can be valuable precisely because it reveals a relation that is difficult to reconstruct. A failure can be useful when it distinguishes competing explanations or exposes a limiting condition. Neither emotional salience nor apparent novelty is sufficient.

Selection then determines which parts of the experience remain accessible. A complete trace can be expensive to inspect, but a summary can remove the condition that made the result valid. The useful unit may be a source pointer, a small executable method, a contrast between two outcomes, or a compact rule. The representation should be chosen for the subsequent decision rather than for resemblance to a taxonomy. A pointer is a substantive alternative: it can preserve access to exact evidence without introducing a new interpretation to maintain. [P1, §§3.2–4.1]

Reflection produces hypotheses about why the trajectory succeeded or failed. It does not create independent confirmation. A model may attribute a success to the wrong step, overlook environmental assistance or invent a causal narrative after the outcome. A negative result may reflect an unsuitable evaluator rather than an inadequate candidate. The observed action, outcome and conditions should therefore remain distinguishable from the explanation derived from them.

Abstraction deliberately removes details. Its value lies in preserving the relations that matter across situations: the cues that select a procedure, the action or decomposition those cues support, the feedback that verifies progress, and the conditions under which the procedure should be rejected. A command sequence without these relations is closer to replay than transferable procedural knowledge. A broad rule without the source's limiting conditions can amplify error more efficiently than an isolated failed attempt.

Consolidation concerns relationships among retained interpretations. Several episodes may support the same procedure; another may contradict it or restrict its domain. Merging useful guidance need not destroy the individual source records. Supersession should distinguish “the earlier event did not happen” from “the earlier recommendation no longer governs this situation.” Retirement can mean withdrawing a rule from present selection while retaining its historical evidential value. Deletion and reduced operational influence are different actions. [P1, §§4–6, 9.1–9.4]

Later use completes the loop. A receiver must recover enough of the current task and the remembered procedure's assumptions to choose, adapt or refuse it. Mere recall is not the endpoint. Nor is a file's presence, a triggered retrieval or a well-formed lesson record. The relevant observation is the resulting decision or working solution under an independently meaningful criterion.

### 2.3 Successes, failures and genuine task change

Success and failure are complementary because they constrain different explanations. A success supplies a feasible construction, but several constructions may work for different reasons. A failure can isolate a necessary condition, but only when the observation distinguishes that condition from other changed factors. Multiple episodes help when they vary the relevant circumstances and preserve enough outcome evidence to identify what transfers. Copying several reports of one episode does not create that variation.

It is helpful to distinguish four reuse situations. Exact repetition may be solved by retrieving a prior answer. A new instance under the same contract may permit a retained algorithm to run on new data. A materially changed task may require adapting a shared relation to a new objective, constraint or composition. An independent task may contain little reusable structure at all. These are not interchangeable tests of learning. A system can perform the first two well while failing at the third, and successful restraint on the fourth can be more appropriate than forced reuse.

Material difference does not require unrelatedness. A later task can share a latent structure while requiring a different decision. Conversely, renaming variables, changing a repository label or replacing a few numbers does not by itself establish broad transfer. For a claim about learning from earlier experience, the procedure should be derived before the later answer is exposed. Target-aware preparation can still be useful, but it answers a different question about prompt or task preparation.

### 2.4 Selectively followed primary evidence

The survey is a map of heterogeneous research, not controlled proof of one architecture. The following primary checks were selected because they alter the interpretation of experience-derived learning. They were not independently replicated here.

**ReasoningBank.** The received v2 describes extraction from successful and failed trajectories, task-similarity retrieval and accumulation of reusable text, and reports task-success improvements in its evaluated settings. Its own cost accounting is instructive: Appendix C.2 reports 53,054.5 total tokens with memory versus 50,847.4 without, despite fewer action tokens. The higher reported total does not erase the reported success benefit; it makes the quality/cost trade-off explicit. One shopping ablation worsens when more memories are retrieved. Inspection of three official files at commit `ed80611788292ea739f1effd31f16c53823b8a0d` corroborated judged extraction, similarity retrieval and sequential accumulation. Those observations support selective testing, not automatic correctness, retirement semantics or net savings. [M1]

**Agent Workflow Memory and SkillsBench.** AWM's received v1 methods describe abstraction of successful subroutines, but also divergence when a retrieved workflow elicits an irrelevant action and lost intermediate observation opportunities in macro-action use. The ICML 2025 publication record was checked; its later full text was not successfully received, so numerical claims were not reconstructed from it. SkillsBench v1's self-generation condition creates skills for a current task before solving it. It is not a longitudinal condition inducing procedures from independently verified earlier episodes. Mixed skill effects therefore neither establish nor refute that stronger learning mechanism. [M2, M3]

**ExpeL.** The received v2 compares failed/successful attempts and patterns across successes, then revises natural-language insights. Its ALFWorld first-attempt table reports 59.0% for the full method versus 54.5% for retrieve-only. HotpotQA-to-FEVER transfer reaches 70% versus ReAct's 63%, but target demonstrations help adapt the insights; transfer without those demonstrations reaches 65%. Both tasks use Wikipedia navigation. Adding reflective text to insight construction hurt performance, and successful trajectories can still be suboptimal. Deterministic textual environments and the adaptation procedure bound the result. The study supports a real abstraction-versus-retrieval question without establishing unrestricted transfer or independent causal validation of each insight. [M4]

**Voyager.** The received v2 retains executable skills and composes them for later Minecraft tasks. Its new-world table includes a useful correct-incumbent comparison: the no-library variant succeeds in all three attempts on three of four tasks, yet the library variant uses fewer prompting iterations on those tasks. The golden-sword means are 30 and 18. The retained library also helps another agent. These small comparisons support reusable programs as a plausible mechanism, but prompting iterations exclude acquisition and broader lifecycle cost; success verification can err. A correct baseline can still have a superior alternative without implying a universal library benefit. [M5]

**AgentCL.** The received v3 separates known dependent streams, ordinary streams with unknown reuse relations and independent later tasks. MemProbe scores 66.7% versus the memoryless reference's 44.8% on its dependent coding setup, but 71.7% versus 72.5% on independent tasks. Some methods were adapted; coding results average three runs with a common top-two retrieval budget. Table 20 reports positive composition of a single-pair routine in BigCodeBench/516 and negative transfer in /877: a remembered numeric-column selection pattern displaces required rejection of nonnumeric inputs. These are author-reported benchmark observations, not independently rerun traces. They show why relation structure and semantic mismatch must be visible in a transfer evaluation. [M6]

Two additional sources clarify information-use conditions. MemoryAgentBench v1's constructed conflict sequence prefers later information, which is a benchmark rule rather than a general policy of authority. Collaborative Memory v1 proposes provenance and filtering against current access relations; its evaluation also reports practical model errors. Neither a temporal rule nor an idealized permission model automatically establishes enforcement in a deployed host. [M7, M8]

The evidence supports conditional opportunity. A reusable relation can help when it matches the later task, and a misleading precedent can damage an otherwise correct decision. It does not support a monotonic relation between memory size and intelligence. A richer treatment must be compared with ordinary source access and selected pointers, including the work required to create the treatment.

## 3. Self-revising discovery: representation, evidence and novelty

### 3.1 Three different changes

The discovery paper distinguishes retrieving an already available artifact, searching within an existing representational regime and revising the regime through which artifacts or operations are expressed. This distinction is useful because an unproductive search can result from a poor decomposition or missing relation rather than insufficient exploration of existing candidates. A different representation may expose a solution, make a joint dependency visible or permit an unnecessary distinction to be discarded. [P2, §§2.1–2.4]

However, the level of description matters. Adding a datum, accepting a new explanatory model and adding a previously unavailable computational primitive are different events. A product interaction can be a meaningful model revision even when multiplication was already available. Giving the same computation a new type name does not prove expanded expressive capacity. Conversely, an unchanged expressive language can still benefit from a new reusable decomposition that changes practical search.

Scientific novelty and engineering utility also differ. A familiar dynamic-programming construction may substantially improve a particular workflow without being a novel scientific operation. A formally nontrivial schema change may be expensive and irrelevant to the eventual decision. The useful comparison therefore needs both a clear account of what changed and an outcome appropriate to that change.

### 3.2 Formal transport preserves declared structure under assumptions

The paper represents an artifact state as a set-valued functor over types and operations. A schema describes kinds of artifacts and permitted transformations; an instance supplies the actual artifacts. This connects to the established schema/instance and data-migration semantics developed in Spivak's *Functorial Data Migration*. That is an explicit mathematical lineage. It is not empirical evidence that a scientific agent can autonomously discover the next useful schema. [P2, §§2.2–2.3, 4.1–4.5; D1]

The strict formulation uses total functions and a defined category of refinements. Real operations may be partial or stochastic, requiring the alternative semantic settings acknowledged in the paper. Stable identifiers, parent links and a typed ledger do not by themselves prove preservation of identity, composition or the required maps. A concrete implementation must still establish the intended semantics of its operations.

Definition 6's strong refinement includes a schema map, an explicit preservation map, injective provenance-preserving transport, compatible old and new gates, and acceptance in the new state. Proposition 4 then distinguishes the transported image from objectwise residual content. The complements need not themselves form a subfunctor. If the relevant full comma category is empty, the stated transport supplies no artifacts at that type. This is a statement about the transport construction, not a recipe for inventing a true scientific model. [P2, §4.4]

Some later claims require additional premises. Proposition 6 assumes heredity of gates on transported substates. That need not hold for a general acceptance rule: an accepted whole may require relations absent from a selected part. Proposition 8 assumes a suitable multicategorical left adjoint and the specified cost decomposition and subadditivity conditions. Those conditions must remain visible when the formalism is used elsewhere. A graph with multi-parent records can represent joint inputs without proving the full theorem regime.

### 3.3 A residual is not, by itself, a novel operation

Consider a schema with one type and only its identity operation. Let the old artifact set be `{a}` and the new set `{a,b}`. Use the identity schema map, inclusion for preservation, and gates accepting both states. Transport preserves the old artifact, and the residual contains `b`. The paper's residual construction behaves as expected, yet no new operation or expressive language has been introduced.

This elementary example does not contradict the Kan-transport proposition. It separates what a nonempty residual can establish from stronger interpretations. The residual can mean newly supplied evidence. The paper itself distinguishes a newly revealed residue population from operations at composite-reachable types. To claim a new operation, model commitment or practical capability, the analysis must identify that additional change rather than relying only on residual cardinality. [P2, §§4.4, 4.7]

### 3.4 Preservation and useful many-to-one abstraction

Injective transport protects an identified source layer. An active summary can serve a different purpose. Let an abstraction be `α: X → Z` and a receiving query be `q: X → Y`. On the represented domain, there is a well-defined query on abstract states satisfying `q = q̄ ∘ α` exactly when `q` is constant on every fiber of `α`.

The necessity is immediate: equal abstract states receive the same value under `q̄`. For sufficiency, define `q̄(z)` using any source state mapped to `z`; constancy on the fiber makes the choice irrelevant. This elementary criterion explains why a many-to-one summary can be adequate for a particular question without reconstructing every original detail. It does not imply adequacy for another query or for source states outside the supported domain.

For example, retaining the sum of two binary coordinates answers a count query. It does not generally answer which coordinate is one. Requiring global injectivity before allowing the count query retains unnecessary information; using the count to answer the first-coordinate query loses necessary information. Preserving the richer source evidence and using a sufficient active projection are compatible practices. The subset-dominance argument in §5 is a concrete decision-oriented instance of this distinction.

### 3.5 The protein experiment and its implementation

The protein-mechanics demonstration pairs incumbent and candidate symbolic models on the same accumulated evidence. Both are refit before the description-length comparison. The reported four stages accumulate 122, 263, 691 and 1,171 residues. The final interaction combines standardized log-compliance with rectified slow-mode participation and reports a 54.3-bit comparison gain. Later stages remove terms as well as add them, including model-code changes of −14.4 and −10.3 bits. The substantive lesson is a willingness to revise and simplify under broader evidence rather than equating progress with accumulation. [P2, §2.5, Table 2, §4.7]

The reported `R²` sequence, .48 → .68 → .54 → .41, concerns changing accumulated populations. It is neither a fixed-test improvement curve nor a simple deterioration curve. The final named validation slice enters the accumulated refit and therefore is not untouched final testing. Residues within a chain are dependent, the chain population is limited, and B-factors combine several physical and measurement influences. The paper limits the result to a structural proxy for within-chain patterns. Gaussian residual coding and fixed bit costs are modeling choices, not a general guarantee against overfitting or a universal measure of scientific utility.

Source inspection narrows the stronger self-revision interpretation. At BreakingTheWorld commit `9a3da118b126329ffe950304465e12dc65d99758`, the feature grammar already permits products, and the relevant log-compliance and mode-amplitude observables are prepared before discovery. The Builder is constrained to a fixed variable/factor alphabet, with unknown primitives rejected. The same-evidence refit is implemented, but the later Kan audit uses four stage-specific schema builders corresponding to accepted expressions. This supports a meaningful new model commitment within an available language. It does not demonstrate a runtime that autonomously installs previously unavailable computational primitives. The paper leaves learning suitable schemas and general convergence open. [BT; P2, §2.10]

The reported 25 accepted proposals out of 388 remain descriptive paper results. No complete raw proposal trajectory or immutable binding of the exact paper run to a code commit was recovered. The inspected source is consequential implementation evidence, not a reconstruction of every reported experimental event.

### 3.6 Provenance infrastructure and the mechanics supplement

CategoryScienceClaw retains typed artifacts, parent lists, content hashes, candidate and rejected models, gates and reports. Multi-input artifacts naturally form a hypergraph: treating joint parents as unrelated unary edges can lose the dependency needed to explain a result. This is useful provenance infrastructure. It does not itself certify semantic equivalence, external evidence independence, scientific truth or every categorical composition law. [P2, §§2.6–2.7]

The inspected certificate and audit paths check declared arity, types, parent identities, self-consistency and certain metadata; some hash checks are conditional on hashes being present. The paper also acknowledges that its artifact reactor does not solve a formal Kan-extension problem and that the discourse map is not a certified functor. These limits identify what the records mean rather than making provenance unimportant. [SC]

The supplementary cases have bounded evidence origins. They include an imported force-extension surrogate for 7T10, a controlled mechanobiology graph and an assigned membrane-energy proxy. They demonstrate calculations and provenance under their stated constructions. They are not replications of biological or atomistic validity merely because a physical interpretation accompanies the plots. [P2, SI S1–S5]

### 3.7 Four claim-specific checks of the fiber report

The fiber example motivates an orientation-sensitive explanation. In the inspected `_build_fiber` function, however, orientation is computed separately from a model comparison between an affine stress–strain fit and a constant mean-stress predictor. The stress generator has no orientation argument. Consequently, the score can support strain dependence under that comparison but does not test the added predictive contribution of orientation. The geometric descriptor and fitted stiffness can still be correct descriptive computations. [SC; P2, Figure 10]

The exact reporting module is from ScienceClaw commit `fd48c2fbe1f245abd1859a208edf6ec97cfb59a4`, selected as paper-era source rather than the later branch head. Its SHA-256 is `787f737371f3bcab13fe2cb3dd8dbe43e13497e8ca07126d53064be4a10831a4`. Four local conditions were executed against the unchanged function. The original control reproduces the reported arithmetic; the other conditions deliberately alter relevant inputs. The [portable evidence capsule](evidence/fiber-report-checks/README.md) preserves exact source, license, formulas, inputs, hashes and outputs.

| Condition | Orientation order S | Fitted stiffness | Linear RSS | AIC difference, constant minus line | Gate | Candidate label |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Original-number control | 0.673115 | 119.4 | 0.001682 | 123.873782 | accepted | accepted |
| Isotropic angles, original stress | 0 | 119.4 | 0.001682 | 123.873782 | accepted | accepted |
| Original angles, constant stress | 0.673115 | 0 | 0 | −2 | review | accepted |
| Original angles, symmetric nonconstant stress | 0.673115 | 0 | 0.0858 | −2 | review | accepted |

The original angles are `[12,18,24,31,37,43,51,58,64,72,81,93]` degrees. The isotropic set is `0,15,…,165`. Strain is `x = 0.01 i`, for `i = 0,…,10`. Original stress is `2.5 + 118x + 14x²`. The nonconstant adverse response is `2.5 + 0.01((i−5)²−10)`. In this symmetric case, the linear slope is zero, both models have positive residual sum of squares 0.0858, and the extra slope parameter loses the declared AIC comparison. The result therefore does not depend on the constant-response case's zero-variance numerical floor.

Two independent points follow. First, replacing the angle set with an isotropic one leaves the score unchanged because orientation is outside the fitted comparison. A metric cannot establish a mechanism it does not vary or measure. Second, the candidate label remains accepted when the model-selection gate returns review because narrative/status fields are assigned separately from that gate. A stated acceptance criterion is insufficient unless its observed result actually controls the claimed disposition.

These are bounded function-level observations. The source describes a fixed synthetic demonstration; a later platform commitment layer might reject the report independently. The checks do not establish that the original published arithmetic was wrong, that the full platform accepted a failed experiment, that every report has this behavior, or that the formal transport propositions fail. The positive control and adverse cases should be preserved together so the valid arithmetic is not lost when the explanatory claim is narrowed.

## 4. Program learning: an intellectual bridge, not an imported result

A useful representation need not expand extensional expressive power. DreamCoder's PLDI 2021 paper learns reusable functions from solved programs together with a search policy. Learned functions can be expanded into the initial primitives. Its held-out solving comparisons include missing-library, missing-recognition and whole-solution-memorization alternatives. This supplies an explicit mechanism by which reusable decomposition and search distribution can matter beyond remembering answers. Typed languages, learned neural guidance, defined task populations and substantial search/training distinguish that system from an already pretrained natural-language agent. [D2]

Stitch's POPL 2023 paper derives parameterized abstractions from common structure in existing programs. It explicitly replaces DreamCoder's costly deductive refactoring search with corpus-guided top-down abstraction synthesis and compares compressivity against that predecessor. This is a documented DreamCoder-to-Stitch method lineage. The input programs need not be failed solutions. Its evaluation includes compression on held-out programs and abstraction-search cost comparisons. These results concern program compressivity and library-search resources; they do not establish success by a later human or language-model engineer. They nevertheless defeat the claim that only a broken incumbent can justify abstraction research. [D3]

The connection here is a **conceptual bridge**: evidence-guided selection of reusable structure can alter practical search while preserving the underlying solution language. It is not a claim that the three supplied papers form one demonstrated algorithm or that all cited authors use the same definition of discovery. Spivak supplies formal data-migration lineage; DreamCoder and Stitch supply program-learning precedents; the memory studies supply external experience-use mechanisms; Mamba supplies a different neural selection mechanism. Their contributions remain individually identifiable.

## 5. An actual method-reuse episode and a derived representation test

### 5.1 Received empirical example

A retained, source-guided model experiment on a finite fictional dispatch problem provides a concrete example of competent method reuse. An initial actor produced an exhaustive solver and a separately implemented verifier. The task assigned indivisible orders to services and waves subject to eligibility, deadlines, service-wave capacity and shared processing limits. The declared objective maximized delivered value points, then minimized fees. The numbers describe the experiment's objective, not stakeholder welfare or real deliveries. [E1]

A fresh receiver received the earlier case, plan, explanation and observed outcome, but only a list of five further available artifacts. It requested the solver and verifier, inspected their implementations, copied their exact unchanged bytes to its authorized output and ran them on changed current inputs. The previous plan was rejected for its old epoch and for using parcel capacity that no longer existed. The current first submission attained the independently checked optimum, 59 points at fee 28; the earlier optimum, 61 at fee 30, remained evidence for the earlier case. This was a genuine completed predecessor contribution with deliberately partial transport, not an invented predecessor failure.

Two controller-created contrary controls distinguish physical validity from objective quality. Merely changing the old allocation's epoch leaves it physically invalid. Deleting only assignments using withdrawn capacity produces a feasible 48/22 plan, below the attainable value. These are deliberate controls, not observed actor mistakes. The controller assessment and a separate review calculation support the finite results. Two algorithms authored by one actor still share an interpretation and do not constitute independent model corroboration. [E1]

The receiver's exact method reuse is supported; causal benefit from memory is not. The task contract remained the same while input capacities changed. There was no matched direct-solving comparison, no measurement of total retrieval/authoring/maintenance cost, no multi-family induction and no claim of installed-host behavior. This is an important baseline: a comparison of richer learning should preserve the receiver's ability to find and revalidate existing executable methods.

### 5.2 The two correct algorithms

The exhaustive solver enumerated all eligible service/wave assignments and deferrals, rejected hard-constraint violations and selected the best lexicographic objective. The verifier separately checked the proposed plan and used a different optimization decomposition. Within each wave it enumerated feasible service assignments, retained the minimum-fee realization for each delivered-order subset, and then combined disjoint subsets across waves.

On the received changed case, the exhaustive path examined 42,000 global combinations. The verifier enumerated 3,456 and 216 per-wave assignments, retained 91 and 23 subsets, and reached 244 combined feasible subsets. These counts belong to different stages and are not interchangeable work units. Their ratio is not a runtime, token or lifecycle saving. Both methods were already present in the original successful work; this receiving does not claim that a new learner discovered the decomposition.

### 5.3 Subset-dominance lemma

The useful mathematical content is the condition under which retaining one realization per subset is sufficient.

Let `A_j` be all assignments feasible within stage `j`, after checking every local eligibility, deadline and resource constraint. Let `S(a)` be the subset of indivisible items delivered by assignment `a`, and `f(a)` its fee. Assume that:

1. Delivered value is determined by the selected item identities, with the source's additive item values.
2. Fees add across stages.
3. All stage-local restrictions have already been enforced in `A_j`.
4. The only remaining cross-stage compatibility restriction is that an item may be selected at most once.
5. The task first maximizes delivered value and then minimizes fee, with no additional tie-break depending on discarded details.

For each feasible subset, define

\[
C_j(S)=\min\{f(a):a\in A_j,\ S(a)=S\}.
\]

**Lemma.** Under these assumptions, replacing every stage realization by a minimum-fee feasible realization of the same selected subset preserves an optimal value/fee result.

**Proof.** Consider any feasible whole assignment. Replacing one stage realization by another from `A_j` preserves that stage's local feasibility. Because its selected subset is unchanged, the other stages see exactly the same item-disjointness condition. Delivered value is unchanged, and the minimum-fee replacement cannot increase total fee. Repeat the replacement for every stage. The resulting whole assignment remains feasible and is at least as good under the stated objective. Conversely, every retained realization was feasible in the original stage domain, so composing disjoint retained subsets creates no new whole assignment unavailable to the original problem. The reduced search therefore preserves the attainable optimum. It may discard alternate witnesses that the declared objective does not distinguish. ∎

A recurrence makes the construction explicit. Let `D_j(U)` be the minimum fee for delivering exactly item set `U` through the first `j` stages. With `D_0(∅)=0` and other initial states unavailable,

\[
D_j(U)=\min_{S\subseteq U}\left[D_{j-1}(U\setminus S)+C_j(S)\right],
\]

where unavailable terms are excluded. The final answer maximizes total value of `U`, then minimizes `D_m(U)`. A witness plan can be retained through backpointers or reconstructed from the minimizing choices if required. Merely computing the objective does not always supply the actionable witness.

This is an elementary derivation from the received task and verifier, not a new general theorem about agent intelligence. The representation is sufficient because every future decision depends only on the retained subset and additive objective. The same argument identifies its failure boundary: if future feasibility or value depends on a discarded realization detail, subset equality no longer establishes interchangeable continuations.

### 5.4 A changed-premise counterexample with a correct control

The new analytical assay makes that boundary concrete without rerunning the original task. It has two jobs, each worth ten points, and two waves with capacity for one job per wave. A shared service costs one and uses one resource unit; a backup costs three and uses none. Every job/service/wave assignment is otherwise eligible. Jobs may be deferred. The objective again maximizes delivered value, then minimizes additive fee, and the output must include a feasible witness.

The control has no cross-wave resource cap. The changed case permits at most one shared-service resource use across both waves. Only this material constraint changes.

| Method | No cross-wave cap | Cap of one shared-service use |
| --- | --- | --- |
| Complete current-contract enumeration | Value 20, fee 2 | Value 20, fee 4 |
| Unchanged subset-only summary | 20/2, correct | 20/2, infeasible |
| Same subset reduction with resource-cap filtering during composition | 20/2, correct | 10/1, feasible but suboptimal |
| State retaining subset and resource use | 20/2, correct | 20/4, correct |

The exact bound is simple. Without the cap, the two jobs can use the cheapest service in distinct waves, attaining value 20 at fee 2. With the cap, delivering both requires at least one backup, so fee is at least `1+3=4`; one shared and one backup assignment attain that bound. No solution can exceed the total value of the two jobs.

The subset-only reduction keeps the cheap shared-service realization and discards the backup realization for each single-job subset. Once that distinction is lost, a validity guard can reject the two-job resource violation but cannot recover the discarded backup. Its reduced feasible space contains only a one-job optimum. Extending the state to `(subset, resource use)` preserves the distinction needed by the later composition and restores the exact result. This illustrates constructive revision of a sufficient state, not simply rejection of an invalid answer.

The [runner](evidence/representation-assay/representation_assay.py) examines 25 full allocations in each case and compares the stated representations. The exact [input](evidence/representation-assay/constructed-inputs.json) has SHA-256 `4b895611b8921a4ee179091d50667275162d6ed8c33203bf08345d8732d04cc0`; the [saved results](evidence/representation-assay/constructed-results.json) have SHA-256 `0739307a0ef416d119054b6ad9a721dbe29158fd742cc0c02075a23b047e0c19`. The complete arithmetic and assumptions make the case checkable independently of a model response.

This is an author-designed analytic construction with a correct ordinary control. It is not evidence that the original programs failed their contract, that an agent naturally made this mistake, or that an added instruction improves discovery. It identifies a decision-relevant difference that a later behavioral evaluation could measure. Once published, this exact construction is a known development example, not an untouched future holdout.

### 5.5 A prospective procedural aid, with explicit exposure

The received episode supports an optional procedural aid: distinguish a reusable method from its old answer; identify what the remaining decision can depend on; discard a realization only when a cheaper representative preserves the relevant continuations; and check the current result against the complete contract. An original pointer comparator directed readers to the same retained source packet without providing the richer abstraction. No comparative behavioral use was observed.

The original procedure and pointer were frozen at 15:54:42.270070 UTC on 6 December 2026, before their author received the concrete two-job target or its answer. The author already knew the research question and generic changed-contract/subset-representation direction, including additive-cost and resource-coupling concerns. The receipt does not establish when another author first conceived the target. It records exposure, not cognitive isolation or experimental blinding.

The public [procedure](evidence/memory/procedure-public-v1.md) and [pointer](evidence/memory/pointer-public-v1.md) are derivatives with different bytes. The former preserves the procedure body with public explanatory material; the latter replaces internal packet pointers with public receiving routes, source hashes and the mathematical derivation. The original programs and complete source packet are not redistributed, so the public pointer has a narrower access surface. The [exposure and provenance record](evidence/memory/exposure-provenance.json) binds original and public hashes. These public derivatives are not the frozen originals or established equal-access experimental arms.

No actor has been observed using either treatment to solve the new case. The aids remain prospective, derive from one validated task family and its labelled controls, and do not demonstrate multi-family learning. Selection, reading, induction, review and maintenance are preparation costs, even when the resulting paragraph is short.

## 6. Mamba: selection within a neural substrate

Mamba changes sequence dynamics inside a trained state-space model. A linear time-invariant state-space layer uses fixed dynamics across positions. The selective model makes step-size and input/output parameters depend on the current token, allowing information to be retained or suppressed according to content. The hardware-aware implementation computes the selective recurrence through fused scan and recomputation rather than materializing every expanded intermediate state in high-bandwidth memory. [P3, §§2–3]

The mechanisms should not be reduced to a metaphor about “remembering important things.” Selection occurs in learned projections and tensor recurrence. Gates around an otherwise fixed sequence layer are not identical to input-dependent sequence dynamics. The one-dimensional special case in Theorem 1 resembles interpolation between previous state and current input, but that mathematical relation does not establish that an external summarizer will preserve everything a later task needs.

The paper also discusses context compression, variable spacing and boundary resetting. A reset can separate packed independent sequences within the modeled recurrence. That does not determine when two real engineering tasks are independent, which historical records must remain available, or what an external system may delete. Those are different questions requiring their own semantics and observations. [P3, §§3.1–3.5]

The supplied experiments support the architecture within specified settings. Selective copying uses a constructed vocabulary and sequence problem, including 16 data tokens in length-4,096 sequences. Induction extrapolation has disclosed differences in training schedules and model dimensions; the attention comparison is limited to length 16,384 by memory. These are useful tests of the selected recurrence, not general guarantees of faithful million-token procedural memory. Language, DNA and audio results depend on their data, objectives and inductive biases. The appendix includes an audio setting where removing selection helps, so selectivity is not universally beneficial. [P3, §4 and Appendix E]

Efficiency claims also require their measurement boundary. The reported hardware setting uses an A100 80GB GPU. Core scan timing omits surrounding work; end-to-end generation uses a 2,048-token prompt, 128 generated tokens and specified batch sizes. A larger throughput model is untrained. Such observations do not directly measure single-agent wall-clock cost, external retrieval overhead or token savings in a prompt-based workflow. [P3, §4.5 and Appendix E.5]

Two official Mamba-1 files were inspected at commit `e9594ce1c732d97440f0332fdc43170a2294dbfa`: `mamba_simple.py` and `selective_scan_interface.py`. They confirm learned input-dependent projections, tensor-state updates and selective-scan kernels. This current source inspection is not represented as the exact runtime of the supplied v2 experiments, and later Mamba generations were not substituted. [SM]

The surviving conceptual bridge is modest but useful: information selection should depend on the decision being made, and a genuine boundary can change what context is relevant. An external context mechanism must nevertheless be evaluated on its own layer. Its work includes finding, reading, filtering and maintaining records. A smaller prompt can lose a rare decisive constraint; a reset can remove stale influence while still requiring preserved evidence. Neural throughput and external decision quality have no automatic conversion factor.

## 7. Synthesis: what learning and discovery claims should mean

### 7.1 A common question with distinct mechanisms

Across the sources, the recurring question is which distinctions are needed for the next useful decision. Memory selects and abstracts from experience; representation revision changes the objects and relations used to search; program-library learning packages reusable computations; selective neural recurrence changes how inputs update internal state. The question is shared, but the mechanisms and evidence are not interchangeable.

This synthesis proposes a conceptual sequence: observe an episode with a meaningful outcome; derive a candidate relation; preserve its assumptions and source; select it for a later task; adapt or refuse it; and judge the resulting decision. That sequence is a research decomposition, not a claim that every system needs a new component for each step. A direct source pointer or a competent solver may already satisfy the practical need.

The two analytical examples explain why preservation cannot be reduced to keeping everything or to making representations smaller. In the fiber report, retaining a valid numerical comparison does not preserve an unsupported orientation claim. In the dispatch reduction, dropping service distinctions preserves the objective only while future compatibility ignores them. The relevant invariant is meaning at the receiving decision, with richer evidence retained where later questions require it.

### 7.2 Correct incumbents and constructive development

A failed incumbent can reveal a problem, but failure is not necessary for improvement research. An already correct solution may require excessive search, obscure a reusable relation, or impose unnecessary reconstruction. A candidate can improve the route to an equally correct result. Conversely, a proposed abstraction can add reading and checking cost without improving anything, or can make a tempting but invalid strategy easier to apply.

The received empirical example is valuable precisely because the incumbent was capable. It produced both the direct solver and the sufficient-state verifier, and a fresh receiver successfully reused them. Any later comparison should retain those abilities. Comparing a rich treatment with an artificially impoverished baseline would measure the removal and restoration of normal competence rather than the incremental value of learning.

A meaningful constructive outcome can be a better working solution, less total work, a useful simplification or a more reliable applicability decision. It need not be a new primitive, a larger library or a novel name. Rejecting or removing an abstraction can also be progress when it preserves the result at lower burden. The criterion must identify which benefit is actually being claimed.

### 7.3 A measurement contract for procedural transfer

A comparison should identify its source episodes, derived artifact, later task and independent outcome criterion before interpreting the result. Underlying eligible information, model, tools, authority and resource conditions should be comparable. The incumbent should retain normal source access and useful prior methods. A direct-pointer alternative distinguishes improved access from a richer induced procedure; identical arms should not be manufactured merely to create a table.

Exposure matters. A procedure written after seeing the target answer can be evaluated as target-aware preparation, but it does not establish generalization from earlier experience. A new input under the old contract is informative about parameterized reuse. A changed objective or coupling can test adaptation. An independent task with little relevant structure tests interference and restraint. An evaluation should state which of these it actually contains.

The primary observation is the subsequent decision or working artifact. Recalled text, retrieved-item counts, generated rules, successful serialization and activated notes are intermediate observations. Both correctness and failures of applicability matter. A treatment that reaches a valid result through a wrong general rule may fail on the next relevant condition; a useful negative-transfer control can reveal that boundary without pretending to estimate its real-world frequency.

Costs should include selection, induction, retrieval, added context, task execution, independent checking, repair, updates and retirement. Faster action after expensive preparation may not reduce total work. Reuse should be amortized over observed opportunities, not imagined lifetime volume. Quality and cost should remain separately visible until an explicit comparison rule trades them off. Shorter code, fewer states and fewer prompting iterations measure different things.

A small study can support a local decision or an honest inconclusive result. It cannot establish universal productivity, broad safety or stable long-horizon learning across models and tasks. Stochastic variation, failed setup, non-verdicts, repaired instruments and excluded cases should remain visible. A corrected evaluator does not retroactively make an earlier candidate pass under the earlier criterion.

### 7.4 Open questions and discriminating next evidence

The strongest unresolved question is whether multiple independently validated episode families reveal a procedure that improves materially different later work beyond their separate pointers. This requires more than accumulating text. The episodes must vary the conditions that matter, the abstraction must contribute a real relation, and the receiver must use or decline it correctly under fresh conditions.

A related question concerns how reusable knowledge should be revised. Preserving evidence can coexist with withdrawing a recommendation, but the effect of consolidation on later selection is empirical. A rare adverse episode may matter more than many familiar successes. Current relevance, legitimate use and historical value can differ, so a simple recency or frequency rule cannot settle every case.

Another question is when a representation intervention changes practical search enough to justify its cost. Program compression, a smaller sufficient state and a new library function are plausible intermediates. Their utility depends on the task distribution, the available executor and the work needed to derive and validate them. The prepared subset example demonstrates an exact applicability boundary; it does not answer that resource question.

The scientific endpoint of this receiving is therefore a set of constrained, testable propositions. Experience-derived procedures can help under real transferable relations; they can also induce error. Representation change can improve correct work without changing computability; it can also erase a consequential distinction. Neural selection provides a substantive architecture mechanism, while its external-memory analogy remains conceptual. These distinctions make a later positive, negative or inconclusive result interpretable without equating documentation, retrieval or compressed representation with a delivered capability.

## 8. Reusable evidence, limitations and references

The evidence directories preserve the executable controls, exact inputs and provenance needed for their bounded claims. The fiber capsule contains unchanged Apache-licensed upstream source and its attribution. The representation assay is a small original standard-library construction; it imports neither the retained dispatch programs nor a model. The memory directory retains proposed treatments and exposure records. Original papers, private coordination and raw conversation transcripts are not bundled here.

This supplement is outside the frozen historical and current family populations of the surrounding research corpus; it adds no family, lineage membership or corpus-counter change. It is a scientific supplement with explicit source routes. The distinctions among original publication, explanatory documentation and operative application are preserved by keeping application-specific claims outside this manuscript.

The supplied-paper findings remain bounded by their versions and received methods. Discovery paper-run-to-commit correspondence was not recovered. Public review reports for the survey were unavailable. AWM's later full text was not received. The reported agent-memory results were not replicated. The earlier dispatch episode was received through its preserved evidence rather than rerun. The analytical examples were selected to expose particular mechanisms and do not estimate their prevalence. No new agent has demonstrated benefit from the proposed procedure.

### References and exact source routes

- **P1.** Huang et al. *A Survey of Agent Memory in the Second Half: Towards Self-Evolving and Long-Horizon Agents*. [arXiv:2602.06052v4][P1]. Exact supplied identity in §1.1.
- **P2.** Fiona Y. Wang and Markus J. Buehler. *Self-Revising Discovery Systems for Science: A Categorical Framework for Agentic Artificial Intelligence*. [arXiv:2606.01444v1][P2]. Exact supplied identity in §1.1.
- **P3.** Albert Gu and Tri Dao. *Mamba: Linear-Time Sequence Modeling with Selective State Spaces*. [arXiv:2312.00752v2][P3]. Exact supplied identity in §1.1.
- **M1.** *ReasoningBank: Scaling Agent Self-Evolving with Reasoning Memory*. [arXiv:2509.25140v2][M1]. Inspected official implementation at `ed80611788292ea739f1effd31f16c53823b8a0d`, specifically `WebArena/memory_management.py`, `induce_memory.py` and `pipeline_memory.py`.
- **M2.** *Agent Workflow Memory*. [Received v1 methods][M2]; [ICML 2025 publication record](https://proceedings.mlr.press/v267/wang25bx.html). These source scopes are deliberately distinct.
- **M3.** *SkillsBench*. [arXiv:2602.12670v1][M3], especially §3.3 and the generation-condition material.
- **M4.** Andrew Zhao et al. *ExpeL: LLM Agents Are Experiential Learners*. [arXiv:2308.10144v2][M4], 18 December 2023, §§4–5 and Appendix D.
- **M5.** Guanzhi Wang et al. *Voyager: An Open-Ended Embodied Agent with Large Language Models*. [arXiv:2305.16291v2][M5], 19 October 2023, §§2–4 and Table 2.
- **M6.** Yiheng Shu et al. *AgentCL: Toward Rigorous Evaluation of Continual Learning in Language Agents*. [arXiv:2606.02461v3][M6], 26 September 2026, §§3–5 and Tables 4, 10 and 20. V1 access failed during this receiving; v3 was deliberately selected as the additional source.
- **M7.** *MemoryAgentBench*. [arXiv:2507.05257v1][M7], particularly the constructed consolidation/conflict task.
- **M8.** *Collaborative Memory*. [arXiv:2505.18279v1][M8], particularly provenance and current access filtering.
- **D1.** David I. Spivak. *Functorial Data Migration*. [arXiv:1009.1166v4][D1]. Received for schema/instance and transport semantics, not an empirical learning claim.
- **D2.** Kevin Ellis et al. *DreamCoder: Bootstrapping Inductive Program Synthesis with Wake-Sleep Library Learning*. PLDI 2021, [DOI:10.1145/3453483.3454080][D2]; [received author-hosted 16-page PLDI paper](https://people.csail.mit.edu/asolar/papers/EllisWNSMHCST21.pdf). A later journal rendering was not silently substituted.
- **D3.** Matthew Bowers et al. *Top-Down Synthesis for Library Learning*. POPL 2023, [DOI:10.1145/3571234][D3]; [received author-hosted Stitch paper](https://mlb2251.github.io/stitch.pdf), especially corpus-guided abstraction and held-out compression.
- **BT.** [BreakingTheWorld at the inspected commit][BT], `9a3da118b126329ffe950304465e12dc65d99758`; relevant model grammar, protein oracle, Builder/Breaker and post-hoc audit paths.
- **SC.** [ScienceClaw paper-era source][SC], `fd48c2fbe1f245abd1859a208edf6ec97cfb59a4`. Later branch head `38b2f681e87272cd505c9b2671760fc3729756c2` contained additional work excluded from support for supplied v1.
- **SM.** [Official Mamba source at the inspected commit][SM], `e9594ce1c732d97440f0332fdc43170a2294dbfa`; Mamba-1 module and scan interface, not the exact v2 experimental runtime.
- **E1.** [Retained finite behavioral advisory and source evidence][E1]; [independent receiving](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/341#issuecomment-7455010168). Archive identity: `AMA_Read_Only_Challenge_Evidence_20261206.zip`, 5,330,700 bytes, SHA-256 `890a451138a2717c96a176595b7a9cf444c7af92bcf0fc51ff84f462b674d060`. This is cited solely as the bounded empirical example in §5.

[P1]: https://arxiv.org/abs/2602.06052v4
[P2]: https://arxiv.org/abs/2606.01444v1
[P3]: https://arxiv.org/abs/2312.00752v2
[M1]: https://arxiv.org/html/2509.25140v2
[M2]: https://arxiv.org/html/2409.07429v1
[M3]: https://arxiv.org/html/2602.12670v1
[M4]: https://arxiv.org/html/2308.10144v2
[M5]: https://arxiv.org/html/2305.16291v2
[M6]: https://arxiv.org/html/2606.02461v3
[M7]: https://arxiv.org/html/2507.05257v1
[M8]: https://arxiv.org/html/2505.18279v1
[D1]: https://arxiv.org/html/1009.1166v4
[D2]: https://doi.org/10.1145/3453483.3454080
[D3]: https://doi.org/10.1145/3571234
[BT]: https://github.com/lamm-mit/BreakingTheWorld/tree/9a3da118b126329ffe950304465e12dc65d99758
[SC]: https://github.com/lamm-mit/scienceclaw/tree/fd48c2fbe1f245abd1859a208edf6ec97cfb59a4/categoryscienceclaw
[SM]: https://github.com/state-spaces/mamba/tree/e9594ce1c732d97440f0332fdc43170a2294dbfa
[E1]: https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/341#issuecomment-7454630875
