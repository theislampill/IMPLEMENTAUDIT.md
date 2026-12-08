# A2 contributing study: Model-Based Diagnosis

**Received programme:** IMKE Strengthened Programme v2; A2 scientific commission. **Research date:** 6 December 2026. **Role:** bounded A2 author contribution, not independent scientific review. **Scope:** diagnosis as disciplined generation, discrimination and revision of model-relative explanations, with logical diagnosis as the main received lineage and a contemporary residual-based counterpoint. No native programme adoption or implementation is recommended by this study.

## 1. Scientific result

The durable contribution of model-based diagnosis is a separation of operations that ordinary troubleshooting often conflates: represent permitted behavior and possible deviations; establish what observations exclude; enumerate or otherwise characterize the remaining explanations; acquire evidence that changes the relevant alternatives; and choose or assess a corrective action. Its value is greatest when several explanations remain plausible and a mistaken intervention is materially costly. A direct inspection or a small explicit hypothesis table can perform the same useful function in a small case.

The research changes several initially attractive statements. A minimal diagnosis is not necessarily a single fault, the likeliest fault, the actual fault, or a complete description of all possible faults. A consistency-restoring change need not restore intended behavior. A sound logical algorithm can faithfully diagnose a wrong model. A useful query need not maximize information gain, and identifying one diagnosis need not be necessary before choosing an action. These are distinct failures, requiring different corrections rather than one stronger confidence score.

Ten evolved properties are retained. They are conditional research conclusions, not adopted implementation requirements. Full types, evidence ceilings, candidate histories and nontriggers are in `data/registry.json`.

| ID | Evolved property | Principal consumer |
|---|---|---|
| DIA-P01 | Keep the diagnosis relative to an explicit system, fault vocabulary, evidence version and inference contract. | Anyone interpreting a diagnosis as a claim about a system. |
| DIA-P02 | Choose consistency, explanatory entailment and fault-mode semantics to match the knowledge and question. | Model and explanation designer. |
| DIA-P03 | Use conflict duality with its exact minimality and algorithm conditions. | Diagnosis enumerator or verifier. |
| DIA-P04 | Separate subset minimality, cardinality, probability and decision loss. | Ranking and action selection. |
| DIA-P05 | Make observation uncertainty and model inadequacy explicit revisable hypotheses when warranted. | Evidence intake and model revision. |
| DIA-P06 | Define query meanings, leading-set coverage and oracle behavior before claiming discrimination. | Sequential inquiry. |
| DIA-P07 | Pay for inquiry only when its expected decision value justifies its full cost. | Inquiry and stopping policy. |
| DIA-P08 | State resource and completeness guarantees for the actual search representation and retained evidence. | Search/solver selection. |
| DIA-P09 | Distinguish component condition, manifested behavior and observation over time. | Intermittent or dynamic diagnosis. |
| DIA-P10 | Test a proposed repair against intended outcomes, using diagnosis as a generator of alternatives. | Repair design and evaluation. |

## 2. Search trajectory, reception and historical forks

The branch map was written before scholarly searches. Actual query and receiving events are retained in `research-history/diagnosis-actual-search-log.jsonl`, including failed article routes, version corrections and late findings that changed a judgment. Search was not a list of final citations retrospectively described as a process. Foundation searches uncovered a material correction to Reiter’s algorithm; exact-title recovery exposed the difference between a 2017 technical report, a 2023 full article, a 2023 online appendix and a 2024 abstract reprint. Current searches reached primary 2025 evaluation criticism and a September 2026 residual-method study. This establishes bounded current coverage, not an exhaustive census of everything published by the research date.

The first historical fork concerns the knowledge used. Design descriptions and structural/behavioral reasoning offered an alternative to accumulated symptom–fault associations. Genesereth’s 1984 DART work is received only through its primary abstract. Davis’s 1984 article is a bibliographic antecedent with inaccessible full text. Reiter explicitly identifies de Kleer and Genesereth as antecedents; that author statement supports a historical influence edge without pretending that the earlier technical arguments were inspected. [SRC-DIA-01, SRC-DIA-17, SRC-DIA-18]

Reiter’s 1987 formalization and de Kleer–Williams’s 1987 general diagnostic engine address a shared problem but make different contributions. The former supplies logical characterizations and a conflict-based computation; GDE joins multiple-fault reasoning, dependency management, probabilities and measurement selection. The received GDE file is the author’s corrected version dated **25 April 2008**, despite its `gde-2006.pdf` filename. Its explicit distinction between troubleshooting an artifact against a presumed-correct model and revising a theory about an artifact is central to this study’s authority boundary. Its best-first candidate restriction is useful but does not make a leading subset an exhaustively normalized probability space. [SRC-DIA-01, SRC-DIA-02]

The second fork concerns explanation. Poole’s 1989 analysis distinguishes consistency with evidence from deriving it, and examines different meanings of normality. Console, Theseider Dupré and Torasso’s 1989 incomplete-causal-model account addresses unavailable or differently granular knowledge instead of assuming complete fault behavior. Console and Torasso’s 1991 spectrum paper is received through its primary abstract only: it supports the existence and motivation of a spectrum tied to model completeness, not a verified reconstruction of its formal results. [SRC-DIA-05, SRC-DIA-06, SRC-DIA-07]

A third fork concerns representation of the entire solution space. de Kleer, Mackworth and Reiter’s 1992 treatment shows why minimal diagnoses alone do not generally characterize every diagnosis when arbitrary fault behavior or exoneration axioms are allowed. It develops more general characterizations. This is a correction to an overgeneralized representation claim, not a refutation of the minimal-hitting-set theorem. The received scan supports the introduction and core distinction; the complete kernel-diagnosis theory was not reconstructed. [SRC-DIA-04]

The contemporary branches are not a linear succession replacing the originals. Memory-bounded search, richer inquiry, uncertain observations, intermittent faults and learned residuals change different parts of a diagnosis problem. A faster enumerator does not supply missing behavioral knowledge; an uncertain sensor model does not validate a human oracle; a refined prior does not turn compatibility into causation.

## 3. Formal object and authority: DIA-P01–P03

Use a finite component set $C$, system description $SD$, observations $OBS$, and a predicate $AB(c)$. Let the complete assignment associated with a fault set $\Delta\subseteq C$ be

$$
A_Δ=\{AB(c):c\inΔ\}\cup\{\neg AB(c):c\in C\setminusΔ\}.
$$

A consistency diagnosis makes $SD\cup OBS\cup A_\Delta$ satisfiable. Subset minimality additionally excludes every proper-subset assignment. A conflict $K\subseteq C$ makes $SD\cup OBS\cup\{\neg AB(c):c\in K\}$ inconsistent. Reiter’s theorem identifies the subset-minimal diagnoses with the minimal hitting sets of all conflicts; minimal conflicts suffice. It does **not** make first-order satisfiability decidable. [SRC-DIA-01, definitions 2.1–2.4 and theorem 4.4/corollary 4.5]

Here are three separate verification questions, formulated in this study.

1. **Admissibility:** is this assignment compatible with this model and evidence?
2. **Minimality:** does any proper subset also qualify under the chosen criterion?
3. **Coverage:** have all qualifying minimal assignments been found, or only a bounded leading subset?

A proof of the first does not prove the other two. A complete answer to all three remains conditional on the represented components and fault modes, the observation contract and the correctness of reasoning. The model has no variable representing an omitted failure source. No amount of exact enumeration can select that source.

Greiner, Smith and Wilkerson’s 1989 correction identifies a pruning problem when the original search encounters nonminimal conflicts. Closing a duplicate route and later pruning its retained counterpart can lose a genuine minimal diagnosis. Their repaired graph procedure accounts for these alternative routes. This is especially useful negative evidence: a theorem about the mathematical objects does not certify every published implementation of their enumeration. [SRC-DIA-03, §§2–4]

For the published conflict family $\{ab,bc,ac,bd,b\}$, our independent finite enumerator finds exactly $\{a,b\}$ and $\{b,c\}$ as minimal hitting sets. This is an oracle for that finite family, **not** a reproduction of either search implementation or of their complexity.

The cheapest adequate operation can be to inspect one small conflict and try the few relevant alternatives manually. Conflict enumeration becomes worthwhile when explanation alternatives or shared constraints exceed what that inspection can reliably track. An empty conflict is particularly informative: if fixed background already contradicts observations, relaxing component normality cannot repair the theory. “No diagnosis” then calls for inspecting the problem formulation or revisable evidence, not choosing an arbitrary component.

## 4. Explanation and fault language: DIA-P02

The question “could this deviation coexist with the observation?” is different from “does this deviation predict the observation?” To expose the difference without relying on a domain-specific example, let the only rule be

$$
\neg fault(A)\Rightarrow\neg symptom.
$$

The assignment $fault(A)$ is consistent with $symptom$, but it also permits no symptom. It therefore does not entail the observed symptom. Adding $fault(A)\Rightarrow symptom$ makes an explanatory entailment available by **adding behavioral knowledge**. Comparing the resulting output as if a different inference procedure alone caused the improvement would be invalid. Our exhaustive Boolean probe verifies these statements. Poole’s original distinction and the incomplete-causal-model branch motivate treating the required explanation relation as part of the input contract. [SRC-DIA-05, SRC-DIA-06]

Weak fault models commonly leave abnormal behavior unconstrained. Strong models specify particular faulty behaviors. Neither is universally better. A weak model can retain an actual but previously uncharacterized failure at the cost of broad ambiguity. A precise but wrong strong model can exclude it. A stronger model is constructive when additional behavior separates interventions or enables a useful prediction; it is wasted work when the decision does not depend on the distinction.

Our two-gate probe makes a second distinction concrete. Two nominal NOT gates receive input 0. A strong fault turns a gate into a buffer; a weak fault permits either Boolean output.

| Observed output | Weak model: all compatible assignments | Strong buffer-fault model: all compatible assignments |
|---|---|---|
| 0 | $\varnothing,A,B,AB$ | $\varnothing,AB$ |
| 1 | $A,B,AB$ | $A,B$ |

For output 0, the minimal diagnosis is empty in both models. Under the strong model, neither singleton is compatible although the two-fault assignment is. Consequently, **supersets of minimal diagnoses are not generally all diagnoses**. This independently constructed counterexample instantiates the concern examined in the 1992 paper. It also shows that nominal external behavior does not prove that every internal component is normal. [SRC-DIA-04; DIA-CASE-STRONG-0]

The receiver must know whether a “fault set” means a relaxed constraint, an explicitly asserted abnormality, a concrete mode assignment, a persistent component condition, or an occurrence on a particular run. Those are useful different bearers. Silently treating them as the same set type creates false implications in later composition.

## 5. Preference is additional knowledge: DIA-P04

Subset minimality prevents unnecessary inclusion under a stated explanatory criterion. Minimum cardinality selects the smallest number of faulty components. Probability ranks hypotheses under a likelihood and prior model. Decision loss concerns the consequences of an action in possible worlds. None can be substituted for the others by renaming a score “confidence.”

Our ranking probe fixes the entire probability model. Independent faults have probabilities (p(A)=p$C$=0.1) and (p(B)=0.001). The observation occurs exactly when

$$
(fault(A)\lor fault(B))\land(fault(B)\lor fault$C$).
$$

The minimal diagnoses are $\{B\}$ and $\{A,C\}$. The former has smaller cardinality. Complete assignment probabilities give $P(A,C,\neg B)=0.00999$ and $P(B,\neg A,\neg C)=0.00081$. After normalization across **all compatible assignments**, their probabilities are $999/1099$ and $81/1099$. The two-fault explanation is more probable. This conclusion follows from the specified model, not from an empirical claim that pairs are usually likelier than single faults.

Logical compatibility alone supplies no (P(OBS\midΔ)). A multiplicative component formula requires a dependence assumption, and a posterior needs an observation model. Normalizing over the diagnoses currently available to an algorithm is not automatically normalization over the actual hypothesis universe. GDE’s leading-candidate discussion and later sequential-query models make this boundary consequential. [SRC-DIA-02, §5; SRC-DIA-11, §3.1]

A cheap alternative is an unordered hypothesis table with reasons for and against each option. Invented probabilities can be worse than acknowledged uncertainty when a numerical rank is consumed as an authority to intervene. Conversely, elicited rough priors can be useful for reversible query ordering if their sensitivity is checked and their use does not discard alternatives prematurely. That is a narrower, constructive benefit than declaring one diagnosis established.

## 6. Revising evidence without erasing the problem: DIA-P05

An observation is an evidential object with a source, time, acquisition conditions and possible error mechanism. Treating every report as unquestionable can redirect exact reasoning toward the wrong subsystem. In our sensor probe, two healthy NOT gates produce 0, while a faulty reporting sensor (S) reports 1. A model that admits faults only in (A,B) returns the singleton component diagnoses. Admitting (S) adds the singleton sensor diagnosis. It does not establish that (S) is actually faulty from that report alone. The new representation improves coverage of the constructed truth while increasing ambiguity.

Cazes and Kalech model uncertainty as distributions over discrete observations and compare observations-to-diagnoses with diagnoses-to-observations enumeration. Their 2020 experiments reverse the comparative advantage across circuit and software settings. Their real-code case treats initially passed tests as certain, a material restriction. The paper itself notes that adding sensor-like components and then projecting them away need not preserve diagnostic likelihoods. Its later journal extension is recorded as dependent work, not a separate replication. [SRC-DIA-08, §§3–4, 7–9; SRC-DIA-19]

The practical lesson is not “make every fact probabilistic.” First distinguish an unavailable reading, an uncertain value, an erroneous reading, a conflict between sources, a variable outside scope and a valid negative observation. They support different operations. A new measurement may resolve uncertain value; a calibration check may address instrument error; contradictory authoritative sources may require model revision. Assigning one generic unknown marker loses those distinctions.

A contemporary counterpoint prevents a one-sided account of uncertainty handling. Jung and Westny’s 2026 extended abstract studies ensemble NODE residuals grounded in structural equation subsets. It reports lower false-alarm exposure from accounting for out-of-distribution inputs, together with missed detections when a larger fault drives inputs outside familiar conditions and raises thresholds. Its engine benchmark and three residual structures do not warrant universal detection or isolation claims. [SRC-DIA-16, §§2–5]

Our synthesis is that uncertainty accommodation has two effects that must be assessed together: it can prevent a false attribution, and it can weaken exclusion of a real fault. Query costs, intervention consequences and the ability to obtain independent evidence determine whether that trade is worthwhile. When evidence or model error is unidentifiable, the sound result can be an unresolved set of explanations plus a bounded next observation.

## 7. Sequential inquiry and oracle meaning: DIA-P06

For a represented diagnosis set (D), a proposed query can separate diagnoses predicting a positive answer, those incompatible with it, and those that decide neither. This partition is relative to the supplied models and to (D). A fourth issue—hypotheses omitted from (D)—is not repaired merely by adding an “undecided” cell for the listed candidates.

The received 2017 Rodler–Schmid–Schekotihin report formalizes queries as sets of sentences. A positive answer says that all are entailed by the intended reference; a negative answer says that at least one is not entailed. That is neither an assertion that all are false nor an entailment of their negations. The report treats unknown answers as a reason to seek another query; this is not a guarantee against confidently wrong answers. Its optimization is relative to a leading diagnosis set and a declared query measure, with additional cost optimization. [SRC-DIA-11, §3.1]

The 2023 online appendix preserves an exact theoretical limitation. Equality between canonical partitions and all query partitions with empty undecided part remains **Conjecture 1**. Approximately 900,000 examined partitions support the conjecture empirically; they do not prove it. The appendix explicitly says the algorithms do not require the conjecture to function, while perfect completeness across that wider space would depend on it. This distinction is received directly from the appendix although the full main article is inaccessible. [SRC-DIA-12, appendix F]

Queries also change the human task. Rodler’s short expert-behavior study distinguishes giving a verdict on a bundle from classifying individual axioms. It proposes singleton questions and evaluates queries drawn from the ontology under specified expert response policies. The simplification removes ambiguity about which sentence a negative answer concerns. Its algorithmic and reported effort results do not establish that every single statement is easy, answerable or correctly classified by a real expert. [SRC-DIA-13, §§1–2]

A minimal useful record is therefore: the exact question; the interpretation of each allowed response; whose or which system’s behavior the answer represents; the candidate set before it; the exclusions licensed by the answer; and whether evidence was actually obtained. This is a mechanism for preserving meaning, not a requirement to build a large new record system for every troubleshooting conversation.

## 8. Economic inquiry and stopping: DIA-P07

The objective of inquiry must be named before optimizing it. Candidate-count reduction, entropy, expert reading time, experiment time, instrument cost, disruption, and expected cost of a wrong repair measure different things. More discriminating observations can be unjustified when the action is already determined or when they cost more than the loss they can avert.

A decision-oriented criterion can be expressed, for a state of knowledge (E), actions (a\in A), and a possible query (q), as

$$
V(q\mid E)=\min_a \mathbb E[L(a,θ)\mid E]
-\mathbb E_z\!\left[\min_a\mathbb E[L(a,θ)\mid E,z,q]\right]
-Cost(q\mid E).
$$

This is an explicit analytical proposal of this study. It is useful only where a probability/loss model and relevant outcomes are available; otherwise the numerical value is UNKNOWN. The cost term must include acquiring and interpreting the result and any material disruption. A lexicographic policy that first chooses the most informative query and then minimizes its cost is a different optimization problem. Neither policy becomes universally appropriate by being mathematically exact.

Pill and de Kleer’s 2025 evaluation analysis argues that diagnosis tests must distinguish injected faults, observable ambiguity and the consequences of repair. Its repair-oriented discussion makes false positive and false negative decisions relevant alongside search metrics. Our resulting economic property is broader than one benchmark score: evaluate the operation against the decision it changes, and expose incompatible units rather than summing them without a preference model. [SRC-DIA-15, §§2–4]

Three nontriggers matter. First, if every admissible explanation licenses the same safe action, more fault discrimination may add no action value. Second, if a direct reversible check costs less than modeling and querying, perform the check. Third, if observations cannot discriminate alternatives under the current model, repeating the same measurement may not resolve the decision. Different operating conditions, a new interface measurement or a representation change may be needed. These are conclusions of decision analysis, not universal empirical claims about implementation cost.

## 9. Resource-aware computation: DIA-P08

Search representation and logical reasoning are separate cost centers. Keeping a search frontier small can require revisiting nodes; caching conflicts can reduce theorem-prover calls while using memory. Producing every minimal diagnosis can itself require large output. A leading set can be sufficient for the next reversible question without being an exhaustive basis for a final causal statement.

Rodler’s received RBF-HS v2 theorem states a linear-space result under a **fixed requested output count and an O(1) number of minimal conflicts**. Appendix B.2 explains retained diagnoses, cached conflicts and recursive search. These premises prevent treating the headline as an unconditional bound on full search, all outputs and arbitrary reasoner workspace. The ontology evaluation uses requested counts 2, 6, 10 and 20 and model-generated oracle answers; its comparator is chosen to share required guarantees, not to establish superiority over all diagnosis methods. [SRC-DIA-09, theorem 1, appendix B.2, §§6.1–6.3]

The constructive design choice is to ask what guarantee the consumer requires. If the immediate consumer needs one consistency-restoring candidate, a proof of complete probability-ordered enumeration may be unnecessary. If a proposed intervention assumes that no conflicting diagnosis remains, incomplete enumeration is insufficient even when its first result arrived quickly. The output type should distinguish complete, leading (k), bounded cardinality, timed out, and unknown coverage. A time limit creates a partial result; it does not refute the unvisited alternatives.

Cheap baselines include exhaustive enumeration for a genuinely small finite model and a direct consistency check for a single proposed correction. Our probes use the former, so their completeness is inspectable and they make no scalability claim. Special-purpose propositional solvers, general black-box reasoners and heuristic fault-localization methods answer different capability/cost questions. Selecting among them requires a declared problem, not a field-wide winner.

## 10. Time, intermittent behavior and hidden faults: DIA-P09

An abnormal component need not produce an abnormal measured value on every use. Two faults can mask one another; an input may not activate a fault; the measured interface may hide the internal distinction. A static hypothesis indexed only by component can therefore conflate a lasting condition with a particular manifestation.

de Kleer’s 2009 intermittent-fault treatment separates degradation probability from the probability that a fault manifests on an event. The received account explicitly assumes, among other restrictions, known inputs, no storage components, no measurement error, independent faults, noninvasive measurements and a stationary process. It distinguishes apparent intermittency caused by abstraction from intrinsic stochastic behavior. Those premises make the model useful in its declared setting and limit transfer to history-dependent systems. [SRC-DIA-14, §§1–2]

The type consequence is straightforward: a fault claim needs a component or event bearer and an interval or run scope. “Normal at this observed output” cannot be used as “always healthy.” Accumulating repeated readings is constructive only if the dependence and manifestation model licenses combining them. Under an unmodeled shared cause, many similar readings can supply much less new evidence than an independence assumption suggests.

This branch is materially bounded. It does not reconstruct the entire theory of partially observable dynamic systems, continuous control diagnosis, temporal abstraction or maintenance scheduling. The current residual study confirms that learned and hybrid models remain active, and exposes a transferable detection/isolation tradeoff. A complete comparison between logical hitting sets and those continuous methods would require a shared task and original studies with comparable observations, outputs and costs. No such comparison is claimed here.

## 11. Constructive repair and representation invention: DIA-P10

Diagnosis can improve design rather than merely identify a broken part. Conflicts expose combinations of commitments that cannot jointly survive evidence. Alternative diagnoses reveal where different repairs would preserve different requirements. Query partitions identify the observation that would make a proposed revision better informed. A new intermediate variable or sensor can make two previously indistinguishable mechanisms separable.

The two-NOT-gate case illustrates the opportunity. Observing only the final 0 cannot distinguish two normal gates from two buffer faults. Observing the intermediate wire under the stated strong model separates them. That result does not prove an instrument should be installed: acquisition cost and the intended action determine whether the distinction is valuable. It does show how a representation change can create a useful diagnostic question that did not exist at the coarser interface.

A proposed repair should name its affected assumptions or components, intended postconditions and possible adverse outcomes. Removing enough axioms can restore formal consistency while destroying wanted entailments. Replacing a healthy component can waste cost while leaving the actual fault. These are different outcomes. A repair evaluation must therefore connect its output back to the model and to independently relevant observations, not treat a smaller conflict count as success by definition. The ontology query account supplies the corresponding distinction between any requirement-compliant repair and the intended semantics. [SRC-DIA-13]

For small problems, a hypothesis–observation–action table is the sufficient mechanism. Its rows need only state alternatives, discriminating evidence and effects of available actions. Formal search becomes useful when the relationships are too numerous or subtle for that table, when proof obligations matter, or when repeated cases amortize the model cost. The benefit claim is retained at that conditional level; actual setup cost, expert reliability and avoided repair loss require local evidence.

## 12. Internal synthesis and receiving interfaces

The properties do not form a mandatory pipeline. Three configurations are useful.

**Small discriminating table.** P01 and P02 fix the hypothesis meanings; P06 identifies one direct observation; P07 decides whether it is worth obtaining; P10 checks the correction. P03’s enumeration machinery and P08’s bounded search need not be instantiated.

**Large constrained diagnosis.** P03 generates minimal candidates; P08 maintains a stated leading-set contract; P04 supplies optional ranking; P06 selects a question. On receipt of evidence, P05 can revise the candidate space and invalidate earlier ranking and conflict caches. P07 can stop the process before unique identification if all remaining options support the same acceptable action.

**Model-inadequacy loop.** An empty conflict, inconsistent independent observations or repeated repair failure triggers P05. P01/P02 then revise fault vocabulary or behavior; P09 may introduce event scope; the earlier diagnoses are recomputed against the new version. Enlarging the explanation language is not itself evidence for any newly admitted explanation.

| Directed dependency | Receiving operation | Guard and failure boundary |
|---|---|---|
| P01/P02 → P03 | Interpret component sets and normality constraints as a diagnosis problem. | Same identities, evidence version and intended satisfaction relation. |
| P03/P08 → P06 | Supply candidates and coverage to partition computation. | A leading set cannot silently become the complete universe. |
| P04 → P06 | Use weights in query prediction. | Explicit normalization, likelihood and undecided-case policy. |
| P06 → P05/P04 | Incorporate an answer and recompute admissibility/rank. | Preserve nonentailment versus negation; invalidate changed evidence. |
| P09 → P02 | Refine static abnormality into mode and event assignments. | Time and dependence assumptions received, not inferred from counts. |
| P06 → P07 | Compare discriminating observations by their consequences. | Candidate separation must affect an available action or justified epistemic goal. |
| P07 → P10 | Choose a correction or defer it. | A common action requires outcome support across the relevant uncertainty. |
| P10 → P01/P05 | Use repair results as new evidence. | Intervention effects and new fault possibilities can change the model. |

For the parent’s cross-discipline synthesis, the exported object is a **typed, versioned hypothesis/constraint/observation structure with a stated satisfaction relation**, not a generic graph called a diagnosis. The imports needed from abstractions, ontologies or transformations are explicit identity and behavioral correspondences. Preserving an abstract state or logical entailment does not automatically preserve fault distinctions, query partitions, rankings or repair effects. The root author is receiving the specialized diagnosis-preserving abstraction literature; this contribution does not preempt its conclusions.

## 13. Executed cases and evidence ceilings

`experiments/diagnosis/probes.py` runs with the Python standard library and writes `experiments/diagnosis/probe-results.json`. It exhaustively checks finite assignments; no performance comparison, field experiment or industrial validation is implied. Six assertions passed across nine case records on Python 3.12.16.

| Case | Adverse discrimination established | What remains unestablished |
|---|---|---|
| Weak/strong two-gate cases | Strong fault assignments need not be upward closed from minimal diagnoses. | Frequencies or prevalence of fault masking. |
| Published conflict-family oracle | The exact minimal hitting sets include both $ab$ and $bc$. | Correctness/runtime of original or corrected HS search code. |
| Probability ranking | Cardinality and posterior ordering disagree in the fixed probability model. | Empirical accuracy of those priors in any domain. |
| Faulty observation | Omission of sensor faults excludes the constructed actual explanation. | Identification of the real sensor fault from one report. |
| Consistency/abduction | Compatibility need not provide explanatory entailment. | Superiority of one criterion for every incomplete domain. |
| Empty conflict | Fixed background inconsistency admits no component-relaxation diagnosis. | Which background statement or observation is wrong. |

The strongest conclusions are formal or finite-model distinctions, conditional on explicit semantics. Empirical claims remain source-reported and population-bound. The contemporary papers are primary studies, not independent replications conducted in this work. The original GDE, corrected GDE file and later papers by overlapping authors are not independent evidence simply because they have different dates.

## 14. Remaining questions and proportionate stopping

The received evidence is sufficient to reject the major conflations, construct the ten conditional properties and specify their interfaces. Further work is justified where it would change a consumer’s operation:

- Obtain the complete 1991 spectrum text before reconstructing its detailed comparison theorem; primary 1989 alternatives already support the narrower criterion distinction used here.
- Obtain the full 2023 sequential article before relying on its complete empirical comparison or exact main-article theorem formulation. The accessed appendix establishes the remaining canonical-partition conjecture directly.
- Calibrate observation reliability, fault dependence, query effort and intervention loss for any proposed application. Existing source benchmarks do not supply those local values.
- Compare temporal/logical and continuous/learned models on a common diagnostic task if transfer across those representations is proposed.
- Verify cache invalidation, leading-set mass and theorem-prover behavior in any actual implementation. The executed finite probes do not validate production search software.

No property is classified as universally mandatory. No source count is used as a closure criterion. Abstract-only frontier leads are retained as open leads or scoped exclusions, not promoted into formal evidence. The work stops at a research-receiving boundary: enough substance to support and challenge a proposed composition, with the material access and applicability gaps visible.

## Source locators

Exact received sections, access states, versions, dependence groups and associated properties are in `data/registry.json`. The following are durable primary locators.

- **SRC-DIA-01** Reiter (1987), *A Theory of Diagnosis from First Principles*. [University-hosted article](https://www.cs.ru.nl/~peterl/teaching/KeR/reiter.pdf). DOI 10.1016/0004-3702(87)90062-2.
- **SRC-DIA-02** de Kleer and Williams (1987; received author correction dated 25 April 2008), *Diagnosing Multiple Faults*. [Author file](https://www.dekleer.org/Publications/gde-2006.pdf). DOI 10.1016/0004-3702(87)90063-4.
- **SRC-DIA-03** Greiner, Smith and Wilkerson (1989), *A Correction to the Algorithm in Reiter’s Theory of Diagnosis*. [University-hosted article](https://www.cs.ru.nl/~peterl/teaching/KeR/Theorist/greibers-correctiontoreiter.pdf). DOI 10.1016/0004-3702(89)90079-9.
- **SRC-DIA-04** de Kleer, Mackworth and Reiter (1992), *Characterizing Diagnoses and Systems*. [Author publication record](https://www.cs.ubc.ca/~mack/Publications/b2hd-AI92-KM.html). DOI 10.1016/0004-3702(92)90027-U.
- **SRC-DIA-05** Poole (1989), *Normality and Faults in Logic-Based Diagnosis*. [IJCAI article](https://ijcai.org/proceedings/1989/0209.pdf).
- **SRC-DIA-06** Console, Theseider Dupré and Torasso (1989), *A Theory of Diagnosis for Incomplete Causal Models*. [IJCAI article](https://ijcai.org/proceedings/1989/0210.pdf).
- **SRC-DIA-07** Console and Torasso (1991), *A Spectrum of Logical Definitions of Model-Based Diagnosis*. [Institutional abstract](https://iris.unito.it/handle/2318/10449). DOI 10.1111/j.1467-8640.1991.tb00388.x.
- **SRC-DIA-08** Cazes and Kalech (2020), *Model-Based Diagnosis with Uncertain Observations*. [AAAI article](https://cdn.aaai.org/ojs/5664/5664-13-8889-1-10-20200513.pdf).
- **SRC-DIA-09** Rodler (2022 version), *RBF-HS: Recursive Best-First Hitting Set Search*. [arXiv 2010.04282v2](https://arxiv.org/abs/2010.04282). Corresponding journal article DOI 10.1016/j.artint.2022.103681.
- **SRC-DIA-11** Rodler, Schmid and Schekotihin (2017), *A Generally Applicable, Highly Scalable Measurement Computation and Optimization Approach to Sequential Model-Based Diagnosis*. [arXiv 1711.05508v1](https://arxiv.org/abs/1711.05508).
- **SRC-DIA-12** Rodler (2023), *Sequential Model-Based Diagnosis by Systematic Search*, online appendix. [Author appendix](https://isbi.aau.at/ontodebug/seq_diag_by_syst_search___online_appendix.pdf). Main article DOI 10.1016/j.artint.2023.103988.
- **SRC-DIA-13** Rodler (2022 version), *On Expert Behaviors and Question Types for Efficient Query-Based Ontology Fault Localization*. [arXiv 2001.05952v2](https://arxiv.org/abs/2001.05952).
- **SRC-DIA-14** de Kleer (2009), *Diagnosing Multiple Persistent and Intermittent Faults*. [IJCAI article](https://ijcai.org/proceedings/2009/0127.pdf).
- **SRC-DIA-15** Pill and de Kleer (2025), *Assessing Diagnosis Algorithms: Of Sampling, Baselines, Metrics and Oracles*. [Author article](https://www.dekleer.org/Publications/Pill2025a.pdf). DOI 10.4230/OASIcs.DX.2025.5.
- **SRC-DIA-16** Jung and Westny (2026), *Uncertainty-Aware Fault Diagnosis of Unknown Faults Using Ensemble-Based NODE Residuals (Extended Abstract)*. [Proceedings article](https://drops.dagstuhl.de/entities/document/10.4230/OASIcs.DX.2026.19). DOI 10.4230/OASIcs.DX.2026.19.
- **SRC-DIA-17** Genesereth (1984), *The Use of Design Descriptions in Automated Diagnosis*. DOI [10.1016/0004-3702(84)90043-2](https://doi.org/10.1016/0004-3702(84)90043-2), abstract only received.
- **SRC-DIA-18** Davis (1984), *Diagnostic Reasoning Based on Structure and Behavior*. DOI [10.1016/0004-3702(84)90042-0](https://doi.org/10.1016/0004-3702(84)90042-0), metadata only received.
- **SRC-DIA-19** Cazes and Kalech (2021), *Model-Based Diagnosis with Uncertain Observations*, journal extension. [Institutional record](https://www.bgu.ac.il/en/researcher/meir-kalech/publications/325870106/). DOI 10.1002/int.22416, abstract only received.
