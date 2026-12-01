# Claude Code compaction occurrence source (R0033, additive)

Owner: `scripts/compaction-source-owner-claude-code.py`, profile
`claude-code-2.1.333-transcript-hook-occurrence-v1`. It sits beside the Codex
owners and changes none of them. The authority ceiling stays `NONE`. A
`JOINED_EVIDENCE_ONLY` result binds transcript bytes. It does not prove host
activation or runtime equivalence, and `host_producer_authenticated` stays
`false`.

## What counts as an occurrence

An occurrence is admitted only when all of these hold:

- An active R003A H0 binding exists for host `claude` and the native session
  id. The `bind-h0` anchor is recorded before the boundary, at the transcript
  EOF at bind time. Boundaries before the anchor are refused with
  `BOUNDARY_BEFORE_H0_NO_RETROACTIVE_H0`.
- An automatic `PreCompact` hook signal is recorded after H0, and its
  transcript size is at or before the boundary offset. A boundary with no such
  signal is refused with `BOUNDARY_WITHOUT_PRECOMPACT_SIGNAL`.
- The transcript `<CLAUDE_CONFIG_DIR>/projects/<munged-cwd>/<session-id>.jsonl`
  has a `{"type":"system","subtype":"compact_boundary"}` row that meets four
  conditions:
  - `compactMetadata.trigger == "auto"`. `manual` is refused with
    `NON_QUALIFYING_MANUAL_TRIGGER`.
  - `compactMetadata.preTokens` is an integer.
  - `version` is in `ADMITTED_VERSIONS` (`2.1.333`).
  - `sessionId` equals the bound session.
- The boundary is followed by a same-session `isCompactSummary: true` user row
  and then a non-meta `user` or `assistant` row (the re-entry). Until that row
  exists, `source_problem` is `COMPACTION_BOUNDARY_AWAITING_SAME_SESSION_REENTRY`.

Unknown shapes or versions are refused with `UNVERIFIED_DIALECT` and are never
inferred. Row shapes were checked against local 2.1.330 and 2.1.331
transcripts. The first live run must confirm 2.1.333, because no 2.1.333 row
had been observed when this profile was written.

The physical locator is recorded per occurrence:
- boundary `uuid`, `offset`, `bytes`, `physical_line` and row `sha256`
- `trigger` and `preTokens`
- the summary and resume locators
- the transcript path, physical id, prefix bytes and prefix sha256
- the H0 currentness
- the `PreCompact` and `SessionStart` event digests

The transcript prefix is append-only custody. Truncation, edits or a changed
file identity cause a refusal (`TRANSCRIPT_TRUNCATED`,
`TRANSCRIPT_PREFIX_CHANGED` or `TRANSCRIPT_PHYSICAL_CHANGED`). A partially
written tail row causes `TRANSCRIPT_TRUNCATED_OR_PARTIAL_TAIL`; retry it.

Pending keys are host-qualified as
`<store>/compaction-audits-v1/hosts/claude/<sha256("claude\0"+session)>/pending.json`.
Codex keys are `<store>/compaction-audits-v1/<sha256(session)>/pending.json`, so
they never alias. The R003A session index is keyed by session id alone, so one
store refuses to bind the same session id under both hosts instead of aliasing
them.

## Command sequence

All commands below are Git Bash. The scripts must run from the source peer
(`source-peers/native-runtime/skills/implementaudit/scripts`), because the owner
loads its adjacent `compaction-audit-pending.py` and `host-session-binding.py`.

```bash
PY="C:/Users/theis/AppData/Local/Programs/Python/Python311/python.exe"
S="C:/workspace/ai/improveimplementaudit/F-eng-r0033/source-peers/native-runtime/skills/implementaudit/scripts"
STORE="C:/Users/theis/AppData/Local/IMPLEMENTAUDIT-claude-r0033-store"   # outside every repo/worktree/run root
OWNER=claude-r0033-owner
SID=<native Claude session id>                                           # e.g. from /status or the transcript name
TRANSCRIPT="<CLAUDE_CONFIG_DIR>/projects/<munged-cwd>/$SID.jsonl"
CL() { "$PY" -B "$S/compaction-source-owner-claude-code.py" --store "$STORE" --owner-id "$OWNER" --session "$SID" "$@"; }
```

### 1. Bind H0 before any qualifying boundary

```bash
"$PY" -B "$S/host-session-binding.py" --store "$STORE" init --owner-id "$OWNER"
"$PY" -B "$S/host-session-binding.py" --store "$STORE" bind --owner-id "$OWNER" \
  --host-id claude --host-session-id "$SID" --controller-id <controller> --claim-id <claim> \
  --explicit-run-root <run-root-inside-worktree> --repository-identity <repo> \
  --git-common-directory-identity <git-common-dir> --worktree-identity <worktree> \
  --activation-event-id <event> --activation-receipt <receipt> \
  --continuity-generation G0001 --continuity-receipt <continuity-receipt>
CL bind-h0 --transcript "$TRANSCRIPT"      # -> H0_ANCHORED_BEFORE_BOUNDARIES
```

### 2. Register the hooks

Add this to the Claude settings for the session's runtime
(`<CLAUDE_CONFIG_DIR>/settings.json` or the project's `.claude/settings.json`)
before the first compaction. Leave `PreCompact` without a matcher so that
manual events are also recorded as non-qualifying. Give `SessionStart` the
matcher `compact`.

```json
{
  "hooks": {
    "PreCompact": [
      { "hooks": [ { "type": "command",
        "command": "\"C:/Users/theis/AppData/Local/Programs/Python/Python311/python.exe\" -B \"C:/workspace/ai/improveimplementaudit/F-eng-r0033/source-peers/native-runtime/skills/implementaudit/scripts/compaction-source-owner-claude-code.py\" --store \"C:/Users/theis/AppData/Local/IMPLEMENTAUDIT-claude-r0033-store\" --owner-id claude-r0033-owner hook" } ] }
    ],
    "SessionStart": [
      { "matcher": "compact", "hooks": [ { "type": "command",
        "command": "\"C:/Users/theis/AppData/Local/Programs/Python/Python311/python.exe\" -B \"C:/workspace/ai/improveimplementaudit/F-eng-r0033/source-peers/native-runtime/skills/implementaudit/scripts/compaction-source-owner-claude-code.py\" --store \"C:/Users/theis/AppData/Local/IMPLEMENTAUDIT-claude-r0033-store\" --owner-id claude-r0033-owner hook" } ] }
    ]
  }
}
```

The hook reads the session id and transcript path from its stdin. It always
exits 0 and never writes stdout, because SessionStart stdout would enter the
model context. It reports its outcome on stderr and records it in the pending
state. `SessionStart(compact)` also scans and registers occurrences whose
re-entry rows exist.

### 3. Let two automatic compactions happen, then read status

```bash
CL scan      # registers any boundary whose re-entry row now exists (idempotent)
CL status    # pending == [first, second]; available_scope; unmatched_precompact_signals
```

### 4. Reserve the first occurrence only

```bash
FIRST='{"id":"claude-boundary-<sha>","version":1,"kind":"COMPLETED_RESUMED_BOUNDARY"}'   # copy from status.pending[0]
echo "{\"child_id\":\"audit-first\",\"bounded_purpose\":\"audit first compaction\",\"scope\":[$FIRST]}" | CL reserve
```

The output includes `delivery_marker`, which has the form
`IMPLEMENTAUDIT_COMPACTION_OBLIGATION=<obligation_digest>`.

### 5. Spawn, observe, return and release the child

1. Spawn the child from the same session with the `Agent` (or `Task`) tool.
   Put the exact `delivery_marker` line in its prompt.
2. Have the child end with a final text line in this form:

   ```
   IMPLEMENTAUDIT_COMPACTION_RESULT obligation=<obligation_digest> status=SUCCEEDED covered=<first id>@1
   ```

3. Bind the child, then record its return and read the release subject:

```bash
echo '{"child_id":"audit-first","agent_id":"<agentId>"}' | CL observe-child
#   agentId: from <session-dir>/subagents/agent-<agentId>.jsonl; -> observation_id
echo '{"child_id":"audit-first","observation_id":"<observation_id>","result_row_uuid":"<uuid of the child final assistant row>"}' | CL return
#   -> return_digest
echo '{"child_id":"audit-first","return_digest":"<return_digest>"}' | CL release-subject
#   read-only -> subject, subject_digest
```

The spawn `tool_use` row must sit after the covered occurrence's re-entry rows.
Otherwise the result is `CHILD_NOT_FRESH_FOR_SCOPE`.

### 6. Join (first only) and read status back

```bash
echo "{\"child_id\":\"audit-first\",\"return_digest\":\"<return_digest>\",\"acceptance\":\"<subject_digest>\",\"covered\":[$FIRST]}" | CL join
#   -> JOINED_EVIDENCE_ONLY, covered == [first]
CL status    # pending == [second]; covered == [{first id, version 1}]
```

### 7. Export for a cold receiver

```bash
CL export > claude-episode-export.json
"$PY" -B "$S/compaction-source-owner-claude-code.py" --check-transcripts verify-export < claude-episode-export.json
```

`verify-export` reads no store and writes nothing. It recomputes the export
digest and checks these invariants:
- occurrence ids and H0
- covered and pending scopes
- return, acceptance and obligation digests

With `--check-transcripts`, it also re-hashes the recorded transcript prefixes.

## Refusals (selection)

| Condition | Reason |
|---|---|
| Session bound under `codex` only | `HOST_CUSTODY_UNAVAILABLE: host session binding is absent` |
| No anchor | `NO_H0_ANCHOR` |
| Duplicate hook delivery | `DUPLICATE_EVENT` |
| PreCompact with no boundary row | `SCAN_REFUSED` / `UNMATCHED_PRECOMPACT_NO_BOUNDARY_ROW` |
| Foreign session row | `FOREIGN_SESSION_ROW` |
| Foreign transcript | `FOREIGN_TRANSCRIPT` / `FOREIGN_TRANSCRIPT_LOCATION` |
| H0 rebind or tombstone after anchoring | `H0_CURRENTNESS_CHANGED` |
| Unreserved child | `FOREIGN_CHILD` |
| Child transcript rows from another agent | `FOREIGN_CHILD_TRANSCRIPT` |
| Join `covered` other than the reserved scope | `WRONG_COVERED_SCOPE` |
| Acceptance is not the release-subject digest | `ACCEPTANCE_NOT_EXACT_SUBJECT` |
| Conflicting retry | `CONFLICTING_RESERVATION` / `CONFLICTING_RETURN` / `ADMITTED_EPISODE_RETRY_DIFFERS` |

Controls: `tests/claude-compaction-source-cases.py`. Every transcript in that
test is a CONSTRUCTED fixture, not live evidence.
