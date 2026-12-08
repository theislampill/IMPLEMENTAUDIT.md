# A1 shared semantics — author working record

## Meaning comes before a universal schema

The composite studies distinct objects and judgments. A database tuple is a value assignment under a schema; an archival record is connected to an originating activity and documentary relations; a retrieval item is something selected for an information need. A single file can play all three roles, but equality of the file does not make the three criteria identical. These are A1 analytical distinctions, not an attempted new ontology or A2 finding.

A source object has identifiable bytes or values; an interpretation binds those values to a schema, units, vocabulary, time and purpose. A proposition says something about a subject in a context. Evidence is an observation or record used to warrant a particular proposition, through an explicitly stated inference. A query returns a value under query semantics. A retrieval procedure proposes candidates for inspection. Neither output is, by itself, authorization to act.

Use separate clocks when they matter: valid time (when a fact is asserted to hold), transaction/system time (when it is represented as committed), observation time (when an instrument or person observed it), and access time (when this researcher received it). Timestamp equality alone does not establish comparable contexts or clocks.

## Separate state axes

- **Research:** NOT_YET_INVESTIGATED, ACTIVE, SUFFICIENTLY_RESOLVED_AT_SCOPE, EXAMINED_UNRESOLVED, BLOCKED_SOURCE. This describes inquiry performed, not truth.
- **Retention:** RETAINED, REFINED, DOMAIN_BOUND, REJECTED, SUPERSEDED, ALIAS, CONTESTED, UNRESOLVED. Rejected universal statements retain their useful counterexample and narrower content.
- **Applicability:** APPLICABLE, INAPPLICABLE, UNKNOWN. Unknown applicability is not silently discarded as inapplicable.
- **Evidence:** sufficient for a specified assessment; limited; inaccessible; not observed. Evidence kinds (formal, analytical, empirical, historical, normative) are not averaged into one score.
- **Evaluation:** PASS, FAIL, UNKNOWN, INAPPLICABLE, NOT_EVALUATED. PASS means the named predicate on the declared subject meets its criterion, never general scientific acceptance. Untriggered cases are INAPPLICABLE, not PASS. A formal universal that has a counterexample is false even if a narrower successor is retained.
- **Authority:** this packet authorizes no operational effect. Historical authority and current applicable authority are different attributes.
- **Delivery/review:** author freeze, author delivery, independent qualification, downstream receiving and engineering acceptance are distinct.

## Required receiver profiles

A useful interpretation profile binds `(object/version, schema or vocabulary, units, intended question, temporal scope, receiver knowledge, source coverage, uncertainty)`. Omitted fields are explicitly unknown, irrelevant to the named question, or supplied by a linked source; an empty string is not proof of sufficiency.

A retrieval profile binds `(information need, candidate population/version, query or interaction rule, judgment dimensions, selection budget, unknown policy, stopping rule, actual answer-use operation)`. Topic similarity, usefulness, truth, current authority and applicability remain separate judgments.

A preservation profile binds `(record and originating activity, documentary context, selected future questions/community, representation dependencies, appraisal losses, migration policy, retained adverse/superseded context)`. A representation can be adequate for one receiver and inadequate for another without either being defective in all contexts.

A derivation profile binds `(input versions, operation and its semantics, positive and negative dependencies, schema/consumer dependencies, result, refresh/change policy)`. Runtime input witnesses answer a different question from an exhaustive dependency set over all permitted future edits.

## Analytical criteria being investigated

**Question-relative preservation.** Let a history be `h`, a preservation transform be `p`, and a declared family of questions be `F`. On a declared domain `H`, a decoder for every `f ∈ F` exists only if `p(h1)=p(h2)` implies `f(h1)=f(h2)` for all `h1,h2 ∈ H`. A single colliding pair with different answers refutes sufficiency. Exhaustive finite checking supports only the enumerated domain; an argument for a model class requires its assumptions. This is an elementary information-loss argument and a direct instance of view determinacy, not a new scientific discovery or a claim that unknown future queries can be preserved minimally. Nash, Segoufin and Vianu (2010), *Views and Queries: Determinacy and Rewriting*, §1 pp.21:2–5, distinguishes information-theoretic determination from an effective rewriting in a particular language (https://dbucsd.github.io/paperpdfs/2010_3.pdf; DOI 10.1145/1806907.1806913). A decoder existing as a mathematical function does not establish an economical receiving procedure; both are investigated separately.

**Selection order.** For a fixed ranking of corpus `C`, `top_k(filter_applicable(C))` need not equal `filter_applicable(top_k(C))`. The second procedure can return no useful item although one exists below the cutoff. It can be repaired by refill or an adequate full scan; prefiltering is not universally superior, because applicability may be unknown or misclassified. This is a noncommutation argument at a fixed corpus/budget, not evidence about any current language model.

**Refresh sufficiency.** A dependency representation is sufficient for a query and edit class only if all edits classified as irrelevant preserve the answer under the fixed interpretation. A stored positive witness need not capture future inserts affecting a negated condition, new maxima or better-ranked candidates. A schema or receiver change can require reinterpretation even when content bytes do not change. Recomputing a small query is the default sufficient alternative when maintaining richer dependencies costs more.

**Joint support.** Authenticity, correct query evaluation, retrieval relevance and intelligibility can coexist while the external proposition remains false. A jointly applicable configuration must identify external observations and inference premises when it claims external truth. This does not make provenance, correct derivation or retrieval valueless; each contributes a narrower capability.

These criteria are bound to the canonical claims, scientific sources and performed discriminators in the constituent and internal-synthesis records. They are not conclusions about an uninspected native IMPLEMENTAUDIT consumer or the separate S programme.

## Economical inquiry in the corrected successor

The qualitative IR-09/10 contribution can be a specific missing dependency, a discriminating question, a scoped stopping decision or a reopening route. It does not require numerical forecasts. The separately developed finite D/T/stop mechanism binds a fixed task, candidate actions, prior, utilities, signal likelihoods, prospective costs and remaining horizon. Its competent posterior-aware comparison table produces the same choices as its general finite policy evaluator. The result establishes a bounded analytical comparison, not empirical superiority or a general search optimum.

A known preparation charge `h` is prospective activation cost paid only if inquiry D or T is selected, with comparison forecasts already supplied. The model does not estimate the cost of obtaining unknown forecasts. Missing required premises produce an examined `UNKNOWN` without an invented policy; an admissible range that reverses the first-action ranking produces no uniquely justified choice. A received observation can update the remaining decision only under its stated condition/version; stale or missing condition bindings are not silently treated as current evidence. Serialized receipt demonstrates the stated finite branch operation, not source authentication or a live retrieval service. The full assumptions, cheap comparator, changed-assumption cases and limits are in `../continuation/INQUIRY-DECISION-MECHANISM.md`.
