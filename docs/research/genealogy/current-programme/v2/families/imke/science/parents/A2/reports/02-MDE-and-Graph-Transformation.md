# A2 contributing research: Model-Driven Engineering and Graph Transformation Systems

**Author status:** scoped A2 research contribution, 6 December 2026. This is neither an independent scientific review nor a native-system recommendation. The attached commission, scientific qualification contract, and private A2 coordination contract govern this work. The machine-readable companion is `data/registry.json`; actual search activity is preserved in `research-history/models_graphs-search-log.json`; executable constructed cases and their results are in `experiments/models_graphs/`. Source IDs below resolve to exact primary URLs and inspected passages in the source register. No paper is represented as fully read when only selected passages were inspected.

## 1. Research conclusion and limits

These disciplines offer several different kinds of scientific resource. MDE provides purpose-specific representations, contracts between languages and realizations, update disciplines, and ways to generate and compare alternatives. Graph transformation provides explicit change semantics, analyses of interference, constrained construction, and conditional guarantees about reduction. Neither discipline by itself settles the appropriateness of a representation, the truth of its external interpretation, the acceptability of an update policy, or the economics of maintaining the machinery.

The resulting property population therefore separates **model conformance, semantic correspondence, synchronization behavior, change validity, convergence, and useful outcomes**. They have different bearers and different evidence. A syntactically conforming model can describe the wrong thing; a lawful synchronization can implement an unwanted policy; a confluent reduction can converge to a poor result; a constraint-preserving rule set can permit no progress. These are discriminating boundaries, not reasons to discard the disciplines.

The most constructive result is a family of configurations rather than one universal pipeline. An analytical model may expose additional feasible designs without generating code. A migration may preserve most artifacts while revising only a justified dependency closure. A graph repair can rank alternative moves, including temporary soft-constraint deterioration, while preserving hard requirements. A single table or direct edit remains an adequate mechanism where it carries the same information and achieves the same result at lower total cost. These are conditional conclusions developed here, not industrial effect estimates.

## 2. Historical structure and rival accounts

### 2.1 MDE is a family of modeling commitments

Schmidt's 2006 exposition locates modern MDE against experience with CASE and describes domain-specific languages and transformations as ways to express problems above platform detail. His account also identifies domain mismatch, integration, and representation drift as obstacles. It is a historically useful participant account, not a controlled demonstration that abstraction raises productivity in every setting. [SRC-MDE-01]

The metamodeling debate matters because different relationships are easily collapsed into the word *model*. Kühne distinguishes modeling roles and representation, instantiation, and generalization; Hesse contests parts of that account and emphasizes descriptive and prescriptive modeling. These are substantive rival conceptual accounts. The current research does not declare one definition universally correct. It instead types the particular model relationship before evaluating an inference or transformation. [SRC-MDE-06; SRC-MDE-07]

MOF supplies language-definition machinery. The inspected MOF 2.5.1 artifact presents a flexible metalevel structure, UML/OCL-based formalization, and reflection. A metamodel conformance relationship should therefore be recorded separately from an intended relationship to a domain. The retrieved PDF cover is October 2019, `formal/2019-10-01`; the OMG catalogue associates version 2.5.1 with October 2016. Both facts are preserved, rather than silently selecting a date. [SRC-MDE-05]

Bidirectional transformations are a further branch, not merely ordinary transformations run backwards. Foster and colleagues develop asymmetric lenses for the view-update problem, where hidden source information must be retained. Stevens develops a relation-based MDE account that distinguishes bidirectionality from bijectivity and separates consistency restoration from leaving an already consistent pair alone. The traditions are related but their domains and laws differ. A TGG provides a third, graph-based route with explicit correspondence structures. [SRC-MDE-02; SRC-MDE-03; SRC-GTS-10]

QVT 1.3 gives a normative technological reference point: Relations and Core support several checking and enforcement scenarios, while Operational Mappings and black-box transformations do not automatically have inverses. Its check-only execution mode changes no model. The standard specifies a transformation language and execution expectations; it does not certify the adequacy of any particular transformation. [SRC-MDE-04]

Coupled evolution addresses a distinct temporal problem. COPE makes metamodel edits and model migrations part of one change operation, with reusable and custom transformations. Its evaluation reconstructs two metamodel histories; the reported reconstruction effort and limitations do not establish a universal maintenance saving. This branch supports selective migration as a mechanism whose cost and semantic adequacy remain workload-dependent. [SRC-MDE-08]

### 2.2 Graph transformation has materially different semantic families

The 1973 Ehrig–Pfender–Schneider paper is an early primary algebraic graph-grammar reference. Its inspected institutional abstract identifies directed graphs, morphisms, and pushouts; no claim here depends on having read its entire proof development. The 2001 DPO reconsideration explicitly distinguishes variants with different matching and rule-morphism restrictions. This prevents treating the label “DPO” as a complete theorem profile. [SRC-GTS-01; SRC-GTS-02]

Löwe's SPO work offers a partial-morphism formulation. A later primary treatment of partial algebras shows why changing the structure/data category can reintroduce application restrictions. Consequently, “SPO always permits every edit” is not retained as a general property. The applicable category, matching, data, and deletion semantics must be named. This research does not reconstruct every SPO theorem from the inaccessible 1993 full text. [SRC-GTS-06; SRC-GTS-07]

Negative application conditions change the conflict problem. Lambers, Ehrig, and Orejas analyze deletion/use and production/forbidden-pattern interference in their precise setting. Their work cannot be replaced by checking only whether the left-hand sides of two rules overlap. Habel and Pennemann's nested conditions then give another constructive route: conditions can be transformed so rules guarantee or preserve specified constraints. This is a logical mechanism for restricting transitions, with progress a separate question. [SRC-GTS-04; SRC-GTS-05]

Schürr's 1994 technical report and subsequent proceedings paper connect graph translation with source, correspondence, and target structures. The later Hermann et al. framework derives synchronization operations and studies their laws. This is established prior composition of modeling and graph transformation. An A2 composite must identify a new contribution beyond saying that these two fields can be connected. [SRC-GTS-09; SRC-GTS-10]

## 3. Canonical MDE mechanisms

### MDE-01 — Purpose-indexed abstraction and conformance

The bearer is a model together with a purpose, domain interpretation, and language version. A useful abstraction removes detail while retaining distinctions required by an explicitly named class of questions. For a formal domain $D$, representation $\alpha$, and query $q$, an appropriate preservation obligation can be written as $q_D(d)=q_M(\alpha(d))$, over a specified population. For empirical domains, the left side requires observation and interpretation; the equation is an assessment target, not an automatic executable oracle.

The canonical attribute records which distinctions are preserved, intentionally collapsed, or unknown. A model with an integer field called `duration` conforms equally well whether that field is intended to hold seconds or milliseconds. Conformance alone cannot choose the interpretation. Conversely, a diagram can answer a useful dependency question without being executable or conforming to a universal metamodel. The trigger is repeated reasoning whose required distinctions can be stated; the nontrigger is representation for its own sake. A small table with the same query behavior is a live rival. [SRC-MDE-05; SRC-MDE-06; SRC-MDE-07]

### MDE-02 — Transformation and realization contracts

The bearer is a versioned transformation, its input/output languages, and the observational relationship promised between their meanings. “Preserves semantics” must be specialized. For a refinement, the intended relation may be inclusion of implementation behaviors in permitted source behaviors. For a translation used in verification, the relevant condition may preserve a property in one direction. Equality is stronger and sometimes inappropriate. A transformation that changes the design intentionally needs a change specification, not an invariant saying every meaning remains identical.

The consumer receives a result and the exact property it is entitled to infer. Tool success, parsability, and conformance are insufficient substitutes. In a generated-code workflow, a handwritten patch may require regeneration or a revised mapping; in an analytical workflow, no code generation is necessary. The cheap alternative is a direct implementation plus the same relevant acceptance observations. The machinery becomes useful when transformations are repeated, reused, or compose several representations. [SRC-MDE-01; SRC-MDE-04]

### MDE-03 — Lawful synchronization with explicit information and update policy

For a total asymmetric lens with source $C$ and view $A$, this contribution tests `get:C→A` and `put:A×C→C` using GetPut and PutGet, with PutPut an explicitly additional law. Partiality and totality cannot be hidden: laws that hold only where operations are defined can be vacuous when no useful operation succeeds. The formal profile and admissible inputs therefore travel with the laws. [SRC-MDE-02]

The executed projection case uses `get(x,y)=x` and `put(a,(x,y))=(a,y)`. It preserves the complementary information and passes all three selected finite-domain laws. A putback that resets the second field fails GetPut. Yet changing the external label from meters to seconds leaves all equations unchanged. Thus the equations govern update behavior; they do not supply the external interpretation.

A general consistency relation may admit multiple repairs. Correctness and stability do not determine which salary component, identity match, or unobserved field ought to change. Those choices belong in the update policy. Some tasks need a deterministic choice; others benefit from presenting alternatives. Retaining alternatives can be more informative than forcing an apparently canonical answer. A one-direction export is cheaper when the receiver never sends updates. [SRC-MDE-03]

### MDE-04 — Coupled evolution and selective repair

The bearer is a change transaction over a metamodel, instances, transformations, and consumers. A schema edit can invalidate conformance, behavior, or both. The property is not “every change requires a complete rebuild.” It is that the dependency and meaning consequences of the change should be explicit enough to identify which obligations remain valid and which require repair.

The executed rename case preserves IDs and field values, changes `name` to `display_name`, and exposes a stale renderer. A corrected renderer recovers the previous observable output. The declared dependency graph excludes an unrelated billing component. This is a positive case for selective revision, conditional on the dependency map being complete for the claimed effect. Missing an implicit dependency invalidates the exclusion. A one-off migration script is sufficient in this small example; a reusable co-evolution language has a larger initial cost that needs repeated use to justify. [SRC-MDE-08]

Lossy change is a separate profile. Removing a distinction cannot generally be undone without a complement, history, or new decision. A migration can be valid and useful while being irreversible. Requiring invertibility for every evolution would reject legitimate simplifications; requiring no accounting for information loss would overstate what later consumers can recover.

### MDE-05 — Constructive option generation and graded proposal admission

A model can define a space of admissible alternatives even when the starting artifact is not defective. The executed task-allocation case enumerates assignments of three tasks to two processors, imposes a colocation constraint, and compares communication and peak-load objectives. Four assignments are feasible; they express two incomparable objective vectors. This establishes the claimed finite result, not an optimal architecture for any external system. A plain relation with identical information yields the same set. The improvement is new explicit options and a visible tradeoff; superiority of a modeling framework is not demonstrated.

Learned completions fit here as proposals with separate serialization, typing, identity, meaning, and usefulness checks. Tinnes et al. evaluate model-change completion on simulated, public, and industrial datasets; their threat analysis and comparison design limit claims about practice or universal method superiority. Their findings do not equate a well-formed suggested edge with the intended change. [SRC-MDE-10]

The 2026 grammar-adaptation preprint supplies a useful adverse case: textual agreement with a target can remain high even when that target is flawed, and much of the study is grammar adaptation without a metamodel change. Its larger example also exposes omissions. A hybrid in which a learned proposal selects an edit and deterministic machinery applies repeated instances is a plausible research configuration, not an established optimal method. [SRC-MDE-11]

### MDE-06 — Contextual efficacy and total lifecycle cost

The bearer is a practice in a workload and organization, not a language in isolation. The industrial study by Hutchinson, Whittle, and Rouncefield uses experienced practitioners and cases, acknowledges selection effects, and emphasizes domain, organizational, and tool factors. It supports mechanisms and contextual hypotheses; it does not supply an unbiased adoption success rate or causal average productivity multiplier. [SRC-MDE-09]

An efficacy profile should expose modeling, language/tool construction, training, integration, transformation maintenance, validation, correction, and retirement costs alongside the useful outcomes. These quantities are not fabricated here. They are observation targets. A useful comparison holds information, task, and decision standard fixed, then asks whether a simpler representation yields the same outcome. A qualitative reduction in ambiguity can be real even when elapsed-time savings are unmeasured; those outcomes should remain separate. A failed cost estimate is an unknown, not permission to assume the technique is free.

### MDE-07 — Independent transformation validation and its evidence ceiling

A transformation theorem and an implementation test answer different questions. End-to-end traces can expose a wrong translation even where the downstream model checker is functioning correctly. Ádám and Micskei's 2026 work develops state-space-based validation; its inspected evaluation uses a bounded statechart suite with excluded features and semantics informed by specifications and developer interviews. These are useful observations with an explicit oracle and coverage limit. [SRC-MDE-12]

For an actual use, the predicate records which constructs, paths, data values, concurrency modes, and observations were covered. A passing bounded suite does not prove all translations correct. A discovered counterexample is much more decisive for the rejected universal. Changing the metamodel, translator, operational semantics, or expected-output oracle can invalidate earlier results. This property complements a formal contract by checking an implementation or semantic bridge; it does not replace that contract with the word “tested.”

## 4. Canonical graph-transformation mechanisms

### GTS-01 — A rule application is relative to a graph and matching profile

The concrete DPO profile used here has finite directed labeled multigraphs, a finite label signature, rules $L\leftarrow K\rightarrow R$ with inclusion legs, and injective matches. In that profile, deletion must not leave an unmatched incident edge attached to a removed node. The constructed `a→b` case rejects deleting `a` alone and admits deleting the explicit incident edge as well. This checks the stipulated finite dangling condition; it is not a general graph engine. [SRC-GTS-03, §2.3]

Typing can exclude nonsensical structural matches; attributes and application conditions can express further restrictions. They also change the applicability proof. It is unsafe to import the same lemma into a different attribute algebra, noninjective matching convention, or SPO category without checking its hypotheses. The cheap control in a tiny data structure is an explicit referential-integrity check. The property becomes more valuable with recurring transformations whose context behavior needs to compose. [SRC-GTS-02; SRC-GTS-07]

### GTS-02 — Independence includes data and forbidden contexts

Parallel independence concerns whether one allowed step obstructs the other and whether residual steps can reach a common result under the selected semantics. Plain structural overlap is only one source of interference. Shared attributes can make two updates order-sensitive. A negative condition can make two initially enabled rules conflict even when their ordinary matched structures do not overlap. [SRC-GTS-04]

The finite discriminator makes this separation visible. Writes to separate coordinates commute. Incrementing and doubling the same value do not. Two separate occupancy updates, each guarded by “no slot is occupied,” are initially enabled but either first update disables the other. This is a finite analogue of production/forbidden-pattern interference. It does not claim a NAC critical-pair implementation. A read/write/guard analysis is an adequate inexpensive control for these examples.

The constructive consumer can use an independence result to parallelize or reorder steps, or use a conflict witness to revise a rule, add a precondition, serialize operations, or generate alternative resolutions. A conflict itself does not decide which resolution is desirable.

### GTS-03 — Critical-pair evidence must retain its exact strength

In the inspected DPO profile, ordinary joinability of all critical pairs is insufficient for local confluence. Strong joinability additionally retains persistent nodes and makes their identities agree after joining. The final published critical-pair lemma is **Theorem 2.5**; the arXiv manuscript numbers it differently and contains a wording defect in the critical-pair definition that the published version corrects. The final source is authoritative for this contribution. [SRC-GTS-03, §§2.5,4]

The canonical property is a conditional certificate method, not “passing a critical-pair tool proves every rewriting system confluent.” A failed sufficient check can mean unknown rather than nonconfluent; an actual divergent, nonjoinable reachable fork is stronger adverse evidence. Attributes, NACs, graph categories, and general matches require their own account. This profile separates logical sufficiency from completeness of an algorithm and from the scope of an implementation.

### GTS-04 — Domain closure, termination, and convergence

Let $D$ be the declared input language. The final Campbell–Plump Corollary 4.9 requires closure of $D$ under rewriting, termination from $D$, and strong joinability of relevant critical pairs. Relevance uses the **subgraph closure** of $D$, because a minimal conflict may occur inside an admissible larger graph. Excluding only critical-pair sources that are not themselves in $D$ can miss such conflicts. [SRC-GTS-03, §4.1–4.2]

The executed abstract relation `s→t`, `t→a`, `t→b`, with $D=\{s\}$, is locally unbranched on the declared domain and terminating. It nevertheless reaches two distinct normal forms, because the first step leaves the domain. This directly demonstrates why dropping closure is unsound; it does not refute the theorem with closure. A separate finite diamond supplies a positive convergence example.

Termination does not say that a normal form is desirable. Confluence without termination says at most one irreducible result can be reached, not that one will be reached. A strategy may select a useful result from a nonconfluent system without making the whole rule set confluent. Design exploration can intentionally retain branching. A requirement for a unique normal form belongs to a particular consumer such as canonicalization, not every graph-generating task.

### GTS-05 — Constraint-preserving and constraint-guaranteeing construction

Habel and Pennemann distinguish a rule that guarantees a postconstraint from one that preserves it when it already holds. Their constructions operate in named weak adhesive HLR settings with additional conditions for particular results. The exact Corollary 5 and Theorem 9 hypotheses are in the profile register. In particular, their weakest-precondition notion includes applicability, whereas the liberal form does not. This distinction prevents vacuous success from being called progress. [SRC-GTS-05, §7]

For a finite, explicitly modeled case one can check candidate successors and retain those satisfying the requirement. More general symbolic conditions can avoid materializing all successors. Both are constructive routes, with different costs. However, pruning all outgoing transitions can preserve every invariant while leaving the task unsolved. The repair discriminator shows that requiring immediate full satisfaction can eliminate a route whose intermediate state violates only an explicitly soft preference. Hard constraints must remain separate from that preference.

### GTS-06 — Exact local repair gain, deliberate detours and global comparison

Fritsche et al.'s final 2026 account separates exact local violation deltas from the search strategy. Its stronger extended evaluation allows initial worsening and repeated runs, and compares against GIPS, which uses graph-rule matches and global ILP assignment constraints. The evaluator is a custom violation sum rather than the normalized CRA index. Handwritten conditions and incremental matching support the implementation. Best AC outcomes over 200 runs match GIPS minima for the three solved small cases; ten GIPS runs and 200 AC runs are unequal budgets. The reported 256 GB failure on larger GIPS cases leaves their optima unknown. These source-reported results are received, not reproduced. [SRC-GTS-08, §§6.2.1–6.2.4]

The original CASE-GTS-04 remains a valid abstract four-state local-trap counterexample. The new CASE-GTS-V2-01 adds an actual typed graph: classes X,Y, methods a,b,c, four immutable directed dependencies and fixedHost(c,Y). A legal host-edge replacement preserves unique hosting and the anchor. Ordered nondependency occurrences within a class and crossing directed dependencies define the soft score. Assignments XX,XY,YX,YY score 2,3,3,0. Strict descent stops at 2; the specified bounded initial-worsening policy and cheap exhaustive four-endpoint control both construct XX→YX→YY and reach 0 using the same allowed moves. Only exhaustive coverage supplies the finite optimum certificate.

Removing dependency a→c changes the scores to 1,2,5,2, making the original XX optimal; removing the fixed host instead permits a greedy move of c to X and score zero. All sixteen states and forty allowed one-step deltas across the three variants are checked, with zero local/whole-evaluation discrepancies. Typed operation counts expose the added branch work; they are not measured runtime or field quality. A complete small table already suffices. The normalized-score representability discussion is bounded to the published formulation: arbitrary finite rational scores can be encoded by endpoint selectors, possibly at exponential cost. Full definitions, constructive proof, source limits and reproducible evidence appear in `reports/11-Graph-Repair-Continuation.md`.

### GTS-07 — TGG correspondence and synchronization

The bearer is an integrated source–correspondence–target structure with typed updates and a chosen operationalization. In Hermann et al., deterministic generated operational rules yield the framework's correctness and completeness. Weak invertibility adds purity and at most one conservative policy; full invertibility adds tightness and no policy. Selected definitions and theorem statements were inspected; the conference paper delegates full proofs to an extended report that remained inaccessible. [SRC-GTS-10, §§3,6]

This property permits alternatives to asymmetric views: each domain can retain exclusive information, while a correspondence structure identifies the shared parts. Its important cost is maintaining that identity and the operational rules. Matching by an unstable name can incorrectly reuse another object's retained information. A new object with the same label is not necessarily the old object. A direct one-way mapping is sufficient when no return updates or persistent identities matter.

TGG's existence as an MDE–graph bridge reduces novelty claims for any proposed composite. A contribution might instead lie in a new admissible domain, a provably preserved distinction, a better policy, a lower revision burden, or an independently demonstrated effect. Merely placing boxes from both fields in a diagram is not that contribution.

## 5. Constructive configurations and internal interactions

The properties form several configurations with different triggers. In an **analytical design configuration**, MDE-01 determines the question class, MDE-05 generates alternatives, and MDE-06 evaluates usefulness and cost. MDE-02 becomes necessary only when a transformation or realization claim is made. An executable generator and a bidirectional update mechanism are optional. The table control shows a case where the least elaborate configuration is sufficient.

In a **synchronized-model configuration**, MDE-03 records the applicable laws and information policy; MDE-04 responds to language change; GTS-07 can realize the correspondence mechanism. MDE-07 checks an actual implementation against its promised behavior. This is a cycle: a counterexample may require changing the mapping, the source model, the relation defining consistency, or the observation used to judge it. It is not a pipeline in which an early unexamined definition becomes permanent truth.

In a **constrained graph-improvement configuration**, GTS-01 gives valid applications, GTS-05 handles hard requirements, and GTS-06 ranks moves under soft preferences. GTS-02 exposes interference among proposed edits. GTS-03 and GTS-04 are applicable if the consumer needs order-insensitive canonical results. If the consumer instead wants several feasible designs, forcing confluence can erase the very alternatives that matter. The chosen objective and consumer determine the configuration.

MDE-04 and GTS-02 also support partial revision: retain observations and artifacts whose dependencies are demonstrably untouched. That conclusion depends on the dependency account, including attributes, constraints, and external consumers. It is not justified by physical file separation alone. Conversely, a semantically global policy change can invalidate many local-looking results.

## 6. Actual constructed evidence

`experiments/models_graphs/discriminators.py` was executed successfully with standard Python. It produces `experiments/models_graphs/discriminator-results.json`. The cases are deliberately small because their role is to discriminate claims, not to estimate field performance.

| Case | Positive observation | Adverse or cheaper comparison | Evidence ceiling |
|---|---|---|---|
| CASE-MDE-01 | Projection lens preserves hidden coordinate and selected laws | Resetting complement fails; direct assignment yields same result | Exhaustive checks on the stated finite sets |
| CASE-MDE-02 | Generates a feasible alternative set and an objective tradeoff | A table/relation produces the same feasible set | Complete enumeration of the constructed assignment space |
| CASE-MDE-03 | Coupled migration restores old observable rendering | Stale consumer fails; unrelated declared component excluded | Dependency-conditioned example, not discovered real dependencies |
| CASE-GTS-01 | Explicit edge-inclusive deletion satisfies the finite dangling check | Node-only deletion fails; referential integrity suffices | One injective graph case, no general DPO engine |
| CASE-GTS-02 | Independent field writes commute | Shared data and negative guards break naive independence | Finite state analogues, no NAC tool run |
| CASE-GTS-03 | Finite diamond has one normal form | Restricted local checks fail without domain closure | Exhaustive finite abstract reduction systems |
| CASE-GTS-04 | A non-greedy route reaches a better soft score | Exact greedy gain stops early; full reachability is sufficient | Stipulated finite search, no empirical algorithm ranking |

No execution establishes that these mechanisms are necessary for all tasks. Their value here is that they separate plausible claims using inspectable examples and same-information controls. Wall-clock speed was not used as an outcome, and no production toolchain or user data were exercised.

## 7. Candidate disposition and research closure

The companion history retains strong claims that were rejected or narrowed: conformance as external truth; universal semantic preservation; automatic reversibility; beneficial migration without dependency accounting; generative-model correctness from format or text match; universal productivity gains; unconditional rule applicability; topology-only independence; ordinary critical-pair joinability as a complete confluence test; closure-free domain restriction; invariance as task completion; and local repair gain as global optimality. These are mapped to canonical boundary properties rather than erased.

Research coverage is judged branch by branch. The main mechanisms now have primary load-bearing passages, a rival or criticism, explicit assumptions, and a consumer-visible conclusion. Historical origins are selectively traced, not claimed exhaustive. The SPO 1993 and DPO 2001 full proofs were not recovered; contemporary mechanized graph proofs were discovered but not read deeply. Those limits prevent transferring their detailed theorems. The selected DPO, NAC, nested-condition, TGG, and repair sources are adequate for the scoped claims made here.

The remaining substantive questions include cost-controlled field comparisons, preservation of intended meaning under language evolution, composition of update policies, sound practical treatment of richer attributes and NACs, reliable identity recovery, and how a repair metric relates to a user's actual objective. Learned proposals require independent prospective usefulness evaluation and an account of who corrects mistakes. These questions remain research objects; they are not silently converted to favorable assumptions.

This contribution is ready for A2 author integration and later independent review. It does not certify the complete five-discipline composite, declare the whole programme complete, or authorize any change to an external system.

## 8. Source reading route

For model interpretation, read SRC-MDE-06 and SRC-MDE-07 together, then the precise MOF sections in SRC-MDE-05. For update behavior, compare SRC-MDE-02 with SRC-MDE-03 and the normative QVT scenarios in SRC-MDE-04. For evolution and practical costs, combine SRC-MDE-08 with SRC-MDE-09 rather than treating automation as a benefit by definition. The contemporary proposals and validation limits are SRC-MDE-10 through SRC-MDE-12.

For graph change, the final published SRC-GTS-03 supplies the concrete DPO and confluence profile. SRC-GTS-04 adds negative-condition interference; SRC-GTS-05 adds nested constraints and careful progress distinctions. SRC-GTS-08 is a constructive current frontier for repair ranking. SRC-GTS-10 supplies an established composed MDE–graph mechanism and its additional invertibility conditions. All exact URLs, inspected versions, sections, and access limitations are in `data/registry.json`.

## Context update as an actual lens receiving operation

The continuation constructs a product lens whose view carries context identities, meanings, three-valued incidence and evidence labels; notes remain complement. GetPut, PutGet and PutPut follow by substitution. Content versioning preserves unchanged scientific claims after a note edit and exposes the added abc row that invalidates an old implication. An external history counter is not silently added to the lens equality. Actual counterexample admissibility remains a separate question from lawful transport. See `reports/12-Receiving-Operations.md`.
