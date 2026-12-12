> **Scientific reading view — prepared 7 December 2026.** This is the complete scientific body with a whitespace-safe presentation. Its exact logical bytes are retained in [Database-Systems-Research.md.gz](Database-Systems-Research.md.gz). See the [storage identity](Database-Systems-Research.md.storage.json) and [restoration guide](../../../../SCIENTIFIC_DATA.md) before using byte identities or scientific instruments. Dated source-status statements retain their original scope.

<!-- SCIENTIFIC_BODY_BEGIN_cbe85f25ec1b3d7f -->

# Database Systems: scientific constituent study for A1

**IMKE strengthened programme v2 · research cutoff 6 December 2026 · A1 author assistance**

## 1. Outcome and scientific status

Database science contributes precise ways to distinguish a representation from its interpretation, a query result from the question it was intended to answer, an admissible state from a true account of the world, and a preserved derivation from a complete account of future change. These distinctions support information work when their assumptions are explicit. They do not imply that every workflow needs a database, an index, a normalized schema, a provenance graph or a maintained view.

The investigation developed sixteen scoped claims, including negative and conditional results. The number is a description of the resulting claim set, not a target or a stopping rule. The machine-readable records preserve the original strong formulations, the narrower admitted meanings, contrary evidence, semantic attributes, predicates, profiles, source access and reentry conditions. All sixteen remain eligible for A1 relationship analysis. A rejected universal statement remains scientifically useful when its counterexample identifies a necessary condition.

Three results are particularly important for the wider A1 synthesis:

1. **An evidence join needs compatible interpretation and context.** Matching names, keys or bytes does not establish that one observation applies to another claim. The temporal distinction between valid time and recorded time supplies a precise precedent; schema evolution and object identity expose additional dimensions.
2. **Current output provenance is not automatically a maintenance dependency specification.** A result can depend on the absence of a future blocker; changes can alter its support while leaving its value unchanged. Selective refresh is justified by adequate change semantics, not by possessing a generic provenance field.
3. **A local guarantee does not automatically become a whole-workflow guarantee.** Semantic-operator accuracy can be relative to an imperfect reference. Probabilities can share hidden ancestry. An optimizer's monotone metric composition need not preserve a strict local improvement at the root.

The last point produced a concrete analytical challenge to the strong formulation of Abacus Theorem 3.1 under its published max-path latency model. A small executable counterexample is included. It does not establish an implementation failure, invalidate reported experiments, or prove that the weaker pruning principle needed by the algorithm is false. That distinction is part of the result, not a qualification added after the fact.

This is completed **constituent author research with stated access and evaluation limits**. It is not independent scientific acceptance, a native implementation crosswalk, a deployment recommendation or an operational benefit measurement. The A1 lead integrates this constituent with Information Retrieval and Archival Science and owns the frozen author delivery. Programme review authority remains separate.

## 2. Research method and evidence discipline

The provisional branch map was written before searching. Receiving began with the supplied disciplinary questions and primary-source seeds, then followed criticisms, successor mechanisms and contemporary work that could change the conclusions. Exact search queries and purposes were saved in ten contemporaneous search files; outcome annotations and source-navigation receipts are consolidated in `search-log.json`. The paths include two search engines, official and author repositories, author publication pages, source-reference navigation and attempts to recover inaccessible texts.

The investigation does not equate finding a PDF with reading it. `sources.json` identifies the sections actually inspected. Most long papers were received through selected primary sections rather than exhaustively read. Examples of consequential access limits are explicit: only Chen's author-hosted first five pages were received; Reiter's report abstract was available but the PDF failed; the semistructured-data PDF extraction was unusable and its readable NASA record supplied only an introduction/abstract excerpt; the October 2026 variance-paper lead remained primary-inaccessible. These sources support bounded historical or research-frontier observations, not unseen proofs or numerical results.

The evidence types are also separate. A theorem under stated assumptions, an empirical result on a benchmark, a design manifesto, an authoritative theoretical synthesis and an author-constructed counterexample warrant different conclusions. Published benchmark results were not reproduced. This Database Systems constituent performed no LLM evaluation calls, production-data evaluation or native database deployment. Separately reported A1 cold-receiver observations belong to the integrating author's evidence account, not to these DB probes. The supplied Python program executes finite scientific discriminators using the standard library; its output is an analytical observation about those inputs.

This selection is not a census of database systems. Branch closure required a received mechanism, material rival or criticism, scope and assumption analysis, a useful discriminator, a cheaper control where appropriate, and a concrete reentry condition. An unreceived source was not classified as false or irrelevant merely to achieve closure. The coverage register retains both unresolved primary-access limits and topics outside the developed transfer scope.

## 3. The field's competing representations and preservation questions

### 3.1 Independence does not choose the right meaning

Codd's relational model separates a user's logical view from access details such as ordering, indexes and access paths. It treats a relation as a set and explicitly distinguishes roles when the same domain participates more than once. Its connection-trap discussion is especially relevant: connectivity through two relations does not, by itself, assert the domain relationship a user might imagine. A system can execute a join correctly while the user has selected the wrong relation to infer. [SRC-DB-01](https://course.ccs.neu.edu/cs3200sp18s3/ssl/readings/codd.pdf), §§1.1–1.3 and connection-trap discussion.

This was never the only design tradition. Bachman's navigation-centered account emphasizes locating and traversing records, with explicit keys rather than an assumption that natural names are unique. Chen's conceptual proposal distinguishes entities and relationships and analyzes semantic information that alternative logical models can obscure. These are different answers to modeling and access problems, not a simple sequence in which one historical vocabulary makes every other problem disappear. [SRC-DB-02](https://people.csail.mit.edu/tdanford/6830papers/bachman-programmer-as-navigator.pdf), opening discussion; [SRC-DB-03](https://csc.lsu.edu/~chen/pdf/erd-5-pages.pdf), introduction.

Later alternatives make the unresolved choices concrete. The object-oriented manifesto separates object identity from value equality: two equal values can belong to different objects, and shared identity affects updates. Its authors explicitly present a positioned design definition, not a neutral performance proof. The received Abiteboul excerpt describes structure that may be irregular, implicit or deliberately ignored for browsing. Cypher's formal property-graph model gives nodes and relationships identifiers, labels/types and partial property maps. Each changes what can conveniently be represented and queried. [SRC-DB-22](https://www.cs.cmu.edu/afs/cs/user/clamen/OODBMS/Manifesto/htManifesto/node4.html), “Object identity”; [SRC-DB-23](https://ntrs.nasa.gov/citations/20050061322), readable excerpt; [SRC-DB-24](https://homepages.inf.ed.ac.uk/libkin/papers/sigmod18.pdf), §4.

**DB-01 therefore concerns preservation relative to a question and an identity model.** A physical plan may change without changing the required answer. A schema or identity change may alter the answer even when every stored byte survives. In DB-CASE-02, the bytes `{"duration":10}` retain exactly the same SHA-256 digest, but a milliseconds interpretation yields 0.010 seconds and a seconds interpretation yields 10 seconds. The hash is doing its job; the inference from byte identity to semantic identity is the failure.

A useful cheap control follows directly. If one small source, its interpretation and a precise locator already answer the question, a direct read can meet the representational obligation. Additional indexing or modeling needs a benefit argument, not merely disciplinary prestige.

### 3.2 Normalization is conditional reconstruction, not an aesthetic rule

Fagin defines dependencies over admissible instances and develops multivalued dependencies with a lossless-join characterization. The distinction between a domain law and a pattern in one observed table is essential. Reconstructing one current table after decomposition does not establish that the decomposition will preserve all admissible future states. [SRC-DB-04](https://www.comp.nus.edu.sg/~lingtw/papers/fagin.pdf), §§1–2 and Theorem 1.

DB-CASE-03 contrasts two constructions. With an explicitly assumed `part → price` dependency, splitting supplier/part/price data into supplier/part and part/price reconstructs the supplied relation. In the adverse example, a relation containing `(a,b1,c1)` and `(a,b2,c2)` is split into `AB` and `AC`. Their join adds `(a,b1,c2)` and `(a,b2,c1)`. The apparent simplification has created associations not present in the source.

**DB-03 retains the formal mechanism and separates three preservation targets:** preserving the original relation, preserving enforceability of its dependencies, and preserving acceptable query/update cost. They need not coincide. A small immutable table may be entirely adequate. A frequently updated relation with repeated facts may justify decomposition. A read-heavy workload may justify a materialized or denormalized view with a separate maintenance obligation. These are research questions about use and cost, not violations of a universal normalization preference.

## 4. Query meaning, incomplete information and integrity

### 4.1 Correct execution can answer the wrong question

The difference between set and bag semantics is not a technical footnote when evidence is counted or aggregated. In DB-CASE-04, one expenditure of 100 has two descriptive labels. A join followed by summation returns 200; the expenditure-once question has answer 100. The joined result is useful if the question concerns label assignments. The same result is misleading if it is read as total expenditure. Adding `DISTINCT` everywhere would be an equally indiscriminate repair because repeated events can be meaningful.

**DB-04 requires an explicit denotation:** what is an entity, what is an occurrence, what counts once, what equality means, and how the language handles missing values and operators. Codd's set model and the later semiring treatment of annotations make different collection interpretations explicit; the graph-language source likewise defines its own data model. None authorizes silently moving a theorem between languages. [SRC-DB-01](https://course.ccs.neu.edu/cs3200sp18s3/ssl/readings/codd.pdf), relational definition; [SRC-DB-13](https://web.cs.ucdavis.edu/~green/papers/pods07.pdf), annotation framework; [SRC-DB-24](https://homepages.inf.ed.ac.uk/libkin/papers/sigmod18.pdf), formal core.

### 4.2 Unknown, absent and false require different evidence

Imieliński and Lipski study representations of incomplete information and the query-language conditions under which they support correct conclusions. Correlations between unknown values matter when operations are composed. Their modeled unknown-but-applicable values should not be generalized into a universal interpretation of every SQL `NULL`, missing document or unavailable source. [SRC-DB-05](https://www.inf.unibz.it/~nutt/Teaching/FDBs1718/FDBsPapers/imielinskiLipski-JACM-84.pdf), introduction and representation-systems setup.

Reiter's closed-world rule instead licenses certain negative inferences from failure to derive corresponding positive facts. The received abstract also distinguishes cases in which this can produce inconsistency. That is an explicit reasoning assumption, not a fact that all data collections are complete. [SRC-DB-06](https://www.cs.ubc.ca/tr/1977/tr-77-16), abstract only.

In DB-CASE-05, an unknown amount has two explicitly admitted completions, 0 and 10. The question is whether it exceeds 5. One completion says no and one says yes. The supplied evidence entails neither answer, so the world proposition has epistemic status `UNKNOWN`. A separate asserted warrant that the evidence entails the negative answer has status `FAIL`, because the permitted value 10 contradicts that entailment claim. Neither result says that no amount exists. This is a finite possible-world calculation, not an experiment on an SQL engine.

**DB-05 admits locally justified closed-world reasoning and rejects an unqualified absence-to-false implication.** A complete register for a precisely bounded population and period can support a negative answer cheaply. An incomplete search over an open corpus cannot acquire the same warrant merely because it returns no rows. Coverage, query scope and access have to travel with the answer.

### 4.3 Structural consistency does not establish worldly truth

**DB-02 is a boundary on the meaning of integrity.** Keys, types and constraints define which states are admissible under a supplied theory. They cannot establish facts that the theory does not encode or verify. An incorrect date can be a perfectly valid date; an outdated observation can satisfy every database constraint; two sources can each be internally consistent yet conflict when combined.

Arenas, Bertossi and Chomicki make the last situation productive by defining answers invariant across specified minimal repairs. Such an answer is robust under that constraint and repair policy. A different policy can select a different set of admissible repairs. This is useful formal robustness, but it is not a discovery procedure for external truth. [SRC-DB-18](https://marceloarenas.cl/publications/pods99.pdf), introduction and §2.

The constructive consequence is to retain integrity checks with their actual scope and separately receive the empirical, historical or authoritative evidence needed for an external assertion. The adverse inference is not repaired by adding more constraint machinery when the missing premise is outside that machinery.

## 5. State, time and schema change

### 5.1 Transaction correctness is a family of obligations

Gray frames a transaction as a constrained transformation of state, with atomicity and durability among its central properties. ARIES supplies a particular logged recovery method, including repeating history before undoing loser transactions. Berenson and colleagues show why isolation terminology and snapshot behavior need careful schedule-level interpretation. The sources concern different obligations; they should not be collapsed into “the database is consistent.” [SRC-DB-08](https://web.stanford.edu/class/archive/cs/cs240/cs240.1236/old/sp2014/readings/Gray81.pdf), opening model; [SRC-DB-09](https://www.cs.cmu.edu/~15849g/readings/mohan92.pdf), abstract/opening; [SRC-DB-07](https://web.stanford.edu/class/cs345d-01/rl/SQL-isolation-critique.pdf), isolation and A5B discussion.

DB-CASE-06 uses two on-call flags and the invariant that at least one person remains on call. Both transactions read the initial state, see the other person on call and clear their own flag. The writes touch different rows, so a write-conflict-only rule permits both. The final state has neither person on call. A sequential guarded control retains one. This is an analytical schedule, not a claim about a particular engine's current isolation setting.

**DB-06 therefore distinguishes visibility, application invariants, atomic transition, serialization and recovery.** A coherent snapshot can be valuable while insufficient for a cross-row invariant. A recovered state can accurately preserve an originally false assertion. A single immutable read may need none of the coordination mechanisms required by a concurrent update workload.

### 5.2 When recorded and when valid are different questions

Snodgrass and Ahn explicitly distinguish transaction time, when information was stored, from valid time, when the modeled relationship held. Their examples separate prior stored beliefs from a later correction of the historical account. Keeping one time axis does not make the other recoverable. [SRC-DB-10](https://www2.cs.arizona.edu/~rts/pubs/Computer.pdf), taxonomy pp.35–37.

**DB-07 extends this distinction analytically to evidence joins.** In DB-CASE-01, a stored test result correctly records `PASS` for release 1. A requirement applies to release 2. A name-only join produces one row that can be misread as a release-2 pass. A context-qualified join produces no applicable observation. Nothing has made the release-1 record false; the release-2 claim remains unknown from the supplied evidence.

Exact version equality is one possible compatibility rule, not the only one. A justified migration or invariance argument might permit an observation to transfer across versions. Such a rule needs its own evidence. A timestamp, digest or matching entity label is not a substitute for that argument.

### 5.3 A schema transformation can preserve values and lose answers

PRISM studies controlled schema modification and includes operations without an ordinary inverse. Its merge example uses additional provenance information and a carefully chosen reconstruction to handle a specific loss. The mechanism is useful precisely because syntax-level conversion alone does not preserve every earlier query. [SRC-DB-11](https://web.cs.ucla.edu/~zaniolo/papers/prism-vldb2008-cameraready.pdf), introduction and §4.2.2.

DB-CASE-11 makes the loss elementary. In one source state, the left table contains `x`; in another, only the right table contains `x`. Set union produces `{x}` in both. The merged output cannot answer “did the left source assert x?” An origin tag can preserve that question. If only union membership matters, retaining the tag may be unnecessary.

**DB-08 is thus preservation relative to a declared question family.** It permits retaining a small original and a schema note, maintaining residual information, preserving an inverse, or explicitly proposing a narrower preservation promise. Honest disclosure of loss cannot make preservation of an originally required question pass. A separately declared narrower target can be evaluated on its own terms. This rejects automatic full semantic preservation from successful parsing or byte survival without confusing fidelity with truthful limitation reporting.

## 6. Provenance: explanation, algebra and its limits

### 6.1 Different explanations need different artifacts

Buneman, Khanna and Tan distinguish why-provenance from where-provenance: supporting input witnesses and origins of copied values answer different questions. The received discussion also warns that provenance for existing view tuples is easier than full view maintenance, which must account for new tuples and reconstruction after change. [SRC-DB-12](https://www.pure.ed.ac.uk/ws/files/16509989/Why_and_Where_A_Characterization_of_Data_Provenance.pdf), opening pp.1–3.

Green, Karvounarakis and Tannen provide a semiring framework in which alternative derivations combine additively and joint contributions multiplicatively. Their valuation theorem for positive relational algebra explains how one symbolic derivation can be interpreted in different annotation structures. The theorem's operator and algebra assumptions are part of its content. [SRC-DB-13](https://web.cs.ucdavis.edu/~green/papers/pods07.pdf), Theorem 4.3.

**DB-09 retains the typed artifact.** A locator says where to inspect a source. A witness set says which input tuples support a result under a specified definition. A derivational polynomial records combinations and multiplicity. An update-dependency specification says which changes can affect an output. These can be connected by justified transformations, but a field called “provenance” does not make them identical.

The distinction also limits evidence confidence. In DB-CASE-07, two displayed derivations both depend on one event `x` with probability 0.8. Treating them as independent confirmations yields 0.96; the shared-event model still yields 0.8. **DB-15** preserves this dependence boundary. Dalvi and Suciu likewise show why derived tuple probabilities need care even when base tuples are independent. A lineage artifact helps identify dependence but does not supply calibrated probabilities or a general theory of human trust. [SRC-DB-25](https://homes.cs.washington.edu/~suciu/tech-report-vldb2004.pdf), §§1–2.

### 6.2 Difference and aggregation are substantive extensions

Amsterdamer, Deutch and Tannen analyze identities expected of difference and show that a desired distributive law fails for several useful annotation structures. The result concerns a package of algebraic requirements; it does not prove that every provenance system with negation is impossible. [SRC-DB-14](https://www.usenix.org/legacy/event/tapp11/tech/final_files/Amsterdamer.pdf), §3, particularly Proposition 3.4 and examples.

Their aggregate work introduces provenance into the computation of values, rather than annotating output tuples alone. Its construction uses commutative associative aggregation assumptions and semimodule/tensor expressions. Those assumptions explain why the aggregate's meaning can be propagated; they do not hold merely because a software function is named `aggregate`. [SRC-DB-15](https://arxiv.org/html/1101.1110v1), introduction and aggregate construction.

**DB-10 therefore requires the operator laws to accompany the guarantee.** A numerical sum and a natural-language summary can both reduce a collection to one output, but that shared shape is not an algebraic proof. Reordering or regrouping a summary may alter what survives. The commission ran no LLM associativity experiment, so this remains a testable condition rather than an observed model defect. A direct exact computation over a small input list is a legitimate cheaper control when it answers the required question.

## 7. Integration and maintained views

### 7.1 Mapping semantics determine what an integrated answer means

Lenzerini's integration framework makes the global schema, sources and mapping explicit. The sound/complete/exact distinction concerns which inclusions or equalities are asserted between source extensions and the corresponding modeled views. The absence of a tuple from a sound but incomplete source does not support the same inference as absence from an adequate complete one. [SRC-DB-16](https://www.cin.ufpe.br/~if696/referencias/integracao/DI%20A%20Theoretical%20Perspective-Lenzerini-survey-pods2002.pdf), mapping semantics.

Fagin and colleagues make data exchange similarly precise through solutions and universal solutions. For unions of conjunctive queries, their Proposition 4.2 characterizes certain constant answers through a universal solution. The following results give tractability conditions and exhibit a boundary when inequalities are admitted. The inquiry inspected both the positive proposition and the nearby adverse extension. [SRC-DB-17](https://s3.us.cloud-object-storage.appdomain.cloud/res-files/500-tcs05.pdf), Proposition 4.2, Corollary 4.3 and Proposition 4.4.

**DB-11 does not conflate universal solutions with repairs.** One quantifies over targets satisfying a mapping; the other quantifies over modifications satisfying a constraint/repair policy. Both are useful ways to define robustness, but they have different admissible-instance sets. Neither decides the external authority of a source. For a small conflict, reading the two original passages and preserving their disagreement can be more informative than constructing an integrated answer that conceals the policy choice.

### 7.2 A view can be maintained cheaply only with the right changes

DBToaster's mechanism materializes delta queries and, where appropriate, deltas of those deltas. Its illustrative examples turn repeated work into small updates of auxiliary state. The received scope and cost discussion make clear that query fragments, materialized state and workload matter. [SRC-DB-19](https://www.vldb.org/pvldb/vol5/p968_yanifahmad_vldb2012.pdf), §1 examples and materialization discussion.

DB-CASE-09 gives an original small control: six values are grouped into three sums. One supplied change from 10 to 15 updates the affected group by 5. Its result exactly matches direct recomputation, with one group update versus six row visits in the declared toy model. Those are operation counts, not measured elapsed time, tokens or money. The initial map, complete change observation and continued maintenance are costs. For one query, direct recomputation can be preferable.

DB-CASE-08 exposes the converse danger. Let `R={a}`, `S={}` and query `R EXCEPT S`. The current answer `a` has an existing positive witness in `R`. Inserting `a` into `S` removes the answer, even though the inserted tuple could not have appeared in the old witness set. A relation/predicate dependency or equivalent delta semantics can detect the change. An existing-witness-only invalidation rule cannot.

DB-CASE-12 separates answer equality from support equality: `[10,20]` and `[15,15]` have the same sum, but different input contributions. If the consumer needs only the numerical answer, the equality may suffice. If the consumer needs the current warrant, a refreshed support record matters. **DB-12** consequently distinguishes maintenance of values, explanations and applicability. It rejects the universal claim that any one of these artifacts automatically maintains the others.

## 8. Optimization and the current semantic-query frontier

### 8.1 Physical optimization has a bounded objective

Selinger and colleagues organize access-path selection around alternatives and estimated costs. The mathematical minimum of an estimate is not a guarantee about actual execution cost outside the considered space. Leis and colleagues later isolate optimizer components with the Join Order Benchmark, finding substantial estimation problems in their tested workload. That empirical critique is informative but does not rank contemporary products. [SRC-DB-20](https://web.eecs.umich.edu/~michjc/eecs584/Papers/selinger_1979.pdf), opening architecture; [SRC-DB-21](https://ir.cwi.nl/pub/24379/24379D.pdf), introduction/methodology scope.

Learned index structures supply a useful distinction. A learned model may predict a physical location while a search correction restores the required access behavior; an overflow structure can protect the specified false-negative property in the studied existence-index construction. Learning in physical access is therefore different from letting a model decide whether an assertion is semantically true. [SRC-DB-26](https://arxiv.org/html/1712.01208v3), §§2, 3.4 and 5.1.

**DB-13 asks for the whole cost horizon:** preparation, query execution, updating, retained state, calibration, validation, retries and eventual disposal. The direct-read or simple-scan control belongs in the plan space. A sophisticated plan can be correct yet have no net benefit for the actual task.

### 8.2 Current frameworks change the cost problem and the guarantee

The 2025–26 primary-source pass found materially distinct approaches rather than one settled architecture:

| Received source | Mechanism relevant to A1 | Scientific ceiling |
|---|---|---|
| LOTUS, 2025 | Declarative semantic operators and optimizations relative to a specified reference algorithm | Reference agreement is not external factual truth; aggregation/order assumptions remain explicit. |
| Abacus, 2026 | Sampling and multiobjective physical-plan selection using estimated quality, cost and latency | Its operator-independence model does not capture all upstream/downstream interactions. |
| SemBench v2, 2026 | Common semantic-query workloads and quality/cost/latency evaluation | Results are system/model/workload snapshots; some controls differ across engines and some authors/data are shared with systems papers. |
| Sema v1, 2026 | SQL-engine integration and adaptive query execution for semantic operators | Only the primary abstract was received; comparative performance claims are not adopted. |

LOTUS defines correct optimization statistically **with respect to a reference algorithm**. That reference specifies a model and its invocation pattern. Abacus explicitly acknowledges that an upstream summary can affect the quality of a downstream filter, outside its simplifying independent-operator cost model. SemBench's received setup documents substantial experimental resource costs and differences in controllable settings. These points constrain transfer; they do not erase the systems' constructive mechanisms. [SRC-DB-27](https://www.vldb.org/pvldb/vol18/p4171-patel.pdf), §§2.2–2.4; [SRC-DB-28](https://www.vldb.org/pvldb/vol19/p1060-russo.pdf), §2.3; [SRC-DB-29](https://arxiv.org/html/2511.01716v2), §§5.1–5.2; [SRC-DB-30](https://arxiv.org/abs/2603.11622), abstract.

**DB-14 separates reference-relative approximation, task correctness and final-pipeline quality.** A reference can share a systematic error with its optimized substitute. A good local filter can face a shifted input distribution after an upstream transformation. A model/prompt/provider change can invalidate calibration. A research benchmark can show useful potential while leaving actual workload benefit unevaluated.

The October 2026 “Same Query, Different Answer” lead was searched and its primary abstract/PDF routes attempted, but primary text was not recovered. Its reported numerical claims are not used. This access gap limits claims of comprehensive current-frontier reception. It does not require treating repeated-run uncertainty as nonexistent: the received benchmark methods already make evaluation scope and control differences material.

## 9. A scoped analytical challenge to Pareto composition

Abacus Equation (1) models total cost by summation, quality by multiplication and latency by the maximum sum along any path. Its Theorem 3.1 states that, under its operator-independence assumptions, every subplan of a Pareto-optimal physical plan is Pareto-optimal. The proof's critical step promotes strict improvement in a subplan to strict improvement of the entire plan. [SRC-DB-28](https://www.vldb.org/pvldb/vol19/p1060-russo.pdf), §2.3 Equation (1) and §3.2.

The following is an **author-constructed counterexample under ordinary weak-all/strict-one Pareto dominance and a branching plan allowed by the stated max-path model**. All operators are independent. There are two parallel branches followed by one common join:

| Operator | Quality, maximize | Cost, minimize | Latency, minimize |
|---|---:|---:|---:|
| A | 1 | 1 | 10 |
| B | 1 | 1 | 5 |
| B′, an alternative to B | 1 | 1 | 4 |
| Common join | 1 | 1 | 1 |

The feasible complete plans are `join(A,B)` and `join(A,B′)`. B′ strictly dominates B. Nevertheless, both complete plans have quality 1, cost 3 and latency 11. The faster B′ is on the noncritical path, so `max` absorbs its strict improvement. Both complete plans are nondominated in the supplied feasible set. Thus the first plan is Pareto-optimal while containing a dominated subplan.

The numerical witness is reproduced by DB-CASE-10. Its force is narrow and exact: independence does not imply strict sensitivity of the aggregator. It is separate from the source's acknowledged practical problem of correlated semantic operators. The witness keeps those independence assumptions intact.

A weaker proposition can still be useful. Replacing B by B′ preserves an equally good complete outcome. Under appropriate monotonicity, substitutability and feasibility assumptions, the optimizer may need only the existence of a representative whose subplans are nondominated. Preserving every Pareto-optimal plan, every frontier outcome and at least one adequate representative are different requirements. The finite witness observes the representative in this example; it is not a general proof of the replacement theorem.

If the authors intended a restricted chain plan space, strict-sensitivity assumptions, or a convention that identifies equal-metric plans as one outcome, the intended claim needs that restriction. A targeted correction search found repetitions of the theorem rather than an inspected correction; this establishes neither novelty nor the absence of an erratum. **DB-16 is retained as a bounded analytical criticism for independent examination.** No conclusion about Abacus's measured performance, implementation correctness or usefulness follows from this counterexample alone.

## 10. Operational semantics for the admitted properties

The semantic register gives each property a bearer, applicability trigger, typed inputs, output, receiver, missing-value rule, invalidation rule and evidence ceiling. Its attributes include identity/role, interpretation context, constraint theory, query collection semantics, admissible worlds, coverage, transaction model, valid/recorded time, schema transforms, typed provenance, operator laws, mappings, repair policies, update dependencies, total workload cost, reference protocols, evaluation observations, probability dependence and metric composition.

The five evaluation results have distinct meanings:

| Result | Meaning in this research |
|---|---|
| `PASS` | The stated predicate is supported for the explicitly examined bearer and scope. A finite-case pass is not a universal theorem. |
| `FAIL` | An applicable requirement is contradicted by adequate evidence or a counterexample in its asserted domain. |
| `UNKNOWN` | An applicable question lacks sufficient evidence, interpretation, coverage or decidable scope. |
| `INAPPLICABLE` | Evidence establishes that the trigger is absent for this particular use. Missing information does not suffice. |
| `NOT_EVALUATED` | The test has not been performed. Having a definition or a completed research report is not evaluation. |

Retention, applicability, evidence strength, evaluated truth, research completion and authority remain separate axes. A retained counterexample can support rejection of a universal implication. A published theorem can be well supported yet inapplicable to a proposed operator. A current source can remain unevaluated for the actual workflow. A successful finite probe confers no release authority.

Six profiles make these distinctions usable without requiring every mechanism everywhere:

| Profile | Required composition | Cheap successful outcome |
|---|---|---|
| Exact read | Identity, interpretation and query meaning; coverage only where a negative inference needs it | One applicable primary source with a precise locator. |
| Maintained view | Query semantics, coherent versions, complete admitted changes and adequate dependencies | Recompute directly when maintenance is not worthwhile. |
| Temporal record | Distinct recorded/valid time plus schema interpretation | Original record with sufficient context and a schema note. |
| Federated answer | Mapping, coverage, conflict policy and dependence | Compare the original conflicting passages openly. |
| Semantic pipeline | Versioned references, metrics, interaction checks and total cost | Direct reading and exact computation for a small task. |
| Provenance use | Explanation type, identities and supported operator algebra | A locator and explicit local derivation. |

These are A1 research profiles, not an externally standardized certification scheme. The machine-readable predicate definitions specify the conditions and the actual constructed observations. No operational profile has been marked passed merely because the research is complete.

## 11. Within-field synthesis and discriminating cases

The strongest within-field composition is a conditional one. A representation fixes identity and query meaning; a mapping and temporal/context rule determine which inputs can be combined; provenance records the appropriate explanation; maintenance observes changes under an adequate update model; cost analysis decides whether keeping the derived state is worthwhile. Failure at one interface is not repaired by excellence at an unrelated interface. An exact query over the wrong context remains inapplicable. A complete lineage of false inputs remains a lineage of false inputs. A recovered database remains subject to its original interpretive limits.

The directed relation register develops twenty-seven material within-field relations and six configurations. These are substantive mechanisms and limits, not a claim that every pair of database concepts interacts. The DB coauthor's assigned cross-constituent register covers all **704** DB↔IR and DB↔AR directed cells exactly once: **686 material conditional relations and 18 scoped negative relations**, with no missing or duplicate cells. The A1 lead owns the complete integrated eligibility and pair ledger.

The bounded DIA-02 follow-up changed two residual exclusions. DB-10 can qualify the operator-supported derivation of a query-created record or relation-evidence artifact received by AR-01; actual execution, activity mapping, actor, time, record boundary and authenticity remain independent. AR-05 can constrain feasible DB-16 plan substitutions when required context must be captured before it disappears; metrics, aggregation, dominance and the remaining substitution premises still need their own evidence. These are analytical interface corrections, with no observed archival identity result, capture deployment or optimization benefit. The complete 121-cell first reconsideration and its subsequent 20-negative state remain explicitly historical; `DIA-02-DISPOSITION.json` preserves that state and the two before/after contracts. The bounded nonauthor diagnostic and author disposition do not constitute terminal independent qualification.

The finite discriminators preserve both constructive outcomes and adverse controls:

| Case | Observed result | Scientific use |
|---|---|---|
| DB-CASE-01 | Name join finds a row; qualified context join finds no applicable row | Local truth does not imply cross-context applicability. |
| DB-CASE-02 | Identical hashes coexist with 0.010-second and 10-second interpretations | Byte identity does not fix units/schema meaning. |
| DB-CASE-03 | Dependency-supported example reconstructs; arbitrary split adds two tuples | Losslessness requires a valid condition. |
| DB-CASE-04 | Tag join gives 200; expenditure-once direct sum gives 100 | Multiplicity must match the question. |
| DB-CASE-05 | Permitted completions yield both truth values | Unknown is not false or inapplicable. |
| DB-CASE-06 | Concurrent snapshot schedule violates the invariant; sequential control preserves it | Schedule-level composition matters. |
| DB-CASE-07 | One repeated 0.8 event remains 0.8, not 0.96 | Duplicate derivations do not supply independence. |
| DB-CASE-08 | New blocker removes an answer missed by existing-witness invalidation | Future absence dependencies need explicit treatment. |
| DB-CASE-09 | Delta and direct recomputation agree; declared toy work differs | A constructive maintenance mechanism with a direct control. |
| DB-CASE-10 | Strictly better subplan leaves whole-plan metrics equal | Monotonicity is not strict sensitivity. |
| DB-CASE-11 | Distinct origin states merge to one union | Preservation depends on future questions. |
| DB-CASE-12 | Same sum, different support | Result equality and warrant equality differ. |

Every check in `probes.py` completed successfully on the supplied constructed inputs. These observations are sufficient to demonstrate the indicated possibilities or refute the indicated universal implications. They do not estimate how often such failures occur, prove that IMKE contains them, or measure a benefit from adding infrastructure.

## 12. Coverage, open questions and reentry

The developed branches cover representation alternatives; dependencies and normalization; set/bag/null and incomplete information; integrity and external truth; transaction/snapshot/recovery distinctions; temporal/context joins; schema evolution; why/where/how provenance; negative and aggregate provenance; integration/exchange/repair semantics; incremental maintenance; physical and learned access costs; contemporary semantic operators; probability dependence; compositional optimizer proof obligations; and within-field synthesis.

The scope deliberately does not supply a current product catalog, distributed-consensus design, storage-engine implementation, security architecture or full verification of every cited theorem. Those topics require different operational questions and failure models. The access register also preserves unreceived details rather than presenting an appearance of exhaustive reading.

The remaining questions are concrete. Which identity, time and context dimensions affect the actual evidence claim? Where can local completeness be established? Which future questions must a migration preserve? What future updates can change a view or its support? At what reuse rate does maintenance beat direct reading? Which semantic-operator reference errors matter to the final task? Does the optimizer theorem require every plan, every outcome, or one feasible representative? Each is linked to a specific reentry condition in the property and coverage registers.

The research is ready for A1's internal synthesis because these interfaces and their boundaries are developed. Operational evaluation remains a separate future task. Any later application should receive its actual corpus, question family, change process, reference protocol and cost observations before converting these scientific properties into a native design or benefit claim.

## Companion records

- `properties.json`: stable DB-01–DB-16 claims with full mechanisms, assumptions, costs, criticism and semantic ports.
- `semantics.json`: typed attributes, claim-specific predicates and scoped profiles.
- `candidate-history.json`: original questions/strong versions, dispositions and semantic-preserving canonical mappings.
- `sources.json`: exact received versions, inspected sections, access ceilings and source-dependence notes.
- `genealogy.json`: documented development, rival traditions and constructed connections distinguished.
- `within-field-synthesis.json`: directed mechanisms and configurations.
- `coverage.json` and `search-log.json`: branch closure/reentry, actual searches and source-access recovery.
- `probes.py` and `probe-results.json`: reproducible original finite discriminators and outputs.
- Authoring utilities are retained privately; the complete scientific registers and finite probe code are included in this edition.

## 13. W01 scientific continuation: actual optimizer inputs and admission-rule reach

D's A1-F01 finding is accepted: twelve incoming DB-16 directions had named possible interfaces without choosing an actual source-derived object and receiving operation. The corrected account is developed in `../continuation/OPTIMIZER-RECEIVING.md` and its machine-readable companion. The original Abacus counterexample, database property population, source genealogy/access ceilings, finite witnesses and narrower optional optimizer question are preserved. No new optimizer implementation or empirical efficacy claim is introduced.

The twelve source-specific constructions now identify the common task and plan, the exact source output, the receiving assessment and the result if that contribution changes or disappears. IR-03 supplies a changed query predicate that invalidates a stale cached answer; IR-04 identifies portfolio overlap that breaks a context-free component-quality assumption; IR-07 supplies a support map that distinguishes successful retrieval from a supported final output; IR-08 supplies the task-sensitive compatibility constraint. IR-09 provides a different kind of input: a coverage disposition can qualify a nondominance assertion over an examined subset only after an independently verified evidence-to-plan map. It does not change the mathematical feasible domain, remove unexamined candidates or prove a global optimum.

The archival inputs are likewise specific. AR-01 distinguishes byte-identical draft and approval occurrences; AR-02 prevents authenticity from being used as factual adequacy; AR-04 preserves source-versus-description attribution; AR-06 supplies the actual missing decoder/codebook dependency; AR-08 separates a historical approval from the current-use assessment; AR-11 identifies an omitted, attributed perspective required by the declared representation question; AR-12 distinguishes a captured historical manifestation from a rerun on changed data. Each can qualify semantic substitutability without supplying numerical metrics or proving the whole Pareto proposition. Each has a competent cheap sufficient alternative, a changed-assumption discriminator, a nontrigger and an explicit unknown boundary. All twelve retain `MATERIAL_RELATION` at those conditional scopes; this is not a quota or a universal necessity finding.

The admission-rule investigation follows the actual 121-cell historical reconsideration across its 43 families. It preserves the earlier two useful-partial-input corrections exactly, including AR-05 capture before context loss and DB-10's operator-supported derivation input to AR-01. It also supplies exact maps for nine analogous DB-10 directions in DBX-074 and DBX-151, selects the receiving contribution of each of the nine preexisting grouped DB-16 inputs, and reexamines the sixteen scoped reverse negatives. The source-to-target direction matters: a semantic requirement can qualify feasibility without making the specific max-path strictness counterexample a theorem about that source operation. Forty DB cross blocks, comprising 46 directed contracts, change in wording or receiving substance; status counts remain 686 material and 18 scoped negative within the 704-cell population. The exact before/after records and source bindings are in `../continuation/W01-RELATION-DISPOSITION.json`.

W02's final canonical IR-09/10 input/output interfaces are also propagated into all 64 DB↔IR-09/10 directions, separately from those W01 scientific changes. Those interfaces occur in 60 blocks; four affected directions overlap W01, so the actual union is 106 affected directions stored in 96 blocks. Expanding every member of these changed grouped storage records gives 279 directions, which is not a claim that all 279 operations changed. The exact receipt preserves both counts and the actual direction identities. General qualitative coverage and stopping remain usable without the finite numerical action model; forecasts already supplied in that model and its prospective activation charge do not become optimizer metrics.

The broader screen records each actual family and its scientific receiving reason; it does not infer error from relation density or manufacture a new 1,260-cell narrative. Root-owned CI formal-receiver directions are explicitly handed to the A1 lead for their own disposition and propagation. Arithmetic and set checks of the constructed examples are author evidence about those finite definitions, not new observed optimizer behavior or terminal independent review. The originating constructor now routes through the W01 successor builder so regeneration cannot silently erase these scientific changes.

<!-- SCIENTIFIC_BODY_END_cbe85f25ec1b3d7f -->
