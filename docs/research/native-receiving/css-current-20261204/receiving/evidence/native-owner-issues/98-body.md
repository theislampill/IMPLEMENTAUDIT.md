# R0018 (legacy alias R24) — Commit-message information contract: the one ledger that always survives carries what changed, why, and its anchor

> Documentary rendering of the captured historical issue body. The [exact original](98-body.md.gz) retains SHA-256 `0e49de93e893c96325b222d41b77764ac6cc19795193cdf0bd1363e6a68423fc`. Only the identifier context recorded in the [projection receipt](../../DOCUMENTARY-PROJECTION.json) and any earlier declared whitespace rendering differ. Current scientific qualification, inherited access ceilings and all substantive judgments are unchanged.

**Classification:** **(c) tightening** of the rule that already exists at
`references/repo-state-comparison.md:65-69` ("Commit bodies should include
finding, owner/source, countermeasure, evidence, boundaries, and Andon/Hansei
when relevant") — an unconditional, unscoped, advisory `should` that is checked
by nothing and, measured over the skill's own 102 in-window commits, was
followed **once**. Composes with the spine's existing proposed-commit-text
product (`SKILL.md:125-126`, `SKILL.md:417-423`) and the template that already
ships the body shape (`templates/final-report.md:75-92`). Hard-dependent on
**R000F/#88** (commit text enumerated as a claim surface — the truthfulness
ceiling this floor requires) and **R0003/#76** (landed post-conditions — the
anchor token this floor cites). **Zero spine bytes.**

---

## The gap

The skill already produces a commit message on every run. `SKILL.md:125-126`
makes it a run invariant — *"Local commit, push, tag, release, publication, and
provenance are separate gates. If local commit is not authorized, provide a
proposed commit message."* `SKILL.md:423` makes it a Trace-and-Closure product —
*"If not committing, report changed files and suggested commit message only."*
`templates/final-report.md:75-92` even ships the body shape as a fenced block
(`Finding:` / `Countermeasure:` / `Evidence:` / `Boundaries:`).

What is missing is the **information contract**: which commits owe a body, what
slots that body must fill, and any mechanical check that the owed body exists.
Three consequences follow.

**Hole 1 — the only rule is an unconditional `should`, and unconditional rules
get rounded to zero.** `references/repo-state-comparison.md:65-69` asks every
commit body to carry six things. Because it asks *every* commit — including
`chore: regenerate checksums` — it is unfollowable as written, and the observed
equilibrium is not "partial compliance" but **collapse to empty**: 101 of 102
in-window commits in the skill's own repository have a completely empty body
(E1). A rule that does not distinguish a behavior change from a regen is a rule
that gets dropped for both.

**Hole 2 — the subject line is doing work the subject line cannot do.** The
in-window subjects are genuinely good — conventional, typed, scoped
(`fix(eval): reject negated matrix records`). That quality is precisely why
SKH's subject-level triage was possible at all, and R0018 is built on it rather
than against it. But a subject is one line: it can name the object, and it
cannot carry why, evidence, or linkage. When ~99 discovered defects exist
**only** as commit subjects, the taxonomy has to be reconstructed by reading
diffs — which is exactly what the 2026-08-05 retrospective was forced to do
(E2), and exactly why 32 same-family recurrences ran without anyone noticing
they were one family (E3).

**Hole 3 — nothing tells a *different* reader what the message means.** Commit
text is written in one context window and read in another — by another agent,
another run, another model, or a retrospective four months later. Thirty-one
of the 102 in-window subjects carry the bare codename `[Sol]`, which is defined
nowhere in `AGENTS.md`, `README.md`, or `eval/README.md` (E4). This is the same
class EXP-11 records at cost in the corpus lane: a human-readable label treated
as if it were self-identifying (E5).

**And the reason this matters more than it looks: the commit log is the only
ledger that always survived.** In this window the skill's own repo produced
**zero** run roots for 102 commits (SKH-6); 19 of 22 run roots in the dawahwiki
lane carry no terminal marker anywhere on disk (OTH-6); the lanes in OTH-1/OTH-4
have no `.IMPLEMENTAUDIT` root at all. Every designed audit object was absent or
mute. `git log` was intact, complete, and the sole record — and it was the
surface this retrospective actually read. That is the resilience argument: a
floor on commit-message information is a floor on the one artifact that does not
depend on the run behaving.

Payload surfaces amended:

| Surface | Lines | Amendment |
|---|---|---|
| `references/repo-state-comparison.md` §Commit Granularity | 53–71 | The `should` at 65–69 becomes a **class-scoped** contract: body required for behavior/contract changes, finding/gate-affecting commits, and decision records; mechanical commits stay legitimately slim. Slot list + anchor grammar + codename rule. |
| `scripts/repo-state.sh` | dispatch at 126; new `cmd_commit_message` | New read-only subcommand scoring **structure only**: body-presence-per-class and anchor presence. ~35 lines. |
| `templates/final-report.md` §Suggested Commit Message | 75–92 | The existing fenced block gains the class marker and the anchor slot; `Finding:`/`Countermeasure:`/`Evidence:` already map to why / what / anchor. |
| `SKILL.md` §run invariants (125–126) and §Local git trace (417–423) | — | **No change.** The spine already mandates the product; R0018 constrains its content in the reference the spine already routes to at `SKILL.md:191-193`. |

---

## Evidence

**E1 — measured directly in this repository, 2026-08-05: 101 of 102 in-window
commits have an empty body.** Repo
`C:\workspace\ai\improveimplementaudit\IMPLEMENTAUDIT` (remote
`theislampill/IMPLEMENTAUDIT.md`), window 2026-07-22 → 2026-08-05,
`git rev-list --count --since=2026-07-22 HEAD` = **102**. Iterating
`git log -1 --pretty=format:%b` over all 102 and testing for non-whitespace
content returns exactly **one** hit:

```text
HASBODY 3ae4dd938e1cf51afafda30f668ed4e80aee73a2 fix(eval): close static collaboration evasions
```

**The single non-empty body is already, verbatim, the shape
`templates/final-report.md:75-92` ships** (Mon Aug 3 00:31:18 2026 -0400):

> `Finding: BLOCK-COLLAB-OPTIONAL-CHAIN-EXECUTION-OMISSION on 1b875d3, with the same bounded static-lexical cause covering escaped identifiers and alias-then-call forms.`
>
> `Countermeasure: recognize optional static access/calls, decode valid identifier Unicode escapes, and track simple scope-aware static aliases independently in official, Matrix, and B3 scanners. Retain inert literal/search controls and V34 fail-closed evidence.`
>
> `Evidence: lifecycle; native parity 251/251; host-read 130/130; hosts; Matrix/B3 rederivers; AST parity/import independence; registry 59/59; pycompile; diff check.`
>
> `Boundary: no skill, product, fixture, prompt, scorer, evaluator, model, packet, campaign, acceptance, package, network, or model execution.`

**This is the load-bearing datum for the whole issue.** The template exists, the
shape is writable, an agent in this window wrote it unprompted — and the
compliance rate is **1/102**. The gap is not authorship capability; it is the
absence of a class-scoped, checked floor. Subject-type census over the same 102:
`fix` **93**, `feat` **3**, `test` **1**, `docs` **1**, and **4** with no
conventional prefix at all (`bfaac2a reject reserved matrix turn identity`,
`fe1189a accept attested Codex matrix envelopes`, `3cdfa2b repair absent
evidence and Codex turn binding`, `0cbc450 repair matrix final response and
capture contracts`).

**E2 — SKH-6 (`SKH-skill-history.md`, finding SKH-6): the defect corpus exists
only as commit subjects, and the taxonomy had to be rebuilt from diffs.**
Verbatim:

> *"~99 discovered defects exist only as commit subjects. There is no Andon log,
> no recurrence tally, no Hansei, and no lesson-lift for any of them — which is
> exactly why the same-family recurrence in SKH-1 ran 32 iterations without a
> second-order judgment. **This retrospective had to reconstruct the failure
> taxonomy from `git log` because no audit object recorded it.**"*

Corroborated in the same finding: `gh pr list --state all --search
"created:>=2026-07-22"` → **empty**; `gh issue list` same → **empty**;
`ls .IMPLEMENTAUDIT/runs/` → 5 roots, newest mtime **Jul 17 07:12** — *"no run
root was created for any of the 102 commits."*

**Measured cost: the entire v0.3.3.0 retrospective's SKH lane — a full read of
102 subjects plus nine full diffs plus `--name-only` frequency census over 60
distinct paths — performed to recover information that four-line bodies would
have carried at write time.**

**E3 — SKH-1: classification required diff-reading because the bodies were
slim.** The 32 scorer-semantics repairs split 16 "over-strict" / 16
"under-strict", and that split is only visible by opening the patches. SKH-1's
own evidence rows are diff quotations, not message quotations — e.g. `0adb10d`
*"fix(eval): accept E5 reliability paraphrases"*, whose actual content is
`eval/candidate_matrix_acceptance.py:279` adding one alternation branch
(`-r"broken|unsound|not sound|…"` → `+r"broken|unsound|not reliable|not sound|…"`)
because a model wrote `"The validator is not reliable:"`. The subject names the
object correctly; **why** (a genuine paraphrase produced a false FAIL on a
release gate) and **evidence** (the rejected output string) live only in the
diff and the transcript.

**Measured cost, from SKH-1 verbatim:** *"~32 commits, i.e. roughly a third of
two weeks of repo work, spent on scorer semantics alone… Any verdict computed
before a given fix is of unknown validity in both directions."* The
second-order trigger (closed #7) never fired across 32 same-family recurrences —
because no reader was ever holding 32 statements of cause at once.

**E4 — measured in this repository: a codename in 31 of 102 subjects, expanded
in none of the three orientation documents.** `git log --since=2026-07-22
--pretty=format:'%s' | grep -cE '\[Sol\]'` → **31**. Examples:
`edf70af feat(eval): bind staged qualification surfaces [Sol]`,
`90d71d4 fix(eval): persist B3 campaign root identity [Sol]`.
`grep -rn -w "Sol" AGENTS.md README.md eval/README.md` → **no matches**. The
label is resolvable only by reading
`docs/superpowers/plans/2026-07-18-v0320-correction-republish.md:21`
(*"**Provenance:** Sol."*) and `:35` (*"Sol-authored work is labeled Sol, never
Fable."*). Six subjects additionally carry `Luna` / `B3-v4` with no in-message
expansion. **This is insider baseball in the durable ledger:** a reader who is
not in the program cannot tell whether `[Sol]` is a component, a milestone, or
an agent.

**E5 — EXP-11 (`EXP-downloads-exports.md`, finding EXP-11): the same class,
priced.** Primary artifact `C:\Users\theis\Downloads\# Recover AR8R exact
payloads.txt`, L31,290–31,294 (corroborated L19,244, L26,516, L16,424),
verbatim: *"The filename `ar8r-recursive-synthesis-continuation.zip` was reused
across multiple checkpoint versions. **Filename identity therefore cannot
substitute for hash identity.**"* Found only via L26,375–26,383
(`displayed_sha256: '90941e3d…'` vs `actual_downloaded_sha256: '22bda3a7…'`,
status `HISTORICAL_LINK_CONTENT_DRIFT`); the identifier-space twin was found
twice independently (L66,492–66,517 `AR8R-T227` carrying two theorem bodies;
L71,883–71,959 `T235`/`T236` colliding with public `T230`, the second only after
PR #16 had merged claiming completeness).

**Measured cost: a dedicated archive-disambiguation sub-pass, a manual
T227→T228 renumbering, and a whole extra branch/PR (#18) after a "complete"
merge.** R0018 does not own the hash-in-row remedy — R000F/#88 does. R0018 owns the
**message-side** half: a codename that appears in durable text is expanded on
first use in that message.

**E6 — OTH-1 (`OTH-other-lanes.md`, finding OTH-1): a verbose body that was
false, which is why R000F/#88 is a hard dependency and not a nicety.** Repo
`orthemology-fable-research`, commit `d9bbffe` (2026-08-04 21:14), body
verbatim:

> *"Finding 4 part 1: generator layout guards (club/widow/broken penalties,
> needspace before headings, clearpage before parts, breakable tables at >=3
> columns, contained small verbatim) … **LaTeX tree regenerated from the
> modified sources.**"*

Measured directly by the OTH lane:
`git show d9bbffe:publication/latex/orthemma-ortheme-systems-draft/main.tex |
grep -c 'needspace|clubpenalty|widowpenalty|raggedbottom|clearpage'` → **1**;
the same command at the repair commit `3af1117` (21:32) → **80**. The successor
commit's own body states the mechanism: *"The earlier attempt's string patches
silently missed their anchors (escape transport); reapplied with hard asserts
and verified 76 guard occurrences in the regenerated orthemma main.tex."* Three
further layout commits (`d873cae`, `9a54817`, `f35047b`) plus three pin chores
were built on the false state.

**Measured cost: ~18 minutes, 6 commits of rework, 3 wasted full PDF rebuild
cycles, and one false claim in a commit body that is now permanent history.**
The reading for R0018: **a body requirement without a truthfulness ceiling
manufactures well-formed falsehoods.** R0018 must not land before or without
R000F/#88 (commit text as a claim surface) and R0003/#76 (a landed post-condition,
which is the anchor a body like `d9bbffe`'s would have had to cite and could
not).

**E7 — OTH-4: the subject-line overclaim, nine claims withdrawn, one permanently
false line of history.** Primary artifact `docs\project-closure\ar8r-v11\
fable-research\AR8R-FABLE-R1-CORRECTION-RECEIPT-V1.md` (`reviewed commit:
f0e386ad…`, `review verdict: BLOCK`, `second-pass verdict: BLOCK CONFIRMED`).
The reviewed subject:

```text
f0e386a research(fable): round 1 — Lean Q0 executed, T299 machine-checked, two premises refuted
```

Receipt §"Withdrawn claims" item 1 ends *"Nothing was refuted."*; item 6:
*"'Four of five negative results refute premises the program was relying on.'
No adopted premise was refuted."* Counted-number claims simply wrong: *"the
pre-correction split was 6 and 6, not the 5 the original commit message
stated"*; *"round 1 added **15** `SHA256SUMS` entries (not 16)"*.

**Measured cost: a full BLOCK + BLOCK-CONFIRMED review cycle, a 180-line
correction receipt, two new committed checkers — and a permanent false claim in
the git subject of `f0e386a`.** OTH-4's class note is the sentence R0018 and R000F
jointly answer: *"**Commit messages and packet prose were not treated as claim
surfaces.**"* Note the shape precisely: `f0e386a` is a *subject* overclaim with
**no** body, and its numeric claims (`T299 machine-checked`, `two premises
refuted`) carry **no anchor**. Under R0018 it is Class B with an empty body ⇒ the
message never leaves the run; under R000F its claims are scored. Both are
required: R0018 forces the body to exist, R000F forces its contents to be true.

**E8 — FUS-9 (`FUS-fusha-campaign.md`, finding FUS-9): a commit message
asserting a check result before the check was re-run.** Primary artifact
`C:\Users\theis\.claude\projects\C--workspace-ai-fusha\
e28236de-e054-4cb2-8281-da9ba9236b04.jsonl`, **L461/L464** — the commit asserted
`self-test 18/18` before re-running it; L464 (self-catch), verbatim: *"I claimed
the self-test in the commit message without re-running it — verifying now before
proceeding."* Same finding, L4209 THINK: *"The labels were created successfully
**even though the output got suppressed—the command would have errored if any
were missing**."*

**The R0018 reading:** the `18/18` in that message is a **count with no anchor**.
An anchor grammar that accepts counts would have accepted it; R0018's grammar does
not (see §Integration (2)) — a bare tally is exactly OTH-4's failure mode. This
is also why R0018 stops at structure: no deterministic checker can know whether
`18/18` was re-run. The checker demands an anchor be *present*; R000F/#88 scores
whether the claim it anchors is *earned*.

**E9 — POSITIVE CONTROL, and the reason this issue extends rather than
replaces.** The in-window subjects are conventional, typed, scoped, and name
their concrete object: `0adb10d fix(eval): accept E5 reliability paraphrases`,
`29cb625 fix(eval): reject negated matrix records`,
`21e12b3 fix(skill): prevent completion marker replay`,
`4b831be fix(eval): remove matrix answer leakage`, and — the sharpest example, a
slim commit that still carries its *why* inside the subject —
`f89a65d hygiene: keep prep/morphline-approved-manifest.json live (joined-path
consumers)` (FUS-10). **Subject-level triage of all 102 commits was possible
because of this quality**, and it produced SKH's entire 16/16 over-strict vs
under-strict split. The contract preserves this exactly: type + scope + concrete
object, unchanged, and adds the body only where the subject provably cannot
reach.

---

## Why fixing this improves the skill

1. **It normalizes language across agents, runs, and context windows.** Commit
   text is the one artifact guaranteed to be read by someone who was not there.
   Today the skill emits it in whatever register the current window happens to
   be in, with codenames unexpanded (E4) and cause unstated (E3). A four-slot
   contract makes a message legible to a fresh reader without the transcript —
   which is the actual working condition of every downstream agent.

2. **It cuts insider baseball out of permanent history.** `[Sol]` in 31 of 102
   subjects, resolvable only from a plan file two directories deep (E4), is a
   small instance of the class that cost EXP-11 an archive-disambiguation pass
   and a post-merge branch (E5). Expanding a codename on first use costs a
   parenthetical.

3. **It cheapens diff and PR chase-down — the measured cost is already on the
   books.** E2 states it flatly: the taxonomy *had* to be rebuilt from `git log`
   plus nine full diffs. E3 shows 32 same-family recurrences that never
   triggered closed #7 because no reader ever held 32 statements of cause. A
   `why` line per behavior-changing commit is the cheapest possible input to a
   recurrence tally, and it is the input R0012/#91's mechanical trigger and R0007's
   quirk memo both need.

4. **It hardens the ledger that actually survives.** Zero run roots for 102
   commits (SKH-6); 19 of 22 roots with no terminal marker (OTH-6); no
   `.IMPLEMENTAUDIT` root at all in the OTH-1/OTH-4 lanes. Every designed audit
   object was absent in practice while `git log` remained complete. Any
   information the run puts *only* in a run root is information that, on this
   window's evidence, is more likely than not to vanish.

5. **It is a floor the program has already proven it can meet.** `3ae4dd9` (E1)
   is a real, in-window, agent-authored body in exactly the template shape,
   carrying finding, countermeasure, evidence, and a SHA anchor — and it passes
   the proposed contract **unchanged**. The ask is not a new discipline; it is
   1/102 → the subset that owes it.

---

## Why no regression and no tech-bloat

**Positive controls that must keep passing.**

- **PC1 — every conventional subject in the window stays legal, unchanged.**
  `fix(eval): accept E5 reliability paraphrases`, `fix(skill): prevent
  completion marker replay`, `hygiene: keep prep/morphline-approved-manifest.json
  live (joined-path consumers)` (E9). R0018 adds **nothing** to the subject line
  beyond what these already do. The subject rule is a description of observed
  good practice, not a new format.
- **PC2 — `3ae4dd9` passes byte-identically.** Its body carries a finding row id
  (`BLOCK-COLLAB-OPTIONAL-CHAIN-EXECUTION-OMISSION`), a why, a countermeasure,
  and an abbreviated-SHA anchor (`1b875d3`). It is Fixture 3 below, and it must
  be green with **zero edits**. If the contract cannot pass the best real commit
  in the window, the contract is wrong.
- **PC3 — mechanical commits stay slim, by rule and by fixture.** Regen, format,
  typo, path move, dependency bump: empty body, green. This is Fixture 2 and
  Fixture 7, both required PASS. The failure mode this issue exists to avoid is
  the *current* rule's failure mode — an unconditional `should` at
  `repo-state-comparison.md:65-69` that asks every commit for six fields and
  therefore gets none.
- **PC4 — no length mandate anywhere.** The checker counts **zero** words,
  lines, or characters. Fixture 8 is a three-short-line Class-B body that must
  PASS; Fixture 2 is a zero-line body that must PASS. "Verbose, not
  unnecessarily so" is a drafting instruction to the author, and prose quality —
  including whether the subject names a genuinely concrete object, and whether a
  codename was expanded — remains **reviewer judgment**, explicitly outside the
  checker (Fixture 9 locks this).
- **PC5 — history is never rewritten and never scored.** The checker runs on the
  **proposed message the run produces** (`SKILL.md:423`,
  `templates/final-report.md:75-92`), before the message is offered or
  committed. It never walks `git log`, never rewrites, never blocks on legacy
  commits. Fixture 6's input is a verbatim historical subject used as a *message
  file*, not as a repo state.
- **PC6 — no git config, no hooks, no repo mutation.** `SKILL.md:118-119` forbids
  commit/push/etc. without separate authorization, and installing a
  `commit-msg` hook would be a repo-config mutation. The check is an in-run
  read-only subcommand of an existing read-only helper
  (`scripts/repo-state.sh`: *"The helper is read-only. It does not mutate files,
  repo config, or the git index."*). That property must survive.

**Anti-bloat argument.** Per-commit cost: **zero** for mechanical commits (the
majority of routine work), and **four short lines** for a commit that changes
behavior, closes a finding, or records a decision — three of which the run has
already written elsewhere (the ledger row supplies the finding, the Smoke-B
comparison supplies the evidence, R0003/#76's post-condition supplies the anchor).
No new artifact, no new ledger, no new template file, no per-finding ceremony.
This is the shape §2.2 demands: *one paragraph-set in an existing reference, one
subcommand in an existing script, one slot in an existing template block.*

**Honest cost note.** Under the class derivation in §Integration (1), 93 of the
102 in-window commits are `fix:` and would owe a body. That number is large and
should not be softened: SKH-1 establishes that those commits changed the
semantics of a **release gate** (*"Any verdict computed before a given fix is of
unknown validity in both directions"*), so the classification is correct rather
than noisy. What R0018 declines to do is claim the 93 are cheap: they are four
lines each, and the argument for paying it is E2's measured alternative — a
whole retrospective lane spent recovering the same information from diffs.

**Spine budget.** SKILL.md is **448/450 lines and 21,807/22,000 bytes**
(verified 2026-08-05: `wc -l -c SKILL.md` → `448 21807`; corroborated by SKH's
census and by the install run `SKILL_BYTES=21807`). **R0018 spends zero.** The
spine already routes this content: `SKILL.md:191-193` (Reference Load Map)
assigns *"complete working-tree comparison, baseline refs, final audit
deliverable checks, and **local commit granularity**"* to
`references/repo-state-comparison.md`, and that file already carries a
`## Commit Granularity` section at lines 53–71. R0018 extends an existing section
of an existing reference that the spine already loads — **no new reference, no
new load-map bullet, no spine line touched.** *(Naming check for the record: the
load-map phrase is "local commit granularity"; the reference's own heading is
`## Commit Granularity`. Same section; see §Overlap.)*

---

## Integration / solution plan

**(1) Class derivation — the conventional type is the declaration; no new
field.** In `references/repo-state-comparison.md` §Commit Granularity, after the
existing rule phrase at line 63:

A commit is **Class B (body required)** if any of:
- its conventional type is `feat`, `fix`, `perf`, or `revert`, or the subject
  carries `!` / the body carries `BREAKING CHANGE`; **or**
- the run's ledger (`templates/STATE.md`) links it to a finding row, an Andon
  row, or a gate; **or**
- it records a decision (a deferral, a supersession, an owner adjudication, a
  scope change); **or**
- **its subject has no parseable conventional type — fail closed.**

Otherwise it is **Class M (body optional)**: regeneration, formatting, typo,
pure path move, lockfile/dependency bump, comment-only edits.

Two properties are deliberate. First, **ledger linkage promotes to Class B
regardless of type** — a `test:` or `refactor:` commit that moves an acceptance
criterion is Class B (E9's `917d4a2 test(eval): align E2a adversarial control
with envelope` is exactly this case). Second, **there is no demotion path**: a
run cannot type its way out of a body when the ledger links a finding. The
residual hole — mislabelling a behavior change as `chore:` — is a *false claim
about the change*, which is R000F/#88's surface, not a structure problem. Say so
in the reference; do not build a second checker for it.

**(2) Body slots and the anchor grammar.** A Class-B body carries, in any order
and any wording:
- **what changed** — the concrete object (file, function, rule, fixture, gate);
- **why** — the finding or cause;
- **evidence anchor** — at least one token from a closed grammar: a commit SHA,
  a `path:line` citation, a check/command name **with its exit status**, a
  fixture or test path, or an R0003/#76 landed post-condition token
  (`occurrences: N`, `anchor: <str>`, `hunk: <spec>`);
- **finding-or-issue linkage** — `#NN`, a ledger row id, or an Andon row id,
  **required when the commit closes or affects a finding or gate.**

**A bare count is not an anchor.** `self-test 18/18` (E8) and `two premises
refuted` (E7) are the exact strings this excludes. The grammar admits the thing
a reader can go check; it does not admit the tally.

*Coupling note:* R0018 requires an anchor **token to be present**. Whether that
token is *adequate* — e.g. full-40-hex per closed #4 and
`scripts/check-evidence-anchor.sh` — is #4/R000E's rule and is **not relaxed
here**. `3ae4dd9`'s `1b875d3` satisfies R0018's presence test; if that commit is
also a closure record, #4 governs its form independently.

**(3) Codename expansion — contract rule, reviewer judgment, not checked.** Same
section: *a codename, internal label, or program-local identifier is expanded on
first use in each message* (`[Sol]` → `[Sol — the Codex-native executor
lane]`). Each message stands alone; expansion does not carry across commits.
**This rule is explicitly outside the deterministic checker** — the false-positive
surface over ordinary capitalized tokens (`SKILL.md`, `PASS`, `CI`, `AST`) is
wider than the rule is worth. Fixture 9 locks the checker's silence here.

**(4) Subject line — codify the observed practice.** `type(scope): imperative
summary naming the concrete object`. This is a description of E9's in-window
subjects, and the only mechanical consequence is that an unparseable subject
fails closed into Class B (per (1)). Whether the object named is genuinely
concrete is reviewer judgment.

**(5) The checker — structure only.** New subcommand on the existing helper:

```bash
bash "${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/repo-state.sh \
  commit-message <message-file> [--ledger-linked]
```

~35 lines added to `scripts/repo-state.sh` (167 lines; `case "$subcommand" in`
dispatch at line 126). It parses the conventional prefix, derives the class,
and asserts exactly two things: **body non-empty when Class B**, and **≥1 anchor
token present when Class B**. `--ledger-linked` additionally requires a linkage
token, and forces Class B irrespective of type. It scores no prose, counts no
lines, and reads no repository state.

*Placement alternative considered and rejected:* extending
`scripts/check-closure-surface.sh`. R000F/#88 already amends that file to
enumerate proposed commit text as a **claim** surface; layering a second,
structural rule into the same hunk would conflate "is this claim earned"
(R000F, semantic, closure-time) with "does this message have a body" (R0018,
structural, message-time), and would create a merge collision on a 90-line
script. Keeping them in separate files keeps the layering legible: **R0018 checks
the envelope, R000F checks the contents.**

**(6) Template.** `templates/final-report.md:75-92` — the fenced block gains a
class marker line and an explicit anchor slot. `Finding:` / `Countermeasure:` /
`Evidence:` already map to why / what / anchor, so the edit is additive and the
existing example stays valid.

**Cross-R dependencies.**
- **R000F/#88 — hard, and R0018 must not land first.** E6 is the proof: a body
  requirement without a truthfulness ceiling manufactures well-formed
  falsehoods. R000F also owns commit text's enumeration as a claim surface; R0018
  consumes that enumeration rather than re-declaring it.
- **R0003/#76 — hard.** R0003's landed post-condition token is a first-class member of
  R0018's anchor grammar, and is the anchor `d9bbffe` (E6) would have had to cite
  and could not produce.
- **R0012/#91** (mechanical recurrence trigger) and **R0007/#80** (environment-quirk
  memo) both consume the `why` line as tally input. Cite, do not merge.
- **R0006/#79** (census discipline) owns denominators; a body's counts remain
  R0006's/R000F's problem, not R0018's.
- **R0011/#90** (run-root self-enforcement, micro-run mode) is the *complementary*
  answer to the same SKH-6 substrate: R0011 makes the run root cheap enough to
  exist; R0018 hardens the ledger for the case where it still does not. Both
  should land; neither substitutes for the other.
- **Placement contention — `references/repo-state-comparison.md` (71 lines) is
  becoming a hub.** R0003/#76, R0004/#77, R0006/#79, R000F/#88, R0010/#89 and R0018 all land
  text there. R0018's hunk is confined to the existing **§Commit Granularity
  (53–71)**; R000F's and R0010's land in/after **§Audit use (42–52)**. Disjoint, but
  the six hunks must be sequenced once, globally — see
  `R00-tracking-v0.3.3.0.md` §Open routing.

**Rollback.** One reference section rewrite, one script subcommand, one template
slot. Revert = drop all three. No data migration: the checker never reads
history, so legacy commits are unaffected by construction, and a run that
predates the subcommand simply does not call it.

---

## Smoke / eval design

New fixture family **`fixtures/commit-message/`**, matching the existing
`-PASS.md` / `-FAIL.md` convention in `fixtures/closure-surface/` and
`fixtures/claim-boundaries/`, driven by a new `tests/commit-message-contract.test.sh`
alongside the existing 59 tests. **All fixtures are static message files plus
checker invocations — no git, no network, no model calls.**

1. **`behavior-change-empty-body-FAIL.md` (required failing fixture).** Subject
   `fix(eval): reject negated matrix records`, body empty. Class B by type.
   **Expected: red — Class B with no body.** *This is the 101/102 equilibrium of
   E1 reduced to a fixture.*
2. **NEGATIVE CONTROL — `mechanical-regen-slim-PASS.md` (required passing
   fixture).** Subject `chore(dist): regenerate CHECKSUMS.txt`, body empty.
   **Expected: green — mechanical commits stay legitimately slim.**
3. **`real-window-best-body-PASS.md` (positive control, verbatim).** `3ae4dd9`'s
   subject and body byte-for-byte from E1. **Expected: green, unedited** —
   finding row id present, why present, anchor `1b875d3` present.
4. **`finding-close-no-anchor-FAIL.md`.** Class-B body with fluent what/why
   prose, closing a ledger-linked finding, but containing no token from the
   anchor grammar — only a bare tally, `self-test 18/18`. Invoked with
   `--ledger-linked`. **Expected: red.** *This is E8 reduced to a fixture, and
   it is the fixture that proves a count is not an anchor.*
5. **`decision-record-PASS.md`.** Subject `docs(plan): defer B3 host parity to
   v0.3.4.0`; body records the decision, the reason, an anchor
   (`eval/test_hosts.py:214`), and linkage (`#85`). Class B by the decision
   clause despite a `docs` type. **Expected: green.**
6. **`unparseable-subject-slim-FAIL.md`.** Subject verbatim from E1's
   unprefixed set — `repair absent evidence and Codex turn binding` (`3cdfa2b`) —
   body empty. **Expected: red — no parseable type ⇒ fail closed into Class B.**
7. **NEGATIVE CONTROL — `docs-typo-slim-PASS.md`.** Subject
   `docs(readme): fix typo in install path`, body empty, no ledger linkage.
   **Expected: green — the rule must not tax trivial documentation commits.**
8. **NEGATIVE CONTROL — `behavior-change-three-line-body-PASS.md`.** Class B
   whose entire body is three short lines carrying what, why, anchor
   (`references/routing.md:88`) and `#79`. **Expected: green — there is no
   length floor; the contract is about slots, not volume.**
9. **NEGATIVE CONTROL — `codename-unexpanded-PASS.md`.** Subject verbatim
   `fix(eval): persist B3 campaign root identity [Sol]` (E4) with a
   slot-complete body that never expands `Sol` or `B3`. **Expected: green — the
   deterministic checker is silent on codename expansion; that rule is reviewer
   judgment.** This fixture is the scope boundary: if it ever goes red, the
   checker has grown past its mandate.
10. **`mechanical-with-long-body-PASS.md`.** A `chore:` commit carrying a
    twelve-line body. **Expected: green — there is no ceiling either.**

**Registry note.** These are deterministic-checker fixtures and belong in
`fixtures/` + `tests/` only. **No `eval/fixtures/` counterpart is proposed** —
nothing here requires a model in the loop, and adding a model-scored fixture for
a two-predicate structural check is precisely the bloat this issue's §2.2
argument forbids.

---

## Overlap & provenance

**Supersedes a prior owner-approved exclusion — stated with its reason.**
`C:\workspace\ai\implementaudit-loop-autonomation-assessment.md` (2026-07-16),
lines 18–22, verbatim:

> *"**Commit-hygiene standardization (assessed separately per mandate):** not
> required to make handoff state mechanically verifiable — `git rev-parse` /
> `status --porcelain` / ledger reads suffice regardless of message style.
> Excluded from #15; **no change** (revisit only if a real verification failure
> traces to message ambiguity)."*

**That assessment is correct on its own terms and is not overturned.** Its
question was whether message style is needed to make **handoff state
mechanically verifiable**, and the answer is still no: `git rev-parse` and
`status --porcelain` do that job, and R0018 changes nothing about it. R0018 is filed
under a **different purpose**: cross-context *comprehension* (a message read by
an agent who was not there — E2, E3, E4) and **surviving-ledger resilience**
(the run roots that the 07-16 assessment assumed would hold this information
were, in practice, absent — SKH-6, OTH-6, and the OTH-1/OTH-4 lanes).

**The trigger as written is explicitly NOT claimed to be met.** No verification
failure in this window traces to *message ambiguity*. E6's `d9bbffe` failed
because the mutation did not land (R0003/#76), not because its message was
ambiguous; E7's `f0e386a` and E8's `18/18` failed because the claims were false
(R000F/#88), not ambiguous. R0018 is filed on the *new-purpose* ground, not the
revisit clause, and any reviewer is entitled to weigh it on that basis alone.

**Closed issues touched (composition, not re-filing):** **#14**
(terminal-success-surface — R0018 adds no surface and no rank; it constrains the
*shape* of one text the run already produces); **#4** (evidence identity anchors
— R0018 requires an anchor to be *present*, and defers entirely to #4 on whether
its form is adequate); **#6** (residual disposition — a decision-recording
commit is one carrier of a residual, never a substitute for the ledger row);
**#7** (second-order recurrence — the `why` line is the tally input #7's
judgment needs, and E3 is 32 recurrences with no such input).

**Sibling R-candidates.** **R000F/#88** and **R0003/#76** are hard dependencies
(§Integration). **R0011/#90** shares the SKH-6 substrate from the opposite side.
**R0012/#91** and **R0007/#80** consume the `why` line. **R0006/#79** owns counts.
**R0010/#89**, **R0004/#77**, **R0003/#76**, **R000F/#88** share the
`references/repo-state-comparison.md` file but not this section — sequence the
hunks once.

**Backlog (`C:\workspace\ai\v0.3.3.0-candidates.md`).** No backlog item covers
commit-message information content. No backlog item is re-scoped by this issue.

**Naming discrepancy recorded, not fixed.** `SKILL.md:191-193` routes *"local
commit granularity"* to this reference; the reference's own heading (line 53) is
`## Commit Granularity`. They are the same section. R0018 extends the section
under its existing heading and does **not** touch the spine line, since
correcting the phrase would spend spine bytes for zero behavioral gain.

**Provenance:** Drafted by Opus 5 from the 2026-08-05 Fable-orchestrated
retrospective (owner-proposed candidate); evidence compendium in
`C:\workspace\ai\implementaudit-v0.3.3.0-evidence\`.
