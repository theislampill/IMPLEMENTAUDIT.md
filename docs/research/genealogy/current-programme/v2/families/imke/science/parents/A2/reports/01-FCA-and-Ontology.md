# A2 constituent research: Formal Concept Analysis and Ontology Engineering

**Author contribution delivered 6 December 2026.** This report and `data/registry.json` supply substantive A2 research for integration into the five-discipline lineage. They are scientific author work, not independent qualification, native adoption, an implementation commission, or a synthesis of A1/A2/A3. The accompanying programme contract governs the receiving scope.

## 1. Findings and scientific status

FCA and ontology engineering offer constructive ways to make a previously implicit distinction usable. FCA can expose combinations of attributes, organize alternatives and use a counterexample to reveal an omitted feature. Ontology engineering can expose a category mistake, state an otherwise hidden relation, connect differently expressed knowledge and limit what must be imported or relearned. Their benefits depend on what the representation means and what the receiver needs to distinguish. Neither a lattice nor an axiomatized vocabulary supplies that meaning by itself.

The contribution develops six FCA and seven ontology properties. These are scoped mechanisms and boundaries, not a quota of new discoveries. It does **not** claim a novel FCA–ontology integration: direct prior work already combines interpretation contexts, implication exploration, description-logic reasoning and ontology completion. [SRC-FCA-08](https://jens-lehmann.org/files/2014/perspectives_on_ontology_learning.pdf)

The central distinctions are:

| Object or result | What it establishes | What remains separate |
|---|---|---|
| Formal concept or implication | A closure relation in the chosen context | Population coverage, measurement adequacy and usefulness |
| Necessary implication over completions | Validity in every admitted completion | Whether completion constraints describe the actual world |
| Grade | Degree under a declared property interpretation and algebra | Ignorance, conflict and probability |
| Ontology entailment | Consequence of axioms under a stated interpretation semantics | Intended-domain truth |
| SHACL conformance | Satisfaction of specified conditions by a supplied data graph | World completeness and conceptual adequacy |
| Module preservation | Equivalence for a specified signature and observation class | Every other query, intended meaning or economic benefit |
| Learned candidate | A proposed term, type or relation with provenance | Correct commitment and net reduction in engineering work |

Three contemporary findings materially sharpen the received account. A 2026 RCA preprint supplies counterexamples to convergence after replacing complete lattices by reduced AOC structures. A 2025 module paper proves a useful conditional preservation result while explicitly demonstrating failure for an unanchored existential query. The 2025 LLMs4OL challenge broadens the empirical task coverage, but its ontology-derived synthetic text and reference-based scores still do not measure total correction effort or intended-domain fidelity. [SRC-FCA-07](https://arxiv.org/pdf/2609.00054) [SRC-ONT-14](https://www.iris.unina.it/retrieve/b2028f30-0371-46c2-820e-0dc738ee230e/1-s2.0-S0004370225000645-main-1.pdf) [SRC-ONT-13](https://www.tib-op.org/ojs/index.php/ocp/article/download/2913/2922)

The property population preserves consequential rejected assumptions. The 29 admitted candidate history records map to 13 canonical representatives; none is silently removed because it was rejected. The complete within-discipline relation population is 15 FCA pairs and 21 ontology pairs, with both directions described. These counts describe the actual delivered population. They are not evidence of research quality or literature saturation.

## 2. Intellectual origins and competing accounts

### 2.1 FCA: closure is a representation of a context

Wille's 1982 formulation connects object–attribute incidence with concept hierarchies and lattice theory. For a context `K=(G,M,I)`, derivation sends an object set to its common attributes and an attribute set to the objects that have them. A formal concept is a pair fixed by these two derivations. This construction explains its mathematical exactness: the concept is exact **relative to the supplied incidence relation**. The publisher's extended abstract was inspected; the complete original chapter and its proofs were not available. Later primary formal treatments corroborate the definitions used here. [SRC-FCA-01](https://link.springer.com/chapter/10.1007/978-94-009-7798-3_15) [SRC-FCA-04](https://arxiv.org/pdf/2012.05267)

This origin matters for engineering interpretation. Choosing objects, predicates and granularity chooses which distinctions the method can discover. A complete lattice may be complete for an impoverished representation. Conversely, a small selected context may answer a useful local question exactly. A claim that a concept reflects a real stable category requires an observation and transfer argument in addition to closure.

The principal methodological alternatives are not merely different software packages. They change the question:

- A crisp context asks about known binary incidences.
- A partial context asks what follows despite unknown crisp incidences.
- A graded context assigns degrees under a chosen interpretation.
- A scale changes which source distinctions the representation reflects.
- A selected view changes which concepts are retained for attention.
- A relational context constructs attributes from relationships to other groups.

These alternatives can be combined only when their interfaces remain explicit. They are not interchangeable answers to a generic “uncertainty” problem.

### 2.2 Ontology engineering: sharing, interpretation and task dependence

Gruber's portable ontology approach addresses reusable formal vocabulary across representation systems. Its constructive purpose is real: declarative commitments can travel between implementations. The original paper also acknowledges that a weaker target language cannot express every source sentence and that translation does not perform the intellectual work of domain design. This is early evidence against treating portability as automatic semantic preservation. [SRC-ONT-01](https://tomgruber.org/writing/ontolingua-kaj-1993.pdf)

Guarino's critique distinguishes intended conceptualization from an extension of relations at one state and discusses disputes about domain, task and method dependence. A shared vocabulary may support partial agreement without uniquely fixing every interpretation. The present inquiry therefore preserves upper, domain and task-oriented ontologies as alternatives to evaluate for their purpose; it does not choose one as the scientific definition of the field. [SRC-ONT-02](https://ksi.cpsc.ucalgary.ca/KAW/KAW96/guarino/guarino.html)

OntoClean adds a useful conditional analysis of category choices, including rigidity, identity and unity. The inspected author manuscript explicitly frames the method as exploring consequences of ontological choices rather than deciding an entity's true nature. A role/type distinction can expose an unintended inference, but imposing its modal premises without justification merely moves the modeling problem. The manuscript's exact edition year remains unverified and is recorded that way. [SRC-ONT-08](https://www.loa-cnr.it/Papers/GuarinoWeltyOntoCleanv3.pdf)

These histories support connections between disciplines without establishing a historically unified five-discipline school. The source register distinguishes direct reading, an author's references to predecessors and unassessed discovery leads.

## 3. FCA property development

### FCA-01 — Context-relative discovery and constructive refinement

The useful capability is to construct a group whose common features cross an existing naming scheme. Once such a group is visible, it can suggest a reusable design or a better question. The corresponding danger is to mistake the group's local implications for general laws.

The executed example contains four stipulated alternatives: local and remote snapshots, and local and remote streams. Closure groups the snapshot alternatives by the common attributes `snapshot` and `reversible`, crossing the location distinction. Adding one remote corrupt-snapshot case defeats `snapshot ⇒ reversible`. The corrective move is constructive: introduce a proposed `verified` dimension and ask whether snapshot verification is the relevant condition. The refined rule holds in the revised toy table, but its new incidence is stipulated, so it remains a locally demonstrated candidate rather than a measured storage-system result.

The property bearer is the versioned context and a proposed implication. Its predicate is finite row validity. Its external consumer must receive population scope, attribute meaning, support and counterexamples. Trigger it when repeated case comparisons obscure reusable combinations. Do not trigger complete-lattice construction merely because a single selected rule needs checking.

### FCA-02 — Implication bases and exploration as a complete operation

The operation now distinguishes a fixed vocabulary and universe, witnessed incidence, valid background implications, a closure evaluator, an oracle and a requested output. Incidence closure can be answered by a row scan, a precomputed table, a canonical basis with repeated rounds or a verified sequential order, a direct unit basis, or an indexed agenda. Minimum rule count does not mean minimum literal count, work or expert effort. The primary basis comparison and its fixed-base preparation boundary are received in SRC-FCA-11; full construction, costs and evidence are in `reports/10-FCA-Bases-and-Exploration.md`.

On the explicit seven-row context over a,b,c,d, extraction yields DG {a→b,b→a,abc→d} and CDUB {a→b,b→a,ac→d,bc→d}. Their complete evaluations agree on all sixteen seeds. D's simultaneous one-round failures ac and bc are preserved. Two of six in-place orders of the three-rule DG basis nevertheless answer every seed in one sweep. This is a checked finite ordering result, not a general DG or D-basis theorem. Setup, index reset and lookup storage remain separate from query operations. [CASE-FCA-V2-01; SRC-FCA-11]

Actual exploration begins with rows ∅ and abcd and warranted background a→b. A finite scoped oracle returns actual counterexamples or confirms a universal over its declared seven objects. The controller learns b→a and abc→d, receives five counterexample rows, and returns a complete equivalent theory after seven questions. A competent unit-consequent controller with identical information also needs seven questions. One selected implication instead needs only one question. Unknown pauses with a partial result and can later resume; it is never recoded as a false row. Accepted same-universe implications and real counterexamples must remain consistent. [CASE-FCA-V2-02; SRC-FCA-02]

Adding the actual row abc explicitly changes the universe version. Exactly ac, bc and abc lose d from closure; only abc→d is invalidated. The formula for adding a complete row updates cached closures exactly. The eight-row successor is complete under the surviving two-rule theory. Removing that row preserves soundness of those two rules but loses completeness. Attribute meanings or new columns require a separate semantic operation: exploration discovers implications in a supplied language, not unnamed attributes. [CASE-FCA-V2-03]

The operational receiver can compile a supplied graph-predicate intent to a conjunction used as a match guard or finite endpoint selector. The predicate dictionary, nonempty extent, version and guard role are consequential. Score zero as a terminal goal permits a 2→3→0 detour; making it an every-state invariant excludes the starting repair problem. This is an actual scoped mapping, not a confluence or external-validity certificate. Human reliability, scalable extraction and net field benefit remain unmeasured. [CASE-FCA-V2-04]

### FCA-03 — Completion-aware missingness

The contemporary incomplete-information account distinguishes known positive, known negative and unknown incidences through admitted completions. Possibility and necessity are different logical claims over that family. They do not assign probabilities to completions. [SRC-FCA-03](https://link.springer.com/article/10.1007/s40314-025-03440-3)

The executable discriminator is minimal. One row has `A=1, B=1`; another has `A=?, B=0`. Completing the unknown with 0 makes `A ⇒ B` true; completing it with 1 makes it false. Treating the missing antecedent as absent suppresses a possible counterexample. If the missing cell instead lies in the consequent, treating it as absent can invent a counterexample.

This distinction can make inquiry economical. It identifies a missing observation whose resolution changes the answer. It does not require enumerating every completion in a large system if a targeted observation or sound symbolic argument suffices. Contradictory fixed evidence needs separate handling: an empty completion family must not be used as effortless universal confirmation.

### FCA-04 — Scaling and grades as explicit measurement choices

Scale measures offer a formal way to compare conceptual views. The inspected definition requires the preimage of every target extent to be a source extent, and refinement compares which extents a scale reflects. This is a precise constructive alternative to treating all abstraction as arbitrary information deletion. [SRC-FCA-04](https://arxiv.org/pdf/2012.05267)

Nevertheless, continuity does not preserve every intended task. In the analytical example, two source objects represent component failure and invalid observation. A constant scale sends both to one incident object. Its sole target extent has a closed preimage, so the scale is formally valid; it cannot preserve the distinction between inspecting a component and repeating a measurement. Retaining one extra discriminator repairs the task without requiring the richest possible representation.

Graded dependencies add a different choice: a truth-degree domain, connectives and a hedge parameter determine implication semantics. A degree of possessing a property is not inherently confidence that an unknown Boolean claim is true. The retrieved primary passages support this semantic distinction, but the complete graded paper was not directly accessible; no completeness proof or empirical grade calibration is claimed. [SRC-FCA-09](https://belohlavek.inf.upol.cz/publications/BeVy-AddgI.pdf)

### FCA-05 — Selected views, stability and proportionality

A full lattice, an iceberg view, a stability-ranked set and a few direct implications solve different workload problems. Stability concerns subsets preserving a concept's intent. The inspected Monte Carlo result bounds estimation error for that internal statistic. It does not supply a model of future observations or establish predictive reliability. The reported experiments were read, not rerun. [SRC-FCA-05](https://www.researchgate.net/publication/262390969_Approximating_Concept_Stability)

Frequency can be useful for common-pattern exploration while being unsuitable for rare consequential cases. The corrupt snapshot in the constructed example is rare precisely because it is one counterexample; removing it by a support rule would restore an attractive but misleading regularity. Selection therefore needs a protected-distinction set as well as a score.

For one implication in the four-row example, four row checks suffice. The deliberately exhaustive closure construction considered 64 attribute subsets and produced ten concepts. Those are different operation counts, not timing measurements or proof that a lattice is generally inefficient. Repeated navigation may justify preprocessing. The Titanic original was recovered only at abstract/first-page level, so its reported implementation comparison is not used to claim a speedup. [SRC-FCA-06](https://www.sciencedirect.com/science/article/pii/S0169023X02000575)

### FCA-06 — Relational abstraction with variant-specific convergence

RCA can construct classifications determined by relationships to other classifications. This supports a richer kind of alternative than flat attribute conjunction. Its scaling operators and iteration policy are consequential semantic choices.

The 2026 AOC-poset study provides concrete cycling examples: deleting a concept removes a relational attribute, which permits another concept to reappear and eventually recreates the earlier configuration. Finite source data do not prevent this cycle. Retaining accumulated relational attributes gives monotone bounded contexts, but a retained attribute may reference a concept absent from the final reduced order. Its historical extent must remain available for interpretation. [SRC-FCA-07](https://arxiv.org/pdf/2609.00054)

The appropriate choice is conditional: full structures, a proved convergent reduction, retained history, a direct relation query or an explicitly bounded-depth description. A timeout is not a termination proof. Conversely, a formal convergence argument is not a claim that the result will be small or comprehensible.

## 4. Ontology property development

### ONT-01 — Scoped commitments and category alternatives

A useful conceptual contract states what a term means in the relevant task and which inferences are excluded. “Active” might mean configured in one system and observed to respond in another. Equating these terms can remain logically coherent while being operationally misleading.

Making the distinction explicit can produce a better abstraction: use separate configured and responding relations, connected by an evidence-bearing observation relation. This is a constructive design option, not a demand for a universal ontology. Role/type or identity analysis is appropriate only where it answers a material question. A small glossary with examples and forbidden inferences can be sufficient.

### ONT-02 — Entailment, validation, identity and world correspondence

OWL2 Direct Semantics defines models and entailment over interpretations. Consistency requires at least one model; entailment requires the query in every model. Distinct individual names are not by themselves forced to denote distinct entities. An unasserted proposition can remain true in some models and false in others. [SRC-ONT-03](https://www.w3.org/TR/2012/REC-owl2-direct-semantics-20121211/)

SHACL2017 addresses supplied data and shape graphs. Its treatment of ill-formed shapes, failures and recursion matters to the result that a receiver can trust. This report's operational receipt distinguishes a concrete constraint violation from a processor failure that prevents establishing semantic conformance; it does not redefine the standard's raw conformance Boolean. [SRC-ONT-05](https://www.w3.org/TR/2017/REC-shacl-20170720/)

The status check found SHACL1.2 Core as a Working Draft dated 4 December 2026. The report therefore pins its normative claims to the 2017 Recommendation instead of silently borrowing draft semantics. It does not assert that every present or future SHACL dialect only validates or cannot generate information. [SRC-ONT-06](https://www.w3.org/TR/shacl-core/)

The finite interpretation probe establishes the distinction with witnesses. `Sensor(s)` and `Sensor ⊑ Device` leave `Fault(s)` unconstrained. Two models differ on that proposition. Separate name assignments permit either co-reference or distinction. These examples are not a general OWL implementation or conformance test.

### ONT-03 — Competency questions as construction and evaluation

Grüninger and Fox's method begins with motivating scenarios and competency questions. The inspected original passages distinguish evaluating a choice of commitments from mechanically generating those commitments. Questions should justify needed distinctions and can expose when an existing ontology already suffices. [SRC-ONT-07](https://eil.mie.utoronto.ca/wp-content/uploads/enterprise-modelling/papers/gruninger-ijcai95.pdf)

A useful suite includes cases where the answer should be positive, negative or unknown. It asks compositional questions, such as which observation concerns which component version under which configuration, rather than merely checking that a label exists. A failed question can motivate a new relation or a smaller alternative representation.

A finite suite remains bounded. If its expected answers are copied from the ontology, it cannot independently validate intended meaning. If it omits the only consequential distinction, complete test success can coexist with task failure. The formal completeness portion of the original paper was not inspected, so no theorem of universal adequacy is claimed.

### ONT-04 — Typed, directional alignment and translation

An alignment must say whether it asserts equivalence, inclusion, overlap or a context-specific translation. Its reverse direction needs separate evidence. It must also identify source constructs that a target cannot express.

The inspected alignment-repair paper demonstrates a practical formal objective and confidence-based heuristics, but its benchmark references and confidence assumptions constrain interpretation. Repairing unsatisfiable classes is different from proving that a mapping expresses the intended meaning. The evaluation's silver standards incorporate other repair methods, so they are not independent world truth. [SRC-ONT-10](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0144807)

The constructed loss case identifies `component_fault` with `observation_invalid`. Such equivalence has satisfying models, but it excludes the intended contrasting cases in which one holds and the other does not. A weak common supercategory plus retained explanation fields preserves more useful possibilities. A modest typed crosswalk can therefore outperform an ambitious equivalence merge for the specified task.

### ONT-05 — Modules preserve a selected observation class

Modular reuse formalizes protection relative to a signature and logic, rather than mere proximity in a graph. Conservative-extension and locality ideas provide ways to reason about unwanted imported consequences and reusable fragments. The exact criterion and decidability conditions matter. [SRC-ONT-09](https://www.cs.ox.ac.uk/people/ian.horrocks/Publications/download/2008/CHKS08a.pdf)

The 2025 conditional ABox method sharpens this boundary. Its preservation theorem assumes a consistent SRIQ(D) knowledge base and exploits disjoint model union. It does not transfer unchanged to nominals or the universal role. Its Example2 has `KB = {A(a)}`, signature `{A}` and an empty conditional module: the source entails `∃x A(x)`, but the module does not. A valid module for one observation class can be inadequate for another. [SRC-ONT-14](https://www.iris.unina.it/retrieve/b2028f30-0371-46c2-820e-0dc738ee230e/1-s2.0-S0004370225000645-main-1.pdf)

This is a constructive economy mechanism when many protected questions recur. Extraction, downstream reasoning and maintenance must be counted together. The smallest fragment is not automatically the cheapest method, and a whole small ontology may be preferable.

### ONT-06 — Evolution against declared observables

Noy and Klein distinguish changes to the domain, conceptualization and explicit specification, and separate instance, query, consequence and consistency preservation. These criteria can diverge. [SRC-ONT-11](https://research.vu.nl/ws/portalfiles/portal/29675469/KAIS03.pdf)

The useful mechanism is a change contract: state which answers should change, which should survive, and which mappings/modules/questions depend on the edited meanings. This permits selective revalidation. It also permits correction: preserving a previously false inference is not always desirable backward compatibility.

No new incremental repair algorithm is established here. The result is a scientific interface for choosing and testing compatibility criteria. A version note and a few decisive regression questions are sufficient for a small change if their dependency coverage is credible.

### ONT-07 — Learned candidates and unresolved net benefit

The 2023 LLMs4OL study evaluates specific ontology-learning components and reports prompt selection among alternatives. Those results support the ability to propose terms and relations under tested conditions; they do not establish complete autonomous ontology engineering or capability of untested current models. [SRC-ONT-12](https://arxiv.org/pdf/2307.16648)

The 2025 challenge adds tasks, unseen-ontology evaluation and varied pipelines. Its Text2Onto data are constructed from ontology elements, verbalized and paraphrased. Metrics evaluate specified labels, type sets and relations. These are valuable tests with a different ceiling from independent verification of a newly modeled domain. Uneven blind participation and shared source/reference dependencies also prevent treating every submission as an independent replication. [SRC-ONT-13](https://www.tib-op.org/ojs/index.php/ocp/article/download/2913/2922)

The qualified constructive use is candidate generation followed by evidence-bearing assessment. Whether that reduces total engineering work remains **examined but scientifically unresolved**. The missing discriminator is a comparable task study measuring correction, source verification, maintenance and downstream errors against a simpler baseline. More benchmark scores alone would not answer that question.

## 5. Within-discipline models and alternatives

The models contain feedback and optional routes rather than a universal pipeline.

For FCA, a versioned context supports direct implication checks or closure construction. A task can select either route. A scale creates an alternative view, and a counterexample can change the context or expose a missing attribute. Completion reasoning handles unknown crisp cells; a graded interpretation is a separate choice. Relational construction adds an iterative dependency that constrains reduction. The complete pair ledger records where these mechanisms enable, constrain, substitute for or fail to compose with one another.

For ontology engineering, commitments and competency questions constrain each other. Reasoning and graph validation provide distinct services. Alignment, module extraction and learning are optional mechanisms whose outputs must satisfy the selected question/meaning contract. Evolution reopens the premises of every dependent service. A language restriction can make reasoning easier while making a required relation inexpressible; a module can be appropriate before one change and unsuitable after a new query enters scope.

| Construction question | Richer option | Cheap sufficient option | Material discriminator |
|---|---|---|---|
| Find a reusable feature combination | Concept lattice or selected concepts | Inspect a small decision table | Repeated questions and genuinely new useful distinctions |
| Decide one implication | Exploration/basis | Direct row scan | Need for unasked consequences versus one known question |
| Resolve one missing incidence | Symbolic completion reasoning | Obtain the missing observation | Which uncertainty can change the answer |
| Represent relation-sensitive classes | RCA | Direct join or bounded query | Useful higher-level description and valid stopping contract |
| Share a few concepts | Axiomatized ontology | Small conceptual contract | Needed inferences and category disagreement |
| Transfer knowledge | Alignment/translation engine | Typed local crosswalk | Preserved questions and lost distinctions |
| Reuse a large theory | Proved module | Whole small theory or explicit subset tests | Exact query class and total amortized cost |
| Discover terminology/relations | Learned candidate pipeline | Existing vocabulary/manual extraction | Validated novelty of candidates and full correction cost |

A sophisticated method failing its cost test is a substantive result. A small method leaving a critical distinction unavailable is equally substantive. The ledger preserves both.

## 6. Concrete FCA–ontology receiving interface and prior art

A particularly precise bridge starts with an ontology interpretation `I`, a domain `Δᴵ`, and a selected set of concept names `M`. Construct a context whose objects are domain elements and whose incidence is membership in the corresponding concept interpretation. An attribute implication `X ⇒ Y` then corresponds to the concept inclusion `conjunction(X) ⊑ conjunction(Y)` **in that interpretation**. The chapter by Rudolph and Sertkaya explicitly develops interpretation contexts and ontology completion. [SRC-FCA-08](https://jens-lehmann.org/files/2014/perspectives_on_ontology_learning.pdf)

The directional boundary is crucial:

- **FCA to ontology:** a rule true of one received context is a candidate axiom. Entailment by an ontology requires the inclusion in every admitted model, not merely the chosen sample interpretation.
- **Ontology to FCA:** a reasoner can discharge consequences already entailed by the ontology under a matching interpretation. It cannot turn an undecided statement into a negative incidence.
- **Feedback:** an admissible example can refute a proposed inclusion, while a validated inclusion can reduce further exploration. Changing the vocabulary changes the completion target.
- **Scope:** completeness over fixed selected names differs from completeness over every richer concept description, every object detail or every domain fact.

Relational scaling supplies another specific interface: an existential relation to a target extent becomes an attribute. Strict-universal scaling additionally requires a nonempty related set; it must not be confused with vacuous universal restriction on an object having no neighbors. A flattening that erases this distinction can change the classification before any later reasoning begins. [SRC-FCA-07](https://arxiv.org/pdf/2609.00054)

This prior integration establishes useful ancestry and defeats an unqualified novelty claim. A stronger A2 configuration could still have a new qualified claim, but it would have to identify a new mechanism or result beyond composing familiar terms. The present contribution makes no such novelty claim.

## 7. Evidence, stopping judgments and remaining limits

Every load-bearing source record identifies what was actually inspected. No abstract was silently promoted to full-text review. Important limits are:

- Wille's original was received through the publisher's extended abstract; later primary formal work supports the used definitions.
- The Titanic full method and experiments remained inaccessible, so its performance comparison is withheld.
- Graded semantics were received through indexed author-hosted passages after direct retrieval failed; completeness proofs were not assessed.
- The competency-method scan was locally rendered and OCRed for the stated sections; later completeness sections were not read.
- The RCA2026 and LLMs4OL2025 PDFs were retrieved privately when web extraction failed. Their exact inspected sections are recorded.
- The 2023 modern EL-axiomatization discovery lead remained inaccessible. No theorem or efficiency claim from it is consumed.
- The OntoClean v3 edition year remains unresolved rather than guessed.
- No published algorithm benchmark or user study was replicated. Executed studies here are explicitly constructed finite probes.

Stopping is tied to the question each branch can still change. The definition-level distinctions, negative transfer examples, oracle premises and formal module boundaries are sufficiently resolved for their scoped properties. They do not become stronger by adding more general surveys. Specific implementation ranking, noise/conflict repair, real population transfer and net learned-ontology benefit remain outside the established claims and have concrete reopening conditions.

The live unresolved items identify their next discriminators: real task scenarios for conceptual adequacy; an explicit uncertainty/noise model for a conflicting oracle; a versioned implementation for RCA replication; exact language/query/workload for module economy; paired meanings and calibration for a real alignment; and a full-cost empirical comparison for learned candidates. None authorizes a native mapping, deployment or acceptance action.

## 8. Scientific data and reproduction route

The complete integrated sources, histories, properties, semantics and coverage are in `data/registry.json`. Original contributor provenance remains in the private predecessor; all current scientific records are supplied here. Run `python reproduce.py` from the packet root; the relevant instrument and expected output are `experiments/concepts_ontology/probes.py` and `experiments/concepts_ontology/probe-results.json`. Exact source locators and access ceilings are retained. Private downloaded papers, OCR and redundant working extracts are not bundled.

## Continued module receiving

A module can contribute a sound partial conflict even without preserving every full-theory repair. For C⊆M⊆T and fixed background/observations, inconsistency of C implies that every full-theory removal diagnosis intersects C. In the executed four-axiom example, the module supplies one genuine conflict but its singleton removal candidates do not repair the full theory. Complete conflicts, repair lifting, component ranking and query preservation are separate obligations; the source module theorem is not refuted by this different predicate. The exact proof and counterexample are in `reports/12-Receiving-Operations.md`.
