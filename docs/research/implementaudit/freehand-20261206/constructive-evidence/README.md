# Public development evidence: a conditional first-k merger

This is original standard-library code for a **source-only algorithm/oracle capsule** accompanying the [full scientific account](../RESEARCH.md) and [constructive derivation](../GENEALOGY.md#8-p1-an-original-local-constructive-hypothesis). These fixtures are publicly exposed development material. They are not held-out tests, model results, production tests, a timing benchmark, or IMPLEMENTAUDIT qualification.

## Question and exact contract

An existing implementation correctly materializes all event records, sorts them, and returns the first `k`. Its adequacy is preserved. Can an alternative exploit an actual sorted-source contract to return the same useful output after consuming fewer records?

Each output is an input occurrence. The total order is `(timestamp, source_index, row_index)`. Identical event identifiers and payloads remain separate occurrences; ties preserve source order and then original row order. `k = 0` returns nothing; `k` greater than the population returns the whole population; negative `k` is invalid.

`reference_first_k` accepts arbitrary per-source order. `sorted_first_k` requires **each source to be nondecreasing in timestamp**. It holds one head per active source in a heap and advances only the source whose head was emitted. The caller must establish the sorted-source premise from the actual contract/evidence. Sampling a prefix does not establish it for an unobserved suffix.

`choose_first_k(..., sorted_contract=...)` illustrates a lawful branch when that premise is supplied. The Boolean is **not a learned selector, model judgment or proof of its own truth**. Its correctness does not establish whether any model can identify the right premise or choose the right method.

## Derivation and limits

Under the sorted-source premise, every remaining item in a source is at least its head under the declared order. The smallest heap head is therefore the smallest remaining global occurrence. Emitting it and replacing it with the next item from the same source preserves this invariant; induction gives the required first `k`. Explicit source and row indices preserve ties and duplicate occurrences.

For positive `k`, `s` nonempty sources and `n` total records, the implementation successfully retrieves at most `min(n, s + k - 1)` records: one initial head per nonempty source, then at most one advance after each output except the final requested output. This is a record-consumption bound, not a measured time or memory result. The heap needs up to `s` entries; the returned result list also retains up to `k` occurrences. Test data themselves are already in memory. No process-memory advantage has been measured.

Without sortedness, the unseen next item may precede its source's head. The included negative demonstrates this exact failure. The ordinary arbitrary-order implementation remains valid, and a tiny ordinary case shows no record-consumption gain from the alternative.

## Reproduce

Run from this dossier directory using normal Python without optimisation flags:

```bash
python3 constructive-evidence/merger_capsule.py --output reproduced-results.json
```

The script uses only the Python standard library, invokes no model, and has no network or plugin interaction. Assertions provide the checks. `results.json` binds the actual code SHA-256 and Python version.

## Observed on 2026-12-06

The original invocation of these exact code bytes exited successfully using Python `3.12.16`. The command above adapts the original working-directory paths and writes a new output so the selected `results.json` is preserved.

| Evidence unit | Actual outcome |
|---|---|
| Positive opportunity: 300 records, three sorted sources, `k = 5` | Both implementations matched the literal expected output. The ordinary implementation retrieved 300 records; the conditional implementation retrieved 7. |
| Stable ties and duplicate event data | Both matched the literal occurrence-level expected output; both identical-data occurrences were retained. |
| Unsorted negative: source A timestamps `[3, 1]`, source B `[2]`, `k = 2` | The conditional method returned timestamps `[2, 3]`, and the oracle correctly rejected it. The required output was `[1, 2]`; the arbitrary-order fallback matched it. |
| Tiny ordinary control: one source, one record, `k = 1` | Both were correct and both retrieved one record. No record-consumption advantage was observed. |
| Complete finite sorted-input enumeration | 20 nondecreasing sequences of length 0–3 over timestamps `{0,1,2}`; 400 ordered two-source pairs; 2,600 comparisons across `k = 0` through `total_length + 1`; all 2,600 matched. |
| Invalid negative `k` | Both functions rejected it: two checked rejections. |

There are four named development scenarios plus the finite enumeration and two invalid-input checks. Counts are neither independent model trials nor statistical sample size. Literal named oracles supplement the differential comparisons; the tested alternative does not define its own expected output. No novel algorithm or observed cognitive gain is claimed.

## Scientific retention and incorporation status

Retain this README, `merger_capsule.py` and the actual `results.json` together with the [full scientific account](../RESEARCH.md), [protocol](../PROTOCOL.md), [source map](../SOURCE_MAP.json) and their [manifest](../MANIFEST.json) identities. They make the premise, derivation, negative case and observed result usable without a live issue tracker. This public-oriented README changes only navigation, invocation paths and retention wording from the original received explanation. The source map preserves both identities; the code and selected result bytes are unchanged. Public incorporation remains separate from this local candidate.

Status: **source-only opportunity demonstrated; guidance policy specified but untested; plugin source unchanged; no product incorporation or delivered behavioral gain**. Any model evaluation needs fresh subjects and the actual protocol, budget and authority. These exposed fixtures can qualify its instrument or support development, but cannot later be called unseen confirmation.
