# Obeya

Obeya is a window that shows the work of one agent thread while you keep using Codex or Claude Code. Open one window per thread to watch several.

It is a viewer, not an authority. It cannot start, stop, approve or change anything. What it shows is a picture of what the thread announced and what its log recorded. A step shown as done is not proof that the work is correct.

## Start

In a terminal of your own:

    python -I -B -X utf8 obeya.py [LINK] [--once] [--tasks] [--store] [--board] [--all] [--plain] [--no-recent] [--seconds 1.3]

Then paste one of these:

- a Codex thread link, `codex://threads/ID`
- a Claude Code session ID, or a line that contains it, such as `claude --resume ID`

IDs that start with `local_`, from the Claude desktop app, are not session IDs and are not accepted.

`--once` prints one picture and ends. It works without a terminal. The window itself needs one, so it is for people, not for agents.

## What you see

- **ACTIVE / NOT ACTIVE / UNCLEAR**: whether the thread is in a turn now. The line below says whether you have to do something.
- **1 ACTIVE, 2 NEEDS ANDON, 3 FINISHED**: the tasks, children under their parents. `a` shows everything.
- Each card has the steps open, returned, accepted and joined. A skill task has the extra step loaded. A yellow `?` is a step that was never announced.
- Every task is in exactly one state: active, needs andon, finished or quiet. The numbers on the tabs count those states. Quiet tasks went a long time without a word: a broken task that nobody took for 24 hours is one of them. They appear only under `a`, and the tab line says how many there are. ACTIVE also shows parents that are kept for their children. They are marked and not counted.
- A task that ended BLOCKED, REFUSED or FAILED, or was rejected, is in NEEDS ANDON until somebody has it:
  - `audit-andon not fired`: nobody has it yet.
  - `handed to audit-andon NAME`: an audit-andon task for it is open. That one is in ACTIVE, the broken one is in FINISHED.
  - `diagnosed by NAME, but no fix or next try is visible`: the diagnosis ended and nothing followed. The broken task is back in NEEDS ANDON.
  - `tried again as NAME`: the same task was opened again under the same parent. The new try is in ACTIVE, the broken one is in FINISHED. If the new try also breaks, that one is in NEEDS ANDON.
  - After 24 hours without any new line in the thread, it becomes quiet.
- A red `≠` is a step that contradicts another block: another result was joined, a refused or rejected result was joined without a new try, an accepted or joined step is later called NO, or no block names what was joined. Such a task is in NEEDS ANDON.
- A yellow `?` is a step that no block announced on its own. A join that does not name its result, although a return did, says so in words.
- The card, the state and the parent's summary use the same steps. A child counts as joined there only if all its steps are green. Otherwise it is named as joined with a step missing or with a contradiction, or as blocked, refused or failed.
- BLOCKED without a return can still be followed by a real return. REFUSED, FAILED or a returned BLOCKED need a new try, which is a new OPEN.
- `unclear: ...` is a block that could belong to more than one task, that names another parent, or that names two. Obeya picks none of them. It shows the block on its own card in NEEDS ANDON.
- `DISPOSITION=SUPERSEDED` closes that one attempt. `DISPOSITION=REJECTED` does not: the work it was for is still owed. Children stay as they are.
- A child that ended before its parent was announced is linked to that parent when it appears.
- `announced ... ago, no worker seen` is an observation, not an error. Some tasks need no worker.

An audit-andon task belongs to a broken task when it is its child, or when it says `ANDON_FOR=<task>`. `ANDON_FOR` is optional. A `PURPOSE` that mentions the task is not a link. The same name with a higher number is not a link either: obeya only says that it may be the next try, and the broken task stays in NEEDS ANDON.

## The run store

If the thread works in an IMPLEMENTAUDIT run, this is the first screen. Key `4` or `b` changes to the announced tasks and `4` back. `--tasks` begins there. The sorting is the engine's own answer to "what now", the same that `status` gives the agent. Obeya only puts it in this order:

1. **WAITS ON YOU**: a question or a decision that only you can settle
2. **NEEDS A LOOK**: an open Andon, a task that failed twice, a helper nobody recorded, an owed audit-state, an outside effect that may have happened
3. **RUNNING**, with a note when the app says that a helper has ended since
4. **CAN GO ON NOW**
5. waits for something outside, blocked by other work, to settle before the end, optional

Then the rest of the project, also for a thread without a run:

- **OTHER RUNS IN THIS PROJECT**: one line for each open run with its progress, what waits on you and what needs a look, as its last command left it. Closed runs are only counted. A run whose copy is missing, broken or behind is shown as that.
- **MESSAGE BOARD**: how many questions and requests nobody has answered. Key `5` opens the board, `--board` begins there. `a` changes between this run and all messages, `u` between unanswered and all. Messages are information, no instruction and no permission, and the names on them are not proved.

Below that is the whole picture:

- every task with its parts below it, its last attempt and who did it, in the store's own words: RUNNING, RETURNED, REJECTED, ACCEPTED, JOINED, LOST. LOADED exists only in the blocks.
- helpers of audit-state, audit-assess, audit-implement and audit-andon, open waits, open Andons, and audit-states that are owed after a compaction.
- `≠` a block and the store say different things. Both sides are shown. Obeya does not choose. The store ahead of the blocks is no difference: the step was only not announced.
- `?` the block is newer than the store's last event, so it is not in the store yet.

The picture comes from `state.json` and `status.json`, the copies that the engine writes after every command. What the app did since then is in it only after the next command. Obeya compares its last event with the database and says so when they differ, or when the database is locked, damaged, missing or from another operating system. It finds the run through the engine's note about the session, otherwise through the folders named in the thread's log. Without a run the window looks as before.

## Keys

| Key | Does |
|---|---|
| up, down, page up, page down, home, end | pick a task or move the list |
| left, right | earlier or later steps of the task |
| shift+down or `m` | read the whole text, shift+up or Esc closes it |
| Enter, `c` | size of one card, of all cards |
| `1` `2` `3`, Tab, `a` | views |
| `4` | the run, and back |
| `5` | the message board, and back; there `a` this run or all, `u` unanswered or all |
| `r` | replay |
| `b` | back to the start screen |
| `q` | quit |

## Files and privacy

- It opens the log of the one thread that you chose, in `sessions` of `CODEX_HOME` (default `~/.codex`) or in `projects` of `CLAUDE_CONFIG_DIR` (default `~/.claude`). A thread you opened earlier in the same window is kept up to date.
- It never opens the logs of other threads or of workers. For those it uses file names and file times only. Thread names come from `session_index.jsonl`, by exact ID. It writes nothing in these folders.
- If the thread has a run, it reads `.IMPLEMENTAUDIT/runs/*/state.json` and `status.json` in that project, opens `run.db` and `board.db` there for reading only, and reads the engine's note in `~/.implementaudit/linked`. It writes, locks and repairs nothing there.
- It uses no network and no AI, and starts no other program.
- It writes one file: the IDs of threads you opened yourself, at most 9, so you can open them again. IDs leave the list after 24 hours of silence. The file is `obeya/recent.json` in `%LOCALAPPDATA%`, or in `$XDG_STATE_HOME` (default `~/.local/state`). `--no-recent` writes no file at all. Nothing is ever written in the program's own folder.
- To clear the list, delete `recent.json`.
- If a log is replaced or has damaged lines, obeya says so. It compares the beginning, the last part it read and the file's identity. A change only in the middle of a log is not noticed.
- Text from logs is cleaned of control characters before it is shown.

## Versions

Needs Python and nothing else. Tested with Python 3.11 on Windows 11 and Python 3.12 on Ubuntu (WSL). macOS uses the same code as Linux but has not been tested. The log formats belong to Codex and Claude Code and can change: read with logs of the Codex app 0.180.0-alpha.5.1, Codex CLI 0.175.0 and Claude Code 2.1.358.

## Limits

- The window needs at least 40 columns and 10 lines.
- In the views `1` to `3` only tasks announced with `CHILD_TASK` blocks appear. What a parent told a worker in its prompt is not shown.
- An archived thread is named as archived, not opened. A thread that was resumed may continue in another log file.
- The size of a card counts characters. Some wide characters can move a border by one column.
- Claude Code writes no "turn finished" line. Obeya takes the reason in the last message. After a crash a turn can look active for ten minutes.
- Whether a worker still runs comes from the chosen thread's log. After an hour without a sign, in that log or in the time of the worker's file, its state is shown as unknown. If the app stopped a Claude Code worker, the chosen thread's log says so and obeya shows it. Codex does not write that there, so obeya cannot show it for Codex.
- A block inside another fenced example is not counted, and obeya says how many it left out. A block quoted without such a fence looks the same as a real one.

## History

Obeya is new code. It is not the earlier dashboard proposal (issue 117, later issue 301) and does not complete it. It takes over one principle from it: the dashboard is a projection, never an authority. It is also separate from the repository evidence work (issue 300).
