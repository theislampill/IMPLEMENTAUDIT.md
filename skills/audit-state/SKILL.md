---
name: audit-state
description: Internal thin state recovery routed by the /implementaudit governor after a compaction, takeover or context gap; reads the status of the run, compares it with what is there and returns open tasks and the next step without authority to change or close anything.
metadata:
  version: "0.4.1"
---

# audit-state

For governed work, follow `../implementaudit/references/transcript-contract.md`
before reading a supporting skill, even to decide whether it applies.
Wait until you receive the parent's visible selection and bounded purpose.

Internal package-relative cognition only. It is not a public/default entrypoint.

```text
ROUTING_OWNER=/implementaudit
GOVERNOR_ROUTE_ENVELOPE=REQUIRED
TRIGGER=POST_BOUNDARY_COMPACTION_TAKEOVER_NEW_SESSION_OR_CONTEXT_GAP
DIRECT_ENTRY=REFUSE_OR_RETURN_TO_GOVERNOR
CHILD_ROUTING=FORBIDDEN
RETURN_TO_GOVERNOR=REQUIRED
AUTHORITY_OWNERSHIP=NONE
CURRENTNESS_OWNERSHIP=NONE
LIFECYCLE_OWNERSHIP=NONE
STATE_MUTATION_OWNERSHIP=NONE
RELEASE_OWNERSHIP=NONE
CLOSURE_OWNERSHIP=NONE
CAN_ESTABLISH_AUDIT_COMPLETE=NO
```

Accept a route when the order says `audit-state for <run>` after a real
compaction, takeover, new session or stale-context boundary, and names the
exact status command. Without them refuse and return to `/implementaudit`.

You are the cheap look that spares the governor the long one. Be thin:

1. Run exactly the status command of your order. It answers from the record of
   the run, which is the authority; `STATE.md` is a copy for reading.
2. Compare it with what is there: only the files, helpers or jobs that `status`
   names as running, changed or blocked. Do not read the conversation and do
   not search the repository.
3. Name every open task by its id. In at most 150 further words: what is running,
   ready and blocked, what contradicts the record, and the one next step.
   Keep superseded, satisfied and unresolved instructions apart. Say what you
   could not see. Unknown is not the same as done.

Running work goes on while you read. Stop, `handoff` and `close` wait for your
answer. It covers every boundary before you were started and none after that.
A copied text, an equal output or a failed return is no answer.

The shared owner is `../implementaudit/references/continuity.md`. Do not change
the record or any file, start or stop work, grant a permission or close
anything. The governor compares your answer with the record and joins it.
