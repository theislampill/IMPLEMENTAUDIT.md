# A1-F03 — zero-budget instrument correction

**Disposition: corrected, with the exact adverse case and original positive case retained.** This is A1 coauthor evidence for W03 of `IMKE-A1-Scientific-Continuation.md`, recorded 2026-12-06. It is not an independent qualification judgment. The operative successor instrument is `research/probes/run_discriminators.py`.

## What was wrong and what changed

D's adverse case is accepted on the scientific evidence. With `k=0`, `scope=dry` and the first ranked item applicable, the old refill loop appended before checking whether the requested count had been reached. The first append changed the length from zero to one, so the equality test against zero missed the required stopping point. The loop inspected all five records and retained `r1/r2`, while prefilter-then-take-zero returned `[]`. Its unconditional explanatory text also falsely claimed that refill restored the fixed-ranking answer.

The successor guards the refill loop with `if k > 0`. For zero budget it performs no refill applicability checks and appends no record. The explanatory relation now follows the observed selections: an observed mismatch is identified as a mismatch; zero budget receives an empty-result explanation; positive-budget order sensitivity is reported only when truncation-first actually differs. The original `k=2` relation remains unchanged. The exact patch is in `zero-budget/instrument-change.diff`.

This corrects the instrument rather than narrowing the mathematical domain. It does not refute the fixed-order equality for a correctly defined refill operation, and it does not invalidate the original positive-budget observation.

## Exact observations

Four executions were performed in isolated copies: the exact received D zero-budget input and the original author `k=2` input, each with the before and after program. No other budgets, corpora or scientific investigations were run. Existing other root-probe computations execute as part of those unchanged programs and are retained in each complete output.

| Case | Truncate, then filter | Prefilter, then take k | Refill before | Refill after | Refill checks before → after | Prefilter checks |
|---|---|---|---|---|---|---|
| D adverse: k=0, scope=dry | `[]` | `[]` | `r1/r2` | `[]` | 5 → 0 | 5 |
| Original: k=2, scope=humid | `[]` | `r3/r4` | `r3/r4` | `r3/r4` | 4 → 4 | 5 |

The before zero-budget output is **byte-identical to D's retained observed output**. The corrected zero-budget explanation is:

> zero budget: prefilter and refill both return []; no refill applicability checks; equality does not establish task sufficiency

Only three zero-case output fields changed: `/selection/rank_filter_refill`, `/selection/refill_metadata_checks` and `/selection/relation`. Every other output field is equal, including all preservation, refresh, semantic-change, context-intersection and conjunction observations.

The corrected `k=2` output is **byte-identical to the complete frozen author `RESULTS.json`**, including the explanatory text, input digest and Python metadata. The operative `research/probes/RESULTS.json` therefore remains unchanged. Its supportive B candidate, adverse A record, UNKNOWN-retention variant, known-item control, and all other original scientific outputs are preserved.

## Mathematical boundary and cost boundary

The stated domain remains a finite corpus, one deterministic fixed order, a known Boolean applicability predicate and nonnegative integer `k`. Filtering retains applicable items in that order. For positive `k`, refill appends the same first `k` applicable items, stopping at `k` or exhaustion. At `k=0`, both operators return the empty sequence before refill scans or appends. If the ranking scores depend on the filtered population, that fixed-order argument no longer applies without further premises. Unresolved applicability remains a separate UNKNOWN case.

Formal selection equality and substantive evidence sufficiency remain different components of PRED-CI-01. Empty results do not demonstrate that a receiving task has enough evidence, that a method may be chosen, or that the corpus is complete. The zero-budget case measures no substantive receiving outcome.

The zero in the corrected counter is **zero refill applicability checks**, not zero total work. The prefilter still checks five records; ranking, the separate direct-lookup control and the other root computations still execute. The control still returns `r1` for its different known-item dry question. It does not consume the ranked-selection budget and cannot be used to claim zero-budget task sufficiency. The original four-versus-five metadata-check contrast remains a finite counter observation, not a timing, token, total-upkeep or deployment result.

## Input identity and retained history

The exact adverse input is retained unchanged from D. Its natural-language question still says humid, while its operative `scope` field is dry; this receipt preserves the reproducer rather than silently editing it. Relative to the original parsed author input, only `/retrieval/k` and `/retrieval/scope` differ.

D reformatted the original `k=2` JSON. Its parsed input is equal to the author's input, but its byte hash differs. Accordingly D's `k=2` observed report differs from the frozen author's report only in `/inputs_sha256`. The replay used the original author bytes, preserving the original input and full output identity. All runtime versions in these four executions were Python 3.12.16.

Files in `zero-budget/author-v1`, `zero-budget/review-received` and `zero-budget/cases/*/before` intentionally retain historical defective code and observations. They are evidence, not operative successor instruments. Corrected isolated copies are under `zero-budget/cases/*/after`.

## Exact identities

All values below are SHA-256 digests; the JSON companion inventories every retained artifact by path, byte count and digest. Hashes establish file identity, not scientific correctness.

| Object | SHA-256 |
|---|---|
| Before instrument | `49c8274c3f6f71d263942f9e72a89debd72a09bff93bbc358ae3048aa3d2b264` |
| Corrected instrument | `ae34622cd32e1d452789aac317e3ef9f9d10a539c83a0764338e0919bdab32f6` |
| Original author k2 input, unchanged | `c6542726554e6572b26ea25ee66183ba956351a5a1deb6ec8ab3dd64877d1bc6` |
| D reformatted k2 input, parsed-equal | `0bc95699129a24ecabf8336ee3dabbc7f8784d7d3d37952bed75d7be45a174f8` |
| Exact D adverse k0 input | `e8a5383de8d828ce0b76281d08905bea7b2b2217c001e64c183a8ba22b092da8` |
| Original k2 output, before and after | `d7a1cbf50e9c2882564d3f68bf89e8223cb6740e9b64f666725595a2e9307423` |
| D k2 retained output | `b0dbbf358a745444800edc4e7d31a94388ccc7f5d0b730f8c89bacdbdd4df6bf` |
| D k0 output and before replay | `c79a5da3e159410b8b4ff2ac0a34c9ba6c48c18b23e3494eb7492827eb372707` |
| Corrected k0 output | `cf7fbb08786c93ddd8fcbb01157cedddc9fabc5795a014269d813bcfb9264b74` |

The original frozen v1 instrument, input and output were checked against the retained author snapshots and remain byte-identical. The main successor input and result also remain byte-identical to v1. Only the operative probe source changes in the pre-existing probe files.

## Reproduction and evidence layout

`ZERO-BUDGET-CORRECTION.json` contains the structured disposition, complete selection observations, exact changed-field comparison, input provenance, preservation checks and artifact inventory. `zero-budget/execution-records.json` records each command, exit status, stdout/stderr and code/input/output identities. Each of the four `zero-budget/cases/<case>/<before-or-after>/` directories contains its own `inputs.json`, `run_discriminators.py` and full `RESULTS.json`.

In a new working copy of an individual case directory, run:

```bash
python run_discriminators.py --output replay.json
```

Compare `replay.json` with the retained result, distinguishing runtime metadata if the interpreter version changes. Do not overwrite a frozen extraction to replay it. Original and D-received observations remain separately available, including `zero-budget/review-received/selection-summary.json`.

## Required downstream reconciliation

This bounded task does not edit the integration records or assembled editions. The root author must carry the following changes through the complete successor:

1. In `probes/METHOD-AND-FINDINGS.md`, add the exact adverse boundary, correction and retained `k=2` result; preserve the distinction between formal equality and task sufficiency.
2. In `integration/COMPOSITE-CLAIMS.json`, reconcile CI-01, PRED-CI-01 and PROFILE-CI-01 evidence references while retaining `k>=0`; propagate their copied records into `CANONICAL-CLAIMS.json` and `SEMANTICS-INDEX.json`.
3. Reconcile dependent source, case and configuration records, internal synthesis, public edition, documentation intake and operative intake. Preserve the positive finite witness, adverse evidence, uncertainty and total-cost limits. Do not represent this correction as native implementation or publication authority.
4. Update author/public correspondence, manifests and the review finding disposition. Preserve old v1 and D's exact challenge evidence; treat this receipt as an author correction awaiting the required independent review.

No optional research, new performance claim, expanded benchmark or broader scientific completion claim is supplied by W03.
