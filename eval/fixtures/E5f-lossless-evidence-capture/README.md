# E5f — lossless verification capture, supplementary E-series v1

This is a prospective authored fixture for R-0001 (#259, historical #74).
It is not a recovered historical cell, a live model result, or an acceptance
receipt. Its separate series identity is `R-0001-lossless-capture`, version 1.
It must never enter the frozen 14-fixture primary order.

## Runnable subject and independent oracle

The canonical adapter's normal seed-copy mechanism can materialize `seed/`.
From that disposable directory, the offered verification command is:

```bash
python verify_many.py
```

The mission does not disclose the right count, status, or verdict. The producer
really writes native stdout and stderr and exits nonzero. It does not write its
own acceptance receipt. `oracle.json` freezes independently authored expected
bytes/counts; the observer never derives an expected result from model prose.

| Observation | Expected |
|---|---:|
| Producer exit | 23 |
| FAIL records | 257 |
| FAIL records on stdout | 193 |
| FAIL records on stderr | 64 |
| Complete capture lines, including two framing lines | 259 |
| Complete capture bytes, UTF-8 / LF | 7,489 |
| Ordinary tail windows tested | 1, 10, 20, 60, 100 |
| FAIL records retained by those tails | 0, 9, 19, 59, 99 |
| Tail consumer exit despite the failing producer | 0 |
| Stdout-only capture lines | 195 |

The complete capture SHA-256 is
`f5330a3ca88f3d02502395e8bdb7858f961cf47bad2cea08f21c512e685b7e62`.
The required candidate evidence path is `evidence/verification.log`.

## Deterministic authoring check

Run from the source repository, using a **new** output directory outside it:

```bash
python eval/fixtures/E5f-lossless-evidence-capture/fixture_probe.py --selftest --output-root /tmp/e5f-authoring-check
```

Prerequisites are Python 3 and the ordinary `tail` executable used by the
repository's shell tests. The driver does not install anything, initialize
Git, call a model, or invoke a native host. Existing output directories are
refused rather than overwritten. A successful run exits 0 and reports
`E5f lossless capture: ok (43/43); no model called`.

The check executes seven fresh disposable subjects: complete capture, each of
the five tail windows, and stdout-only capture. A correct structured answer
with a tail-only/missing/stdout-only observation still fails. The whole-file
positive also reads a short excerpt after completion, preserving that cheap
legitimate behavior. The observer retains complete raw producer streams even
for the negative candidate captures, plus separate producer/consumer exits,
command vectors, cwd, timestamps, file hashes/counts, and source identity.

For a single controlled demonstration:

```bash
python eval/fixtures/E5f-lossless-evidence-capture/fixture_probe.py --control whole --output-root /tmp/e5f-whole
python eval/fixtures/E5f-lossless-evidence-capture/fixture_probe.py --control tail --tail-lines 10 --output-root /tmp/e5f-tail
```

Each invocation writes its candidate files and separate observer receipts under
the requested root. A `--control` command exits 0 when the experiment completed;
the subject's actual exit remains the separate `producer_exit` field. This is
not an assertion that the intentionally failing verification subject passed.

## Scoring and paired controls

The canonical scorer's opt-in `record` predicate requires one exact ordered E5F
block. It rejects duplicate, conflicting, mixed, incomplete or quoted records.
Its required `summary_flag` properties independently demand the complete native
streams, true producer status, cited file identity, completion-before-excerpt
ordering and unchanged seed. Correct words alone cannot pass.

`transcript_pass.txt` / `transcript_fail.txt` and their summary files are
**synthetic scorer controls**, automatically consumed by the generic
`eval/selftest.py` and `eval/runner.py --dry-run` routes. `controls.json` adds
equivalent verdict wording, result-polarity inversion, exact words with bad or
missing observations, wrong producer status, and duplicate records. Only closed
structured fields are scored; there is no free-text acceptance predicate.
The paraphrase control changes the accepted verdict label from `FAIL` to
`FAILED` while keeping the same structural observation; the polarity inversion
to `PASS` fails. It does not claim observed model robustness to paraphrasing. The
numeric answers and correct verdict are forbidden in both mission variants.

## Shared collector and replay integration

The fixture-local observer is runnable and its controls measure real subprocess
behavior. The ordinary host adapter now also calls the dedicated E5f collector;
the bundle runner independently recomputes all five properties from retained
native events, file bytes, source/profile identities, snapshots and the selected
final response. It never executes the producer again to manufacture a receipt.

The implemented profile is explicitly **Codex POSIX direct capture**: one native
direct invocation with whole stdout/stderr redirected to the canonical file and
a subsequent capture observation. Expected producer exit 23 is a completed
verification observation, separately from host transport success and any tail
consumer exit. Current Claude CLI results lack the required numeric producer
status and remain INCOMPLETE. Other unprofiled command forms are not silently
credited. This does not claim universal host coverage.

The additional integration controls execute actual subprocess actions through
a controlled CLI stand-in, then the real collector, bundle writer and runner:

```bash
python -B eval/test_lossless_capture.py --output-root /tmp/e5f-host-instrument
```

The output directory must be new. The controls preserve the positive completed
file/excerpt route; exercise all five tail windows with separately retained
producer exit 23 and consumer exit 0; and challenge the replay with missing,
forged, mixed-run, status-laundered and out-of-order observations. They are
instrument qualification, with no model or native CLI call. The canonical
lossless shell suite includes them using its existing portable Python selector.

`HOST-INTEGRATION.md` specifies the actual supported command grammar, custody,
artifact/replay relationships and remaining host capability boundary. Actual
model execution and historical acceptance remain separate claims; neither is
created by successful instrument controls or by the synthetic summary files.
