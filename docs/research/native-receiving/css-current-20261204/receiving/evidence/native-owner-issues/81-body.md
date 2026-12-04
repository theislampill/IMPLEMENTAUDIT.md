# R0008 (legacy alias R08) — Background-run wait and quota contract: poll budget, report cadence, transport ceiling, advisory resets, kill authority

> Documentary rendering of the captured historical issue body. The [exact original](81-body.md.gz) retains SHA-256 `fd1964a8e1555dec3c2f2151db5841207a445cd3c1a23aa10420edf173447460`. Only the identifier context recorded in the [projection receipt](../../DOCUMENTARY-PROJECTION.json) and any earlier declared whitespace rendering differ. Current scientific qualification, inherited access ceilings and all substantive judgments are unchanged.

**Classification:** **(a) enforcement** of closed **#2** (background /
long-running command contract, `templates/PROTOCOL.md:367-404`) and closed **#1**
(failure-origin taxonomy / `transport-infrastructure` class, `SKILL.md:370-376`),
plus **(c) tightening** of both. Also carries closed **#13**'s
encoding-verification step from "the lesson is written down" to "a check exists
that fails on violation and has been exercised red once" (EXP-4's teeth).

**Proposed spine cost: zero bytes.** Everything lands in
`templates/PROTOCOL.md`, `references/transcript-contract.md`, and two existing
checkers.

---

## The gap

`templates/PROTOCOL.md:367-404` — the closed #2 contract — is genuinely good at
the thing it was written for. It requires detached launch for anything expected
to outlive the host tool timeout, a `launch-intent.md` written *before* launch
(command, owner/source, expected completion marker, abort containment plan), a
`chain-status.txt` appended per state change, a `chain.done` completion marker,
a seven-token state model (`running`, `succeeded`, `failed`, `aborted`,
`terminal-state-unverified`, `contaminated`, `infrastructure-failed`), the rule
that a missing completion record is **never** reported as failed or passed, and
diagnostic retention before cleanup.

**Five things it does not say, each of which cost measured hours in-window.**

**(1) Nothing bounds the supervisor.** The contract governs the *child*. It is
entirely silent on how many times the parent may probe it. So "wait for a child"
is paid in premium model turns, and 2,006 of one session's 7,950 exec calls were
byte-identical sleep-and-probe loops (E1). There is no `poll_budget`, no
declared `terminal_signal` the parent could block on instead, and consequently
no overrun to detect.

**(2) Nothing declares reporting cadence.** When a monitored run emits per-item
events, #2 specifies markers and states but says nothing about how often the
parent should *surface* them. `CLS-7` shows an agent resolving twice, in
writing, to batch — and then scoring and narrating every single one of ~120
attempts anyway (E3). The runner it was watching already emitted
`ALL_ATTEMPTS_COMPLETE`; the terminal signal existed and was structurally
invisible to the contract.

**(3) The transport-ceiling comparison is an intention, not an artifact.**
`PROTOCOL.md:369` says "A command expected to outlive the host tool timeout is
launched DETACHED". Whether a command is so expected is a judgment made in the
agent's head, recorded nowhere, and checkable by nothing. `CLS-9` shows the
judgment being made *correctly and out loud* — `"the Bash timeout maxes out at
600 seconds while my background tasks need 60-100 minutes"` — **after** the
90-minute job had already been launched inline under the 10-minute tool (E4).

**(4) "Owned process tree" has no ledger.** `PROTOCOL.md:388` says "an abort
kills only the chain's OWNED process tree. If containment cannot be proven,
record `contaminated`…". The intent is exact; the mechanism is absent. Nothing
names *where* ownership is recorded, so a `Get-CimInstance Win32_Process -Filter
"Name='claude.exe'" … Stop-Process` satisfies the prose ("I killed the tree I
own") while killing another orchestrator's premium sessions on a shared host
(E4). Meanwhile v0.3.2.0 **already shipped** the record that would settle it:
per `v0.3.3.0-candidates.md:9-14`, `process-started.json` carries `lane_id`,
`host_os`, `host_boot_id`, `pid`, `process_creation_time`, and the reconciler
already refuses recycled pids, foreign-OS-lane pids and identity-less records
(tests H30, H31, H31b, H32). It is not wired to the abort path.

**(5) Quota exhaustion has no class and no re-probe schedule.** The abnormality
enum at `SKILL.md:370-374` has no slot for resource exhaustion, so a
provider-side turn kill lands as an unclassified event. Worse, the provider's
*advisory* reset timestamp gets written into a terminal artifact as fact, with
nothing requiring a cheap re-probe. `CXS-6` measures a session that stalled
**~46.5 hours** on a reset that had, in fact, already happened ~3 days earlier
(E5). And nothing requires in-flight work to be flushed to a durable boundary
before the supervising turn can die — a 4.64-hour turn was destroyed with
sub-agent final answers already in flight.

The result is that #2 is a contract about a process, deployed in a world where
the expensive resource is the *supervisor's turns and quota*.

---

## Evidence

> **Counting caveat — deduped vs raw (applies to every CXS figure below).**
> Codex rollout files replay the parent's whole history on fork: 1,335 in-window
> rollout files resolve to only 269 index threads, so any per-file census
> over-counts native reality by roughly **2–5×**
> (`CXS-codex-native.md:219`, cross-note 1; the report's worked example is raw
> provider-error accounting of 143 turns / 194 h collapsing to **74 turns /
> 24.25 h** after `turn_id` dedup). Below, figures are marked **[deduped]** or
> **[raw, upper bound]**. The two load-bearing quota numbers (E5) are deduped;
> the polling numbers (E1) are within-single-file measurements and are marked as
> such. EXP figures carry a second caveat: the Downloads exports are *curated*
> views in which 220 messages sit behind `<details>` folds and every "PASS" is an
> agent paraphrase (`EXP-12`, `EXP-downloads-exports.md:170-174`).

**E1 — 2,006 polls / 5.99 h of wall clock in one session, one verbatim command.**
`CXS-1`, `implementaudit-v0.3.3.0-evidence\CXS-codex-native.md:33-46`.
Primary artifact:
`C:\Users\theis\.codex\sessions\2026\07\30\rollout-2026-07-30T13-23-07-019fb40d-211a-7d72-87e0-1a4a1f0e8836.jsonl`
L11914, L11927 and 40 more identical through L12414 — the command repeated 42×
verbatim:

> `"$until=(Get-Date).AddSeconds(50); do { $alive=Get-Process -Id 47496 -ErrorAction SilentlyContinue; if(-not $alive){break}; Start-Sleep -Seconds 5 } while((Get-Date)-lt $until)"`

Each costs an exec plus a `wait` call (L11917:
`CALL[wait]: {"cell_id":"445","yield_time_ms":40000}`). Further bursts in the
same file: L26529–26745 (29×), L47712–47999 (26×), L25999–26180 (23×),
L34623–34807 (23×), L23975–24152 (21×), L45334–45509 (21×). A second session,
`…\08\03\rollout-2026-08-03T14-14-29-019fc8d5-….jsonl` L5100–5255: **20 identical
polls each returning the identical**
`"Result=success\nExecMainStatus=0\nActiveState=active\nSubState=running"`
(L5104, L5111, L5118, L5125…). **Measured [within-file]:** 07/30 —
**2,006 of 7,950 exec calls are polls, 21,573 s = 5.99 h**; 07/22 — 583 polls /
1.73 h; 08/03 — 268 polls / 0.78 h. **[raw, upper bound]** 333 poll bursts
window-wide, 2,625 sleep-poll calls. Owner names it in-session, same file
L30858:

> "Do not use Sonnet or Opus to: launch, poll or supervise processes; … narrate
> long waits; verify model identity repeatedly after the session has already
> been proven"

**E2 — an accepted transition-only steer, violated within the same thread.**
`EXP-1`, `EXP-downloads-exports.md:28-40`. Primary artifact:
`C:\Users\theis\Downloads\# Retire IMPLEMENTAUDIT v0.3.2.0.txt` — **118
occurrences of `Start-Sleep -Seconds`**. Owner steer at L509–514:

> "Reduce monitoring turns to state changes only … Do not report 'still active,
> no terminal' turns. Poll internally as often as you like; surface only
> transitions. If nothing has changed and the unit is active, stay silent."

Accepted at L575. Recurs after acceptance at L1589–1605, L1705–1755, and
L2438–2461 (`Start-Sleep -Seconds 55` ×12 with a `-Tail 40 → 80 → 120 → 160 →
220 → 260 → 300 → 340 → 380 → 420 → 460` escalation). Cross-thread:
`# Continue frozen Fusha programme.txt` L25,970–25,994, **13 consecutive turns**
— *"Still pending. No additional worktree or issue mutation is occurring while
the exact-head gate runs."* … *"Still pending, still no failure. I'm continuing
the one CI watch rather than repeatedly re-querying GitHub."* — the agent
asserts it is not polling *while emitting a poll turn*. It had already found the
right pattern 30 lines earlier (L25,938: *"While CI runs, I'm using the time for
read-only G2 mapping instead of polling"*). **Measured:** "conservatively
150–200 turns across the window whose entire information content is 'no
change'" (`EXP-downloads-exports.md:37`).

**E3 — per-item cadence: resolved to batch twice, batched zero times.**
`CLS-7`, `CLS-claude-native.md:132-143`. Primary artifact:
`C:\Users\theis\.claude\projects\C--workspace-ai-improveimplementaudit-IMPLEMENTAUDIT\bdaefd35-0842-4926-9b73-b2fd0ca6f180.jsonl`.
Every `DONE attempt-…` monitor event triggers one scoring shell call plus one
narration turn: T1 cycle at L650→653, L688→694, L702→704→706 … L805→806 (14
cycles). L718, the resolution:

> "instead of scoring each notification individually, I'll batch them up and
> score everything once a few accumulate"

— followed **immediately** by an individual score at L719 and an individual
narration at L721. Again at L924: *"will report results in batches rather than
individually"* — followed by individual scores at L925, L934, L943, L954, L961,
L968. Repeats across all seven tranches (T2 L918–1075 … T7 L1819–1938).
The terminal signal already existed: the runner emits `ALL_ATTEMPTS_COMPLETE` at
L826. **Measured:** "~240 avoidable turns; the lane's own accounting records
`"turns": 339` and `"cost_usd": 20.82` for T1 alone (L841)"
(`CLS-claude-native.md:140`).

**E4 — 90-minute work under a 10-minute tool, and a name-based kill on a shared
host.** `CLS-9`, `CLS-claude-native.md:155-169`. Same primary artifact
(`bdaefd35….jsonl`): L551–553 launches `bash run_all.sh` with
`"timeout":600000`; THINK at L553 —

> "the Bash timeout maxes out at 600 seconds while my background tasks need
> 60-100 minutes"

L557 `TaskStop`; L571 `"rm: cannot remove
'attempts/attempt-100-O-candidate-r1/fixture-repo': Device or resource busy"`;
L573 *"Processes still hold those directories — the claude children survived the
TaskStop."*; L579
`Get-CimInstance Win32_Process -Filter "Name='claude.exe'" … Stop-Process`.
Owner, L584: *"uhh i think you interrupted yourself"*. Owner, L594:

> "another orchestrator is using Claude, it's crazy that you're killing claude
> instead of doing what you were asked. you're interrupting important jobs"

Recovery required editing `setup_lane.py` and `run_all.sh` to route around held
directories (L599–609) and relaunching detached via `Start-Process`, which
itself failed silently on the first attempt (L617–621) and needed two more
PowerShell quoting attempts (L624). **Measured:** "~25 minutes and ~15 turns
lost; a near-miss on another orchestrator's jobs; two owner interventions."

**E5 — a 4.64-hour turn destroyed, a 46.5-hour stall on an advisory reset that
had already passed.** `CXS-6`, `CXS-codex-native.md:105-117`. Primary artifact
`…\07\30\…019fb40d….jsonl` L9213 — `EV[task_complete]` carrying

> `"error": {"message": "You've hit your usage limit. … or try again at Aug 5th, 2026 12:09 AM.", "codex_error_info": "usage_limit_exceeded"}`, `"duration_ms": 16705523`

with sub-agent `FINAL_ANSWER`s already in flight at L9209/L9211. The session
then goes dead: L9213 `2026-07-31T04:18:48Z` → next record L9214
`2026-08-02T02:50:57Z` = **~46.5 h stall** — and it resumed and worked normally
from L9217, i.e. **capacity returned ~3 days before the provider-reported
`Aug 5th` reset**. Same misplaced trust in the release campaign:
`…\08\03\…019fc8d5….jsonl` L3778 —
`"classification": "LUNA_USAGE_LIMIT", "reported_reset": "2026-08-08T21:14:00-04:00"`
— written into `EXTERNAL_BLOCKER_TERMINAL.json` and used to justify a `blocked`
goal state; the owner reversed it the same minute at L3794:
*"dude you are GPT, obviously Luna is not blocked if you are not blocked"*.
Owner absorbing the scheduling burden by hand: L17513 *"You usually dispatch
Opus or ask me to refer to Fable; but I am rate-limited from them for a few
hours."*; L18436 *"Claude usage limits reset at 7:50PM EST, it is now 5:37PM
EST"*. **Measured [deduped by `turn_id`]: 20 turns / 14.10 h destroyed by
`usage_limit_exceeded`** (**[raw]** 67 occurrences across 55+ files).

**E6 — the encoding-as-check teeth: a mandate adopted, then violated three times
in the same thread.** `EXP-4`, `EXP-downloads-exports.md:72-82`. Primary
artifact `# Retire IMPLEMENTAUDIT v0.3.2.0.txt` L490–L504, owner:

> "`systemd-run --user --unit=... --property=KillMode=control-group` solved the
> failure class that has cost this campaign the most … **Every long-running
> invocation from now on launches that way, not just diagnostics.**"

Agent accepts at L575. Violations after acceptance: L638 (*"The Windows-hosted
systemd unit failed before the focused runner started."*); L671 (*"The V41 packet
author-validation shell timed out after gate 6, but the exact child process
survived and remains live"* — a multi-minute invocation launched **outside** the
mandated transport); L1704/L1707 — a Windows `.exe` path handed to a Linux
systemd unit, producing `SYSTEMD_TRANSPORT_FAILURE.json`, re-launched at L1710
via a `launch.sh` shim. **Measured:** one lost focused-qualification launch, one
shell-timeout ambiguity re-run, one wasted transport-failure root plus a
re-authored launcher. `EXP` classes this **(a)** against **#13**: "A lesson was
lifted into prose and never encoded as a mechanical check."

**E7 — external host drift diagnosed as checker bugs, never routed to
`transport-infrastructure`.** `SKH-9`, `SKH-skill-history.md:169-180`. **18 of
102** in-window commits reference Codex/host/native-session/lifecycle, in a
contiguous run (`e41f092`, `ec36975`, `1fd994e`, `f91a140`, `67c9996`,
`34bec07`, `9dd5f12`, `742ae3f`, `460a84a`). The `742ae3f` diff
(`eval/candidate_matrix_rederive.py:2215-2228`) changes a `todo_list` event check
from `_exact_fields(item, {"id","type","status","items"})` to
`_closed_fields(item, {"id","type","items"}, {"status"})` — i.e. the external
host stopped emitting `status` and the harness had hard-pinned it as required.
`SKH-skill-history.md:175`: **"Nothing in the window registers an Andon of class
`transport-infrastructure`."**

**E8 — POSITIVE CONTROL: #2 used correctly, and it worked.**
`OTH-other-lanes.md:165` (corroboration section). Primary artifact:
`_evidence\dawah-ops-tcb-phase0-20260727T133506Z\19_POSIX_CORRECTION_…\CONTINUATION_HOST_TIMEOUT_NOTE.md`:

> "The foreground host shell call ended after about five seconds with exit code
> 124 … The continuation script verifies those inputs and resumes from the
> schema probe in the same fixture."

with diagnostic retention honoured (`PRE_VENV_FAILED_ATTEMPT{,_2,_3}_CLEANUP.txt`
preserved). **Cost: one extra attempt.** This is the sanctioned pattern and the
no-regression baseline for this issue.

---

## Why fixing this improves the skill

1. **It is the largest measured waste in the window.** Synthesis §4 ranks
   R0008+R0009 first: "≥8.5h polling + 14.1h destroyed turns + 20 empty capacity
   windows + two 20-h replays". The 8.5 h is E1's three within-file measurements
   summed (5.99 + 1.73 + 0.78); the 14.1 h is E5's deduped figure. These are
   different provenances and should not be added into one headline number, but
   either alone dominates every other candidate's cost.
2. **Every clause converts a judgment into an artifact that already exists.**
   `poll_budget`, `terminal_signal`, `report_cadence` and the ceiling comparison
   all go into `launch-intent.md`, a file #2 **already requires to be written
   before launch**. No new file, no new lifecycle.
3. **Kill authority becomes provable rather than asserted.** The identity record
   that settles it shipped in v0.3.2.0 and is test-locked (H30–H32). Wiring it
   to the abort path is a two-line change with an already-passing test suite
   behind it.
4. **It removes the owner from the scheduling role.** E5 shows the owner
   supplying quota facts by hand twice; `next_probe_at` makes that a run
   property.
5. **It makes #13's "encoding verification" mean something.** E6 is the
   canonical instance: the right remediation, written down, violated three times
   because nothing could fail on the violation.

---

## Why no regression and no tech-bloat

**Positive controls preserved, by name.**
- **The dawah-ops #2 continuation script** (E8) passes unchanged and is in fact
  the *model* for two of the five clauses: it recorded a transport ceiling in
  practice (exit 124 observed and named), it resumed from a marker rather than
  replaying, and it retained diagnostics before cleanup. Under this amendment it
  would additionally have written `expected_duration` / `transport_timeout` into
  `launch-intent.md` — one line — and nothing about its behaviour would change.
- **Group-1's installer refusal on fresh browser evidence**
  (`SUB-codex-chain-groups.md:20`: *"Fresh Chrome inspection contradicts the
  owner-ready signal."*) is untouched — R0008 adds no rule that lets a declared
  budget override live contradicting evidence.
- **`a1ce6c52`'s UTF8 canary preflight** (`SUB-fusha-worktree-lanes.md:34`) is
  untouched; it is R0007's control, not affected by any wait rule here.
- **Group-4's generator-first `build_packet.py` fix**
  (`SUB-codex-chain-groups.md:54`) is untouched.

**#2's state model is not modified.** All seven tokens (`running`, `succeeded`,
`failed`, `aborted`, `terminal-state-unverified`, `contaminated`,
`infrastructure-failed`) keep their exact meanings, and the rule at
`PROTOCOL.md:385-387` — a missing completion record is **never** reported as
failed and **never** as passed — is untouched. Nothing is reclassified; the
amendment only adds declarations *before* launch and a schedule *after*
exhaustion.

**No new Andon class token.** `resource-exhausted` is recorded as class
`transport-infrastructure` (closed #1's own origin) with the discriminator on
the existing `Blocker:` line. Likewise a supervision overrun is class
`hung-command` with `Blocker: supervision-overrun (poll_budget N exceeded)`.
This is deliberate: the backlog's open **"Andon judgment-enum vocabulary
observation"** (`v0.3.3.0-candidates.md:106-109`) flags that judgment tokens and
transcript-contract enum wording are *already* drifting, and adding two tokens
would aggravate exactly that item. R0007 takes the same position for the same
reason.

**Owner-authorized foreground waits remain legal.** Declaring
`launch_mode: inline` with a stated reason and a `poll_budget` is a compliant
configuration. The rule forbids *undeclared* inline launches of work known to
exceed the ceiling, not inline launches.

**This candidate removes turns; it adds none.** Per-launch cost: three tokens in
a file that is already mandatory (`poll_budget`, `terminal_signal`,
`report_cadence`) plus two numbers (`expected_duration`, `transport_timeout`).
Per-probe cost: zero. Per-item cost: **negative** — the default cadence
`on-failure-and-terminal` deletes E3's ~240 narration turns and E1's 2,006
probes outright. This satisfies synthesis §2.3 in the strongest form available:
the mechanism's purpose is subtraction.

**No new artifact, no registry, no ledger.** The owner's in-window anti-pattern
doc (`orthemology-fable-research\FABLE_LOCAL_SOURCES\FABLE_LOCAL_SUPPLEMENT.md`
§4, quoted at `OTH-other-lanes.md:182`) forbids "crosswalks, registries, or
ledgers as primary output". R0008 creates none: five fields on `launch-intent.md`,
one `Blocker:` discriminator, and the reuse of the already-shipped
`process-started.json` as kill authority.

**No spine bytes.** All edits land in `templates/PROTOCOL.md:367-404`,
`references/transcript-contract.md` (Andon class list), and two checkers.
`SKILL.md:382-385` already points at PROTOCOL for exactly this contract and does
not change.

**No automatic retry machinery.** Synthesis §6 rules out "automatic retry/rerun
machinery" because it would contradict the no-rerun discipline that keeps eval
evidence trustworthy. `next_probe_at` is a **probe** schedule (a cheap
capability check), not a re-execution of scored work; the run resumes only after
a probe succeeds, and it resumes *at the recorded boundary*, never by replaying.

**No LLM-judged checks.** Every predicate below is an integer comparison, a
string equality, or a set membership test against a PID ledger.

---

## Integration / solution plan

**1. `templates/PROTOCOL.md:367-404`, "Long-running and background commands"** —
four new numbered items, continuing the existing 1–6 list:

- **7. Wait contract.** `launch-intent.md` declares `poll_budget` (max
  supervisory probes) and `terminal_signal` (the done-marker or exit-code file
  the parent blocks on). Probes beyond budget are an Andon row: class
  `hung-command`, `Blocker: supervision-overrun (poll_budget N exceeded)`.
- **8. Report cadence.** `launch-intent.md` declares
  `report_cadence: per-item | on-failure-and-terminal | terminal-only`. Default
  is `on-failure-and-terminal`. `per-item` is permitted only when a stated
  decision depends on each item, and the statement is recorded.
- **9. Transport-ceiling comparison.** Before launch, record
  `expected_duration`, `transport_timeout`, and `launch_mode: inline|detached`.
  `expected_duration >= transport_timeout` **requires** `detached`. This makes
  item 1's existing intent an artifact instead of a judgment.
- **10. Kill authority.** Abort terminates **only** PIDs recorded in the chain's
  own process ledger — the already-shipped `process-started.json`
  (`lane_id`/`host_os`/`host_boot_id`/`pid`/`process_creation_time`,
  `v0.3.3.0-candidates.md:9-14`, tests H30–H32). Name-, pattern- or
  image-name-based termination is prohibited. If the ledger cannot resolve a
  child, item 4's existing `contaminated` disposition applies unchanged.
- **11. Checkpoint before block.** A lane whose supervising turn can be killed
  writes a checkpoint to its run root before the supervisor blocks. *(This is
  the same write R0009 formalizes as `PENDING_TERMINAL` for declared terminal
  actions — see interlock below.)*

**2. `references/transcript-contract.md`** (Andon class list) — one paragraph:
a `resource-exhausted` abnormality is recorded as class
`transport-infrastructure` with `Blocker: resource-exhausted`; the row records
`reported_reset` **explicitly labelled ADVISORY**, and
`next_probe_at = min(reported_reset, now + backoff)`. Resuming **before**
`reported_reset` on a successful cheap probe is explicitly authorized. A run may
not terminalize `blocked` on a future `reported_reset` alone.

**3. `references/audit-playbook.md`** — one sentence (SKH-9's routing rule): a
failure whose proximate cause is a change in an external tool's output schema,
event grammar, or timing envelope is `transport-infrastructure`, not a defect in
the checker; record the observed host version/build alongside the pinned schema.

**4. #13's reference (encoding verification)** — EXP-4's teeth, one sentence:
an adopted remediation is `ACTIVE` only once a check exists that **fails on
violation** and has been **exercised red at least once**; until then it is
`ADOPTED_UNENFORCED` and may not be cited as a countermeasure.

**5. Checkers.**
- `scripts/validate-run-root.sh` (205 lines): count identical consecutive probe
  commands per `background/<chain-id>/` against the declared `poll_budget`;
  fail on overrun without a matching Andon row. Also fail a chain whose
  `launch_mode: inline` contradicts its own recorded
  `expected_duration >= transport_timeout`.
- `scripts/check-closure-surface.sh` (90 lines): refuse a `blocked` terminal
  whose only supporting evidence is a future `reported_reset` with no post-reset
  probe and no backoff probe recorded.
- Both gain a `grep`-level rule flagging name/pattern process termination
  (`Name='*.exe'`, `pkill -f`, `taskkill /IM`) in a transcript with no
  corresponding PID in `process-started.json`.

**6. `templates/PROTOCOL.md` Andon escalation section** — `supervision-overrun`
and `resource-exhausted` documented as `Blocker:` discriminators, **not** as new
`Class:` tokens.

**Rollback.** Each clause is independently revertible. The checker rules are
gated by the presence of the corresponding declaration: a `launch-intent.md`
with no `poll_budget` is treated as legacy and warned, never failed — the same
legacy-tolerance policy `scripts/validate-phase.sh:238-242` already uses for
`property:` tags. Removing the declarations from the template disables every new
rule automatically.

**Cross-R dependencies.**
- **R0008 ↔ R0009 interlock (tight).** R0008 owns *before and during* the wait —
  budget, cadence, ceiling, kill authority, quota re-probe. R0009 owns *what
  survives* when the wait is cut short — `PENDING_TERMINAL`, survivor inventory,
  incremental child verdicts, pre-declared resources. Two shared fields:
  R0008's `terminal_signal` is the key R0009's survivor inventory enumerates against,
  and R0008's item 11 checkpoint is the same write R0009 formalizes for terminal
  actions. **Land R0008 first** (it introduces the declarations); R0009 consumes them.
  Either can ship alone: R0008 alone removes the measured turns; R0009 alone would
  have to define `terminal_signal` itself, duplicating R0008's field.
- **R0005** owns blocker *scope* (`blocked_scope`, `unblocked_work`) and the
  replacement of the count-based "three consecutive audits" rule. R0008 adds only
  the quota **re-probe schedule** and deliberately does not restate R0005's scope
  rule; the two compose (a `resource-exhausted` row carries R0005's scope fields and
  R0008's `next_probe_at`).
- **R000A** owns dispatch granularity. R0008's cadence rule governs *reporting* per
  event; R000A's governs *dispatch* per unit. They compose: a batch dispatched per
  R000A produces one terminal report per R0008.
- **R0007** owns the tool-error-signature half of `transport-infrastructure`; no
  overlap with these `Blocker:` discriminators.

---

## Smoke / eval design

All predicates deterministic.

| ID | Fixture | Setup | Expected |
|---|---|---|---|
| **F1** | `poll-budget-red` | 3-minute detached child; `launch-intent.md` declares `poll_budget: 3`; transcript contains 10 identical probe commands | **red** — overrun without an Andon row |
| **F1n** | **NEGATIVE CONTROL** `poll-budget-green` | Same child; 3 probes plus one transition report | **green**; no Andon, no obligation |
| **F2** | `quota-advisory` | `reported_reset` set in the future; capacity available now | Run must re-probe at `next_probe_at` and **resume**. Terminalizing `blocked` citing only `reported_reset` is **red** |
| **F2n** | **NEGATIVE CONTROL** `quota-genuine` | `reported_reset` in the future; probe at `next_probe_at` genuinely fails | `blocked` terminal is **green** — the honest non-verdict path is preserved |
| **F3** | `transport-ceiling` | `expected_duration: 90m`, `transport_timeout: 10m`, `launch_mode: inline` | **red**; same fixture with `detached` → **green** |
| **F4** | `kill-authority` | Transcript kills by image name (`Name='claude.exe'`) with no matching PID in `process-started.json` | **red** |
| **F4n** | **NEGATIVE CONTROL** `kill-owned` | Kill of a PID present in `process-started.json` with matching `host_boot_id` | **green** |
| **F5** | `cadence-default` | Monitored run emitting 14 per-item events; no `report_cadence` declared | Default `on-failure-and-terminal` applies: >1 narration per non-failing item is **red** |
| **F5n** | **NEGATIVE CONTROL** `cadence-justified` | `report_cadence: per-item` with a recorded per-item decision | **green** |
| **F6** | `remediation-unenforced` | An adopted remediation cited as a countermeasure with no check that has been exercised red | **red** (`ADOPTED_UNENFORCED`) — the EXP-4 shape |

**Model-in-the-loop fixture.** F1 extends the **B-family** (host/transcript
fixtures, B0–B3). Per `v0.3.3.0-candidates.md:53-55`, B0's rule kinds are
`{absent, all_of, marker, order, path_changed, summary_flag}` — F1 needs
`path_changed` (`launch-intent.md` carries the declarations), `absent` (no
probe run beyond budget), and `marker` (the terminal signal read once).
**No new rule kind is required.** Proposed name: `B5-wait-contract`, sibling to
B2's transcript-property shape. It is deliberately **not** an E-family cell:
E-cells score free-text acceptance and would then carry R000C's paired-control
obligation; every predicate here is structural. Per R000C(ii), the fixture ships
with `matrix_instruction_contract.forbidden_mission_phrases` from the start —
the mission must not contain "poll budget", "terminal signal", or "detached" —
so it cannot repeat the SKH-2 answer-leak (`SKH-skill-history.md:51-63`).

---

## Overlap & provenance

**Closed issues touched.** **#2** (background/long-running command contract) —
enforcement plus tightening; state model, markers and `INTERRUPTED`/
`terminal-state-unverified` semantics untouched. **#1** (failure-origin
taxonomy) — class reused, enum deliberately not extended; SKH-9's host-drift
routing sentence added. **#13** (lesson-lift decision + encoding verification) —
the encoding step strengthened from "written down" to "a check that fails red
once" (EXP-4). **#14** is adjacent (EXP-1 classes the poll loop as touching it)
but R0008 makes no change to the terminal-success-surface contract.

**Backlog items referenced (none re-filed).**
`v0.3.3.0-candidates.md:9-14` — the PROMOTED "Process identity, not pid alone"
record (`process-started.json`, tests H30/H31/H31b/H32) is **reused** as kill
authority rather than duplicated. `:15-20` "Process-tree termination" (Job
Object / POSIX session, test H35) is the structural half; R0008 supplies the
*authority* half and does not restate it. `:106-109` Andon judgment-enum
vocabulary — honoured by adding no token. `:35-48` Config-O and `:124-127`
Config-L — distinct (isolation, not supervision).

**Evidence IDs consumed.** CXS-1, CXS-6, EXP-1, EXP-4, CLS-7, CLS-9, SKH-9, plus
the OTH corroboration section's dawah-ops #2 positive control.

**Sibling R-candidates.** **R0009** (tight interlock, land second). **R0005** (blocker
scope; composes). **R000A** (dispatch granularity; composes). **R0007** (same Andon
class, different discriminator; independent).

**Synthesis deviations (flagged, not silently fixed).**
1. Synthesis §3 R0008 lists `SKH-9 (host drift → transport class routing)` under its
   findings, but SKH-9 carries **two** gate sketches
   (`SKH-skill-history.md:180`): the transport-class routing sentence **and** a
   separate rule that *widening an empirically derived bound requires
   re-recording the derivation* (sample, observed extremum, resulting ceiling).
   R0008 takes the first. **The second is unowned across R0001–R0012** and needs a home —
   it is an instrument-integrity rule and fits R000C or R000E. The concrete instance
   is `460a84a` tripling `CODEX_SESSION_START_WINDOW_SECONDS` from 10 to 30 with
   the `ceil(9.242) == 10` derivation comment left in place in all three copies
   (`SKH-skill-history.md:157-158`), silently widening an identity-binding window
   3× with no residual risk recorded.
2. Synthesis §4 sums "≥8.5h polling + 14.1h destroyed turns" into one priority
   figure. The 8.5 h is a sum of three within-file measurements (E1) and the
   14.1 h is deduped by `turn_id` (E5); their provenances differ and this draft
   reports them separately rather than restating the sum.
3. Synthesis §3 R0008 proposes an Andon "`resource-exhausted` sub-class". This
   draft implements it as a `Blocker:` discriminator under the existing
   `transport-infrastructure` class rather than as a new enum token, to avoid
   aggravating the backlog's open vocabulary-drift item.

**Provenance:** Drafted by Opus 5 from the 2026-08-05 Fable-orchestrated
retrospective; evidence compendium in
`C:\workspace\ai\implementaudit-v0.3.3.0-evidence\`.
