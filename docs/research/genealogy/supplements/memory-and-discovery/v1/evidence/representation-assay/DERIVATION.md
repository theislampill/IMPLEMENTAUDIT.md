# A useful abstraction and the distinction it must retain

## Motivation from correct completed work

A retained source-guided engineering episode used two correct methods for a finite dispatch task. The first enumerated each order's eligible service/wave choices or deferral. The second enumerated feasible assignments within each wave, retained the cheapest realization for each delivered-order subset, and combined disjoint subsets. A later receiver inspected and reused unchanged copies under changed capacities. The [public incorporation account](https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/aec858247633e39b843c94713466bb9acf2b2211/docs/research/implementaudit/ama-current-incorporation/candidate/INCORPORATION.md) and [published independent review](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/341#issuecomment-7455010168) retain the historical scope.

The current finite objective was 59 points / fee 28. The exhaustive method considered 42,000 global combinations. The alternative enumerated 3,456 and 216 per-wave assignments, retained 91 and 23 subsets, and ended with 244 combined subsets. These are different stages and units of computation. They do not imply a 42,000/244 speedup, reduced total work or a causal effect of additional guidance. Both programs were authored by the same actor and share the supplied model interpretation; distinct controller/reviewer checks support their bounded result. Full original code and transcripts are not redistributed here.

This episode supplies a positive conceptual source: **an already correct solver can admit a more useful representation without requiring a new expressive primitive.** It also strengthens the comparator. The ordinary capable route already discovered the subset relation; a new prompt or lesson cannot claim credit for that earlier achievement.

## The preservation proposition

Let `F_w` be the locally feasible realizations for wave `w`. Let `M(a)` be the set of jobs delivered by realization `a`, and `c(a)` its fee. Define:

`C_w(M) = min { c(a) : a ∈ F_w and M(a) = M }`.

This retains one cheapest realization for each subset. It preserves the global objective under the following assumptions:

1. Local feasibility already includes all constraints internal to the wave.
2. Across waves, compatibility depends only on disjoint delivered-job subsets.
3. Delivered value depends only on the delivered set.
4. Fees add across realizations, and a lower fee is preferred once value is fixed.
5. No later constraint or objective depends on an omitted realization coordinate.

To see why, take a feasible global plan using any local realization `a`. Replace `a` with a cheapest realization `a*` of the same subset in the same wave. Local feasibility still holds. The unchanged subset preserves every cross-wave compatibility condition and delivered value. Its fee cannot increase. Repeating the replacement yields a plan represented by the reduced states with no worse objective. Conversely, each retained state has a feasible local witness, and disjoint compatible witnesses compose under the assumptions. The reduced search therefore has the same optimum.

This is a model-relative dominance argument. It is not a theorem that arbitrary summaries preserve future behavior, and it says nothing about the cost of discovering or maintaining the summary.

## Constructive search

The subset procedure can be expressed independently of a specific implementation:

```text
For each wave:
    enumerate its locally feasible realizations
    group by delivered-job subset
    keep the lowest-fee realization, with a witness

Start with empty delivered subset and zero fee.
For each wave:
    combine current states with its retained realizations
    reject overlapping delivered-job subsets
    group by the union subset and retain the lowest fee

Choose maximum delivered value, then minimum fee.
Reconstruct the retained witness assignments.
```

Witness retention matters. An objective-only verifier can establish a value without producing an executable plan. Replacing a plan-generating incumbent requires enough predecessor/witness information to construct the result, not merely a smaller score table.

## Changed premise: a global resource constraint

The bundled construction changes one load-bearing assumption: a service consumes a resource shared across waves. Two local realizations of the same job subset may now have different permitted future continuations. A cheap resource-consuming realization can block later work while a more expensive backup can permit it.

The two jobs each have value 10. Two waves each admit one job. Shared service costs 1 and consumes one unit; backup costs 3 and consumes none. With no cross-wave cap, the subset abstraction is sufficient and both jobs cost 2. With total shared use limited to one, the complete solver correctly returns value 20 and fee 4.

An unchanged subset summary chooses the shared service in each wave and reports an infeasible fee-2 plan. Adding a guard at composition prevents that invalid plan, but the backup alternatives were already removed. The reduced search can then deliver only one job, producing a feasible yet inferior value-10 result. **Correct rejection of an invalid candidate does not restore a solution that the representation excluded.**

A sufficient refinement uses `(delivered subset, shared-resource use)` as the state key. It keeps the cheapest realization for each such pair, combines only disjoint subsets within the resource cap, and retains witnesses. This restores value 20 / fee 4 in the exact finite construction. It retains a consequential relation rather than every raw route detail. More general tasks may require additional state or a nondominated frontier; the appropriate relation depends on the actual future query and objective.

## What is established

The positive control, invalid result, feasible-suboptimal result and restored optimum are executable in [representation_assay.py](representation_assay.py) against [constructed-inputs.json](constructed-inputs.json); the observed output is [constructed-results.json](constructed-results.json). The complete enumeration and hand-checkable bound establish this finite example.

The example does not establish that an engineer needed an added procedure to discover the refinement. A capable receiver with current source and ordinary retrieval may derive it directly. The [public procedure and pointer](../memory/README.md) are prospective aids, not validated treatments. Their source author knew generic comparison/applicability aims before the exact constructed target and later reviewed the target; the records do not support blinding or a transfer effect.

The result is useful in its own right: better abstractions can improve reasoning about correct solutions, their sufficiency can be stated precisely, and an adversarial changed premise can distinguish adaptation from unsafe reuse. Actual engineering superiority still depends on the receiver, task, available knowledge and total work.
