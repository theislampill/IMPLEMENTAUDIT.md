# Context-epoch continuity (#35)
The run survives the loss of a context. A summary of an earlier conversation is an OBSERVATION OF HISTORY, never authority. What was done, what is open and who said so stands in the record of the run ([engine.md](engine.md)). LIVE STATE WINS over remembered text.

## Boundary contract
A boundary is a compaction, a new session, a takeover, a handover or a gap that you notice yourself. Never claim a compaction that the app did not report. An uninterrupted turn adds no ceremony.

```text
COMPACTION_STOPS_RUNNING_WORK=NO
AUDIT_STATE_AFTER_BOUNDARY=REQUIRED
RUN_END_WHILE_AUDIT_STATE_OWED=REFUSED
STANDING_CONSTRAINT_ROLE=DO_NOT_PROMOTE_WITHOUT_LIVE_STATE
```

1. The SessionStart hook names the open run, the exact command line and whether an audit-state is owed. Without the hook call `status` yourself. A compaction that the app logged is found by Stop and by `resume` as well.
2. Start the audit-state helper first. Its order contains `audit-state for <run>`. Show the visible events of [Child-skill routing observability](transcript-contract.md#child-skill-routing-observability).
3. Helpers that were running go on. Ready work may go on as well, decided by `status` and never by the summary. Do not start a replacement for work that is still running.
4. When the helper has returned, read its answer, compare it with `status` and record it: `resume --helper <agent id>`. Correct with `item`, `reopen` or `reject` what does not fit.
5. Your first substantive message says what the run is, what is running, ready and blocked, and every difference you found.

Every boundary has to be covered by an audit-state that began after it. One that began before a later boundary does not cover that one, not even with the same state and the same words. One that began after the last boundary covers all before it, also those that a former session still owed. A gap that you noticed yourself gets the same helper, recorded with `helper <agent id> --purpose AUDIT_STATE --reason ..`. A start, a failed return, an equal text or a later right answer is no audit-state. Stop, `handoff` and `close` wait until it is joined. If it cannot be done, say so visibly; do not call the run finished.

`audit-state` is cognition. It grants no permission, closes nothing and makes no state current. The record does that.

A new session takes the run over with `open <run>` under its own session id. It owes an audit-state too, also when all tasks are done. The engine compares the files with the record and opens a finding for each difference. A shared folder or a quoted text does not make a session the owner of a run, and an unrelated chat stays free.

## What was already done
Refuse to repeat a satisfied one-shot: `Target already satisfied at <evidence>; no duplicate action taken. Current open state is <state>.` An identical new message of the owner is fresh authority, but does not undo what is there: a repetition needs a reopened task, a changed target or evidence that the first no longer holds.

Before an outside effect record the intent (`effect`), afterwards what is there (`effect-end`). An interruption in between leaves it open: look whether it happened, then settle it. So an unfinished one-shot is never lost, and a finished one is never done twice.

## Instructions
Kinds: `one-shot-action`, `standing-constraint`, `standing-authorization`, `persistent-objective`, `query-or-information-request`. Only a one-shot is satisfied; the others hold until the owner ends them, their scope ends or newer words replace them. A constraint stays binding, but does not become the active work because a summary retained it prominently.

Record as `item` what has to survive the context: the exact words where the wording matters, the source, and what it replaces. Permissions are never items; they are `grant`, with the owner's exact words. Do not copy whole conversations.

## Which model did the work
```text
model-identity: requested_model: <model> | actual_model: <model> | evidence: self-report|host-event:<id> | claims: bound|IDENTITY_UNBOUND
```
Prefer what the app logged over what a helper says of itself. If they differ, claims that rest on the model stay `IDENTITY_UNBOUND` until they were checked again. `round .. --model` refuses a review by another model than the one asked for.

## Where it lives
The record is local to the project and one writer at a time appends to it. `.IMPLEMENTAUDIT/host-notes.md` is local context, not authority; rules for everybody go through `AGENTS_UPDATE_DECISION`. The hooks read only the log of their own session that the app names, on this computer, and send nothing anywhere.

A run of version 0.4.0 or older (files `STATE.md` and `ROADMAP.md`, in a folder of their own or right in `.IMPLEMENTAUDIT`, refs under `refs/implementaudit/`) is history. Leave it as it is. Read it as evidence, and carry what is still open into a new run that names the old one in its title. Finished parts get a fresh look at their evidence before they are recorded as done; open ones become tasks. The start of a session, `status` and `open` name such runs as long as this version has no record of its own here.
