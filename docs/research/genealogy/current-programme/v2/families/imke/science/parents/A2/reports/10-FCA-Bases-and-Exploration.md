# FCA implication bases, exploration and actual receiving operations

**A2 substantive continuation, 6 December 2026.** This is author development under A2-W01, with concrete inputs for W03/W04. It is not independent scientific qualification. The frozen v1 science and D’s evidence remain untouched. The executable subject is `experiments/fca_basis/fixture.json`, `experiments/fca_basis/run_fca.py` and `experiments/fca_basis/results.json`; structured receiving contracts and integration proposals accompany this report.

## 1. Finding and disposition

D’s developmental objection is accepted. The earlier FCA account correctly distinguished contextual validity, external warrant, incomplete incidence, scaling and stability. Those results did not finish the commissioned implication-basis and exploration operation. A discussion of the full lattice versus a few table rows was also too narrow: a basis, its evaluator, its preparation and the actual workload are separate choices.

The continuation supplies an exact finite incidence context; independently extracted canonical and direct bases; six evaluator/control choices; a real implication-oracle interaction; unknown and changed-context behavior; and a concrete graph-predicate receiving map. The mathematical mechanism is completed at this declared scope. Human reliability, wall-clock advantage and external practical benefit remain unmeasured.

D’s finite discriminator is preserved exactly: its three-rule Duquenne–Guigues (DG) basis fails a **simultaneous** single consequence round for `ac` and `bc`, while its four-rule canonical direct unit basis (CDUB) succeeds. Further analysis finds that two of the six sequential orders of the compact basis compute all sixteen closures in one in-place sweep. D already warned that order and workload matter; this is development of that warning, not a refutation of D’s actual conclusion. It would refute a stronger inference that the extra direct rule necessarily reduces total execution cost.

The actual exploration control is equally consequential: a bundled-question controller and a competent unit-consequent controller both need seven oracle calls on identical information. No superiority in question count is established. One named implication needs only one oracle call; a complete theory is a different required output.

## 2. Exact scientific operation

Let a context be `K=(G,M,I)`, with finite, explicitly interpreted attributes `M`. Each object `g` has row `r_g⊆M`. For a seed `X⊆M`, the incidence closure is

\[
C_K(X)=\bigcap\{r_g:X\subseteq r_g\},
\]

where the intersection of an empty family is `M`. Thus `X→Y` holds in this context exactly when `Y⊆C_K(X)`. Empty support gives a logically valid implication without an existence witness or empirical support. Closure and nonempty extent must be available separately to downstream users.

The required input is more than a binary table:

| Input | Type and role |
|---|---|
| Vocabulary | Attribute identifiers, predicate meanings and semantic version. The learner cannot ask about an unspecified attribute. |
| Universe | Exact finite object population, or a declared larger intended population to which an oracle answers. These are different evidence regimes. |
| Incidence | Complete rows, or known-positive/known-negative/unknown cells with admissible completion constraints. |
| Background | Implications already warranted in that universe, with version and evidence. A statistical sample pattern is not automatically background truth. |
| Task | One implication, arbitrary closure queries, a complete equivalent theory, or exploratory questions. |
| Evaluation | Basis representation, rule order when necessary, closure algorithm, preparation state and invalidation rules. |
| Oracle contract | Valid, actual counterexample, or unknown; object identity and proof/observation provenance; a conflict policy. |
| Cost account | Setup, query processing, answer acquisition, counterexample validation, storage and subsequent correction are separate dimensions. |

A basis is a rule set whose consequence closure equals the context closure on every seed in the claimed domain. Our finite certificates enumerate every seed. This is a complete finite check, not statistical generalization. For a larger vocabulary, exhaustive construction and certification may be prohibitive; the demonstrator is deliberately transparent rather than proposed as a production extractor.

### Source-grounded alternatives

Baixeries and Napoli’s arXiv v2 distinguishes minimum rule count, order-independent direct consequence and ordered-direct evaluation. It studies Closure, LinClosure and WildClosure with different bases. Its D-basis account requires a standard closure; the experimental contexts are reduced and clarified. Reported timing assumes a fixed base, excludes constant index construction and precomputed binary closure, and includes per-query counter updates. These boundaries prevent importing a universal or changing-context performance ranking. The full final journal text was not received; theory here is pinned to v2. [SRC-FCA-11, §§2–6.4; primary PDF](https://arxiv.org/pdf/2404.12229), [journal identity](https://doi.org/10.1016/j.ijar.2025.109509).

We use the following operational distinctions in our own construction:

* **Minimal basis:** minimizes the number of implications among equivalent bases under the relevant definition. It does not thereby minimize literal count, index work, rounds or expert difficulty.
* **Direct basis:** one operator `ΠΣ(X)=X∪⋃{B:A→B∈Σ, A⊆X}` reaches closure using the original seed in every premise test.
* **Ordered-direct evaluation:** process implications in a suitable order, immediately adding each conclusion to the set used by later premise tests. Order is part of the contract.
* **Indexed agenda:** store which rules mention each antecedent attribute and count unprocessed antecedent members. Newly derived attributes activate relevant rules. Index construction and counter reset are real work.
* **Direct table:** answer from the complete incidence rows; it requires no extracted theory. At this tiny scope, precomputing a sixteen-entry closure lookup table is another sufficient control.

These options preserve the same logical answers when their own contracts hold. None independently establishes the vocabulary’s adequacy.

## 3. Incidence-derived basis construction

### 3.1 Exact input and output

`CASE-FCA-V2-01` independently reconstructs the closure system in D’s example from the following **supplied incidence rows**, not by returning consequences of D’s rules as the learner’s answer mechanism. The symbols are finite column predicates; no empirical meaning is invented for them.

| Object ID | a | b | c | d |
|---|---:|---:|---:|---:|
| u0 | 0 | 0 | 0 | 0 |
| u_c | 0 | 0 | 1 | 0 |
| u_d | 0 | 0 | 0 | 1 |
| u_ab | 1 | 1 | 0 | 0 |
| u_cd | 0 | 0 | 1 | 1 |
| u_abd | 1 | 1 | 0 | 1 |
| u_abcd | 1 | 1 | 1 | 1 |

Row intersections yield the same sixteen seed closures as D’s separately supplied theory `{a→b,b→a,ac→d}`. The seven rows are precisely its closed valuations. That equality is independently checked; the initial learning input is still only the two rows specified in §4 plus valid background.

The extraction enumerates pseudo-intents in subset-compatible order and minimal antecedents for each missing attribute. It produces:

\[
\Sigma_{DG}=\{a\to b,\ b\to a,\ abc\to d\},
\]

\[
\Sigma_{CDUB}=\{a\to b,\ b\to a,\ ac\to d,\ bc\to d\}.
\]

The compact basis contains three rules and eight literal occurrences; the direct unit basis contains four rules and ten literal occurrences. All sixteen closures agree under complete evaluation.

There is a simple independent lower-bound argument for this fixture. Producing `b` from `a` and `a` from `b` needs two different productive rules; neither seed has `c` or `d`, and the empty closure is empty. Producing `d` from `ac` requires another rule. Three rules therefore suffice and are necessary. Direct one-round evaluation additionally needs a rule enabled by `ac` and a rule enabled by `bc` that derives `d`; neither singleton nor `c` alone entails `d`. This explains the fourth direct rule without treating redundancy as an error.

For seed `ac`, the simultaneous compact round adds `b`, giving `abc`; a second round adds `d`. The sequential order `a→b`, `b→a`, `abc→d` instead adds `b` early enough for the last rule to fire. For `bc`, the second rule supplies `a`. Placing `abc→d` first fails on both seeds. Exhaustively checking the six orders finds exactly two universally successful ones: the two singleton rules may exchange places, but the nonlinear rule must follow both.

This is an exact property of this compact basis. It is not a claim that every DG basis has a suitable single-pass order. Moreover, `C(a)=C(b)=ab`, so this example fails the distinct singleton closures in the received D-basis standardness condition. We do not relabel it a D-basis.

### 3.2 Ordered-direct source example received independently

The source’s Example 5.1 supplies `d→c, bc→a, ad→b, ab→c, bc→d, ab→d`. Our separate finite check confirms its original-seed round on `bd` returns `bcd`, while the displayed in-place order returns `abcd`. Binary preclosure followed by a simultaneous round also returns every correct closure. All sixteen seeds and the example’s standardness conditions are checked. This receives the actual ordered-direct issue without implementing a general D-basis generator or importing its theorem to the nonstandard main fixture. [SRC-FCA-11, §5.1, Example 5.1](https://arxiv.org/pdf/2404.12229).

### 3.3 Workloads and costs

The following are exact operation counts from `experiments/fca_basis/results.json`. A row test, a premise test, a queue operation and a lookup are different units. They are not timings and are not added into a fabricated scalar cost.

| Evaluator | One `ac` query | All sixteen seeds once | `ac`,`bc`, fifty times each |
|---|---:|---:|---:|
| Complete row scan | 7 row tests; 1 intersection | 112 row tests; 37 intersections | 700 row tests; 100 intersections |
| Compact simultaneous fixed point | 9 premise tests; 3 rounds | 81 premise tests; 27 rounds | 900 premise tests; 300 rounds |
| Verified compact sequential order | 3 premise tests; 1 sweep | 48 premise tests; 16 sweeps | 300 premise tests; 100 sweeps |
| Direct unit simultaneous round | 4 premise tests | 64 premise tests | 400 premise tests |
| Compact indexed agenda | 3 counter initializations; 5 links visited; 4 attribute pops | 48 counter initializations; 56 links; 43 pops | 300 counter initializations; 500 links; 400 pops |
| Precomputed closure table | 1 lookup | 16 lookups | 100 lookups |

The fixed-point evaluator includes its final unchanged round; one should not compare its three loop rounds for `ac` with a statement that two rounds add consequences. Complete operation vectors, including head unions, are retained in the JSON.

Preparation is not free. The shared sixteen-closure extraction table costs 112 row tests and 37 intersections. DG extraction then examines sixteen candidates and twelve prior-pseudo-intent checks. Direct-unit extraction examines 64 attribute/candidate pairs and nineteen immediate-predecessor checks. The agenda adds three rule records and five index links. The actual exhaustive order certification examines six orders on sixteen seeds, totaling 288 premise tests. A handwritten proof of the selected order can replace that finite certification, but its cost must not be silently credited as zero empirical labor. The complete lookup table stores sixteen results and requires the same initial closure computation; its exponential storage ceiling is clear.

The practical conclusion is bounded. A single query on the received seven-row context is already adequately answered by a table scan. Repeated queries can reuse a basis, index or table, but these counts supply no measured break-even point. On this fixture a properly ordered compact evaluator uses fewer premise tests than the direct unit evaluator; it also performs different head operations and has an ordering obligation. The agenda’s generic benefit of avoiding irrelevant rules is real as a mechanism, but this tiny workload does not establish a cost advantage. No full-lattice construction is necessary for any of these answers.

## 4. Actual exploration and a sufficient control

### 4.1 What is learned

`CASE-FCA-V2-02` starts with the fixed vocabulary `{a,b,c,d}`, known-valid background `a→b`, and observed rows `u0` and `u_abcd`. The intended universe is exactly the seven-row context above, hidden from the controller behind a deterministic oracle. That oracle tests the supplied universe and returns the first actual contradicting row in the stated fixture order, or a valid answer if none exists. This is a complete finite oracle, not a model of an omniscient human.

Felde and Stumme’s inspected exploration account fixes the attribute language and requires universe-consistent acceptances and admissible counterexamples. Its unknown treatment distinguishes actual examples from fictitious bookkeeping objects; the latter are outside the universe. The present demonstrator instead pauses on unknown and returns an incomplete result. It does not claim the source’s stronger maximal-information completion behavior. [SRC-FCA-02, §3.5, steps E1–E4 and Fact 3.28](https://arxiv.org/pdf/1908.08740).

The controller maintains valid theory `L` and actual examples `E`. It enumerates subsets in increasing cardinality, then bit-mask order. For each `L`-closed subset `X`, it computes the current example closure. If `C_E(X)≠X`, it asks `X→C_E(X)\X`. An acceptance extends `L`; a rejection must add an actual row containing the premise and missing a consequent. Known examples are therefore reused to prevent repeated questions already refuted. Background entailment prevents questions already answered by the accepted theory.

This is an authored finite exhaustive controller, not a claimed implementation of NextClosure or a scalable replacement for established exploration software. Its correctness follows from an explicit invariant:

\[
C_L(X)\subseteq C_U(X)\subseteq C_E(X).
\]

When every `L`-closed set `X` is closed in the example context, take any seed `A` and put `X=C_L(A)`. Validity gives `X⊆C_U(A)`, while `C_U(A)⊆C_U(X)⊆C_E(X)=X`; hence both closures are equal. An accepted nonentailed rule or a new actual counterexample makes progress in a finite space. This termination argument assumes a total consistent oracle; it is deliberately not invoked for unknown answers.

### 4.2 Exact transcript

| Step | Question | Answer | Material state change |
|---|---|---|---|
| 1 | `b→acd` | Counterexample `u_ab` | Add row `ab`; do not negate each consequent separately. |
| 2 | `b→a` | Valid | Add the reverse equivalence. |
| 3 | `c→abd` | Counterexample `u_c` | Add row `c`. |
| 4 | `d→abc` | Counterexample `u_d` | Add row `d`. |
| 5 | `cd→ab` | Counterexample `u_cd` | Add row `cd`. |
| 6 | `abc→d` | Valid | Add the nonlinear implication. |
| 7 | `abd→c` | Counterexample `u_abd` | Add row `abd`. |

The final accepted theory, including background, is exactly the three-rule DG basis. The example set has now received every object of this small universe. Equality with incidence closure is checked on all sixteen seeds. The two accepted implications were previously unknown to the controller, so this is actual implication discovery over a supplied language. The background implication was supplied, and no new attribute was discovered.

The competent unit-consequent control uses the same subset ordering, accepted theory, example closure, oracle, initial rows and required complete-theory output. It asks only the first unresolved consequent of each candidate instead of bundling all of them. Its sequence is `b→a`, `c→a`, `d→a`, `ab→c`, `cd→a`, `abc→d`, `abd→c`. It also asks seven questions, accepts two implications and receives five actual counterexamples. Both require 34 oracle row-validity tests under the specified oracle. Bundling has no question-count gain here. Local candidate and example-scan counts differ slightly, but do not measure expert work.

This is a credible sufficient comparator because it reuses background and counterexamples and seeks the same complete result. It is not a strawman that asks every syntactically possible implication. For the different task “decide `abc→d` only,” one oracle call is sufficient; learning the complete theory would be unnecessary overhead.

### 4.3 Unknown, conflict and counterexample validation

The unknown run follows the first rejection, then abstains on `b→a`. It returns the background theory, three actual examples and the unresolved question. It adds neither an implication nor a fabricated object. Its theory differs from the intended universe on some seeds, and the result explicitly says `partial_unknown`. Resuming the same state with the complete oracle asks six further questions and reaches the complete result; earlier accepted facts and real examples are preserved.

A counterexample must belong to the intended scope, contain every antecedent attribute and have at least one known-negative consequent. A partial row with unknown antecedent membership is not yet a refutation. A new row contradicting previously warranted same-universe background is a conflict requiring evidence correction or scope revision; it is not an ordinary harmless learner update. The executable oracle checks compatibility of every returned row with the accepted theory. General noisy, mistaken or conflicting experts remain outside the demonstration.

## 5. Changed context, selective reuse and language changes

`CASE-FCA-V2-03` changes the intended finite universe explicitly from `K1` to `K2` by adding actual object `u_abc={a,b,c}`. It preserves the old seven rows, column meanings and identities. The old `abc→d` certificate is now false; `a→b` and `b→a` survive. Both newly extracted bases reduce to those two rules.

This is a **change of the certified universe**, not a later contradictory answer from the truthful complete oracle on the original fixed universe. That oracle could not truthfully accept `abc→d` in `K1` and then produce `u_abc` as a member of the same `K1`. The original acceptance remains valid at its original scope; reuse at `K2` is what fails.

For an unchanged vocabulary and one added complete row `r`, the exact update is

\[
C_{K+r}(X)=
\begin{cases}
C_K(X)\cap r,&X\subseteq r,\\
C_K(X),&X\nsubseteq r.
\end{cases}
\]

This follows directly by adding one term to the defining intersection precisely when the new object belongs to the seed’s extent. The implementation checks the formula against freshly computed incidence closure for all sixteen seeds. Exactly `ac`, `bc` and `abc` change from `abcd` to `abc`; every other cached closure can be retained under the new certificate. A stale cache would wrongly retain `d` for those three queries.

Because `K2` is explicitly the complete eight-object population, the surviving two-rule theory is complete, and the updated exploration state requires zero new oracle questions. That is a property of this exact update. For a partially observed growing external population, surviving sample checks alone do not re-establish universal scope. Selective invalidation requires a complete dependency description of the actual edit.

Deletion has the opposite asymmetry. Removing `u_abc` from `K2` cannot invalidate an implication that held in `K2`, but it can make additional implications valid. Returning to `K1` therefore leaves the two-rule theory sound but incomplete; `abc→d` must be restored if the required output is complete. An arbitrary cell edit can be treated as removing the old row and adding the corrected row, with both effects considered. A changed attribute meaning is a semantic version change, not a nominal row update that inherits certificates.

A new attribute requires an externally supplied predicate and incidence/measurement interpretation. Pure exploration over `M` cannot produce an unnamed predicate, its observation procedure or its intended semantics. A bijective renaming can transport a certificate by an explicit map. Adding a genuinely new column creates a larger implication problem; old-language implications may remain usable when their population and incidences are unchanged, but they cannot certify new-column consequences. The earlier manually supplied `verified` refinement remains a useful authored design suggestion, not evidence of automatic feature discovery.

## 6. Concrete FCA-to-graph receiving map

`CASE-FCA-V2-04` consumes the graph continuation’s exact four states and supplied violation scores. The graph’s hosts are classes `X,Y`, methods `a,b,c`, with `c` fixed at `Y`; allowed moves change one of `a,b` at a time. This FCA operation supplies a finite predicate/guard map. The graph continuation owns the graph structure, objective evaluator and its proofs.

| State | Received host predicates | Score in G1 | Score in G2 after removing `a→c` |
|---|---|---:|---:|
| XX | `Host_a_X`, `Host_b_X` | 2 | 1 |
| YX | `Host_a_Y`, `Host_b_X` | 3 | 5 |
| XY | `Host_a_X`, `Host_b_Y` | 3 | 2 |
| YY | `Host_a_Y`, `Host_b_Y` | 0 | 2 |

The supplied attribute `ScoreZero` means that the named version’s violation score equals zero. Each intent is compiled by replacing its attribute names with declared predicates and taking their conjunction. For example, `{Host_a_X}` becomes the actual match precondition `host(a)=X`, selecting states `XX,XY` for moving `a` from `X` to `Y`. `{Host_a_Y,Host_b_Y}` becomes `host(a)=Y∧host(b)=Y`, selecting exactly `YY`.

In `G1`, the latter intent closes to include `ScoreZero`. In `G2`, it does not. The state identity and host predicates persist, while the objective predicate changes under the explicitly named graph edit. A versioned context receiver can therefore identify the exact incidence dependency that invalidates the implication. It has not inferred an arbitrary rewrite theorem from an attribute table.

The selected guard’s role matters scientifically. As a **terminal goal**, zero score admits the two-move path `XX→YX→YY`, with scores `2→3→0`. If the same endpoint property is imposed as an **every-state hard invariant**, the initial state and every first successor are excluded, so no such repair path is admitted. Thus a learned endpoint regularity cannot automatically be promoted to an invariant of the search. This is a consequential receiving operation, not merely a renamed relation.

There is a separate feasibility boundary. In `G2`, no state has `ScoreZero`; its closure is all five attributes because its extent is empty. That logical top closure supplies no endpoint witness. The receiver must check nonempty extent before treating a goal as attainable.

For a separate **partial receiving input** where the three other zero statuses are known false but `ScoreZero(YY)` remains unknown, there are two admitted incidence completions. The implication from both methods at `Y` to zero is possible but not necessary. This family is relative to the information actually received. If the complete fixed graph and its evaluator are available, they settle the cell and incompatible completions must be removed; we do not manufacture uncertainty by ignoring background evidence.

The forward port materially supplies a match-domain or endpoint-domain operand. A graph operation can in reverse supply an actual projected state row or a valid counterexample, provided the same dictionary and version are used. Neither direction alone supplies confluence, termination, a critical-pair certificate, complete repair or external semantic adequacy. These remaining premises are independent, and the two directions are assessed separately in `data/fca-receiving-contracts.json`.

## 7. Synthesis, preservation and stopping judgment

The useful scoped capability is: derive the consequences of supplied predicates; ask an admissible question when examples and warranted theory differ; retain an actual counterexample or an unresolved answer; reuse unaffected consequences after an explicit edit; and compile a supported intent into a declared receiver predicate. Removing the implication machinery still leaves a direct table adequate for one question. Removing the shared vocabulary dictionary makes the graph map uninterpretable. Removing universe-scoped answer evidence prevents sample validity from becoming a universal law. Removing version/delta information prevents justified selective cache reuse. These are actual consequences of removing essential components, not a compulsory conjunction of every FCA, MDE, ontology and diagnosis property.

Within FCA, basis extraction complements context closure; it does not replace scaling, incomplete information, support/stability selection or relational-context semantics. The new result says which operation is being purchased: a complete finite theory and reusable query evaluator, or a particular answer. It preserves the earlier warning that filtering rare cases can erase decisive counterexamples. It also preserves the direct-table result and strengthens it with a sufficient table-lookup control for the tiny repeated workload.

For CMP-06, this continuation establishes a concrete fixed-language question/refinement mechanism, not a measured improvement in conceptual adequacy or net inquiry cost. The graph map supplies one actual cross-disciplinary use, while the original ontology interpretation-context bridge retains its own model/entailment boundary. Wider novelty remains unclaimed: implication exploration, canonical/direct bases and Horn closure are established science. The specific finite integration is an authored demonstration, with D’s discriminator explicitly credited.

The v1 FCA theorems and limitations, all five previously reproduced suites, original source-access ceilings, the authored `verified` refinement, and D’s contrary evidence are preserved. The old sufficient-resolution judgment for BR-FCA-02 is recorded as premature for the larger commission; the successor now resolves the finite operation and meaningful alternatives at the stated scope. Human efficiency, noisy expertise, scalable production extraction and arbitrary graph-condition compilation remain explicit unperformed claims. None is needed to support the bounded result presented here. PAC/OMQA is left as an optional uninvestigated lead because no claim in this continuation depends on it.

## 8. Reproduction and evidence

Run `python reproduce.py --continuation-only` from the packet root. The standard-library runner executes each instrument in a temporary directory and compares its deterministic results with the frozen expected bytes. The result includes fixture/code SHA-256 identities, all sixteen closures, every DG rule order and failures, exact setup/workload counters, full before-state oracle transcripts, unknown/resume results, changed-context certificates, the independently checked source example and the graph receiving outputs. It makes no network call, changes no frozen source and installs no solver.

The source receipt file records actual sections, versions, primary access, failed routes and the final-journal access limit. The source code is an authored scientific demonstrator rather than a native implementation. D’s affected receiving and the separate fresh nonauthor review remain outside this author contribution’s authority.


**Integrated reproduction route:** run `python reproduce.py --continuation-only` at the packet root. The runner uses temporary copies and leaves the frozen evidence unchanged. Public source receipts remain in `research-history/`; private assembly proposals are disclosed in `ACCESS-LIMITS.md`; current authoritative scientific records are in `data/`.
