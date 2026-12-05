# Independent publication and terminal failure readback — SPR correction

**Disposition: publication and subject identity PASS; corrected candidate canonical qualification FAILED and requires a narrow source successor.** This is an independent bounded receiving report, with no SPR acceptance, merge, closure or deletion authority. Earlier source/focused PASS findings retain their stated scope; they do not supply a successful canonical receipt for this candidate.

## Exact observed subject and status

The independent metadata snapshot was received at **2026-12-05 17:25:40 UTC**; the full already-terminal job log was received by **17:25:53 UTC**. There was one metadata snapshot and one dependent log GET, without a polling loop.

| Object | Independently received identity/state |
|---|---|
| Published correction | `2cba21af9ea660143a6ffa2404bef046ad19eb5a`, tree `aa7c7f9492f4045d543f2363a98e5cd2a11e1fe0`, single parent `f0ea4d3bd11fa3cf8fe676d9a0373327ebfeb458` |
| Correction branch | `pro/spr-filing-correction-20261205` points to `2cba21af9ea660143a6ffa2404bef046ad19eb5a` |
| [Draft PR340](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/340) | Open, draft, unmerged; head `2cba21af9ea660143a6ffa2404bef046ad19eb5a`; base/main `0fd508bff44abfcbf1056b5bb717192c32768ece` |
| [Frozen PR333](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/333) | Open, draft, unmerged; head remains `99658af477e2e17206f9fa044edaa20f4aa21a3b`; base remains `0fd508bff44abfcbf1056b5bb717192c32768ece` |
| Synthetic merge | `e68fe67e0be09046ed469d5c6424e60e6b4bb0e9`, tree `aa7c7f9492f4045d543f2363a98e5cd2a11e1fe0`, ordered parents main `0fd508b…`, correction `2cba21a…` |
| [Canonical run47547297965](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47547297965) | Attempt1; `pull_request`; workflow `.github/workflows/validate.yml`; API head `2cba21af9ea660143a6ffa2404bef046ad19eb5a`; **completed/failure** at `17:22:51Z` |
| [Job145758691366](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47547297965/job/145758691366) | `package`, Ubuntu24.04; `17:20:52Z`–`17:22:51Z`; failed step10, **Verify package contract** |

The actual runner checkout is independently proved by log lines137, 198 and 200–201: the checkout command, resulting HEAD and `git log -1 --format=%H` all identify `e68fe67…`. The C5 source-preparation receipt at log line229 separately records the same commit, tree `aa7c7f…`, ordered parents, clean checkout and complete objects. This distinguishes the PR/API head from the actual synthetic merge checkout; it does not infer checkout merely from the PR merge-ref field.

## Decisive failure and cause

`bash scripts/verify-package.sh` started at `17:21:49Z`. At `17:22:47.792Z`, the public-claim owner reported the following four archived files, all at line212 under `docs/reviews/spr-filing-correction-20261205/SPR-L3/historical-308/`:

- `issue-body-first-SPR-filing-exact.md`
- `issue-body-before-correction.md`
- `final-convergence-issue-body.md`
- `pre-convergence-issue-body-exact.md`

All four diagnostics were `universal host support claim requires host evidence: universal host support`. Each exact archived row contains this explicit boundary clause:

> Checksums establish integrity; not signatures, provenance, marketplace installation or universal host support

The checker searches the positive substring but does not recognize this multi-object negative construction in its same-line negative-context list. The historical text denies the unsupported capabilities. This is a genuine canonical checker deficiency exposed by lossless filing, not evidence that the archives asserted current universal support. The process nevertheless exited1; the canonical suite stopped here, and remaining mandatory checks did not complete. This occurrence cannot qualify the complete corrected candidate. The unchanged product99658 qualification is not invalidated by this newly filed historical-text interaction.

## Smallest sound repair and receiving route

Preserve all four historical Markdown files, exact bytes, paths and custody hashes. Correct the claim checker with a mask for only this complete explicit negative clause, replacing only that clause with neutral residual text. Compose it before the existing exact scientific-clause masks and continue scanning the remainder of the line under every applicable claim class. Do not add a broad history exemption or blanket `not ` escape.

Use the existing real-checker mutation controls in `tests/docs-portal.test.sh`, adding the actual Markdown form: exact denial passes; separate affirmative universal-host wording both before and after it fails; removing `not` or changing the clause to an affirmative fails; independent proof, signing, install and attestation suffixes still fail. The focused public-claim checker and affected existing test wrappers are sufficient to discriminate this fix before one successor canonical run. If the shared proof residual transform changes, run the existing proof-level wrapper as an affected consumer. Preserve all prior unchanged registry/helper/focused evidence; do not repeat unrelated scientific, model or native campaigns.

Publish a new exact commit/tree on the existing correction PR after focused receiving, retaining this failed run as adverse history. A successful terminal canonical receipt for that successor, including exact API/run/job/runner-checkout-tree identity and mandatory inner limits, is still required before full corrected-candidate qualification. Any previous “in progress” wrapper is historical and should be explicitly superseded by this completed/failure observation. Merge/integration, SPR acceptance and closures remain the user's decisions.

## Inner observation limits and evidence

The outer successful C5 prerequisite step reports `overall_admission: UNQUALIFIED`, `authority: NONE`, `native_admission: false`, `provider_acquired: false`, `original19_started: false` and `provider_imports: 0`. It grants no native acceptance. The final policy receipt reports `ACTIVE_POLICY_AND_RECEIPT_RETAINED`, `SNAPSHOT_ONLY_NOT_LAUNCH_EXCLUSION`, retained until ephemeral VM disposal; policy was not unloaded and receipt was not unlinked. Later VM disposal is not observed. These limits survive the outer step-success labels.

The complete raw metadata, full decoded job log, per-file hashes and structured findings are adjacent in `PUBLICATION-AND-FAILURE-READBACK.json`. The job log retains its UTF-8 BOM and trailing newline: **74,304 bytes**, **389 lines**, SHA256 **`ea0c1a5dba1bc68925912dd2784e038f81b69f8c86e03051dbc23df3995bece7`**. The machine report also hashes the four exact failed archive files as read from immutable commit2cba. No source edits, tests, reruns, commits, pushes, or external mutations were performed by this reviewer for this receiving task.
