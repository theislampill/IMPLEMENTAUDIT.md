# Delegated DAG PreToolUse interlock

The optional repository companion `scripts/work-graph-pretool.py` compares one
already bound R0035 TASK's delegated Codex v2 `spawn_agent` intake. Enqueuing
that cell is the protected DAG_DISPATCH effect. This profile limits the child
node to declared READ_ONLY work and covers one task name reserved in an
explicit owner session and worktree. Ordinary reads, mechanical currentness,
route support, other tool paths and other task names receive no decision.
Cheap serial work requires no registration or comparison.

Codex 0.172.0 routes `spawn_agent` through function PreToolUse before its
handler. The v2 handler consumes the request's `task_name` and `message`.
The hook compares the whole parsed request against an opaque planned request
digest. It never interprets the message as policy, executes it or supplies
replacement arguments. A matching comparison would leave normal host
permission flow in place through exit 0 with empty output. A selected denial
uses the documented blocking exit code 2. None of these outputs grants
permission, establishes READY, or accepts a route or JOIN. PostToolUse has no
comparison authority.

The R0035 compiler owns graph digest, stable node, delegated placement,
dependency readiness and writer/resource selection. The comparator consumes
those results and the R003A session/turn and worktree binding. The R0036
owner must also pin the exact node, graph dispatch and node input identities,
lane, reserved task name and planned request digest before the child exists. An already allocated child thread ID
is not asserted at PreToolUse. The current R0033 observation, where available
from the graph owner, is compared by digest.

## Host integration boundary

The synchronous documented registration for a separately authorized isolated
Codex v2 owner profile is `PreToolUse` with matcher `^spawn_agent$`:

```text
<ABS_PYTHON> -I -S -B <TRUSTED_SOURCE>/scripts/work-graph-pretool.py <RESERVED_TASK_NAME> <OWNER_SESSION_ID> <OWNER_WORKTREE>
```

Use a trusted absolute interpreter and independently owned artifact. The
reserved task, session and worktree belong to the owner's config. The selected repo-only
profile is for multi-agent v2. The matcher also resolves to `spawn_agent`
for v1 and by itself proves neither semantics nor runtime mode. A native
owner must independently identify the v2 occurrence, bind the actual source
and lifecycle, and qualify hook trust and failure semantics before activating
the profile. No default plugin or standalone package registers this hook.

The stock CLI has no authenticated R0035/R0036/R003A observation producer
wired. In an explicitly reserved profile, its selected enqueue reports
`OWNER_OBSERVATION_UNAVAILABLE` with exit 2. Valid unbound events receive
empty output and exit 0. If framing cannot identify a selected request,
the wire reports unavailable with no blocking decision. The Codex CLI provides
no JSON, environment or file path for callers to supply owner state.
The positive comparison is executed through the same decoder and response
adapter with graph state derived from constructed source and an in-process
constructed owner pin. This grants no live activation or prevention.

Native activation requires current authenticated owner observations and exact
v2 host behavior. The existing R003A portable reader supplies neither native
event provenance nor enforcement capability. Windows R003A custody is
unsupported. A disabled, untrusted or timed-out hook or missing event may
never reach the adapter and does not establish prevention. Protection from
concurrent enqueue or a change after the check depends on the dispatch
owner's own fences. Protecting arbitrary tools, other effects, physical
containment and activation are outside this evidence.

## Claude Code profile

`scripts/work-graph-pretool-claude.py` is an additive sibling profile for the
Claude Code host. It reuses the Codex profile's event decoder and request digest
and leaves that profile's code and wire unchanged. Its covered path is the
PreToolUse event for the subagent dispatch tool `Agent`. Claude Code 2.1.x
records that name in hook events and transcripts. The historical name `Task`
and every other tool get no decision (`UNBOUND_TOOL`). A host that reports
`Task` therefore has no coverage and no prevention claim.

Registration is the matcher `Agent` with this command:

```text
<ABS_PYTHON> -I -S -B <TRUSTED_SOURCE>/scripts/work-graph-pretool-claude.py hook <OWNER_DIR> <RESERVED_DESCRIPTION>
```

The reserved `description` value plays the role of the Codex reserved
`task_name`. The model must send it exactly. It matches
`[a-z][a-z0-9_]{0,63}`.

### Owner pin

Before the child exists, the R0036 owner runs the `pin` subcommand. It reads
the R0035 compiler's native run and frontier selection. It accepts only a
TASK that is READY, unblocked, PERMITTED, READ_ONLY with no writes, and placed
as `DELEGATED_EXECUTOR_CANDIDATE`. Otherwise it writes nothing. The pin
records:

- node, graph digest, dispatch ID and node input digest;
- route identity, writes and resources;
- lane;
- reserved description and the planned `tool_input` digest;
- owner `session_id` and worktree.

A SHA-256 seal covers the record. Only `CONSTRUCTED_FILESYSTEM` graphs are
pinned. Native continuity needs R003A attribution, which this profile lacks.
On Windows, R003A custody is unsupported. `revoke` deletes the pin.

The hook reads owner state only from `<OWNER_DIR>`. That path is fixed in the
owner's registration argv. The hook reads no environment for owner state and
nothing from the event. This resolves the Codex-side rule that no caller-supplied
JSON, environment or file path carries owner state: here the owner configures
the path and no caller names it. The seal detects change or truncation, not
authorship. Any same-user process that can write `<OWNER_DIR>` can replace the
pin. That includes the session's own shell tools. Protection against that
writer is NOT_CLAIMED. Keep the owner directory, trusted source and settings
file outside the session worktree.

### Decision order

| Event | Decision | Wire |
|---|---|---|
| Not PreToolUse | unavailable | exit 0, `systemMessage`, no block |
| Tool is not `Agent` | `UNBOUND_TOOL` | exit 0, empty |
| `description` not reserved | `UNBOUND_TASK` | exit 0, empty |
| Pin missing, unreadable, unsealed, for another description, or revoked | `OWNER_OBSERVATION_UNAVAILABLE` | exit 2 |
| `session_id` differs from the pin, or the event carries `agent_id` (a dispatch from inside a subagent) | `FOREIGN_EXECUTOR` | exit 2 |
| `cwd` differs from the pinned worktree | `FOREIGN_WORKTREE` | exit 2 |
| Keys outside `description`, `prompt`, `subagent_type`, `model`, `effort`, `isolation`, `run_in_background`, or a request digest different from the pin | `REQUEST_OUTSIDE_PROFILE` | exit 2 |
| In-process re-observation differs: node, lane, route, writer, resource, effect, eligibility or graph | `FOREIGN_NODE`, `FOREIGN_EXECUTOR_TASK`, `STALE_ROUTE`, `WRITER_CUSTODY_CHANGED`, `RESOURCE_CUSTODY_CHANGED`, `EFFECT_OUTSIDE_PROFILE`, `NODE_NOT_ELIGIBLE` or `STALE_GRAPH` | exit 2 |
| Everything matches | `MATCHING_DAG_DISPATCH_REQUEST` | exit 0, empty |
| Unparseable stdin | `INVALID_HOOK_EVENT` | exit 0, `systemMessage`, no block |

Blocking uses exit 2 with the reason on stderr. The hook never emits
`permissionDecision`, so a match leaves the host's normal permission flow in
place and grants nothing. A session ID mismatch on the reserved description
denies here. The Codex profile instead abstains on it, because there the
session is part of the registration.

The CLI has no fresh owner re-observation at hook time. After pinning, its
currentness is the owner's revocation. A graph, route or binding change
requires `revoke` or a new pin. The stale-state denials run against in-process
re-observations from the compiler.

Each hook invocation appends one line to
`<OWNER_DIR>/claude-pretool-receipts.jsonl` with:

- UTC time, session, `transcript_path` and `tool_use_id`;
- tool name, outcome, reason and exit code;
- request digest and keys;
- pin seal, pin request digest, node, graph, dispatch and input digests.

No prompt text is recorded. If the append fails, a matching request is refused
as `OWNER_OBSERVATION_UNAVAILABLE`. Receipts observe and never feed a later
decision. The `verify` subcommand pairs transcript `tool_use`/`tool_result`
blocks with receipts. The [live kit](work-graph-pretool-claude-live.md) holds
the exact registration, both arms and the read-back.

### Tested scope

- Host and path: Claude Code PreToolUse, matcher `Agent`, one reserved
  description per registration, for a delegated DAG_DISPATCH whose node is
  READ_ONLY. The owner targets Claude Code 2.1.333. A live claim names the
  version recorded by the live run.
- Fixture level (`tests/work-graph-pretool-claude-cases.py`): items 5–11 and
  15–17 of the amendment, as follows.
  - Item 5: a matching request continues and grants nothing.
  - Item 6: stale graph and route deny.
  - Item 7: foreign session, subagent origin and lane deny.
  - Item 8: writer and resource changes deny.
  - Item 9: a changed prompt, `subagent_type`, extra key or effect denies.
  - Item 10: other tools and unreserved descriptions get no decision.
  - Item 11: `Task`, `Bash`, `Read` and `Write` are unbound.
  - Item 15: prompt text claiming authority only changes the digest.
  - Item 16: PostToolUse is unavailable.
  - Item 17: an ineligible node gets no pin, and nothing sets READY.
  - The real command wire runs with a real pin file, a missing, tampered or
    revoked pin, malformed stdin and a non-isolated start.
  - The read-back classifier runs on constructed transcripts. A dispatch with
    no receipt is `NO_RECEIPT_UNAVAILABLE` (item 13).
- Live only: whether this host fires PreToolUse for `Agent` with this stdin
  shape and blocks on exit 2. Also whether a matching dispatch then runs the
  child, and whether a disabled or timed-out hook yields no receipt (items 12,
  13, 18 as host behavior). No live run has been performed by this change.
- NOT_CLAIMED: R003A attribution on this host, native graph continuity,
  protection against same-user writers to the owner directory, concurrent
  dispatch after the check, any tool other than `Agent`, any effect other than
  this DAG_DISPATCH, and package or plugin activation. No default plugin
  registers this hook.

`python -B tests/work-graph-pretool-claude-cases.py` runs the Claude profile
controls.

`python -B tests/work-graph-pretool-cases.py` runs constructed comparison and
wire controls. Rollback removes the opt-in registration and repository
companion. The existing graph routing and authority checks stay with their
owners.

Sources: [#209 amendment](https://github.com/theislampill/IMPLEMENTAUDIT.md/issues/209#issuecomment-5349213181),
[owner decision](https://github.com/theislampill/IMPLEMENTAUDIT.md/issues/209#issuecomment-7294658344),
[Codex hooks](https://learn.chatgpt.com/docs/hooks#pretooluse),
[pinned Codex dispatch registry](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/core/src/tools/registry.rs),
[pinned v2 spawn handler](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/core/src/tools/handlers/multi_agents_v2/spawn.rs),
[R003A contract](../../skills/implementaudit/references/host-session-binding.md),
[Claude Code hooks](https://code.claude.com/docs/en/hooks).
