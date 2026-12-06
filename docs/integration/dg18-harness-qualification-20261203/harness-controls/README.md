# Claude 2.1.333 local capability controls

This small kit reproduces two non-inference checks using the real pinned Claude Code executable and a deterministic loopback server:

1. **HC03 registration:** register a harmless CLI-defined agent and expose only the `Read` and `Agent` tools. Read back actual native initialization metadata and the tool schema names sent to the local provider. The fixture requests no tool or agent invocation.
2. **HC05 incomplete stream:** send native SSE message-start and partial-text events, then deliberately stall. An in-sandbox supervisor owns the exact native child, sends SIGTERM after four seconds, waits for it, and records any terminal result or its absence. The deadline is a supervisor control, not an observation of the provider's own timeout policy.

These are `REAL_HARNESS_CONTROLLED_PROVIDER` observations with authority `NONE`. All provider text and usage integers are constructed. The kit does not perform remote inference, authenticate an upstream model, manufacture a natural compaction, create governance state, change rotation thresholds, or establish production completion.

## Requirements

- Linux x86-64 with the usual glibc `/usr`, `/lib` and `/lib64` layout.
- Python 3.11 or later for the launcher and `/usr/bin/python3` in the sandbox.
- `bwrap`, with working unprivileged user, mount and PID namespaces.
- An already acquired official native Claude Code **2.1.333** binary, SHA-256:

  `d8b4eb85b7df544a72d690779048ec5eff60c1475f00cdd4f73d0c473634967b`

The script refuses a different executable hash. Obtain the binary through the official release process and verify its signed manifest. The qualified release manifest SHA-256 is `290cedf042449aaaaa4748cfc3dbac31b78b06ea9bbd5c759bba77fd25597939`, with signing fingerprint `31DDDE24DDFAB679F42D7BD2BAA929FF1A7ECACE`. This kit does not download software, install dependencies, or read the user's existing Claude configuration.

Official setup and integrity instructions: <https://code.claude.com/docs/en/setup>.

## Run

Keep the four Python/config files together. Use a new, nonexistent output directory for each invocation. Even an empty or sentinel-marked existing directory is refused, so a failed launch cannot reuse a prior native result:

```bash
python3 qualify.py \
  --task-root ./capability-run \
  --binary /path/to/verified/claude-2.1.333
```

`--task-root` and `--binary` are resolved from the caller's working directory. There are no hardcoded outer workspace paths. `/lab` and `/harness/claude` are deliberately fixed paths **inside** the sandbox. The script prepares the minimal task-owned configuration, profile and canary files, mounts the executable read-only, and starts only a loopback fixture server.

The environment is an explicit allowlist: it includes an inert local bearer value and a fixed `127.0.0.1` API endpoint, and excludes real provider credentials and inherited proxy configuration. Optional telemetry, updates and connector discovery are disabled. The sandbox has no real home profiles or DNS configuration. **Networking is shared, not OS-enforced loopback-only.** The server never forwards requests. The kit does not claim an exhaustive socket-attempt census.

The registration session uses the documented `--agents` JSON/file interface and `--restricted`. See <https://code.claude.com/docs/en/cli-reference> and <https://code.claude.com/docs/en/sub-agents>. The stalled session's SIGTERM control is separate from a user interrupt; the documented distinction is at <https://code.claude.com/docs/en/headless>.

## Read the results

Start with `capability-run/reports/summary.json`.

- `outputs/registration.native.json` contains the real native `system/init`, exit code and terminal result.
- `outputs/provider-requests.jsonl` records request hashes and actual outgoing tool names, without recording authentication values or whole prompts.
- `outputs/stalled-stream.native.json` records the exact signal target, deadline, exit code, stream event types and terminal result list.
- `outputs/*.hooks.jsonl` contains actual command-hook payloads.
- `outputs/listener.json` records server ownership, closure and a post-close connection probe.
- `reports/transcripts.json` records native transcript hashes and row types; raw transcripts remain under the disposable profiles.

In the qualified run, native registration metadata named `Task` and `Read`, while the provider request named `Agent` and `Read`. The canary appeared in the native agent inventory. Preserve this observed alias distinction rather than rewriting raw evidence.

The stalled run emitted `message_start`, `content_block_start`, and `content_block_delta`, then exited 143 after direct SIGTERM. It emitted `SessionEnd`, no `Stop`, and no terminal `result`; its transcript had no assistant row. A supervisor exit, partial text, or successful cleanup does not establish a completed model turn. Different outcomes must be retained as observed instead of forced to match this example.

The procedure is reproducible; native UUIDs, timestamps, process IDs and their digests naturally vary. Do not reuse a previous run's identity as if it belonged to a new process. This kit does not test remote quota, native automatic timeout/retry policy, live tool execution, child completion, compaction, rotation or cold receiving.

## Files safe to copy into a reviewable source change

This directory contains only `qualify.py`, `native_supervisor.py`, `capture_hook.py`, `agents.json`, and this README. Keep generated profiles, transcripts, downloaded executables, task outputs and diagnostics out of tracked source. No license or publication decision is made by this kit.
