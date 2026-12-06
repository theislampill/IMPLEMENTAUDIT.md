# Query-sufficient representation: portable analytic assay

This newly authored finite assay compares a correct exhaustive solver with increasingly informative summaries of the same problem. It tests the mathematical boundary of a useful representation. It does not run a language model, import the original native programs or diagnose a native defect.

## Reproduce

Use Python 3.10 or newer; no package installation is needed. From this directory:

```bash
python -I representation_assay.py --output replay-results.json
```

All inputs resolve relative to the script. The explicit output argument preserves the supplied `constructed-results.json`; the runner's default would overwrite that result filename. A successful run prints `ANALYTIC_CHECKS_PASS` after exhaustive and analytical consistency checks. This marker concerns the two finite cases only.

## Exact construction and result

Two jobs are each worth 10. Two waves may each deliver at most one job. Either service can deliver either job in either wave, or a job can be deferred. The shared service costs 1 and consumes one shared resource unit; the backup costs 3 and consumes none. The objective is maximum delivered value, then minimum fee, with no further tie-break. Return a feasible assignment witness.

| Method | No cross-wave resource cap | Total shared-resource cap = 1 |
|---|---|---|
| Full exhaustive solver using the current contract | 20 points / fee 2 | 20 / 4 |
| Cheapest local realization keyed only by job subset | 20 / 2, correct | 20 / 2, infeasible |
| Same subset summary plus resource guard | 20 / 2, correct | 10 / 1, feasible but suboptimal |
| Cheapest realization keyed by subset and resource use | 20 / 2, correct | 20 / 4, correct |

There are 25 global job assignment/deferral combinations per case. The correct changed-contract result is also immediate by a bound: delivering both jobs gives 20, at least one must use backup, so fee is at least `1+3=4`; separate waves attain it. The subset-only summary has dropped the backup realizations before the guard can use them.

See [DERIVATION.md](DERIVATION.md) for the preservation argument, constructive algorithm, native motivating episode and applicability limits. [provenance.json](provenance.json) binds the unchanged executed runner/input/result bytes and the limited independent arithmetic review.

## Evidence class

The stored results come from one completed two-case analytic execution on 6 December 2026. The public packaging step did not rerun it. The construction was designed around a known condition and is now exposed. It is not a natural-task benchmark, a future untouched holdout, a memory-learning observation, or a causal evaluation of instructions. A different researcher inspected the complete files and checked the arithmetic without rerunning; that researcher also authored the prospective procedure, so the check is not independent acceptance of that procedure's efficacy.
