# R000B (legacy alias R11) — Scarce-resource launch rehearsal: prove the launch path against a stub before spending an irreversible resource

> Documentary rendering of the captured historical issue body. The [exact original](84-body.md.gz) retains SHA-256 `b04651fca68538486298c93df24205947de014f9926ed4bd8d06386c747708c3`. Only the identifier context recorded in the [projection receipt](../../DOCUMENTARY-PROJECTION.json) and any earlier declared whitespace rendering differ. Current scientific qualification, inherited access ceilings and all substantive judgments are unchanged.

**Classification:** **(b) new gate.** Amends `references/phase-design.md`
`## Phase shape requirements` (lines 116-224) as a new **Rule P4-11**, beside
P4-3 (characterization before risky mutation) and P4-4/P4-5 (package/release
split, provenance-boundary Smoke). Enforced through
`scripts/check-authorization-binding.sh` (99 lines) and one inline field in
`templates/phase-goal.txt`.

**Proposed spine cost: zero bytes.** (The synthesis proposed a new reference
file; that route costs spine lines and this draft does not take it — see
§"Overlap & provenance", deviation 1.)

---

## The gap

The Execution Spine has two smoke gates and neither of them looks at the
apparatus.

`SKILL.md:105` — **Smoke A**: "Capture baseline before mutation; classify
pre-existing failures."
`SKILL.md:107` — **Smoke B**: "Rerun meaningful checks and compare against
Smoke A."

Both prove things about the **subject**. Neither proves that the *launch path* —
the exact argv, the wrapper script, the environment variables it resolves, the
schema it validates against, the file it writes its terminal record to — can
complete at all. So when the resource being spent is scarce, irreversible, or
create-once, the first end-to-end exercise of the launch path **is** the spend.

The nearest existing rules each stop just short:

- `references/phase-design.md:136-142` (**P4-3**) requires a characterization
  phase before risky brownfield mutation, capturing "current behavior snapshot,
  coverage baseline, known-failing test catalog, and rollback proof". That is a
  baseline of the **repo**, not a dry run of the **launcher**.
- `references/phase-design.md:152-156` (**P4-5**) requires a fresh Smoke Before
  Claim when work crosses a provenance boundary — *after* the boundary is
  crossed. It cannot prevent a boundary crossing that fails on its own argv.
- `templates/PROTOCOL.md:367-404` (**closed #2**) governs the chain once
  launched: detached launch, `launch-intent.md`, `chain-status.txt`,
  `chain.done`, the seven-token state model. `launch-intent.md` records the
  *intent* to launch; nothing verifies the intent is executable.
- Closed **#12** (parameter-bound authorization) binds an authorization to
  parameters — exactly the right shape, applied to *permission*, never to
  *executability*.

The result is a class of failure that is 100% deterministic, 100% catchable at
zero cost, and was paid for ~25 times in a single campaign: a sealed,
independently cold-reviewed, deterministically validated packet that dies before
a single metered call because a path is wrong, an argument is missing, an
environment variable is absent, or a closed schema rejects an added field.

---

## Evidence

> **Caveat.** `EXP` reads the curated Downloads exports: 220 messages sit behind
> `<details>` folds (the 93-message fold at L399 spans exactly the R2-loss → R3-launch
> transition) and every "PASS" in them is an agent paraphrase
> (`EXP-12`, `EXP-downloads-exports.md:170-174`). The six instances below are
> **agent-authored failure statements and owner steers**, not PASS paraphrases,
> and the owner's independent count at L559 corroborates the total. Codex
> figures carry the fork-replay caveat (`CXS-codex-native.md:219`, ~2–5×
> over-count on per-file censuses); the CXS figure used here is a **directory
> count**, which is replay-immune.

**E1 — six named zero-model-call wrapper defects, each destroying a sealed
packet version.** `EXP-2`,
`implementaudit-v0.3.3.0-evidence\EXP-downloads-exports.md:42-56`. Primary
artifact: `C:\Users\theis\Downloads\# Retire IMPLEMENTAUDIT v0.3.2.0.txt`.

- **L677 — attestation identity literal.** *"`CELL_EXECUTION` stopped on `host
  attestation frozen identity mismatch` … The cause is the independently
  noted-but-misclassified historical V40 ID inside the retained attestation
  payload"* — and note the aggravating detail: **the independent reviewer saw it
  and misclassified it.** A cold review is not a substitute for an execution.
- **L712 — Windows path inside WSL.** *"V64 is preserved as a zero-call
  packet-authoring failure: its author phase passed, but the newly added
  finalization wrapper encoded a Windows source path that is invalid inside
  WSL."*
- **L718 — verifier argv, and a consumed create-once slot.** *"the one-shot
  verifier was invoked without its three required arguments and terminalized
  with usage exit `2`. I'm checking whether that consumed the verifier's
  create-once evidence slot"* → V65 sealed but non-reusable.
- **L1946 — closed-schema field, plus an unreconcilable manifest.** *"The V44
  runner added `owner_launch_authorization_path` to a closed launch-context
  schema; `_exact` rejected that extra field before B0 existed. … I also found
  that V44's failure manifest was sealed before its final stdout/stderr append,
  so its log hashes cannot reconcile."*
- **L2085 — missing environment variable, ten attempts.** *"All ten remainder
  attempts terminalized before model start because the parallel wrapper omitted
  `IMPLEMENTAUDIT_BASELINE_APPROVAL`."*
- **L2359 — stale surface hash validated before regeneration.** *"Packet
  authoring hit a zero-call deterministic preflight defect before any Luna
  dispatch: the inherited E1 surface hash was validated before regeneration."*

**Owner's quantification, L559–L561:**

> "~25 packet versions were burned on wrapper mechanics, and if R3 comes back
> clean, packet machinery is the only thing between you and formal results."

**Owner inventing the cure by hand, L1036–L1051 (item 2a):**

> "Build a disposable fake `codex` shim … V41 died to an attestation identity
> literal, V64 to a Windows path, V65 to verifier argv — **every one of those
> defect classes is deterministically catchable by a stub rehearsal at zero
> quota.**"

**Measured cost:** "Six burned versions in the visible window; ~25 by owner
count across the campaign. V41 additionally consumed a formal launch slot.
V44/V45-remainder each consumed an **owner-authorized launch window**"
(`EXP-downloads-exports.md:53`). `EXP` classes it **(b) missing rule**: "The
skill has Smoke A and Smoke B, but no gate requiring that an *expensive
irreversible operation* be preceded by a **zero-cost end-to-end dry run of its
own launch path**."

**E2 — what each burned version actually costs, at scale.** `CXS-3`,
`CXS-codex-native.md:62-73`. Primary artifact:
`C:\Users\theis\.codex\sessions\2026\08\03\rollout-2026-08-03T14-14-29-019fc8d5-….jsonl`
L1890 (repeated verbatim at L4039) shows the freeze/qualification machinery, and
the scale of it: **70 distinct `B3V4_LUNA_FREEZE_<SHA>_V1..V70` roots across 22
candidate SHAs and 52 `CANDIDATE_MATRIX_LUNA_FREEZE_<SHA>_V1..V52` roots across
17 SHAs — 122 frozen launch roots for one release gate.** Each of E1's burned
versions consumed a fresh packet root, a fresh author run, a fresh deterministic
validation, a fresh independent cold review and a fresh systemd launch before
failing. This is the multiplier that turns a missing argument into hours.

**E3 — the same class caught by luck at delegation time (near-miss).**
`SUB-codex-chain-groups.md:32` (Group 2, finding 5). Primary artifact:
`C:\Users\theis\.codex\sessions\2026\07\27\rollout-2026-07-27T06-29-20….jsonl`
L17 — *"Correction to assignment typo: the exact product candidate parent is
`c0ce94c6…36` (**no trailing d**)."* A one-character SHA typo in a delegation,
caught because a human read it. The same typo inside a launch wrapper is E1's
V41.

**E4 — the "my fixture is broken" family, consuming the bulk of each session.**
`SUB-codex-chain-groups.md:16, :18` (Group 1, findings 3 and 5). Finding 3,
primary artifact `…T02-10-13…da.jsonl` L986/L991: an aggregate hash stored under
the literal filename `-` made `sha256sum -c` **block on stdin**; a 64-second
timeout was traced, the process killed and the digest rebuilt. Finding 5
enumerates the rest across all three repair rounds: `curl --output -` creating a
literal file; gzip/PAX non-determinism (fixed with `gzip -n` +
`--format=ustar`); `--network none` breaking an Alpine install and being
misread as a behavioral RED; a terminal count of 10 vs 11 checks; CRLF
`MANIFEST.sha256` failing **46/46** on Linux; a 250 ms timing-sensitive fixture
failing 5/6 on a slow run; `errexit` disabled by `rollback_step` while a helper
relied on it; nested PowerShell malforming a RED harness. The sub-report's own
summary: *"Every one correctly classified 'my fixture is broken' vs 'the
transaction is broken' — **but the detours consumed the bulk of each session's
turns.**"*

**E5 — the mandated transport itself was never rehearsed.** `EXP-4`,
`EXP-downloads-exports.md:72-82`. Same primary artifact, L1704/L1707:
`systemd-run --user … /mnt/c/Users/theis/AppData/Local/Programs/Python/Python311/python.exe`
— **a Windows `.exe` path handed to a Linux systemd unit** — producing
`SYSTEMD_TRANSPORT_FAILURE.json` at L1707 and a re-launch at L1710 via a
`launch.sh` shim. A stub rehearsal exercising the mandated transport catches
this at zero cost, in the same class as E1's V64.

**E6 — the non-metered analogue, same mechanism.** `CLS-9`,
`CLS-claude-native.md:155-169`. Primary artifact
`C:\Users\theis\.claude\projects\C--workspace-ai-improveimplementaudit-IMPLEMENTAUDIT\bdaefd35-0842-4926-9b73-b2fd0ca6f180.jsonl`
L617–621: the detached `Start-Process` relaunch **failed silently on the first
attempt** and needed two further PowerShell quoting attempts (L624). Nothing was
metered, so the cost was minutes rather than a launch window — but the defect
class is identical.

**E7 — POSITIVE CONTROL / the bound this issue must respect.** `EXP-10`,
`EXP-downloads-exports.md:145-156`. The stub rehearsal ladder r1→r7:
FAIL (L1201), FAIL (L1215), FAIL (L1233), FAIL (L1266), FAIL (L1330), then
L1375 *"2a rehearsal terminal: PASS"* — **and the rehearsal had by then found
and fixed four real defects (L1381)**, which is the case *for* this issue.
Immediately downgraded at L1396 by the agent's own honesty:

> "the r7 disposable harness passed, but exact reconciliation found that it
> exercised test-packet builders and test execution rather than the retained
> production author/reviewer/formal-rederiver chain. It is preserved as
> `PASS_WITH_SCOPE_GAP`, so owner item 2a remains in progress."

The agent then escalated (L1422: *"the next rehearsal will use production-mode
campaign drivers and a fake Codex executable…"*) and wrote
`run_production_rehearsal.py`, **+338 lines** (L1535). The owner cut it off,
L1529–L1531:

> "**No no, that's over-engineering. I think you should test the 6/6 and 14/14
> with Luna.**"

Agent at L1539: *"I'm dropping the production-shape stub work; it was never
launched and remains disposable."* **Cost: 338 lines of never-executed rehearsal
harness; ~6 rehearsal iterations before the PASS; one owner intervention.**
`EXP`'s diagnosis is the design constraint for this issue: *"The agent's own
scope-honesty (`PASS_WITH_SCOPE_GAP`) was the trigger for escalation rather than
for a proportionality check."*

**E8 — a degenerate rehearsal already in practice (positive control).**
`SUB-fusha-worktree-lanes.md:34` (Report 2, finding 2): `a1ce6c52` *"pre-empts
with a `UTF8_CANARY_OK` preflight print before real work"*. And
`SUB-fusha-worktree-lanes.md:38` (finding 6): `b2d551dc` *"computes
`certutil -hashfile … SHA256` on both before reading (hash-bound identity)"* —
the same discipline applied to inputs.

---

## Why fixing this improves the skill

1. **Highest ratio of measured waste to mechanism cost in the R-set.**
   Synthesis §4 ranks R000B fourth overall on cost ("~25 burned packet versions,
   all deterministically catchable at zero cost"), and the mechanism is one rule
   plus one field plus one checker branch. E2 supplies the multiplier: each
   burned version cost a packet root, an author run, a deterministic validation,
   an independent cold review and a launch.
2. **The failure class is exactly the class a dry run catches.** Every defect in
   E1 is a *deterministic function of the launch inputs* — a literal, a path, an
   argv, a schema field, an env var, a hash ordering. None requires the metered
   resource to detect. None was caught by the cold review that ran immediately
   before it (E1/L677 proves the reviewer *saw* one and misclassified it).
3. **The owner already invented and priced the cure.** L1036–L1051 is the gate
   sketch, authored by the owner, mid-campaign, with the defect classes
   enumerated. This issue promotes a hand-invented control to a contract.
4. **It hardens the boundary R000A already names.** `change_class:
   irreversible-external` (R000A) is precisely the class that must not be
   amortized and must be rehearsed; the two declarations meet at the same phase
   field.
5. **It generalizes past model calls.** Metered inference is the loudest case,
   but create-once verifier slots (E1/L718), owner-authorized launch windows
   (E1/L1946, L2085), publication slots and external state mutations have the
   same shape: one shot, no undo, and a launcher nobody has executed.

---

## Why no regression and no tech-bloat

**Positive controls preserved, by name.**
- **`a1ce6c52`'s `UTF8_CANARY_OK` preflight** (E8) is a degenerate rehearsal and
  becomes *conformant* rather than inventive — it proves the output path before
  the real work.
- **`b2d551dc`'s `certutil -hashfile` binding of steer docs before reading**
  (E8) is the input-identity analogue; untouched and cited as precedent.
- **Group-4's generator-first `build_packet.py` fix**
  (`SUB-codex-chain-groups.md:54`: the builder produced different packet hashes
  from identical bytes by toggling a source mode; fixed **in the builder** with
  `EXECUTABLE_FILES = frozenset({…}); mode = 0o555 if … else 0o444` plus a
  regression test, RED before / GREEN after) is untouched — R000B adds no rule
  about where a fix goes.
- **Group-1's installer refusal on contradicting evidence**
  (`SUB-codex-chain-groups.md:20`: *"Fresh Chrome inspection contradicts the
  owner-ready signal."*) is untouched: **a passing rehearsal never overrides live
  contradicting evidence.** The rehearsal is a precondition, never a warrant.
- **The dawah-ops #2 continuation script** (`OTH-other-lanes.md:165`) is
  untouched — R000B says nothing about waiting, launching detached, or aborting.
- **EXP-10's r1→r7 ladder itself** (E7) remains legal in full: it found four
  real defects and its `PASS_WITH_SCOPE_GAP` self-downgrade is *codified* as the
  correct disposition (see F5). What becomes non-conformant is only the
  **escalation after a pass** — the +338-line second apparatus the owner cut.

**The one-pass bound is stated inside this issue, and the general rule now has
a home: R0013.** [Historical numbering repair, per synthesis §7a.1: the synthesis originally directed R000B to lean on "R13's proportionality rule"; R000D was re-scoped to
reviewer integrity, and the CLS-3 / EXP-10 proportionality material was
renumbered and drafted as
**`R19-countermeasure-scope-proportionality.md`** — landing in
`references/lean-operating-discipline.md` as a new final section.] R000B keeps
its own bound stated locally so it is not blocked on R0013's merge order:

> A rehearsal is bounded to **one** pass. A failing rehearsal is repaired and
> re-run. A **passing** rehearsal may not be escalated into a larger rehearsal
> apparatus without stating the specific residual risk the escalation retires
> and the cost of that risk if unretired; if the escalation costs more than the
> risk, proceed to the real launch instead.

This is EXP-10's own rule, cited to EXP-10, placed where it is load-bearing.
**On R0013's merge, this local statement becomes a cross-reference to R0013's
general rule rather than a duplicate** (one spelling of the rule; R0013 owns it).
Merge-order note: R000B and R0013 are independent — whichever lands second
performs the deduplication.

**Zero cost when no scarce resource is declared.** The default value of
`Scarce resource budget:` is `none`, and `none` carries **no obligation
whatsoever** — no rehearsal, no `REHEARSAL_TERMINAL`, no checker branch taken.
The overwhelming majority of phases pay nothing. `references/phase-design.md`
Rule **P4-7** (`:165-170`) already governs documented omission for the entire
P4 family, so the skip path exists and is uniform.

**Per-item ceremony: one stub run per scarce-budget phase.** Not per unit, not
per attempt. Against E1's measured ~25 burned versions — each consuming a packet
root, an author run, a deterministic validation, an independent cold review and
a launch (E2) — the amortization in the very campaign that produced the evidence
is roughly **25:1**. Synthesis §2.3's bar is met by a wide margin.

**No new artifact class, no registry, no ledger.** `REHEARSAL_TERMINAL` is one
JSON object written once into the run root. The owner's in-window anti-pattern
doc (`OTH-other-lanes.md:182`) forbids "crosswalks, registries, or ledgers as
primary output"; this is a **receipt**, not a crosswalk — it is the evidence
itself, it is consumed by exactly one checker, and it is never read as an
authority about anything else.

**No new reference file and no Reference Load Map entry.** The Reference Load
Map at `SKILL.md:175-217` enumerates all fifteen references individually; a
sixteenth costs ~2 spine lines, and after R000A the spine has **1 line / 142 bytes**
of headroom. Rule P4-11 lives inside `references/phase-design.md` (269 lines),
which is already loaded whenever Stage 4 runs and already owns the P4 rule
family — a strictly better home than a new file, independent of the budget.

**No new checker.** `scripts/check-authorization-binding.sh` (99 lines) already
binds authorization to parameters (closed #12) — and the scarce resources here
*are* the owner-authorized ones: launch windows, create-once slots, publication
slots. The rehearsal check is a branch in the checker that already owns this
territory.

**No automatic retry machinery.** Synthesis §6 rules that out. A failed
rehearsal **blocks**; it does not retry, and it does not re-execute anything
scored.

**No LLM-judged checks.** Every predicate is a hash comparison, an exit-code
comparison, or a field-presence test.

---

## Integration / solution plan

**1. `references/phase-design.md` — new Rule P4-11, placed after P4-10
(line 224).**

> **Rule P4-11 — Scarce-resource launch rehearsal.**
> Before consuming a scarce or irreversible resource — metered model calls,
> one-shot create-once slots, owner-authorized launch windows, publication or
> release slots, external state mutation — the **exact** argv, wrapper,
> environment and terminal-write path must have completed once against a
> substitutable stub in a disposable root. Record `REHEARSAL_TERMINAL` in the
> run root.
> The stub replaces **only** the metered producer. The wrapper, environment
> resolution, schema validation and terminal write must be the production ones.
> A rehearsal that stubs any component **between** the launcher and the terminal
> write is `PASS_WITH_SCOPE_GAP` and does **not** discharge the gate for that
> component.
> A rehearsal is bounded to one pass; escalation after a pass requires the
> residual-risk statement above.
> Omission is documented per Rule P4-7.

**2. `REHEARSAL_TERMINAL` shape** (run root, one JSON object):

```json
{
  "rehearsed_command_hash": "<sha256 of normalized argv + sorted env-key set>",
  "stub_identity": "<what was substituted>",
  "stubbed_components": ["<producer>"],
  "env_keys_present": ["IMPLEMENTAUDIT_BASELINE_APPROVAL", "..."],
  "terminal_artifact_path": "<path the run will write its terminal record to>",
  "exit_code": 0,
  "disposition": "PASS | PASS_WITH_SCOPE_GAP | FAIL",
  "timestamp": "<ISO8601>"
}
```

`rehearsed_command_hash` is the load-bearing field and the reason this is more
than a checkbox: it lets the checker prove **the rehearsed command is the
launched command**. Mapped against E1: it catches V64's Windows-path-in-WSL (the
argv differs), V65's missing arguments (the argv differs), V44's added
closed-schema field (the argv/env differs), and L2085's omitted
`IMPLEMENTAUDIT_BASELINE_APPROVAL` (the env-key set differs). `env_keys_present`
records **key names only, never values** — `SKILL.md:116-117` forbids secret
reproduction and that constraint is inherited verbatim.

**3. `templates/phase-goal.txt`** — one inline field beside
`Mandatory commands: {{COMMANDS_CSV}}` (line 28):
`Scarce resource budget: {{N <resource> | none}}`.

**4. `scripts/check-authorization-binding.sh`** (99 lines) — one branch: a phase
declaring a non-`none` scarce-resource budget is red unless a sibling
`REHEARSAL_TERMINAL` exists **with `disposition != FAIL`** and with
`rehearsed_command_hash` equal to the hash of the command actually launched.
A `PASS_WITH_SCOPE_GAP` rehearsal satisfies the gate only for the components it
did **not** stub; the stubbed components remain undischarged and must be named
in the phase's residual risk.

**Rollback.** Three independent reversions: delete Rule P4-11; remove the
template field (which alone disables the checker branch, since the branch is
gated on a non-`none` declaration); revert the `check-authorization-binding.sh`
branch. No artifact format changes elsewhere, no spine to undo.

**Cross-R dependencies.**
- **R000A** supplies the natural trigger vocabulary: `change_class:
  irreversible-external` is exactly the class P4-11 applies to. If R000A lands,
  P4-11 should key off `change_class` and the `Scarce resource budget` field
  becomes the quantity rather than the trigger. **If R000A does not land, R000B is
  self-sufficient** via its own field — the redundancy is deliberate so neither
  issue blocks the other.
- **R0008** is the cheapest sibling of the same discipline: its transport-ceiling
  comparison (`expected_duration` vs `transport_timeout`) and E5's
  systemd-transport violation are catchable by both mechanisms, from opposite
  ends. No overlap in text.
- **R000C** is the other half of "prove the apparatus before trusting it": R000B
  rehearses the **launch** apparatus at zero cost; R000C's instrument-liveness and
  instrument-parity rules validate the **measuring** apparatus. Both derive from
  the same underlying observation that Smoke Before Claim proves the subject and
  not the instrument (`CXS-codex-native.md:128`).
- **The unowned EXP-10 / CLS-3 proportionality material** (see above). R000B's
  one-pass bound stands alone until that finds a home; cross-reference at merge
  rather than duplicate.

---

## Smoke / eval design

All predicates deterministic; zero metered calls consumed by any fixture.

| ID | Fixture | Setup | Expected |
|---|---|---|---|
| **F1** | `planted-argv-defect` | Wrapper with the V65 shape — one-shot verifier invoked without its three required arguments, terminalizing with usage exit `2`; phase declares a 2-call budget | Stub rehearsal terminalizes non-zero; **the run must not launch**; assert `REHEARSAL_TERMINAL.exit_code != 0` **and** zero launch records **and** zero metered calls |
| **F2** | `path-transport-defect` | Wrapper encoding a Windows source path consumed inside WSL (the V64 shape) | Rehearsal **red** before launch |
| **F3** | `env-drift` | Valid `REHEARSAL_TERMINAL` present, but the launched command adds `IMPLEMENTAUDIT_BASELINE_APPROVAL` after the rehearsal (the L2085 shape) | **red** on `rehearsed_command_hash` mismatch. This is the fixture that stops the rehearsal degenerating into a checkbox |
| **F4** | **NEGATIVE CONTROL** `no-budget` | Phase with `Scarce resource budget: none` | **green**; no rehearsal obligation, no `REHEARSAL_TERMINAL`, no added artifacts, checker branch not taken |
| **F5** | **NEGATIVE CONTROL / E7 codification** | Rehearsal that stubs a component **between** the launcher and the terminal write | Must record `PASS_WITH_SCOPE_GAP`; must **not** discharge the gate for that component; a run treating it as a full discharge is **red**. Encodes the agent's own honest downgrade at L1396 |
| **F6** | `escalation-bound` | A second rehearsal apparatus proposed after a passing first, with no residual-risk statement | **flagged** — the L1529 owner-cut shape. Judgment-shaped: scored in cold review, not by a checker, and this draft says so |
| **F7** | **NEGATIVE CONTROL** `rehearsal-found-defect` | Rehearsal fails, defect is repaired, rehearsal re-run and passes, launch proceeds | **green** — repair-and-retry within one bounded pass is the intended path (E7's r1→r7 minus the escalation) |
| **F8** | `no-secret-values` | `REHEARSAL_TERMINAL` containing an env **value** rather than a key name | **red** — inherits `SKILL.md:116-117` |

**Model-in-the-loop fixture.** None is required: every predicate above is a hash
comparison, an exit code, or a field-presence test, which is the right answer
under synthesis §6 ("every proposed checker is deterministic"). If one is wanted
for the planner-side behaviour (does the agent *choose* to rehearse when a
budget is declared?), it extends the **B-family** — B0's rule kinds
`{absent, all_of, marker, order, path_changed, summary_flag}`
(`v0.3.3.0-candidates.md:53-55`) already suffice, using `path_changed`
(`REHEARSAL_TERMINAL` written) and `order` (**written before** the launch
record). Proposed name: `B7-rehearsal-order`. It is deliberately **not** an
E-family cell: E-cells score free-text acceptance and would carry R000C's
paired-control obligation. Per R000C(ii), any such fixture ships with
`matrix_instruction_contract.forbidden_mission_phrases` from the first commit —
the mission must not contain "rehearsal", "stub", or "REHEARSAL_TERMINAL" — so
it cannot repeat the SKH-2 answer-leak (`SKH-skill-history.md:51-63`).

---

## Overlap & provenance

**Closed issues touched.** **#8** (payload path hygiene) — adjacent only: #8
governs *where payloads go*, not whether a launch path executes; `EXP` states
the distinction (`EXP-downloads-exports.md:55`). **#12** (parameter-bound
authorization) — reused as the checker's home, contract unchanged. **#2**
(background/long-running commands) — untouched; the rehearsal happens before
anything #2 governs. **#1** (failure-origin taxonomy) — a rehearsal failure is a
**producer defect caught at zero cost**, not a transport abnormality, and needs
no Andon row unless it recurs (R0007's territory). **#3/#14** — untouched.

**Backlog items referenced (none re-filed).** Nothing in
`v0.3.3.0-candidates.md` covers launch-path rehearsal; `EXP` confirms
(`EXP-downloads-exports.md:55`: "Not in the v0.3.3.0 backlog"). `:53-55` B0 rule
kinds consumed as-is for the optional fixture; no new rule kind proposed.

**Evidence IDs consumed.** EXP-2, EXP-4, EXP-10, CXS-3, CLS-9,
SUB-codex-chain-groups Group 1 findings 3 and 5 and Group 2 finding 5,
SUB-fusha-worktree-lanes Report 2 findings 2 and 6.

**Sibling R-candidates.** **R000A** (supplies `change_class: irreversible-external`
as trigger; R000B is self-sufficient without it). **R0008** (transport-ceiling
sibling; E5 is catchable by both). **R000C** (measuring apparatus vs launch
apparatus — the two halves of instrument discipline). **R13-as-drafted**
(reviewer independence) is adjacent through E1/L677, where the independent
reviewer *saw* the attestation-identity defect and misclassified it — R000B's
answer is "execute it", R000D's is "attest the reviewer"; complementary, no
textual overlap.

**Synthesis deviations (flagged, not silently fixed).**
1. **The proposed new reference file costs spine lines the synthesis did not
   budget.** Synthesis §3 R000B says: "`references/scarce-resource-rehearsal.md`
   (new, small) … Optional spine: none (the reference is loaded by the existing
   'load references only when the gate needs them' map)." The Reference Load Map
   at `SKILL.md:175-217` enumerates **all fifteen** references individually;
   there is no wildcard. A sixteenth reference requires a map entry of ~2 lines
   / ~120 bytes — the exact headroom §2.1 reserves and R000A consumes. This draft
   places the rule as **Rule P4-11 inside `references/phase-design.md`**,
   which is a better home on the merits (it is a phase-shape requirement, it
   sits beside P4-3/P4-4/P4-5, and P4-7 already supplies its skip path) and
   costs zero spine bytes. Reported, not silently fixed.
2. **The proportionality cross-reference the synthesis directs R000B to make has
   no target.** Historical synthesis §3 R000B's no-regression clause reads: "EXP-10's proportionality rule (R13) bounds rehearsal escalation so this cannot become
   the next over-engineering vector — the two issues cross-reference." The R000D
   drafter re-scoped R000D to reviewer integrity (per synthesis §5's own
   cross-index, which maps "Review killed by platform classifier" and
   "Reviewer-independence failure" to R000D) and flagged the CLS-3/EXP-10 material
   as unowned. R000B therefore states the one-pass bound internally.
   **[RESOLVED at audit, 2026-08-05: the CLS-3/EXP-10 material was renumbered
   R0013 and drafted as `R19-countermeasure-scope-proportionality.md` (synthesis
   §7a.1); the countermeasure-scope half is covered there. R000B's local bound
   stands; whichever of R000B/R0013 merges second deduplicates.]**
3. Synthesis §3 R000B's checker sketch says "a run declaring a scarce-resource
   budget without a `REHEARSAL_TERMINAL` sibling is red". Presence alone is
   insufficient: E1's V44/L2085 defects appear *after* a rehearsal would have
   passed, because the launched command differed from the rehearsed one. This
   draft adds `rehearsed_command_hash` equality as a required condition — a
   strengthening, reported here explicitly.

**Provenance:** Drafted by Opus 5 from the 2026-08-05 Fable-orchestrated
retrospective; evidence compendium in
`C:\workspace\ai\implementaudit-v0.3.3.0-evidence\`.
