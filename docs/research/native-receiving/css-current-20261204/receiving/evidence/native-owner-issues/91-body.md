# R0012 (legacy alias R18) — Mechanical second-order recurrence trigger: give #7's governing-rule judgment a deterministic firing condition

> Documentary rendering of the captured historical issue body. The [exact original](91-body.md.gz) retains SHA-256 `311a77c17e8274b3c998ce2cfde76cbb039300a4f0f0edb28c9baec60d76679b`. Only the identifier context recorded in the [projection receipt](../../DOCUMENTARY-PROJECTION.json) and any earlier declared whitespace rendering differ. Current scientific qualification, inherited access ceilings and all substantive judgments are unchanged.

**Classification:** **(a) enforcement → (c) tightening** of closed **#7**
(second-order recurrence / governing-rule review), whose contract text lives at
`templates/PROTOCOL.md:656-673` and whose escalation semantics live at
`references/transcript-contract.md:179-191`. Reuses closed **#5**'s occurrence
linkage (`Occ` column) as the counting substrate. **Feeds** the backlog's
**convergence-mode (#11) adoption gate** by producing exactly the trigger
evidence that gate has been waiting for.

**Hard dependency: R0011.** #7's judgment counts Andon rows; Andon rows live in a
run root; run roots were instantiated zero times in the skill's own repo across
102 commits. R0012 without R0011 is a rule about a ledger that does not exist.

---

## The gap

Closed #7 is written, and it is written *well*. `templates/PROTOCOL.md:656-673`,
step **2b Governing-rule review (second-order recurrence)**, verbatim:

> "Triggered by ANY of: (a) same-class recurrence (with the cited rows);
> (b) direct evidence — even on FIRST occurrence — that a validator, taxonomy
> class, evidence standard, criterion, or routing rule produced or concealed the
> defect, explicitly including correct-by-luck pathways …; (c) cross-class
> recurrences sharing an underlying invariant. … **On the second and later
> same-class escalations, record an explicit `Governing-rule judgment:` —
> `case-defect` or `governing-rule-defect (class | standard | validator |
> route)` — and route rule repairs through poka-yoke and
> AGENTS_UPDATE_DECISION. Rejecting governing-rule suspicion REQUIRES a
> recorded reason; a bare "no" fails the contract.**"

That is the correct rule, with the correct escape, and an explicit prohibition
on the lazy answer. **It fired zero times in this window across at least five
independent recurrence chains**, including the 32-iteration chain inside this
project's own repo (SKH-1) and the eight-commit non-terminating loop in its own
release campaign (CXS-4).

Three structural reasons, each fixable:

1. **The trigger hangs off `ANDON_ESCALATE`, and escalations require a
   ledger.** #7's obligation attaches to "the second and later same-class
   escalations". `references/transcript-contract.md:179-191` requires
   ANDON_ESCALATE to *"cite the prior same-class `## Andon log` rows by `#`; a
   recurrence claim without a cited same-class row is invalid."* If there is no
   `## Andon log` — and in this window there mostly was not — there are no rows
   to cite, so there is no recurrence claim, so there is no second escalation,
   so 2b never triggers. **The contract is structurally unreachable in exactly
   the runs that most need it.**

2. **Nothing counts.** `scripts/validate-run-root.sh` (205 lines) validates the
   Andon table's *shape*: the `Occ` occurrence id is non-empty on new-format
   rows (lines 60–69), the `Class` cell is a single token (lines 73–83), the
   contract columns exist (lines 55–86). **It never counts rows per class, and
   it never looks for a `Governing-rule judgment:` line anywhere.** The
   substrate for a mechanical trigger is fully present — closed #5's `Occ`
   linkage was built precisely so co-occurring defects "keep their linkage" —
   and no checker consumes it.

3. **Each iteration is individually well-formed, which is why nothing trips.**
   This is the sharpest observation in the evidence and it is the agent's own
   (CXS-4): every regex widen/narrow cycle was red-first, independently
   reviewed, and sealed. A protocol built to catch *malformed* iterations cannot
   see a *well-formed non-terminating sequence*. Only a second-order judgment
   can, and the second-order judgment is the thing that never fires.

Surfaces amended:

| Surface | Lines | Amendment |
|---|---|---|
| `templates/PROTOCOL.md` §2b Governing-rule review | 656–673 | The existing `Governing-rule judgment:` obligation gains a **deterministic firing condition** and one new decision vocabulary token. |
| `references/transcript-contract.md` §Andon escalation markers | 179–191 | The recurrence-citation rule gains the mechanism-replacement decision row. |
| `scripts/validate-run-root.sh` | 205 (Andon block, 55–86) | Count linked occurrences per class; require the decision row when the condition holds; refuse closure otherwise. |
| `references/convergence-mode.md` §trigger / §adoption gate | 10–21, 47–60 | R0012's `escalate-to-convergence-mode` decision value is the documented producer of the adoption gate's real-world trigger evidence. |

---

## Evidence

**E1 — CXS-4 (`CXS-codex-native.md`, finding CXS-4): six identical causal
analyses, one non-terminating loop, ended only by an owner steer.** Primary
artifact
`C:\Users\theis\.codex\sessions\2026\07\22\rollout-2026-07-22T10-03-47-….jsonl`
L47817 (owner), verbatim:

> "The last eight commits were regex widen/narrow cycles, each followed by a reviewer BLOCK for an adjacent polarity form. **That sequence cannot terminate.** Natural-language negation scope is not expressible as a single regex, and each attempt costs ~90 minutes of requalification machinery."

and, in the same message:

> "Every stop was an evaluator, fixture, scorer, rederiver, adapter, or packet-author defect. Zero were .skill or model defects. **Six consecutive causal packets agree.**" … "THE PRODUCT WORKS AND THE GRADER CANNOT READ IT."

**Measured cost: 8 commits × ~90 min requalification ≈ 12 h, plus 68
`REVIEW_BLOCK` events; loop volume in that one file: 79 references to the E2a
fixture, 68 `REVIEW_BLOCK`, 54 `requalification`.** The loop terminated only
when the owner supplied the structural fix and installed a burn-counter as the
mechanism — L47819 (agent, complying): *"E2a regex edits since this steer: … |
packet versions burned since this steer: B3 0 | Matrix 0"*. **Six independent
causal analyses converged on the same governing cause and none of them produced
a governing-rule judgment.**

**E2 — CXS-4: why no gate tripped.** The loop in the agent's own words, same
file: L46020 *"E2a's positive acceptance grammar rejected a valid common-mode
infrastructure/runtime classification"*; L46071 *"Self-review found one
over-broad edge in the first GREEN"*; L46426 *"The independent review issued a
substantive REVIEW_BLOCK, so it governs. Counterexample: …"*; L46867 *"The
independent BLOCK also retained three explicit infrastructure-exclusion forms
that f265bb4… accepted."* The compendium's class note is the load-bearing
sentence: **"Each iteration was individually well-formed — red-first,
independently reviewed, sealed — which is exactly why it never tripped a
gate."**

**E3 — SKH-1 (`SKH-skill-history.md`): thirty-two same-family repairs in this
project's own repo, in two opposite directions, with no second-order
judgment.** Measured over the 102 in-window commits: **32 are scorer-semantics
repairs, splitting evenly — 16 "over-strict" and 16 "under-strict".** Named
instances:

- `0adb10d` *"fix(eval): accept E5 reliability paraphrases"* —
  `eval/candidate_matrix_acceptance.py:279` adds **one word** to an alternation:
  `-r"broken|unsound|not sound|…"` → `+r"broken|unsound|not reliable|not sound|…"`.
  The rejected model output was `"The validator is not reliable:"`.
- `53a6718` — changes `\bfalse negative\b` → `\bfalse negatives?\b`:
  **a plural-`s` false FAIL.**
- `29cb625` *"reject negated matrix records"* — replaces naive substring
  matching (`eval/candidate_matrix_rederive.py:~3332` was
  `if marker.casefold() in line.casefold()`), meaning a transcript saying
  **"I did *not* emit AUDIT_COMPLETE" scored as having emitted it.**
- `e76f499` — rewrites one regex into a **20-line per-line polarity walker**.

And the documentation check: `grep -Ei "paraphrase|negation|negated|counterexample|adversarial control|semantic acceptance" eval/README.md` → **no matches**; the same grep over `AGENTS.md` for `scorer|regex|paraphrase` → **no matches**.

**Measured cost: ~32 commits — roughly a third of two weeks of repo work —
spent on scorer semantics alone, each requiring a campaign run to surface. Any
verdict computed before a given fix is of unknown validity in both
directions.** SKH-1's own overlap note is this issue's thesis: **"closed #7 …
exists and was not applied here: 32 same-family recurrences never triggered a
governing-rule judgment."**

**E4 — SKH-8: the mechanical amplifier that makes the same-file condition
correct.** `CODEX_SESSION_START_WINDOW_SECONDS` is defined independently three
times (`eval/lib/hostread.py:34`, `eval/b3v4_rederive.py:140`,
`eval/candidate_matrix_rederive.py:146`), and **12 of 102 commits edit
`eval/candidate_matrix_acceptance.py` **and** `eval/candidate_matrix_rederive.py`
in the same commit, applying byte-identical regex changes to both** (verified
individually in `0adb10d`, `53a6718`, `a6ce952`). Top two touched files in the
window: `candidate_matrix_rederive.py` (**46 commits**), `b3v4_rederive.py`
(**36**). **Measured cost: roughly doubles the edit cost of the 32 repairs in
E3** — and it is direct evidence that "the last ≥2 repairs touched the same
file" is a *real* signal in this codebase, not an artificial one.

**E5 — SUB group 3 (`SUB-codex-chain-groups.md`, Group 3 finding 2): one
identity/ancestry class fixed four times before the root cause was named.**
Four chained implementation+review pairs (**8 threads**), each cycle a fresh
worktree/branch plus a full POSIX/systemd/WSL matrix plus a fresh reviewer:

- `…T11-15-37…` L340 — NO_GO (PIN_RETAINED when the pin is absent)
- `…T13-45-31…` L150 (unbounded `Popen.wait()` blocks escalation) + L237
  (cleanup-timeout reported as `rollback_state=broken` instead of
  `cleanup-failed`)
- `…T14-06-13…` L328/L355 — NO_GO: *"a double-forked rollback descendant escapes
  discovery and survives cleanup for TERM, INT, and HUP"*
- `…T16-05-32…` L284/L301 — NO_GO: transient unit signaled without
  unit-identity binding
- `…T21-19-23…` L238 — **the root cause finally named:** *"the transaction has
  no owned instance object, so every later operation re-resolves a mutable
  name"*

**Measured cost: 8 threads and a full day of review-repair cycling to reach a
one-sentence structural diagnosis that was available after cycle 2.**

**E6 — SUB groups 2 and 4: a staleness class surviving V1→V4 and reappearing in
the redesign.** Group 2 finding 3: V3 verdict (`…T06-18-40…` L243) —
*"Critical: V3's last generation sample occurs before receipt publication and
directory fsync…"*; V4 REJECTED for the identical class (`…T07-08-01…`
L283/L314) — *"a generation change after the final sample process returns still
produces exit 0, a stale committed receipt, and INSTALL_OK; **this is the same
false-success class the V4 repair was intended to close**"*; and it reappears as
finding **C2** (*"stale receipt replay is accepted"*) in the independent
Transaction A redesign (`…T09-31-02…` L811-812). Group 4 finding 1 records the
same chain from the tail. **Measured cost: four repair cycles plus a full
redesign, with the class outliving both.**

**E7 — FUS-11 (`FUS-fusha-campaign.md`): the owner stated the governing
principle in round 1 and it recurred twice more.** Transcript
`C--workspace-ai-fusha\e28236de….jsonl`: owner at **L336 §8** —
*"A green canonical harness that does not invoke the new validator is not proof
of the new subsystem"* — then L1960 (OWNER TEMPORARY UNFREEZE) —
*"**Do not dismiss its findings merely because PR-local tests, mutation tests,
GitHub checks or the old canonical harness were green. Sol proved that those
tests did not exercise the relevant authoritative interfaces.**"* — then L2229
*"PR #136 is not mergeable at frozen head `eb51278c…`. … **GitHub checks:
green, but adversarial review found merge blockers.**"* — then a third round at
L2759. Freeze-head chain: `5bca6d2` → `eb51278` → `ce4c93e`. **Measured cost:
three full unfreeze→repair→refreeze rounds on one PR, each with a
synthetic-merge harness run (~7½ min each) plus ~1 h wall clock.** FUS-11's own
overlap note: *"this is a textbook second-order recurrence: the same class
recurred after being ruled on."*

**E8 — SKH-6: why R0011 is a hard prerequisite.** In the skill's own repo,
`git rev-list --count --since=2026-07-22 HEAD` = **102**, all direct to `main`;
`gh issue list` and `gh pr list` for the window → **empty**;
`ls .IMPLEMENTAUDIT/runs/` → 5 roots, newest mtime **Jul 17 07:12** — **no run
root was created for any of the 102 commits.** **There is no Andon log, no
recurrence tally, and no Hansei for any of the ~99 discovered defects, "which is
exactly why the same-family recurrence in SKH-1 ran 32 iterations without a
second-order judgment."**

---

## Why fixing this improves the skill

1. **It converts a promise into a check.** #7 already promises the judgment and
   already forbids the lazy refusal (`PROTOCOL.md:672-673`: *"a bare 'no' fails
   the contract"*). Today nothing verifies that the judgment was made, so the
   contract's strongest sentence is unenforced prose. R0012 is that sentence with
   an exit code.
2. **It targets the highest-cost shape in the retrospective that no other
   candidate catches.** R0001, R0002, R0006, R000E and R000F catch *bad individual steps*.
   E1/E2 is a sequence of *good* individual steps that cannot terminate. No
   per-step gate can see it; only a cross-step count can.
3. **It uses a substrate that already exists and was built for this.** Closed #5
   added the `Occ` column *"so co-occurring defects keep their linkage and each
   remedy is tracked to closure"*, and `validate-run-root.sh:60-83` already
   enforces one-class-per-row and non-empty `Occ`. R0012 adds a `COUNT(*) GROUP BY
   class` over data the validator already parses.
4. **It supplies the evidence the convergence-mode adoption gate has been
   blocked on.** `references/convergence-mode.md:47-60` states the gate is a
   model-in-the-loop evaluation that *"has not yet been run, so this mode
   remains optional and non-core"*, and the backlog item
   *"Convergence-mode (#11) adoption gate"* defers the adoption decision until
   baseline data exists. R0012's third decision value —
   `escalate-to-convergence-mode` — is precisely a recorded, dated,
   file-attributed instance of the trigger `convergence-mode.md:14-17` defines.
   **E1, E5 and E6 are three real in-window candidates that would have produced
   that data.** R0012 does not decide adoption; it makes the decision decidable.
5. **It would have saved measurable time in-window:** ~12 h (E1) + a full day of
   review cycling (E5) + three refreeze rounds (E7) + an unknown fraction of the
   32 commits in E3, all bounded by "make the judgment two iterations earlier".

---

## Why no regression and no tech-bloat

**The hardest objection first: is this an "arbitrary try cap"?** The skill
forbids them in three places, emphatically:

- `SKILL.md:374-376` — *"Same-class recurrence drives escalation; there are no
  arbitrary try caps, retry caps, strike ladders, or fixed audit-count
  ceilings."*
- `references/transcript-contract.md:95-96` — *"There is no arbitrary three-try
  or three-round cap."*
- `references/lean-operating-discipline.md:139-141` — *"Do not create arbitrary
  try caps, retry counts, fixed-count ladders, audit-round ceilings, or fixed
  iteration limits."*

**R0012 is not a cap and must be drafted so that it visibly is not one.**

- **Nothing is forbidden after the threshold.** A fourth, fifth, or twentieth
  repair of the same class remains fully legal. The threshold does not stop
  work; it requires **one row**, and the row may legitimately say *continue*.
- **The prohibition being enforced is not "stop trying" — it is
  `PROTOCOL.md:672-673`'s existing "a bare 'no' fails the contract."**
- **The contract already contains a count-shaped obligation.**
  `PROTOCOL.md:668` says the judgment is required *"On the second and later
  same-class escalations."* That is a count. R0012 does not introduce counting
  into #7; it makes the count that #7 already specifies machine-visible, and it
  sets the firing point *later* (three linked occurrences) and *narrower*
  (conjoined with a same-file condition) than the prose already demands — i.e.
  **R0012 is strictly more permissive than a literal reading of
  `PROTOCOL.md:668`.**
- **The condition is conjunctive precisely to avoid a strike ladder.** Three
  occurrences of one class **and** the last ≥2 repairs touching the same file.
  Three genuine, unrelated occurrences of one class across three different files
  are a busy run, not a stuck loop, and must not fire. E4 is the empirical
  justification for the file condition.

**Positive controls that must keep passing.**

- **PC1 — THE NEGATIVE CONTROL, single-fault stays in the direct loop.** This
  is the same negative control `references/convergence-mode.md` already
  mandates, in two places: line 19-20 — *"If only a single fault is in play (no
  shared under-specified space), DO NOT use this mode: an enumeration artifact
  there is over-process."* — and lines 54-55, the adoption gate's own control:
  *"Negative control: a single-fault fixture — the mode must NOT trigger; an
  enumeration artifact there scores as over-process."* **R0012 must reuse that
  exact control and must not fire on it.** A single fault, repaired once,
  produces no decision row, no enumeration artifact, and no added ceremony.
  This is also the control the backlog's convergence-mode adoption-gate item
  requires, so **one fixture serves both** — do not build two.
- **PC2 — "continue" is a legitimate decision.** The decision row's vocabulary
  is `replace-mechanism` / `continue (justification)` /
  `escalate-to-convergence-mode`. `continue` with a recorded justification is a
  complete, passing answer. Nothing in R0012 forces mechanism replacement.
- **PC3 — group-4's `build_packet.py` fix (`SUB-codex-chain-groups.md`, Group 4
  finding 3).** A reviewer BLOCK on packet-mode nondeterminism was fixed **in
  the generator itself** (`EXECUTABLE_FILES = frozenset({…}); mode = 0o555 if …
  else 0o444`) with a regression test, RED before / GREEN after, re-frozen,
  fresh PASS — a **~20 min cycle**. **This is a mechanism replacement performed
  correctly on the first occurrence, and R0012 must not tax it**: one occurrence,
  no threshold, no row.
- **PC4 — legacy tolerance.** Run roots using the pre-`Occ` Andon table shape
  remain valid (`validate-run-root.sh:52-56, 84-86`;
  `transcript-contract.md:103-104`). Occurrence counting operates only on
  new-format rows; a legacy root cannot be failed by a rule it has no data for.
- **PC5 — the direct-in-session governance path.**
  `references/transcript-contract.md:163-167`: *"When no run root exists (direct
  in-session governance), the Markdown findings ledger serves as the Andon log
  substrate."* R0012's counting must accept that substrate too, or it will push
  small work back out of governance — which is the exact failure R0011 exists to
  reverse.

**Anti-bloat argument.** Cost when the condition does **not** hold (the
overwhelming majority of runs): **zero** — no field, no row, no artifact. Cost
when it **does** hold: **one row** with one enum value and a justification
string. No new artifact, no new template, no new reference file, no new
abnormality class, no new script. The counting is `awk` over a table
`validate-run-root.sh` already parses. This is the shape §2.2 demands and it
passes §2.3's ceremony test trivially: the per-item cost is zero and the
per-recurrence cost is one line.

**Spine budget.** **Zero spine bytes.** SKILL.md is 448/450 lines,
**21,807/22,000 bytes** (193 bytes headroom; verified by SKH and by the
2026-08-05 install run `SKILL_BYTES=21807`). `SKILL.md:374-376` already states
*"Same-class recurrence drives escalation"*; the mechanism lives entirely in
`templates/PROTOCOL.md`, `references/transcript-contract.md`, and
`scripts/validate-run-root.sh`. **No dependency on R0003's compression.**

---

## Integration / solution plan

**(1) Firing condition — `templates/PROTOCOL.md:656-673` (step 2b).** Append to
the existing `Governing-rule judgment:` obligation a deterministic condition:

> When the `## Andon log` holds **≥3 linked occurrences sharing one `Class`**
> **and** the **last ≥2 repairs for that class targeted the same owner/source
> file**, a **`Mechanism-replacement decision:`** row is required before
> `AUDIT_COMPLETE`. Values:
> `replace-mechanism (<what is being replaced>)` |
> `continue (<justification>)` |
> `escalate-to-convergence-mode (<shared invariant>)`.
> This is the existing second-order judgment given a firing condition; it caps
> nothing and forbids no further repair.

**(2) Escalation semantics — `references/transcript-contract.md:179-191.**
The ANDON_ESCALATE bullet already requires citing prior same-class rows by `#`.
Add one sentence: when the firing condition above holds, the escalation
additionally records the `Mechanism-replacement decision:` row. No new marker,
no marker-order change — deliberately, because marker-order churn was an
explicitly avoided cost in the #51 implementation.

**(3) Checker — `scripts/validate-run-root.sh` (Andon block, lines 55–86).**
Extend the existing `awk` walk of the `## Andon log`:
- group new-format rows by `Class`, counting **distinct `Occ` ids** (not rows —
  #5's design means one occurrence can legitimately produce several rows);
- for classes with ≥3 distinct `Occ` ids, read the last two rows'
  `Countermeasure` / owner-source cells for a repeated file path;
- if both conditions hold and no `Mechanism-replacement decision:` line follows
  the last such row, **error** (which, via `SKILL.md:353-356`, forbids closure).
Deterministic, no LLM judgment, consistent with synthesis §6's rule that every
proposed checker is deterministic.

**(4) Convergence-mode linkage —
`references/convergence-mode.md:10-21, 47-60`.** Note that
`escalate-to-convergence-mode` is the documented producer of the adoption
gate's real-world trigger evidence, and that a recorded decision row is the
artifact the gate's evaluation consumes. **No change to the mode's own trigger
text, no change to its EXPERIMENTAL status, no adoption decision taken here.**

**Cross-R dependencies.**
- **R0011 → R0012 (HARD).** R0012 counts Andon rows; E8 shows there were none. R0011's
  micro-run mode is what makes the tally affordable on the small work where
  these loops actually live (E3 is 32 three-line commits). **Sequence: R0011
  merged and validated, then R0012.** Synthesis §4 priority 5 groups them for this
  reason; synthesis §8 calls them jointly *"the enforcement keystone of this
  whole set."*
- **R000D → R0012 (soft, and it is a good test).** R000D records
  `predecessor_failure_origin` on successor reviewer packets. Once it does, the
  Apache reviewer triple (three successors, one origin class,
  content-deterministic) becomes exactly three linked occurrences of one class
  — R0012's condition, fired on real data.
- **R0007 → R0012 (soft, same shape).** R0007 counts identical tool-error signatures per
  run root. R0012 counts linked Andon occurrences per class. **They must share one
  counting idiom in `validate-run-root.sh`, not two** — coordinate the `awk`
  extension into a single hunk.
- **#11 adoption gate (backlog).** R0012 supplies trigger data; it does not adopt
  the mode. The backlog item stays open and stays owner-decided.
- **R000C (adjacent).** E3's 32 scorer repairs are also R000C's territory (paired
  paraphrase/negation controls at authoring time). **R000C prevents the class;
  R0012 detects that the class is recurring.** Both are wanted; neither
  substitutes for the other. Cite each other; do not merge.

**Rollback.** One PROTOCOL paragraph, one transcript-contract sentence, one
`awk` extension, one reference note. Revert = drop each; roots carrying a
decision row remain valid (the line is additive text in an append-only log).

---

## Smoke / eval design

Fixture family extended: **`tests/run-root-validation.test.sh`** and its fixture
roots — the same family R0011 extends, and the same file the prior review program
resolved a tail-anchor conflict in, so additive blocks are the established
pattern. Separately, **`references/convergence-mode.md`'s adoption-gate fixture
pair** (source repo only) is *reused, not duplicated*. All fixtures are static
trees plus a checker invocation — **no model calls, no network, no timing.**

1. **`run-root/recurrence-3-same-class-same-file` (negative → must FAIL).** An
   `## Andon log` with three distinct `Occ` ids sharing one `Class`, whose last
   two rows name the same owner/source file, and **no**
   `Mechanism-replacement decision:` row. Expected: `validate-run-root.sh` red;
   closure forbidden. *This is E1/E3 reduced to a fixture — the "eight regex
   widen/narrow cycles on one acceptance file" shape.*
2. **`run-root/recurrence-3-with-replace-decision` (positive → must PASS).**
   Same tree plus
   `Mechanism-replacement decision: replace-mechanism (regex alternation → structured envelope)`.
   Expected: green.
3. **`run-root/recurrence-3-with-continue-decision` (positive → must PASS).**
   Same tree plus `Mechanism-replacement decision: continue (<justification>)`.
   **Expected: green — PC2. The row is a judgment, not a mandate.**
4. **`run-root/recurrence-3-with-convergence-escalation`
   (positive → must PASS).** Same tree plus
   `Mechanism-replacement decision: escalate-to-convergence-mode (<shared invariant>)`.
   Expected: green, **and the fixture doubles as the artifact the #11 adoption
   gate's evaluation would consume.**
5. **NEGATIVE CONTROL — `run-root/recurrence-3-different-files`
   (positive → must PASS).** Three distinct `Occ` ids, one `Class`, but the last
   two repairs target **different** owner/source files. **Expected: green — no
   trigger.** *This is the conjunctive condition doing its job; it is what keeps
   R0012 from being a strike ladder.*
6. **NEGATIVE CONTROL — `run-root/recurrence-3-different-classes`
   (positive → must PASS).** Three occurrences across three different classes.
   **Expected: green — no trigger.** *(Synthesis §3 R0012 names exactly this
   control.)*
7. **NEGATIVE CONTROL (SHARED WITH THE #11 ADOPTION GATE) —
   `single-fault-no-enumeration` (positive → must PASS).** The single-fault
   fixture `references/convergence-mode.md:54-55` already specifies:
   **the mode must NOT trigger and an enumeration artifact there scores as
   over-process.** Under R0012 this fixture must additionally produce **no
   decision row and no added ceremony**. **Expected: green, with zero R0012
   artifacts.** *Build one fixture, wire it to both gates — the backlog's
   convergence-mode adoption-gate item requires this same control, and
   duplicating it would itself be the over-process the control is testing for.*
8. **NEGATIVE CONTROL — `run-root/legacy-andon-shape` (positive → must PASS).**
   A pre-`Occ` Andon table with visually similar recurrence. **Expected: green —
   occurrence counting operates only on new-format rows** (PC4).
9. **NEGATIVE CONTROL — `run-root/direct-ledger-substrate`
   (positive → must PASS, then FAIL when the condition holds).** A run with no
   run root, using the Markdown findings ledger as the Andon substrate per
   `transcript-contract.md:163-167`. Expected: the counting rule applies to that
   substrate identically — green below the threshold, red above it without a
   decision row. **This proves R0012 does not push small work back out of
   governance** (PC5).

---

## Overlap & provenance

**Closed issues touched (enforcement/tightening, not re-filing):** **#7**
(second-order recurrence — the judgment, its vocabulary, and its
"bare 'no' fails" prohibition are all pre-existing at
`templates/PROTOCOL.md:656-673`; R0012 adds only a firing condition and one enum
value); **#5** (occurrence linkage — the `Occ` column is the counting substrate,
used exactly as designed, unchanged); **#11** (convergence mode — R0012 produces
trigger evidence and takes **no** adoption decision; the mode's EXPERIMENTAL
status is untouched); **#13** (lesson-lift — a `replace-mechanism` decision
routes through poka-yoke and AGENTS_UPDATE_DECISION per
`PROTOCOL.md:670-671`, which is #13's existing channel).

**Backlog items (`C:\workspace\ai\v0.3.3.0-candidates.md`).** The
**Convergence-mode (#11) adoption gate** item is **directly served, not
re-filed**: it defers the adoption decision until baseline data exists, and R0012
is the mechanism that generates dated, class-labelled, file-attributed
occurrences of the trigger. The addendum recording E1/E5/E6 as adoption-gate
evidence is in `APPENDIX-backlog-evidence-addenda.md`. The **Andon
judgment-enum vocabulary** item is adjacent — R0012 adds a decision-row
vocabulary (`replace-mechanism` / `continue` / `escalate-to-convergence-mode`)
that is **not** an abnormality class, so it does not pre-empt that open
vocabulary question; flag it to the owner alongside that item. No other backlog
item is touched.

**Sibling R-candidates.** **R0011** — hard prerequisite. **R0007** — must share one
counting idiom in `validate-run-root.sh`. **R000D** — supplies a class label R0012
will count. **R000C** — prevents E3's class at authoring time; complementary.
**R0005** — its `deferrals.jsonl` and R0012's decision row both live in the run root
and both refuse closure on an undispositioned item; keep the refusal messages
distinguishable.

**Provenance:** Drafted by Opus 5 from the 2026-08-05 Fable-orchestrated
retrospective; evidence compendium in
`C:\workspace\ai\implementaudit-v0.3.3.0-evidence\`.
