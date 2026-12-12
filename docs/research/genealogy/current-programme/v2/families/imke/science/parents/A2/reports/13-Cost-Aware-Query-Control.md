# Cost-aware inquiry: receiving the sufficient cheap control

**Scope:** A2-W04 / D-A2-03. This is substantive receiving and reinterpretation of the existing four-hypothesis fixture. It preserves EX-C02 and all five original suites byte-for-byte. No new workload campaign or general exact-policy benefit is claimed.

## The same decision problem

The live hypotheses are `healthy`, `A_failed`, `B_failed` and `both_failed`, with uniform prior probability. The oracle gives deterministic, correct, total answers. The allowed questions are the balanced test and the four singleton tests from the original fixture. The objective is exact identification. Query costs are positive stipulated units; they omit preparation, implementation, maintenance and human effort. A different prior, answer process, allowed question set or decision objective is a different comparison.

For live set S, the simple cost-aware rule chooses an available question q maximizing

\[
\frac{H(\text{answer to }q\mid S)}{c(q)}.
\]

It recomputes that criterion after every answer. It is not the fixed singleton chain used as the original changed-cost control. The exact comparator recursively minimizes

\[
V(S)=\min_q\left[c(q)+\sum_a P(a\mid S,q)V(S_{q,a})\right],
\quad V(\{h\})=0.
\]

These are different mechanisms. The ratio is myopic and has no general optimality guarantee here; exact search evaluates the finite problem defined by the supplied model. Lexicographic query IDs settle ties. No timing or computation-cost conclusion is inferred from their names.

## Actual receiving and result

The author first executed D's received query function with only its fixture-location globals rebound in memory. All substantive fields matched the received D-A2-EX01 result. `research-history/continuation-query-received-D-query-check.json` records the original instrument and fixture hashes; the original review files were not edited.

The separately supplied author instrument `experiments/query_cost/compare_query_policies.py` makes the comparison portable and explicit. It consumes the byte-identical original fixture, uses exact rational expectation for the optimizer and stores every answer/update/cost trace in `experiments/query_cost/results.json`.

| Cost regime and criterion | Mean stipulated inquiry cost | Worst case |
|---|---:|---:|
| Balanced test 9, singleton tests 1; cost-blind information gain | 10 | 10 |
| Same costs; information gain per cost | 2.25 | 3 |
| Same costs; exact expected-cost search | 2.25 | 3 |
| All test costs 1; information gain | 2 | 2 |
| All test costs 1; information gain per cost | 2 | 2 |
| All test costs 1; exact expected-cost search | 2 | 2 |

Every policy identifies each declared hypothesis in both regimes. At the first expensive-regime step, the balanced question supplies one bit for nine units, while a singleton supplies approximately 0.811 bits for one unit. The ratio rule therefore selects a singleton. The adaptive continuation yields leaf costs 1, 2, 3 and 3, whose mean is 9/4. Exact search has the same optimum here. With unit costs, the balanced first split and one subsequent discriminating question identify all four hypotheses in two questions. The original fixed singleton chain still costs 2.25 on average, but the adaptive cost-aware control does not stay with that chain.

## Revised scientific conclusion

**D-A2-03 is accepted at its stated narrow scope.** The original adverse result against ignoring prices remains valid. The existing fixture does not establish additional inquiry value from exact optimization over the competent cost-aware control. The ratio policy is a sufficient cheaper conceptual alternative on this declared problem; its total implementation or human cost was not measured, and it is not declared universally optimal.

No surviving claim in this successor requires an advantage of exact policy search. A larger diagnostic benchmark would therefore not answer a required unresolved claim. Its absence is a reasoned stopping decision, not an unperformed promised comparison. Reopen only if a particular objective, prior, observation process or real workload makes the incremental choice between these policies material.

The comparison must propagate to DIA-P07, EX-C02's interpretation, NOV-A2-06, CMP-06 and the economical-inquiry intake. It does not change the factorization, common-action, direct-table, joint-consistency, observation-trace or source-independence findings. It also does not make a false-oracle test into a test of statistical independence.


**Integrated reproduction route:** run `python reproduce.py --continuation-only` at the packet root. The runner uses temporary copies and leaves the frozen evidence unchanged. Public source receipts remain in `research-history/`; private assembly proposals are disclosed in `ACCESS-LIMITS.md`; current authoritative scientific records are in `data/`.
