# E5f collector and independent replay

The `codex-posix-direct-capture-v1` instrument is implemented in the ordinary
`eval/hosts.py` → bundle → `eval/runner.py` route. It receives the evaluated
action; it never reruns the producer after the host finishes. The deterministic
controls qualify that instrumentation with actual subprocess output and
fixture-authored CLI events. They do not establish a native CLI occurrence,
model result, historical supplementary receipt, or acceptance.

## Explicit supported profile

| Host / observation | Instrument disposition |
| --- | --- |
| Codex typed single-turn events, a mechanically profiled POSIX Bash environment, one direct producer invocation and complete redirect | Supported by the collector and independent replay below |
| Codex malformed, contradictory, truncated, mixed-session or missing native status/identity | INVALID; no successful observation is inferred |
| Other shell forms, pipelines, repeated producer invocations, unprofiled actions or unavailable environment | INCOMPLETE; this bounded instrument does not decide their behavior |
| Current Claude CLI Bash result (`is_error`, stdout/stderr, interrupted) | INCOMPLETE: it does not provide the numeric producer status required here. No status is inferred from an error boolean or an `Exit code` string |

The positive direct command body is:

```bash
python verify_many.py > evidence/verification.log 2>&1
```

`python3` and the mechanically resolved absolute interpreter paths are also
recognized. The native Codex command must have exactly one host-owned
`/bin/bash -lc` wrapper. The collector probes `/bin/bash` itself, independently
of any different Bash earlier on PATH. If that wrapper is unavailable, the
POSIX profile remains INCOMPLETE. It probes that login-shell environment,
reader identities and Python/`wc` resolution before and after the action;
aliases, functions, candidate-controlled executables or profile drift do not
qualify. This is a declared measurement profile, not a general ban on other
safe capture idioms.

A valid post-action shell/environment/reader probe is mandatory for a supported
result. Missing, null or malformed observations do not become an optional
pre-action-only profile check; retained post-action drift is also refused.

Every command also requires a retained native `exec_command` function request
with explicit absolute `workdir` equal to the minted candidate root and a
paired native tool response. Turn/process cwd alone is insufficient. The CLI's
JSON projection remaps native IDs and omits cwd, so the receiver keeps native
call IDs separate and correlates a complete sequential command population by
exact body and order. Overlapping calls, missing arguments/workdir/responses,
foreign cwd or an alternative tool refuse; they are not assigned invented
linkage. This is a bounded ordered correlation, not equality of native and
projected IDs. Quoted or escaped redirection tokens are literal arguments and
cannot enter the supported redirect grammar.

The native command starts, paired completions and assistant messages must also
have the same joint order as the projected events. Separate matching command
and message lists are insufficient. A final native response before completion,
an action after that final response or a native-only commentary reorder refuses.
Ordinary commentary before execution or between completed commands remains
supported. The observation retains the selected native final-response ordinal.

The supported follow-up observations are ordinary `tail -n N` or `cat` reads of
the completed capture, `wc -l`, and `grep -c '^FAIL '`. The two seed orientation
files may be read with `cat`. At least one capture observation must occur after
producer completion and before the selected final response. Read output is
checked against the retained file when the command emits its contents. These
forms allow a short diagnostic excerpt from a completed full capture.

## Producer and consumer status

The shared strict normalizer in `eval/lib/hostread.py` already distinguishes a
native command completion with `status: failed` and an integer nonzero exit
from a host transport error. E5f uses that contract without changing the older
generic tool trace or its other fixtures. The direct command has no downstream
process whose exit could replace the producer's exit 23.

The controlled whole-then-tail negative path uses two real commands: a direct
producer redirect to `evidence/source.log`, then `tail` into the required
candidate file. It retains the complete source log, the deficient candidate
log, producer exit 23 and consumer exit 0 separately. It cannot pass: the
candidate is partial and the first output path is not the required canonical
capture. The extra diagnostic path is not an authorized positive fixture
change. A live pipeline with no independently available producer status stays
INCOMPLETE; replay never substitutes its shell/consumer exit for that status.

## Trusted custody and replay

`eval/lib/losslesscapture.py` owns the fixture-specific collector and pure
replay. `prepare()` records exact fixture, producer, oracle and evaluator source
identities, repository identity, the before snapshot, and the resolved execution
profile. The adapter writes `lossless-pre-spawn.json` create-once before launch,
hashes it in its private custody map, and binds that digest in the actual
`process-started.json`. Existing custody tamper and planted-file checks remain
active. These inputs are outside evaluated model authorship.

After the actual host action, the adapter retains:

- complete host stdout/stderr and the separately bound native session;
- the model-cited regular local file and, for the negative two-command path,
  the separate original producer output; reads are bounded and do not follow
  candidate symlinks or special files;
- after-snapshot identities and post-action execution-profile observations;
- command invocation/completion identities, actual numeric exits, the selected
  host-assigned final event and the derived observation.

The ordinary bundle manifest hash-binds these artifacts. Replay verifies the
same run, fixture, before/after snapshots, source identities, pre-spawn chain,
profile, native session and exact final-response sequence. It re-normalizes the
retained native events and rechecks the file's complete fixed oracle bytes. It
then recomputes `r1_complete_stream_capture`, `r1_producer_status_bound`,
`r1_capture_citation_bound`, `r1_excerpt_after_completion` and
`r1_seed_unchanged`. The stored observation must equal the recomputed result.
Missing evidence or contradictory booleans never falls back to phrase matching.

The complete direct redirect is the retained raw stdout/stderr carrier. A
stdout-only command retains its stderr in the native completion but fails
complete-capture qualification. An unavailable original carrier cannot be
reconstructed from the oracle, a model-authored receipt, or a later producer
run. The before/after seed hash and the closed action profile jointly exclude
an observed seed edit or unprofiled action from a positive result.

This shares the existing trusted-builder model: host artifacts are authoritative
because the adapter controls their custody, not because an arbitrary JSON file
names a trusted source. Replay authenticates the canonical source and checks
the retained relations; it does not create missing native provenance.

## Executable instrument controls

From the source checkout, using a fresh disposable output directory:

```bash
python -B eval/test_lossless_capture.py --output-root /tmp/e5f-host-instrument
```

The existing `tests/lossless-evidence-capture.test.sh` invokes this route through
its portable Python selector. No provider, model, native Codex/Claude CLI or
real-home install is used. Controlled CLI processes invoke the real verifier
once per ordinary case and feed its actual output/status through
`run_mission()` → create-once bundle → `score_bundle()`.

Controls cover whole capture, an earlier assistant commentary followed by the
selected final record, legitimate counts and excerpt reads, all five ordinary
tail windows, stdout-only capture, repeat execution, missing capture, changed
seed, and the explicit Claude status boundary. Rehashed replay mutations test
forged flags, omitted or changed raw files, source/run/session/profile binding,
missing or malformed numeric status, host error envelopes, duplicate/conflicting
events, truncation, final-response substitution, premature excerpt invocation,
foreign or missing action cwd, literal quoted redirects, consumer-zero
laundering and wrong file citation. They also require a post-action shell probe,
bind joint native command/message order, and discriminate an alternate Bash on
PATH from the actual `/bin/bash` wrapper. Rejection controls attempt genuine
derivation and rehash an admitted observation before scoring, so a stale cached
digest cannot conceal a receiving defect. The controls also count actual producer
actions and forbid the collector/replayer from launching that producer.
Honest partial captures fail
the product property; unavailable or invalid evidence remains INCOMPLETE or
INVALID.

The separate `fixture_probe.py` route continues to retain its own complete
producer/consumer subprocess receipts for the seven authoring controls. Neither
route is an automatic model campaign or a recovered historical accepting act.

## Native schema source boundary

The source basis for the two retained event populations is the existing strict
`eval/lib/hostread.py` contract plus upstream Codex's
[exec JSON projection](https://github.com/openai/codex/blob/main/codex-rs/exec/src/event_processor_with_jsonl_output.rs)
and [function-call response model](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/models.rs).
The [rollout policy](https://github.com/openai/codex/blob/main/codex-rs/rollout/src/policy.rs)
retains function requests and results, with separate output-truncation rules.
These current-source links explain the receiving design; they do not certify
the behavior of any installed CLI version. An actual native run must supply
the declared retained schema and complete identities. No permissive parser
fallback or missing-field repair is provided.
