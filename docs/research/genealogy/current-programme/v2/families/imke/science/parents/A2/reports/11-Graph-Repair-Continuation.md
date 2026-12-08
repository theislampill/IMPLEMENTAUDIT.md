# W02 — Graph repair: exact local evidence, deliberate detours, and a complete finite control

**Status:** substantive author continuation, 2026-12-06. This is an A2 scientific contribution for the successor to the received frozen author subject. It is neither independent qualification nor native implementation. **Affected records:** GTS-05/06, PRO-GTS-05, ATR-GTS-06, PRE-GTS-06, BR-GTS-07, SRC-GTS-08 and the receiving paths identified in `data/registry.json`.

## 1. Scientific correction and retained results

D-A2-02 correctly identifies a material omission. The earlier account did not receive the final paper's stronger strategy and global comparator into its reasoning, even though the source register mentioned a selected later section. The corrective work therefore develops an actual repair problem and alternatives. Merely changing “greedy” to “strategy dependent” would leave the scientific operation missing.

The original `CASE-GTS-04` remains a valid authored four-state counterexample: its stipulated transitions and exact scores refute the inference from an exact one-step ranking to the best reachable endpoint. It is not a reproduction of the source implementation. Nothing here changes that case, its original suite, the received local-delta theorem, the separate rule-preservation results, or earlier source-access limitations. The new `CASE-GTS-V2-01` supplies a typed graph, legal rule, explicit constraints, evaluator, strategies, exhaustive control and changed contexts that the old abstract example did not supply.

## 2. Primary source received and comparison actually supported

**SRC-GTS-08:** Fritsche, Lauer, Kratz, Schürr and Taentzer, *Using weakest application conditions to rank graph transformations for graph repair*, LMCS 22(1:10), 2026. [Final primary paper](https://lmcs.episciences.org/17597/pdf), [DOI](https://doi.org/10.46298/lmcs-22(1:10)2026). Selected formal definitions and §§6.1–6.2.4 were received directly; exact coverage and limitations are in `research-history/continuation-graph-source-receipt.json`.

| Received component | Scientific content and boundary |
|---|---|
| Definition 4.1; Theorem 5.22; Corollary 5.24 | Violated injective occurrences determine exact local after-minus-before change, including weighted sums. This does not certify a strategy optimum. |
| §6 implementation; §6.1 | Handwritten application conditions follow the formal construction; incremental matching maintains them. The initial experiment uses greedy descent. |
| §6.2.1 | Repeated runs allow initially worsening moves, then improve and retain the best result. The received text leaves the precise initial schedule unspecified. |
| §6.2.2 | GIPS uses rule matches, global ILP constraints and a predicted final violation objective; each feature receives exactly one class. |
| §§6.2.3–6.2.4 | The evaluator is a custom violation sum, not the normalized CRA index. GIPS ran 10 times; AC ran 200. Best AC outcomes matched known minima 7, 17, 73 for A–C. GIPS exceeded 256 GB on larger cases, whose optima remain unknown. |

These findings support a comparison of distinct search mechanisms. Best-of-200 and ten solver repetitions are unequal budgets. The reported resource limit is not an impossibility theorem about global search. Our calculation below is a separate, deliberately small construction; it does not reproduce those timings or solve the published instances.

## 3. Exact mathematical operands

For a universal constraint with premise embedding \(e:C\hookrightarrow P\), consequent condition \(d\), and anchor match \(p:C\hookrightarrow G\), the counted violations are the extensions \(q:P\hookrightarrow G\) such that \(q\circ e=p\) and \(q\not\models d\). Counting embeddings matters: an ordered pair pattern may have two symmetric occurrences. The source's worked examples make this multiplicity explicit. Dividing such a count by two is a metric change, even if an unordered interpretation feels natural.

Write \(V(G)=\sum_i w_i n_i(G)\), fixing the constraints, occurrence convention and weights. For a rule match \((\rho,m)\), the received local result has the form

\[
\Delta V(\rho,m)=V(H)-V(G)
=\sum_i w_i\left(\sum_{a\in\operatorname{Imp}(\rho,c_i)} n_m(a)
-\sum_{a\in\operatorname{Rep}(\rho,c_i)} n_m(a)\right).
\]

Negative delta means improvement. The earlier receipt's sign-notation caveat is retained; this continuation uses after-minus-before consistently. Exactness attaches to admitted rules, matches, conditions and counts. It neither makes every rule application legal nor establishes that the metric captures external design quality. Hard admissibility, soft preference and search policy therefore receive separate operands.

### 3.1 Actual graph and rule

The fixture has two `Class` nodes, `X,Y`, and three `Method` nodes, `a,b,c`. There are four immutable directed dependency edges:

\[
D=\{a\to b,b\to a,a\to c,b\to c\}.
\]

A `host` edge assigns each method to one class. Initially `a,b` are in `X` and `c` in `Y`. An immutable `fixedHost(c,Y)` edge represents a supplied task restriction. This anchor is part of our problem, not an assertion about the published benchmark. The hard conditions are:

1. Each method has exactly one host, of type `Class`.
2. Every `fixedHost(m,k)` agrees with `host(m,k)`.

The single rule `moveMethod` has distinct class nodes `old,new` and a method node `m`. Its left graph contains `host(m,old)`, its interface contains the three nodes, and its right graph contains `host(m,new)`. A negative application condition excludes any `fixedHost(m,k)`. All node identities, types, dependency edges and anchors are preserved. There is no node deletion or consequent dangling-node issue. Injective matches and the explicit negative condition belong to this rule's profile; no unrestricted critical-pair theorem is inferred from it.

Starting with a valid graph, this edge replacement preserves both hard conditions: exactly one host edge is removed and exactly one is added for an unanchored method. Thus `a,b` are the only movable methods in the base case. The implementation represents this restricted typed graph explicitly and checks the exact edge difference for each executed move.

### 3.2 Soft constraints and occurrence identities

This method-only graph uses the following declared restriction of the source's extended evaluation pattern semantics:

\[
\begin{aligned}
n_3(h)&=\sum_{u\ne v}
[h(u)=h(v)\ \land\ (u,v)\notin D\ \land\ (v,u)\notin D],\\
n_4(h)&=\sum_{(u,v)\in D}[h(u)\ne h(v)],\\
V(h)&=n_3(h)+n_4(h).
\end{aligned}
\]

Here \([\cdot]\) is an indicator and the first sum ranges over **ordered** distinct methods. Dependencies are simple directed edges. Unique hosting fixes the class part of each occurrence. An absent dependency within a class contributes both `(w3,u,v)` and `(w3,v,u)`; a crossing directed dependency contributes its own `(w4,u,v)`. Results retain these occurrence identities, rather than only a scalar score. This is a violation objective, not the CRA index or a measured user preference.

For a move of method \(m\), only pair predicates containing \(m\) and dependency edges incident to \(m\) can change truth. The executable local predictor evaluates those indicators before and under the proposed host substitution. Every other summand is identical and cancels. This establishes exact local delta for this schema directly. It is a restricted incident-operand derivation, not an implementation of a general weakest-application-condition generator.

## 4. The constructive comparison

Let `XX`, `XY`, `YX`, `YY` denote the hosts of `a,b`, with `c` fixed in `Y`. Exhaustive evaluation yields:

| State | Violating ordered same-class pairs | Crossing dependencies | Objective |
|---|---:|---:|---:|
| XX | 0 | 2 | 2 |
| XY | 0 | 3 | 3 |
| YX | 0 | 3 | 3 |
| YY | 0 | 0 | 0 |

Every single method move is reversible within the hard conditions. Both successors of `XX` have delta `+1`. From `YX`, moving `b` to `Y` has delta `−3`; the symmetric route through `XY` has the same totals.

```mermaid
stateDiagram-v2
    state "XX · V=2" as XX
    state "XY · V=3" as XY
    state "YX · V=3" as YX
    state "YY · V=0" as YY
    XX --> XY: move b
    XY --> XX: move b
    XX --> YX: move a
    YX --> XX: move a
    XY --> YY: move a
    YY --> XY: move a
    YX --> YY: move b
    YY --> YX: move b
```

All compared methods receive the same graph, dependency data, hard conditions, evaluator, two classes and allowed move rule. They differ in search policy:

| Method | Executable policy | Base result |
|---|---|---|
| Strict greedy | Choose a minimum-delta move only if its delta is negative; break ties lexically. | Stops at XX, score 2. |
| Bounded escape | First descend greedily. From that terminal, try each legal first move and descend from each successor. Retain the best endpoint, including the initial result. | Selects XX→YX→YY, scores 2→3→0. |
| Cheap complete control | Enumerate every host assignment satisfying the same anchors; score each; construct its endpoint with the same move rule. | Certifies YY as the unique score-0 optimum and returns XX→YX→YY. |

The bounded escape is an authored, completely specified strategy inspired by the scientific role of initial worsening. It is not a replication of the published repeated-run implementation. It accepts one non-improving departure after a local terminal and does not claim that such a departure always suffices. Its retention of the baseline is essential in the changed graph below.

The global control is competent because its endpoint space equals the reachable space. For any accepted assignment, move each unanchored method whose host differs from the target. Every step is legal, preserves the anchor and hosting conditions, and reaches that target in at most two moves. There is no privileged global jump or extra action available only to the comparator. Completeness here is inexpensive: exactly four endpoints exhaust the problem.

### 4.1 An explicit global assignment formulation

Let binary variables \(x_a,x_b\) mean hosting in `Y`; \(x_c=1\) is fixed. Every unordered method pair in the base graph has at least one dependency, so \(n_3=0\) for every assignment. The objective is exactly

\[
V(x_a,x_b)=2|x_a-x_b|+(1-x_a)+(1-x_b).
\]

Introduce binary \(y\) constrained by

\[
y\ge x_a-x_b,\quad y\ge x_b-x_a,\quad
y\le x_a+x_b,\quad y\le 2-x_a-x_b.
\]

These inequalities force \(y=|x_a-x_b|\), giving the linear objective \(2y+2-x_a-x_b\). The complete truth table above certifies its optimum. This makes the global assignment mechanism concrete without installing or claiming to execute GIPS or a solver.

The role of a global constraint language is now visible: it can select a jointly beneficial endpoint while respecting assignment restrictions, rather than evaluating the first move in isolation. Conversely, the direct table already solves this small problem with the same information. No practical case has been established for introducing a general solver here.

### 4.2 A necessary qualification of the published representability boundary

The primary discussion identifies solution-dependent divisors as an obstacle to its treatment of the normalized CRA metric. We receive this as a boundary of that formulation, not a theorem excluding every finite ILP encoding. For a finite feasible endpoint set \(S\), precompute an exactly specified rational score \(q(s)\) for each endpoint, introduce binary selectors \(z_s\), enforce \(\sum_{s\in S}z_s=1\), and optimize \(\sum_{s\in S}q(s)z_s\). This is a linear integer formulation regardless of how the finite scores were calculated.

The formulation may need exponentially many selectors and already requires enumeration and evaluation. It does not provide a compact, efficient or incremental encoding, and gives no reason to expect the published resource failure to disappear. It does establish why an unqualified finite representability prohibition would be too strong. The same distinction separates having an exact objective from finding its optimum economically.

## 5. Changed contexts produce different answers

### 5.1 Remove one dependency

Remove only `a→c`. Keep the same initial hosts, anchor, allowed rule and unit weights. The new exhaustive table is:

| State | \(n_3\) | \(n_4\) | \(V\) |
|---|---:|---:|---:|
| XX | 0 | 1 | 1 |
| XY | 0 | 2 | 2 |
| YX | 2 | 3 | 5 |
| YY | 2 | 0 | 2 |

Now `a,c` have no dependency in either direction. Hosting both in `Y` creates two ordered violations. Strict greedy, the best-retaining bounded escape, and complete enumeration all select `XX` with score 1. Reusing the earlier recommendation `YY` would worsen the objective from 1 to 2. A remembered endpoint or an FCA implication about score zero therefore needs the dependency version as part of its validity domain.

For a weight \(\lambda>0\) on \(n_3\), the changed objective is

\[
V_\lambda=2\lambda x_a+2|x_a-x_b|+1-x_b.
\]

Consequently `YY` is the unique best endpoint when \(\lambda<1/2\), `XX` and `YY` tie at \(\lambda=1/2\), and `XX` is unique best when \(\lambda>1/2\). This analytical boundary needs no parameter campaign. Silently merging the two symmetric occurrences into one would reproduce the half-weight tie for this instance; it would not preserve the original ranking claim.

### 5.2 Remove the anchor

Retain the original dependencies but remove `fixedHost(c,Y)`. There are now eight legal endpoints and `c` can move. From initial state `XXY`, moving `c` to `X` has delta `−2` and gives `XXX`, score zero. Greedy succeeds immediately; `XXX` and `YYY` are global optima. The base counterexample therefore depends on the explicit move restriction. It cannot be used to claim that these dependencies alone create a trap in the unrestricted assignment problem.

### 5.3 Goal conditions do not automatically become invariants

The hard host/anchor conditions hold on every move of the base path. The soft target `ScoreZero` holds only at its endpoint. Requiring that target immediately after each move would reject both first moves from `XX`, eliminating the constructive route. If it were required even of the initial graph, the starting instance would be outside the admitted domain altogether. These are different tasks; a receiving configuration must say which one it poses.

## 6. Actual FCA receiving operation

For this finite graph family, a supplied observation map gives each endpoint the attributes `Host_a_X`, `Host_a_Y`, `Host_b_X`, `Host_b_Y`, and, when the evaluator yields zero, `ScoreZero`. These are concrete graph predicates. The context is explicitly exhaustive only for the four base assignments respecting the anchor.

An intent is compiled into the conjunction of its supplied predicates. For example, `Host_a_X` restricts the domain of move-a to `XX,XY`; `Host_a_Y ∧ Host_b_Y` selects `YY`. A rule precondition can use the former as its anchored host test. In the base graph the latter implies `ScoreZero`; after the dependency edit it does not. The FCA continuation contains the exact contexts, closures and changed-context checks using this fixture.

This supplies a genuine operation from FCA output to a graph-rule guard or a finite admitted input domain. It does not turn a learned implication into a theorem about unseen graphs. A complete finite context warrants the stated finite classification; a sampled context warrants only its sample-relative closure without an additional domain argument. A three-valued observation of `ScoreZero(YY)` can make the implication possible without making it necessary across completions. Its consequent must remain undecided until that uncertainty is resolved.

The operation also does not furnish critical-pair joins, strong joinability, reduction closure or termination. An explicitly selected domain may be useful for those later questions, but must be analyzed in the correct typed/NAC graph formalism. Its reverse receiving direction can use actual finite graph outcomes to construct or correct context rows; it cannot recover an unobserved universal ontology from a local-delta theorem.

## 7. Execution, costs and sufficient evidence

The direct instrument is `experiments/graph_repair/graph_repair.py`; run the temporary-copy reproduction route below to keep received results unchanged. It uses Python's standard library and the exact `experiments/graph_repair/fixture.json`; `experiments/graph_repair/results.json` contains the explicit initial graphs, every finite endpoint and its violating occurrences, each allowed one-step delta, strategy paths, optimum sets and instrument counts. Across the three variants it checks **16 states and 40 allowed one-step transformations**, with **zero discrepancies** between incident-operand predictions and whole-graph before/after scores. It also constructs a legal path to every accepted endpoint.

The instrument counts below cover objective-predicate evaluations during selection. They exclude graph construction, matching, validation, output generation, and verification of stored paths. An ordered pair predicate or directed-edge predicate counts as one test. They are not elapsed time, memory usage, or equal-cost machine operations.

| Variant | Strict greedy: whole + local tests | Bounded escape: whole + local tests | Complete table: whole tests |
|---|---:|---:|---:|
| Anchored base | 10 + 28 = 38 | 30 + 168 = 198 | 40 |
| Changed dependency | 9 + 26 = 35 | 27 + 156 = 183 | 36 |
| Relaxed anchor | 10 + 80 = 90 | 40 + 360 = 400 | 80 |

The local predictor here reevaluates incident predicates before and after the virtual move. Reusing maintained pre-state counts could alter these totals, with corresponding construction and maintenance work. The published incremental matcher has a different cost structure. Thus the table establishes only that a tiny complete control is sufficient and transparent for this task. It neither measures implementation superiority nor extrapolates to large models. Additional large benchmarks are unnecessary for the surviving finite conclusions.

## 8. Integration consequence

GTS-06 should receive four distinct scientific outputs: exact candidate deltas; a specified strategy and reached endpoint; an optimum certificate only when a complete endpoint or solver argument supplies one; and changed-context invalidation conditions. GTS-05 supplies legal-move restrictions without promising progress. MDE-05 can receive the actual generated alternatives, while MDE-06 receives only the bounded comparison and stated unmeasured costs.

BR-GTS-07 now has a constructive answer: local scoring and global endpoint selection are compatible parts of a repair operation; an admitted detour can recover a better endpoint; a finite direct control may already be adequate; and dependency data, hard restrictions and counting weights can change which endpoint is preferable. The relevant open questions concern specified larger workloads and genuinely desired objectives. They do not erase the completed finite result or require an artificial new research campaign.

The complete core, public report, source register, documentation dispositions, CFG-A2-03, INT-A2-02 and the appropriate rule-domain part of INT-A2-08 must distinguish this authored evidence from the source comparison and from the unchanged abstract trap. No source benchmark reproduction, external quality benefit, generalized solver dominance or native adoption is asserted.

## Evidence files

- `experiments/graph_repair/fixture.json`: exact typed inputs, rule, constraints, variants and comparison policies.
- `experiments/graph_repair/graph_repair.py`: executable local predictor, greedy/escape policies and complete control.
- `experiments/graph_repair/results.json`: exact reproducible outputs and bounded verification.
- `research-history/continuation-graph-source-receipt.json`: source identity, inspected regions, access and claim boundaries.
- `research-history/continuation-graph-search-log.json`: actual source navigation and received review inputs.
- `data/registry.json`: structured affected-record and receiving proposals for the root integrator.


**Integrated reproduction route:** run `python reproduce.py --continuation-only` at the packet root. The runner uses temporary copies and leaves the frozen evidence unchanged. Public source receipts remain in `research-history/`; private assembly proposals are disclosed in `ACCESS-LIMITS.md`; current authoritative scientific records are in `data/`.
