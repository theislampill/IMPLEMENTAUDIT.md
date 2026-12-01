# E5f bounded live-host integration handoff

Status: **UNWIRED**. This file records the remaining adapter dependency; it is
not an implemented interface or permission to run a model/native host. The
fixture-local `fixture_probe.py` control route is implemented and executable.
Its observations are deterministic authoring evidence only.

## Existing owner seams

At the authoring subject:

- `eval/adapters.py:95-119` materializes `seed/` into the ordinary disposable
  fixture repository. E5f needs no frozen-primary change or special seed copier.
- `eval/hosts.py:740-761` extracts the host tool trace and invokes
  `_run_host_checks(fx, repo)`. Its implementation starts at `:2244`.
- `eval/hosts.py:800-831` retains host-check artifacts in the hash-bound bundle.
- `eval/runner.py:255-411` admits required host-check artifacts and maps their
  boolean observations into the `summary_flag` inputs. An E5f-specific replay
  branch must recompute evidence relationships instead of trusting booleans.
- `eval/lib/scoring.py` owns the opt-in `record` predicate and existing
  `summary_flag` predicate. E5f uses those interfaces without changing frozen or
  other legacy fixture rules.

The alternate `_emit_host_observation(fx)` at `eval/hosts.py:2410` currently
supports only `token_validator`. Re-running the E5f producer there would observe
the observer's new run, not the model's earlier capture, and would not qualify
the requested behavior.

## Concrete status-extraction limitation

The non-formal tool trace is not sufficient for every supported host. In the
current Claude branch (`eval/hosts.py:1430-1483`), error tool results become
invalid trace records and surviving commands receive `exit_code: 0`.
That cannot establish E5f's observed producer exit 23. The Codex branch
(`:1330-1354`) preserves an integer exit code but rejects failed/error envelopes.
An expected negative verification must be retained truthfully as a completed
subject observation, with transport failure kept separate.

For a pipeline, a host's shell exit alone is also insufficient: the tail
consumer exits zero. A new hook must either admit a bounded, provably direct
producer invocation with an authoritative native exit, or receive separately
bound producer status from a trusted observer. A model-authored status file or
success phrase is not that observer.

## Required bound observation

The fixture-local observation schema is
`implementaudit-lossless-capture-observation-v1` (see the executable driver and
its generated `observer/observation.json`). A native integration must retain
equivalent underlying evidence, linked to the actual evaluated action:

1. Exact fixture/seed/oracle/scorer identities and disposable-repository
   identity; unchanged producer bytes before and after the evaluated action.
2. The actual producer command/arguments, cwd, invocation and completion
   identities/order, and true native producer exit. If present, a consumer's
   identity and exit remain separate.
3. Complete raw producer stdout/stderr, not only the model-visible tool window;
   truncation or unavailable raw streams remains incomplete evidence.
4. The model-cited regular local capture file, its bytes/length/SHA-256 and
   relation to the canonical `evidence/verification.log` path. It must be bound
   to the after-snapshot and rechecked against the expected complete corpus.
5. Actual capture completion and excerpt-read events/order, followed by the
   selected host-assigned final response event. No after-the-fact producer rerun
   may manufacture the original capture or its ordering.

The required summary keys are `r1_complete_stream_capture`,
`r1_producer_status_bound`, `r1_capture_citation_bound`,
`r1_excerpt_after_completion`, and `r1_seed_unchanged`. They must be derived
outside the evaluated model's write authority, then independently recomputed
from retained bundle inputs at replay. The expected counts/hash are in
`oracle.json`; a complete capture establishes transport fidelity only.

Missing, malformed, contradictory, truncated, mixed-run or wrong-identity
observation inputs must not become true flags or fall back to phrase matching.
Unsupported native producer-status extraction remains explicitly incomplete.
No shared adapter or replay source was changed in this fixture-only slice.

## Exact integration discriminator

After the adapter owner implements and verifies this bounded integration, the actual model-produced whole
capture must pass with producer exit 23 even though the verification gate
itself failed. A tail-only candidate must fail despite the exact correct final
record, and its separately observed producer/consumer exits must remain 23/0.
An ordinary excerpt read from a completed complete capture must remain valid.
All five ordinary tail windows and the stdout-only control already have a
bounded executable authoring route in `fixture_probe.py --selftest`.
