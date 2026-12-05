# DG18 HC03 and HC05 supplemental capability evidence

Report state: **PARTIAL**. Authority ceiling: **NONE**. The two requested supplemental non-inference controls are evidenced. The original production/native DG18 qualification remains unchanged and unclaimed.

This supplement preserves the original report and index unchanged:

- Original report SHA-256: `1d9e911388d7e5bab7baee71b36f0e2839638777b2237d966494980732617275`.
- Original evidence-index SHA-256: `98ae984e1ac678d4cf8fbe46da2d64920d75588e31f6a4811b77e48ddcb82a4c`.

No previously successful case was rerun. No production source, original profile, credentials, observer, governance state, threshold or native subject was changed.

## Pinned subject and execution

The exact same official Claude Code 2.1.333 Linux x86-64 executable was used, SHA-256 `d8b4eb85b7df544a72d690779048ec5eff60c1475f00cdd4f73d0c473634967b`. `public-kit/qualify.py` verifies this hash before starting any case.

The actual invocation was:

```text
python3 public-kit/qualify.py --task-root <isolated-task>/harness-lab/supplemental --binary <isolated-task>/harness-lab/bin/claude-2.1.333
```

The portable script accepts the outer paths as arguments. Its fixed `/lab` and `/harness/claude` paths are sandbox mount points. It creates separate task-owned profiles for the two cases. The executable is read-only; no real home/profile or credential is visible. The loopback server never forwards requests. Only an inert test bearer value is supplied. Network and observation limits remain those stated in the original report: shared networking, no DNS or proxy configuration, no real provider credentials, optional traffic disabled, and no exhaustive socket-attempt tracing.

The server received exactly **two** POSTs, both `/v1/messages?beta=true` from `127.0.0.1`. The fixture generated all response text and usage values. Both native initializations reported `served_by_anthropic: false`. All results are **REAL_HARNESS_CONTROLLED_PROVIDER**, not fresh authentic inference or production observations.

## HC03 — actual native tool and custom-agent registration

A JSON file defined `dg18-registration-canary` with a harmless registration-only description, a bounded prompt, `Read` as its only tool, inherited model, `dontAsk` permission mode, and `maxTurns: 1`. The invocation used documented `--agents /lab/config/agents.json`, explicitly exposed `Read,Agent`, and used `--restricted`. It requested no actual tool or child invocation.

Observed native session: `757eb7d5-4de3-45d1-964a-62e95706a462`.

| Surface | Actual observation |
| --- | --- |
| Native `system/init.tools` | `Task`, `Read` |
| Native `system/init.agents` | Includes `dg18-registration-canary` alongside the built-in agents |
| Provider request `tools[].name` | `Agent`, `Read` |
| Terminal result | Native success result; exit 0 |
| Subagent execution | `subagent_stats.spawned` is 0; no tool use requested by the fixture |
| Hooks | `SessionStart`, `Stop`, `SessionEnd` |

The native metadata and provider-schema tool names differ (`Task` versus `Agent`). This is retained as observed. The request schema did **not** contain the custom agent name; registration is proved by the native agent inventory and the exact supplied configuration, not by pretending that the tool schema enumerated it.

This closes the evidence gap in the previous all-tools-empty controls **for registration and discovery only**. It does not claim live delegation, execution safety under arbitrary model actions, actual child identity, child result production, acceptance or JOIN.

The official CLI/subagent references document dynamic JSON definitions and the allowed fields: <https://code.claude.com/docs/en/cli-reference> and <https://code.claude.com/docs/en/sub-agents>. The exact executable's help also advertised this interface. Evidence files are `outputs/registration.native.json`, `outputs/registration.stdout`, `outputs/provider-requests.jsonl`, and `config/agents.json`.

## HC05 — partial stream, owned timeout and actual native termination

Observed native session: `3845a2bf-e694-463d-bba0-dd3830deb659`.

The provider sent valid SSE `message_start`, `content_block_start`, and `content_block_delta` events. The text delta contained the explicit fixture marker `PARTIAL_CONSTRUCTED_STREAM_NO_TERMINAL`. It intentionally sent **no** `content_block_stop`, `message_delta`, or `message_stop`, and held the response open.

An in-sandbox supervisor created and owned the actual native child. After **4.011318011995172 seconds**, its four-second deadline expired and it sent SIGTERM **directly to that exact child**, namespace PID 3. This was not a signal solely to the outer Bubblewrap wrapper. The supervisor then waited for native exit within the five-second grace allowance. It did not need SIGKILL.

| Surface | Actual observation |
| --- | --- |
| Stream events captured | `message_start`, `content_block_start`, `content_block_delta` |
| Native return code | 143 |
| Outer supervisor/wrapper return | 0; this reports supervisor completion, not turn completion |
| Terminal `result` records | **0** |
| Assistant transcript rows | **0** |
| Hooks | `SessionStart`, `SessionEnd`; no `Stop` |
| Provider calls for this case | 1; no retry observed before termination |
| Grace deadline exceeded | No |
| Actual native child waited | Yes |

The recorded disposition is `NO_NATIVE_RESULT_OBSERVED; TURN_COMPLETION_NOT_ESTABLISHED`. Partial text, orderly process termination and successful cleanup are not a terminal model result. The observed turn remained unfinished; no successful or failed semantic task result was manufactured.

This is a supervisor-deadline/SIGTERM control. `API_TIMEOUT_MS` was 60,000, so it does not establish the harness's own network-timeout, retry or eventual-error policy. It does not test SIGINT or SDK interrupt semantics. The official headless documentation describes SIGTERM as exit 143 with no result for the unfinished turn and SessionEnd handling: <https://code.claude.com/docs/en/headless>. The result above is an actual observation of that behavior for this pinned executable and constructed response.

Evidence files are `outputs/stalled-stream.native.json`, `outputs/stalled-stream.stdout`, `outputs/stalled-stream.hooks.jsonl`, `outputs/stalled-stream.wrapper.json`, and `reports/transcripts.json`.

## Cleanup, custody and public subset

Both exact native children and both wrappers were waited. The provider listener was closed, its thread ended, and the post-close connection probe returned 111 (connection refused). No running record remained. The two added transcripts contain zero compaction boundaries; they supply no production occurrence credit.

The public-ready subset is `public-kit/`: `qualify.py`, `native_supervisor.py`, `capture_hook.py`, `agents.json`, and `README.md`. It contains no hardcoded outer scratch path, executable, credential, profile or transcript. It uses only Python's standard library and the declared Linux sandbox prerequisites. The same supplied files were used for this supplemental execution; the README explains the reproducible invocation and the limits on its claim.

Raw profiles and transcripts remain local. The supplemental digest index seals the added command/output/config/report evidence and the public-kit files without modifying the original index. No product defect or production patch is established by these two controls. The focused final clean-candidate plugin-discovery check remains available when the root supplies its artifact.


Public derivation: ephemeral task-root paths normalized; original SHA-256 `5f08ea0e6babed9900ffcb4fee69d3a91e67c8f87813d8d82a850981b70f68f8`. Original record retained separately.
