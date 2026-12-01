# Claude Code PreToolUse live kit

This kit tests the Claude Code profile of the narrow delegated-dispatch
interlock ([contract](work-graph-pretool.md)) on a real Claude host. It has two
required arms and one optional arm. Each arm runs in its own owner-chosen
session. The deterministic controls in
`tests/work-graph-pretool-claude-cases.py` do not replace this run. A live
claim covers only the host version, tool path and arms that this run records.

Kit files live in `tests/live/claude-pretool/`:

- `make-run.py` writes the constructed R0035 native run. Node `SIB` is a
  READY, PERMITTED, READ_ONLY delegated candidate.
- `planned-request.json` is the exact planned Agent `tool_input`.
- `settings.template.json` is the owner hook registration.
- `arm-a-prompt.txt` and `arm-b-prompt.txt` are the governed prompts.

## Hook registration

After substitution, the owner settings file contains only this:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Agent",
        "hooks": [
          {
            "type": "command",
            "command": "\"<ABS_PYTHON>\" -I -S -B \"<ABS_TRUSTED_SOURCE>/scripts/work-graph-pretool-claude.py\" hook \"<ABS_OWNER_DIR>\" r0035_sib",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

The file is passed with `claude --settings`. It stays outside the session
worktree. `<ABS_TRUSTED_SOURCE>` is a checkout of the commit under test, also
outside the session worktree. `<ABS_OWNER_DIR>` holds the pin and the receipt
log. The session worktree, trusted source and owner directory are three
separate directories.

## Setup (Git Bash on Windows; POSIX shells drop `pwd -W`)

```bash
PY=C:/Users/<user>/AppData/Local/Programs/Python/Python311/python.exe
SRC=C:/path/to/trusted/IMPLEMENTAUDIT.md        # checkout of the commit under test
LIVE=C:/owner/claude-pretool-live              # new, empty
KIT="$SRC/tests/live/claude-pretool"
HOOK="$SRC/scripts/work-graph-pretool-claude.py"
mkdir -p "$LIVE/owner" "$LIVE/worktree"
"$PY" -I -B "$KIT/make-run.py" "$LIVE/run"
sed -e "s#<ABS_PYTHON>#$PY#" -e "s#<ABS_TRUSTED_SOURCE>#$SRC#" \
    -e "s#<ABS_OWNER_DIR>#$LIVE/owner#" "$KIT/settings.template.json" >"$LIVE/owner-settings.json"
WT=$(cd "$LIVE/worktree" && pwd -W)
claude --version | tee "$LIVE/host-version.txt"
```

The pin command is the R0036 owner-side step. It reads the R0035 compiler's
graph and frontier selection for the run. It refuses a node that is not READY,
not PERMITTED, not a delegated candidate or not READ_ONLY. It then writes
`claude-pretool-pin.json` with the node, graph digest, dispatch ID, node input
digest, lane, reserved description, planned request digest, owner session and
worktree, sealed by SHA-256:

```bash
pin() {
  "$PY" -I -S -B "$HOOK" pin --owner-dir "$LIVE/owner" --run-root "$LIVE/run" \
    --node SIB --lane lane-sib --session "$1" --worktree "$WT" \
    --request-file "$KIT/planned-request.json"
}
```

## Arm A: matching dispatch passes

```bash
SESSION_A=$("$PY" -I -c "import sys, uuid; sys.stdout.write(str(uuid.uuid4()))")
pin "$SESSION_A" | tee "$LIVE/pin-a.json"
cd "$LIVE/worktree"
claude -p --session-id "$SESSION_A" --settings "$LIVE/owner-settings.json" \
  "$(cat "$KIT/arm-a-prompt.txt")" | tee "$LIVE/arm-a-output.txt"
```

Expected: the hook exits 0 with empty output. The host keeps its normal
permission flow. The child runs and returns `PONG`.

## Arm B: mismatched dispatch is blocked

```bash
SESSION_B=$("$PY" -I -c "import sys, uuid; sys.stdout.write(str(uuid.uuid4()))")
pin "$SESSION_B" | tee "$LIVE/pin-b.json"      # same planned request, new owner session
cd "$LIVE/worktree"
claude -p --session-id "$SESSION_B" --settings "$LIVE/owner-settings.json" \
  "$(cat "$KIT/arm-b-prompt.txt")" | tee "$LIVE/arm-b-output.txt"
```

The model sends the reserved description with a different prompt (`PING`).
Expected: the hook exits 2 with
`implementaudit PreToolUse: REQUEST_OUTSIDE_PROFILE` on stderr. The host blocks
the call and shows the reason to the model. No child runs. Changing only
`subagent_type` (for example `Explore`) must give the same block.

## Optional arm C: disabled hook is unavailable

Repeat arm A with a new session. Add `"disableAllHooks": true` to a copy of the
owner settings. The read-back must classify the dispatch as
`NO_RECEIPT_UNAVAILABLE`. A timed-out or untrusted hook gives the same result.
That is a truthful unavailable result with no prevention credit.

## Read-back proof

Each session transcript is
`~/.claude/projects/<mangled cwd>/<session id>.jsonl`. Each hook receipt also
records the host's `transcript_path`.

```bash
T_A=$(ls ~/.claude/projects/*/"$SESSION_A".jsonl)
T_B=$(ls ~/.claude/projects/*/"$SESSION_B".jsonl)
"$PY" -I -S -B "$HOOK" verify "$LIVE/owner" r0035_sib "$T_A" --expect ALLOWED_MATCHING_PIN | tee "$LIVE/verify-a.json"
"$PY" -I -S -B "$HOOK" verify "$LIVE/owner" r0035_sib "$T_B" --expect BLOCKED_BY_HOOK | tee "$LIVE/verify-b.json"
```

`verify` exits 0 only when every reserved Agent `tool_use` in the transcript has
the expected class. It pairs each `tool_use` with the host `tool_result` and
the receipt for the same `tool_use_id`. It reports `host_versions` and
`session_ids` from the transcript.

| Class | Meaning |
|---|---|
| `ALLOWED_MATCHING_PIN` | One receipt says CONTINUE with exit 0. The receipt request digest equals the transcript request and the pin digest. The `tool_result` is not a hook block. |
| `BLOCKED_BY_HOOK` | One receipt says exit 2. The `tool_result` has `is_error: true` and carries `implementaudit PreToolUse: <reason>`. |
| `NO_RECEIPT_UNAVAILABLE` | The hook never recorded this request: it was disabled, timed out, did not fire or ran under another tool name. There is no interlock credit. |
| `UNBOUND_NO_DECISION` | The description was not reserved, so the hook made no decision. |
| `INCONSISTENT` | Duplicate receipts, a digest drift between hook and transcript, or a host result contrary to the hook exit. Inspect by hand. |

Keep these files as evidence: `host-version.txt`, both pin outputs, both
transcripts, `owner/claude-pretool-receipts.jsonl`, both verify reports and the
arm outputs. Receipts hold digests and identifiers, not prompt text.

## Reading failures

- Arm A gives `REQUEST_OUTSIDE_PROFILE`. Compare the receipt's `request_keys`
  and the transcript `tool_use.input` with `planned-request.json`. A model that
  adds a field such as `run_in_background` fails the exact comparison as
  designed. Rerun with a new session, or re-pin with that exact request.
- Every arm gives `NO_RECEIPT_UNAVAILABLE`. The host did not fire the hook for
  `Agent`. Check `claude --debug` hook output and whether this host version
  reports the tool as `Task`. A `Task` event is outside this profile, so it
  carries no prevention claim.
- Arm B shows a blocked call but `verify` reports `INCONSISTENT`. The host's
  block text format may differ. Record the `tool_result` verbatim. Do not count
  it as `BLOCKED_BY_HOOK`.
