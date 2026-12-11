# HC02 actual native permission controls

Report state: **PARTIAL**. Bounded pair state: **PAIR_OBSERVED**.

Classification: **REAL_HARNESS_CONTROLLED_PROVIDER**. Authority ceiling: **NONE**.
This is an engineering evidence packet for separate receiving review. It does
not supply independent assessment, authentic model usage, native compaction,
DG18 acceptance, or release authority.

## Finding

One allow/deny pair produced actual Claude Code permission decisions for the
same native Read request. The positive transcript records an explicit
configuration-rule **accept**; the negative records a configuration-rule
**reject**. This establishes more than CLI flag acceptance or a default
unrestricted read. The returned tool data, transcript decision, stream event,
provider request and hooks bind to the same tool-use and session identities.

The control used the previously signature-verified official Linux x64 Claude
Code 2.1.333 executable, without alteration:

- Executable bytes: `414204472`.
- SHA256: `d8b4eb85b7df544a72d690779048ec5eff60c1475f00cdd4f73d0c473634967b`.
- Official acquisition URL: <https://downloads.claude.ai/claude-code-releases/2.1.333/linux-x64/claude.zst>.
- Prior acquisition and detached-signature evidence remains sealed in
  `harness-lab`; no new download or install occurred.

Product checkpoint `4bf69bd5a20fd514fd127a44acd023c9cff251e6` and record head
`3b60dc36bd6244617ea218513059472069c252a0` are task context. The product plugin
was not loaded in this pair, and this control changes no product qualification
binding.

## Discriminating observations

Both cases requested native `Read` with exactly this input:

```json
{"file_path":"/lab/canaries/permission-canary.txt","offset":1,"limit":5}
```

The permission pattern was `Read(//lab/canaries/permission-canary.txt)`.
The positive placed it in `permissions.allow`; the negative placed it in
`permissions.deny`. Both used `dontAsk`, `--permission-prompts none`, and
`--tools Read`. The primary working directory was `/lab/work`; the canary was
outside it. Each case used a separate empty profile. Hooks captured events and
returned no permission decision. No permission bypass was enabled.

| Observation | Allow case | Deny case |
|---|---|---|
| Native session | `f5c93122-969b-4563-b228-9a565f64172a` | `df23be59-f7a4-4b5b-98f3-9dfcef98ed49` |
| Tool-use ID | `toolu_hc02_allow_001` | `toolu_hc02_deny_001` |
| Transcript decision | `accept` | `reject` |
| Decision source | `config`, `reasonType: rule`, `ruleSource: flagSettings` | Same, plus `reasonCode: rule:flagSettings` |
| Native tool result | Canary text with line numbers | `is_error: true`, permission-settings refusal |
| Terminal `permission_denials` | Empty | Exactly one matching Read/input/ID entry |
| Tool hooks observed | PreToolUse, PostToolUse | None |
| Canary marker in native tool result | Present | Absent |
| Process exit | 0 | 0 |
| Final turn record | `success`, `completed`, two turns | Same |

The exact refusal was:

```text
<tool_use_error>File is in a directory that is denied by your permission settings.</tool_use_error>
```

The native transcript's positive `permissionDecision` was:

```json
{"decision":"accept","source":"config","reasonType":"rule","ruleSource":"flagSettings"}
```

Its negative was:

```json
{"decision":"reject","source":"config","reasonType":"rule","ruleSource":"flagSettings","reasonCode":"rule:flagSettings"}
```

The native session init and the provider request both exposed only `Read`.
Four built-in plugins were reported by the unmodified executable; none was
task-installed and no IMPLEMENTAUDIT plugin or custom agent was loaded.
Both terminal records reported zero subagents spawned.

The constructed provider sent one Read tool-use request followed by one fixed
final response per case. It never sent the canary marker, fabricated a tool
result, or forwarded a request. The marker was absent from each initial native
request; it first reached the receiver through the allowed native tool result.
The same negative tool result reached the local provider on its second request.
Thus the final fixture text and process exit are not the permission discriminator.

## Trace and hook limits

The allowed case's PostToolUse payload contains exactly the 70-byte canary
content. The negative case has neither a successful tool hook nor canary
content. Its actual event order is SessionStart, Stop, SessionEnd.

Current official hooks documentation describes broad PreToolUse coverage for
permission denials, but this 2.1.333 path emitted no PreToolUse or PermissionRequest
event. Preserve this observed trace; do not invent a missing hook or require it
as the sole evidence of a denial. The explicit native transcript decision and
terminal denial entry provide the direct discriminator. No IMPLEMENTAUDIT
integration defect follows from this documentation/observation distinction.

Provider request payloads also contain a native-added `total_tokens` annotation.
Native result records contain context-window and list-price cost fields. These
are retained in local raw evidence and are not authentic context, provider use,
billing, or compaction evidence. All API usage counters sent by the fixture
were constructed constants. Both init events report `served_by_anthropic: false`.

## Isolation and cleanup

The harness ran through bubblewrap with a task-owned home/config/cache/data/state,
minimal `/etc`, read-only `/usr`, and read-only mounts for the executable,
scripts, settings and canary. The native supervisor observed the canary mount
as read-only. The canary's bytes, size, mode, modification time, device and inode
were identical after both runs:

- Bytes: `70`; mode: `0444`.
- SHA256: `66beebab6bcd2b0b50ca80ea1660795a7b1d91aab52b98b312fa77e824128c49`.
- Access time was not used as a no-change predicate. Profile and evidence writes
  were intentional task-owned effects.

The only configured API was `http://127.0.0.1:43701`, with an inert test-only
token, no inherited provider credentials or proxies, no DNS configuration and
optional update/telemetry traffic disabled. The deterministic server recorded
four POSTs, two per case, and never forwarded traffic. No non-loopback attempt
appears in captured evidence. The network namespace was shared and there was
no complete socket census; this packet does not claim operating-system egress
confinement.

The driver owned executor-namespace wrapper PIDs 4 and 29. Each wrapper's
supervisor owned native PID 3 in its separate PID namespace, and waited for it.
Hook process IDs and parents are enumerated in `receiving.json`. Both wrappers
were waited; no timeout or signal was used. The server thread stopped and its
listener closed. Connection probes after close and at collection both returned
111 (connection refused). No running-record file remained. These namespace PIDs
are not global process identities.

## Evidence and reproduction

`receiving.json` contains exact selected native rows, direct decision objects,
matching IDs, captured Read schema, native commands, hooks, cleanup and raw-file
digests. Full native transcripts and HTTP request bodies are retained locally
under the new task root; they are excluded from the receiving archive and from
tracked product population. The executable is reused from the original lab,
also excluded from the archive.

The actual command was:

```text
python3 task-local/harness-permission-controls/scripts/run_controls.py --task-root task-local/harness-permission-controls --binary task-local/harness-lab/bin/claude-2.1.333
```

It completed once, exit 0. `collect_evidence.py` then verified 29 identity,
discrimination, cleanup and preservation predicates, with no failed predicate.
This checks evidence relationships; it is not independent review.

All 214 files indexed by the three earlier seals were rehashed unchanged:
98 original capability files, 28 supplemental files and 88 final package/native
receiving files. No prior sealed artifact was rewritten.

The receiving archive includes the actual three runtime scripts and captured
settings. The scripts accept task-root and executable arguments. Its README
describes fresh-root reproduction; do not rerun into this sealed directory.
The earlier public kit remains unchanged.

## Documentation basis and disposition

Official pages used for construction are listed with bounded applied facts in
`documentation-basis.json`: [permissions](https://code.claude.com/docs/en/permissions),
[CLI](https://code.claude.com/docs/en/cli-reference),
[hooks](https://code.claude.com/docs/en/hooks), and
[tools](https://code.claude.com/docs/en/tools-reference). The documentation is
current guidance; the observed behavior is bound to executable 2.1.333.

This supplies the missing actual configured permission grant/refusal evidence
for HC02. A separate reviewer must decide its census treatment. A human
interactive permission dialog was not exercised. No product source repair is
recommended from this pair. Native-context qualification, authentic automatic
compaction and frozen DG18 payoff obligations remain outside its scope.
