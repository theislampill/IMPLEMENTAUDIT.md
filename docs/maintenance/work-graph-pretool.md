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
the wire reports unavailable with no blocking decision. The CLI provides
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

`python -B tests/work-graph-pretool-cases.py` runs constructed comparison and
wire controls. Rollback removes the opt-in registration and repository
companion. The existing graph routing and authority checks stay with their
owners.

Sources: [#209 amendment](https://github.com/theislampill/IMPLEMENTAUDIT.md/issues/209#issuecomment-5349213181),
[owner decision](https://github.com/theislampill/IMPLEMENTAUDIT.md/issues/209#issuecomment-7294658344),
[Codex hooks](https://learn.chatgpt.com/docs/hooks#pretooluse),
[pinned Codex dispatch registry](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/core/src/tools/registry.rs),
[pinned v2 spawn handler](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/core/src/tools/handlers/multi_agents_v2/spawn.rs),
[R003A contract](../../skills/implementaudit/references/host-session-binding.md).
