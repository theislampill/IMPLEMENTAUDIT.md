# Phase Design

Use phases when a supplied audit or synthesized goal is too large, risky, or
dependent to close as one atomic implementation pass. Execution continues
phase-by-phase until terminal audit closure (`AUDIT_COMPLETE`) or an explicit
audited handoff (`AUDIT_HANDOFF`); the run does not stop at a partial phase
boundary unless the handoff is explicit and recorded.

## Native integration support reference

Phase design supports native audit-object integration by preserving read-only audit-object
closure boundaries, repo-content-as-data security handling,
branch/diff classification, execute/review isolation, and reconciliation inside the run root. The primary
behavioral contracts live in `audit-category-matrix.md` and
`plan-lifecycle.md`; `terminology-integration.md` supplies only route/field/checker
terms that strengthen those native contracts. Phases carry those contracts into
executable specs.

## Phase rules

- Each phase must close one coherent slice of audit risk.
- Each phase mutates or verifies against the same `tdqyq-audit-object` unless an
  owner decision explicitly splits the work into a new audit object.
- Release-affecting or package-boundary phases must first update the audit
  object with the finding and allowed scope, then use `ydqyq-audit-action`
  operations to implement against that object, then verify the object's terminal
  state.
- Each phase needs an owner/source, acceptance criteria, Smoke A, Smoke B, and
  a rollback or deferral path.
- If an external term is used, each phase needs its native parent, runtime
  phase, route or lens, owner/source, evidence boundary, Andon trigger,
  fixture/checker or justified non-mechanical boundary, and final-audit check.
- Stage 4 derives the phase count from dependencies, risk, and evidence shape;
  do not merge unrelated work to fit an artificial count.
- Stage 5 writes a namespaced run root under
  `.IMPLEMENTAUDIT/runs/<task-slug>-<id>/` when phase planning is selected:
  `ROADMAP.md`, `STATE.md`, `THINKING.md`, `PROTOCOL.md`, `context.md`,
  `tools.md`, `sidecars.md`, `applied-context.md` or
  `applied-memories.md`, `repo-map.md` for brownfield work, and one
  `phases/phase-N.md` file per phase.
- Final audit and cleanliness checks use complete working-tree comparison
  against the phase baseline when available.
- `P0` work precedes `P1`; `P1` precedes `P2` unless a dependency demands a
  different order.
- Generated artifacts follow generator-first policy.
- Scope creep is logged instead of silently absorbed.
- A blocked dependency defers dependents; it does not license guesswork.
- There is no artificial phase-count cap. Use as many phases as evidence and
  rollback safety require.
- Namespaced planning artifacts prevent run artifact clobbering. They do not
  make simultaneous source edits safe; use separate git worktrees for true
  parallel implementation, nor do they make source edits safe while a
  verification is reading the same tree; see the verification-window rule in
  `templates/PROTOCOL.md`.

## Owner/source discipline

Patch the place that owns the behavior. A failing rendered doc, generated file,
or downstream checklist may identify the symptom, but the owner/source is the
canonical file, generator, manifest, policy, or runbook that controls it.

## Broad Rewrite Threshold

A broad rewrite is any patch that touches more than one logical unit not named
in the audit, restructures surrounding code or docs unrelated to the finding,
changes public contract shape, migrates layout, deletes legacy behavior, or
mixes source, checker, runtime, docs, package, and release/provenance lanes
without separate evidence boundaries.

Rule phrase: more than one logical unit not named in the audit.

### Re-spec completeness

The Broad Rewrite Threshold limits what a patch may touch; a named constant,
range, identifier scheme, or path change has the reciprocal risk of reaching
too few carriers. Before propagation, record `<run-root>/respec-impact-set.md`.
Use the two-method census in `repo-state-comparison.md`: preserve separate
literal and stem/dirname outputs and counts, deduplicate them, then disposition
every repo, generated, run-root, continuity, external, and distribution
carrier. Enumeration does not grant mutation authority. Replacing a file also
records the validator- and harness-enforced invariants carried forward.

Owner decision is required before a broad rewrite unless the audit explicitly
authorizes that scope. Prefer a strangler/mixed route when new behavior must
wrap or replace old behavior: preserve the legacy validation path, add the new
route behind a clear boundary, prove Smoke B, then retire the old path only
when evidence supports it. Split phases when rollback, package boundary,
generated artifacts, or owner/source evidence differ. Reject scope creep when
the broader work is not necessary to close the current audit item.

## Phase closure markers

Every executing phase must emit:

```text
IMPLEMENTAUDIT_PHASE_START
IMPLEMENTAUDIT_PHASE_VERIFY
AGENTS_UPDATE_DECISION
IMPLEMENTAUDIT_PHASE_DONE
```

Andon escalation uses:

```text
ANDON_PROBE
ANDON_ESCALATE
ANDON_HANDOFF
```

Final audit uses:

```text
AUDIT_START
AUDIT_VERIFY
AUDIT_GAPS
AUDIT_COMPLETE
IMPLEMENTAUDIT_RUN_COMPLETE
```

`AUDIT_COMPLETE` means the audit object reached terminal verified closure, not
merely that an auditing operation was attempted. `IMPLEMENTAUDIT_RUN_COMPLETE`
may appear only after `AUDIT_COMPLETE`.
`AUDIT_HANDOFF` is a handoff path only when gaps, blockers, or handoff-required caveats remain; do not print it with `IMPLEMENTAUDIT_RUN_COMPLETE`.

Use `"${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/repo-state.sh` for deliverable and added-line checks when a
baseline is available. If the baseline is missing or invalid, mark the evidence
as weaker rather than claiming full release proof.

## Phase shape requirements

These rules apply to any plan that covers a full product, feature, or
operational-hardening objective. Single-surface or hotfix changes (one file,
one checker, one config tweak) may bypass them when the final audit documents
the decision.

**Rule P4-1 — Hardening phase required for full plans.**
Any plan that implements a new feature, migration, or multi-surface change must
include a final hardening phase (or operational-parity phase) unless the final
audit explicitly explains why none is needed and what covers each hardening
concern (cleanliness, error handling, fallback, identity hygiene, observability).
Absence without documentation is a gap, not a savings.

**Rule P4-2 — Rendered-consumer evidence requirement.**
For material representation-dependent output, require rendered-consumer
evidence and preserve governed detail; source/unit green cannot close.
Ordinary prose stays cheap (public/release: R001D in `audit-playbook.md`).

**Rule P4-3 — Brownfield safety-net before risky mutation.**
Before any risky brownfield mutation — schema migration, public API change,
deletion of actively-used code, filesystem restructuring — a characterization
phase must run first. Capture current behavior, coverage, known failures and
recovery evidence for the actual affected state and effects. Tested file
restoration can suffice for a genuinely file-only reversible change; clean Git
or a successful rollback command does not prove data or service restoration.
For persistent state or external effects, name the baseline, required recovery
result, relevant dependencies/concurrent changes, usable resources and access,
responsible actor, authority and required response time. Use applicable current
evidence or a representative isolated rehearsal to verify the needed data,
function and timing; retain its limits and any unrecovered or irreversible
effects. A stop or smaller isolated exposure can protect its own bounded scope
without reversing prior effects. If full reversal is unavailable, assess an
adequate authorized containment, compensation or roll-forward path and its
residuals. Hold or redesign the affected mutation if no adequate permitted path
is established. Proceed only after its baseline, response and residual decision
are received by the entitled actor; do not add a rehearsal where existing
evidence or direct file restoration already covers the actual consequence.

**Rule P4-4 — Package and release phases must be separate.**
Phases that *build* artifacts (compile, zip, sign) must not be merged with
phases that *publish* them (push to registry, create GitHub release, deploy).
Each has a distinct evidence boundary:
- Package evidence: locally-produced file + checksum
- Release evidence: live-registry confirmation or live-URL response
Merging these hides whether the release step actually ran.

**Rule P4-5 — Provenance boundary crossing requires fresh Smoke Before Claim.**
When work crosses a provenance boundary (local → package, package → release,
release → deployment), the receiving phase must run its own Smoke Before Claim.
It may not inherit the prior phase's evidence as proof of the new boundary.
Each boundary adds a "Remaining risk" entry if the live check is blocked.

**Rule P4-6 — Hardening phase scope restriction.**
A hardening phase must address operational concerns: cleanliness, identity
hygiene, error handling, fallback paths, monitoring hooks, or
operational-parity gaps. It must not introduce new features. If new feature
work is discovered during hardening, log it as scope creep and open a follow-up
finding. Merging feature work into a hardening phase breaks the risk boundary.

**Rule P4-7 — Skip documentation.**
Any plan that omits one of the above phase categories (hardening, safety-net,
visual polish, package/release split) must document the omission in the final
audit ledger with: category omitted, reason, and what alternative coverage
(or deliberate owner decision) justifies the skip. Undocumented omissions are
treated as unverified gaps.

**Rule P4-8 — Polish & Harden phase (optional terminal phase shape).**
A "Polish & Harden" phase is a native optional terminal phase shape in
IMPLEMENTAUDIT. It is default-recommended for:
- full plans covering a new feature, migration, or multi-surface change
- any run that produces public docs, UI, or generated artifacts
- package-boundary or release-adjacent work
- high-risk runs with many acceptance criteria

Polish & Harden phases must:
- address operational concerns only: cleanliness, generated artifact freshness,
  stale docs, dead/debug debris, UX/accessibility where relevant, proof-boundary
  wording, identity hygiene
- not introduce new feature scope (new features discovered during this phase are
  logged as scope creep and deferred)
- verify that no extra command branding, slash-command variant, or marker
  appears in tracked surfaces
- run all smoke checks and mandatory commands from earlier phases

Skippable with explicit rationale in the final audit ledger documenting: what
was skipped, why, and what alternative coverage (or owner decision) justifies
the skip. Undocumented omission is treated as a gap per Rule P4-7.

Use `Type: polish-harden` in the `IMPLEMENTAUDIT_PHASE_START` block of a phase
spec to indicate this phase shape (see `references/goal-format.md`).

**Rule P4-9 — Terminology cannot be orphaned.**
External method terms may appear only when attached to a native parent, phase,
route or lens, evidence boundary, Andon condition, and fixture/checker or
explicit non-mechanical boundary. Existing references own their concepts:
Lean owns A3/Poka-yoke/Standard Work/Jidoka/Andon, routing owns DMAIC/DMADV,
Plan Closure owns sustainment, and final audit owns proof. Orphan terms,
glossary-only lists, generic "apply SOLID" advice, numeric RPN theater, and
separate term lanes are phase-design defects and trigger Andon.

**Rule P4-10 — Executor reconstructibility (#50).**
A phase spec is an executor-facing artifact: a fresh, weaker-context executor
must be able to reconstruct the intended change from disk alone. Newly
authored specs carry an ordered `## Implementation steps` section in which
each step names its exact target — file path, plus symbol when symbol
precision is material (a path alone that leaves plausible wrong-but-compiling
candidates is a defect; counter-example:
`fixtures/phase-design/negative-paths-without-symbols.md`, source repo only) —
states the change precisely, and carries its own verify command with expected
success shape. Specs also carry `## Scope boundaries` with an explicit
`Out of scope:` line and plan-specific `## STOP conditions` tied to this
phase's actual risks; boilerplate STOPs fail validation. Step granularity
stays proportional to dependency, risk, and executor needs — a single-owner
hotfix keeps one step; structural completeness never substitutes for
operational specificity. The read-only handoff lane
(`templates/read-only-plan.md`) and the executing phase bar align on this
requirement where their contexts overlap. `validate-phase.sh` enforces the
mechanical parts; cold review owns materiality judgments.

**Rule P4-11 — Scarce-resource launch rehearsal (#84).**
Before a scarce or irreversible resource is spent, rehearse the exact production
wrapper, argv, environment-key names, transport, and terminal path with the
producer stubbed and zero metered calls; a strict receipt/hash binds them.
Environment values are never captured or inherited.
`IMPLEMENTAUDIT_REHEARSAL_PRODUCER_STUB` gives the wrapper only a checker-owned
mediator bridge, never producer/proof/terminal; its zero substitute exit lets
the checker publish the terminal. Interposed stubs yield `PASS_WITH_SCOPE_GAP`
and `Residual risk:` names each. A second apparatus remains a cold review
judgment. Failure blocks launch: manual repair and re-run only; no automatic
retry may consume the resource.

**Rule P4-12 — Paired controls on free-text acceptance.**
Any acceptance criterion that matches free text ships with two named controls
recorded beside it: one legitimate paraphrase that must PASS, and one
polarity-inverted restatement that must FAIL. Both are evaluated by the
predicate under test. A predicate that fails either control is defective at
authoring time and is replaced, not widened.

**Rule P4-13 — Prompt independence.**
Scored evidence must not be derivable from the instruction that requested it.
Declare `forbidden_instruction_phrases` alongside the scored property; a scored
answer string appearing verbatim in the stimulus is a fixture defect, not a
passing result. This generalizes the candidate Matrix
`matrix_instruction_contract.forbidden_mission_phrases` control.

**Rule P4-14 — Instrument parity.**
A verdict produced by any path other than the one that will adjudicate the
terminal claim requires a parity witness: one canned input, both paths, and an
identical verdict, recorded before any verdict from the secondary path may be
cited in a causal report or drive a repair. Without the witness the secondary
path is diagnostics only.

**Rule P4-15 — Instrument liveness.**
Any command that can emit a negative verdict includes a positive control that
fails loudly if the instrument is broken, such as hashing a known-good member
first and asserting a non-null actual value. A verdict of "all N failed" with
missing or null actuals is an Andon row — class `evidence-mismatch`,
`Blocker: instrument-suspect` — not a finding.

**Rule P4-16: Post-failure evaluator mutation (#164).**
Activate only when candidate `C` fails evaluator `E` and `E` or another
judgement surface for that claim then changes. Product repair with unchanged
`E`, unrelated tests, and pre-candidate red-first authoring remain ordinary.
Reuse the finding/repair row; retain the failure; classify `PRODUCT_DEFECT`,
`EVALUATOR_DEFECT`, `COUPLED_CHANGE`, or `UNRESOLVED`; and record owner/consumer,
product/evaluator/stimulus/population/contract deltas, independent contract
evidence, proof level, population before/after, held-out
positive/negative/boundary/adjacent results, residual, rollback, and stop or
reclassification. Changed evaluators need the old/new product × old/new
evaluator matrix or an authoritative independent instrument; unisolated effects
remain `UNRESOLVED` or owner-decided.

Evaluator repair PASS requires authoritative property evidence to disprove the
old evaluator, retained witness, feasible known-bad rejection, and
discriminating held-outs. Changed contracts retain history, effective boundary,
and migration/population effects; representation retains property equivalence
and held-outs. `STIMULUS`/prompt/mock/secondary-instrument changes require
independence, parity, liveness, and proof level. Record before/after missions,
answers, forbidden phrases, distractors, and held-outs without exposing answers/distractors.
Easier assertions, goldens, answers, tolerances, denominators, populations, bypasses,
skips, mocks, or prompts prove no unchanged semantics; literal retention or a
complete form cannot defeat lost property or held-out failure. After owner,
repair class, original/held-out discrimination, and coupled residual resolve,
absorb evidence and retire the row—no permanent evaluator registry/worksheet.

**Rule P4-17 — Triggered state-synthesis acceptance.**
For material currentness, receiver, evaluator, proof, consequence or recovery,
record only decision-changing: decision/consumer; required function, not health
proxy; current authority/state; evaluator fitness; evidence limits; independent
basis against self-confirmation; recovery/reopen. Before an automated or
automation-proposed consequential action, explicitly bound all six: false-alarm
cost, missed-detection cost, latency, diagnosis confidence, reversibility, and
authority; if any is unbounded, block the action. Keep conformance, translation,
correspondence/environment, tool/result class and replay/currentness distinct;
no green leg promotes another. Reviewer/replica/run/score counts are not
independence. One
authoritative deterministic discriminator keeps small reversible work on
inspect → act → verify → done. Reuse surfaces; add no mode, worksheet or audit
object.

The same row's `CANDIDATE_CONTROLLED_VALIDATION_POLICY` surface activates only
when candidate semantics intersect validation authority judging that candidate;
path/name/support changes alone and product-only work stay ordinary.

Classify `PRODUCT_ONLY`, `POLICY_STRENGTHENING`, `AUTHORISED_POLICY_CHANGE`,
`CANDIDATE_CONTROLLED_POLICY_WEAKENING`, `NEW_POLICY_NO_BASELINE_EQUIVALENT`, or
`COUPLED_OR_UNRESOLVED` without replacing product/evaluator class. Candidate
deletion, skip, config, narrowing, bypass, registry removal, or unreachable owner
cannot self-authenticate green. Strengthening supplements the required baseline;
authorised repair retains witness, contract, and four held-outs; genuinely new
policy also needs external owner authority and independent discrimination.

Moved validation owners remain normally discoverable; otherwise FAIL unless
authoritative migration proves route and equivalent-or-stronger property (R001E
owns reachability). In R0023 record full candidate/parent identities, exact changed
versus invoked owners, independent owner/contract/effective boundary and distinct
authority identity, retained witness in the complete evidence population,
classification, four baseline/candidate verdicts, discovery/migration, residual
coupling, rollback/reclassification. Derive—not assert with bare Booleans—
activation, authority, retention, and equivalence. Add no universal ledger,
test-path trigger, model call, helper, marker, or parallel lifecycle.

### Conditional evidence distinctions

For trade-offs, resource or solver decisions and linked evidence transfer,
read the applicable rules in `planning-depth.md`. For receiving reviewer/team
evidence, read `child-agents.md`'s independence and shared-state rules even
without dispatch. These conditional reads preserve each owner's triggers and
cheap paths; they require no planner stages, study or worksheet.

For an identification, semantic-transfer, requirement or whole-result claim,
bind the actual receiving query before choosing evidence or a representation.
State the observations, their protocol and admissible alternatives. A query
can be identified without a unique model or nuisance coordinates. Keep finite
agreement, prediction, parameter recovery and causal identification distinct;
an exact model-family calculation does not establish real-system inclusion.
For an action consumer, apply the nonempty-family and common-action rule in
`planning-depth.md`.

For a transformation, bind source and target meanings, units, scope, observed
behavior/effects, map and information loss. A many-to-one map suffices when all
source states it collapses agree on the receiving query; do not demand global
injectivity for that narrower promise. Keep an adequate implicit relation
without choosing a branch unless the consumer needs one and its extra premise
is supplied. Byte equality or a round trip establishes only its stated byte or
representation property, not external meaning. After abstraction or another
transfer, establish target membership, suite completeness and observed
agreement in the same actual receiving fault/representation domain; raw-suite
completeness does not automatically survive that transfer.

For external requirement satisfaction, identify the domain premises K, machine
specification S and requirement R, their meanings and a compatible domain
witness. Machine conformance alone does not establish K or R; inconsistent K
cannot qualify satisfaction by vacuity. Preserve checked conformance when
calibration or another bridge is unknown, withholding only the dependent
claim. For allocation or strategy, bind who controls each variable, what can
be observed and when, event order, capacity and rights. Satisfying pairs or a
different action after each environment choice do not establish a strategy
for an earlier commitment. Actual behavior may lawfully be a stricter subset
of permitted behavior; require equality only when the actual claim needs it.
Mathematical satisfaction and an entitled accepting decision remain separate.

Preserve useful known fields, assumptions and limits in bounded inputs,
returns and continuation even when a stronger theorem, effect or whole result
is unknown. Nominal types, a study's design and an intrinsic observation remain
usable at their source-bound scope; they do not fill an unavailable map, proof
or current benefit estimate. A missing support premise is not a false
applicability guard. Successful prevention does not deactivate the fixed
effect-bearing contract; safety, progress and compensation for an already
emitted prohibited event are different claims. Distinguish a proposition's
truth from faithful reporting of its refutation or unknown result. A known
false necessary conjunct can defeat a conjunction despite another unknown;
failure to prove a merely sufficient premise need not falsify the property.

For a composed claim, establish one compatible whole witness in the actual
common domain with aligned variables, units, assumptions, evidence, timing,
resources and authority. Pairwise compatibility and local passes do not supply
that witness. Apply the actual propagation rule to whole tolerances: an
observed aggregate violation differs from an inconclusive loose upper bound.
Use existing claim-level conditions/gaps and native integration owners; do not
create a new JOIN mechanism or merge distinct accepting rights. Preserve a
bound intrinsic historical result when only its external interpretation or a
later stochastic run changes. Reopen only uses affected by changed premises.

These distinctions apply where they can change the actual conclusion. A
direct authoritative check, adequate relation, supported partial result or
ordinary reversible correction needs no full model, graph, worksheet, new
child or trial merely because a research method exists.

When empirical evidence governs a decision, fix property/estimand, scope,
consumer, target population, consequential error and an independently
justified threshold before measuring; demonstrate discrimination at that
boundary. Separate systematic bias from precision, within-condition
repeatability from changed-condition reproducibility, and both from validity;
state the factors actually varied. For judgement-based measures, match the
design to use and inspect disagreement by case/decision boundary, not just
aggregate agreement; unresolved decision-changing disagreement blocks the
dependent claim. References must cover the claimed range/context and resist
shared defects and optimisation. Recalibration requires independent evidence,
an old/new bridge and reconsideration of materially affected prior
conclusions.

Identify the actual sampled or assigned experimental unit, the observation
or technical-repeat unit, and material dependence. Match uncertainty and
error assessment to the design actually run. Correlated or repeated
observations may add justified conditional information or measurement
precision; retain that contribution without counting them as independent
replication or treating a fitted model as new assigned units. Judge obtained
evidence by its validity and identifiable information. Acquisition cost
governs whether to seek more evidence; it does not retroactively invalidate
a sound observation.

Account for attempted, missing, censored, excluded and selected units;
preserve selection reasons and bound inference when the missingness mechanism
is unknown. Exhaustive enumeration replaces sampling only for the closed
population checked. Carry uncertainty far enough to discriminate the action; a
conservative bound may suffice. Control limits flag departures from a specified observed-stream baseline
under its calibration assumptions; a signal alone proves neither latent
process change nor its cause. Requirements and tolerances govern conformance,
with justified guard bands or decision rules for uncertain results.
Cause-specific repair needs discriminating cause evidence; separately
justified temporary containment may proceed while causal identity remains
unresolved. Report consequential effect magnitude
and uncertainty; empirical equivalence or noninferiority needs a justified
margin fixed independently of observed results. A non-significant difference
is not equivalence.

Choose experiment structure only to remove live ambiguity: randomise when it
reduces causal ambiguity and preserve actual assignment; block pre-outcome
nuisance factors without hiding interactions; vary interacting factors
together. Treat response surfaces as local provisional maps; confirm the
selected point and relevant neighbourhood. Retain the opportunity set of
variants, metrics, subgroups, prompts and repeated looks; separate exploration
from confirmation and preserve valid stopping/error assumptions. Adaptive
reuse cannot manufacture fresh confidence. Complex rare-event or multivariate
monitoring needs added discrimination over a cheap baseline, interpretable
response and recalibration. Separate mean, variation, tails, temporal
reliability and robustness claims. Bound transport to tested contexts;
held-outs do not establish deployment validity or universal robustness.

For stochastic simulation, separate input/model uncertainty, transients,
dependence and independent replications; pair/common-random-number comparisons
only where appropriate and stop at decision-sufficient precision. Replication
cannot cure structural model error. Formal checking binds the exact statement,
assumptions, semantics, abstraction, artefact and toolchain/version. For a finite
exhaustive check, distinguish property satisfaction from a counterexample. An
absence result requires complete, sound coverage of its declared domain; a
completely checked bounded domain supports no claim beyond that bound.
Interrupted, incomplete or unknown search supplies no unestablished absence,
while valid results already obtained retain their scope. Compose results only
where the supplying guarantee discharges the particular receiving assumption
under compatible semantics, interfaces and frame conditions; mutual assumptions
alone do not discharge each other. State the direction and properties preserved
by an abstraction or refinement. Translation, source/environment correspondence,
runtime activation and stakeholder meaning remain separate. A valid local
theorem survives an unproved wider application, and no proof or solver result
grants acceptance authority. Direct exact predicates, small enumeration,
deterministic mechanism checks and conservative bounds remain cheap alternatives;
no empirical study is required merely because a method is named.

For decision-relevant remote, derived or degraded state, retain as-of age,
source/transformation lineage, uncertainty/calibration,
missingness/degradation, and measured versus inferred versus claimed values;
direct current local facts need no decoration. Fallible advice/actions expose
task/state-specific limits and verification/abstention routes. Communicate
material reliability or scope changes before restoring reliance, using
representative recalibration evidence. Expose only decision-changing intent,
evidence, constraints, uncertainty and future/counterfactual factors.
Joint-system improvement claims need consequential outcomes, error classes,
intervention quality, coordination/recovery timing and cost, with human-alone,
automation-alone and joint baselines where relevant. Cognitive-construct
claims need task/process evidence plus the least intrusive justified validated
measure; preserve disagreement rather than averaging it away. Deterministic
functions expose inputs, rule, result and failure; low-risk iteration may use
observed task outcomes without a trust programme or comparative trial.

---

## Phase shape examples

See `fixtures/phase-design/` in the IMPLEMENTAUDIT source repo (repo-side;
not shipped in the installed package) for concrete multi-phase plan outlines:

| Fixture | Shape | Phases |
|---------|-------|--------|
| `simple-greenfield.md` | New isolated feature, no UI, no release | 3 |
| `brownfield-mutation.md` | Risky mutation of existing code | 4 |
| `ui-feature.md` | Feature with visible user output | 4 |
| `package-release.md` | Artifact build + registry publish | 4 |
| `full-hardening-run.md` | Operational parity / multi-gap hardening | 5 |

---

## Stage 6 self-critique

Before handoff or mutation through a generated phase plan, print
`Self-critique:` and check at least:

- falsifiable acceptance criteria
- phase atomicity
- weakest dependency
- owner/source clarity
- rollback/deferral path
- mandatory checks and evidence type
- generated-artifact ownership
- optional sidecar boundaries
- completion markers and final-audit path

Patch the phase artifacts before proceeding when the critique finds a gap.
Show the owner a concrete review menu before Stage 7: Start now; Adjust
assumption; Tweak a phase; Restructure phases; Abort / handoff. Do not print the
ready-to-paste handoff until Start now is explicitly selected.

## Stage 6.ii pre-flight

Deduplicate mandatory commands across phase specs and run the safe baseline set
once before Stage 7 handoff or phase-plan mutation. Print `PREFLIGHT_GREEN` or
`PREFLIGHT_RED`. Red pre-flight must classify failures as target, unrelated, or
unclear; unrelated or unclear failures require Andon or OWNER DECISION. Failed,
timed-out, hung, or substituted commands must be recorded as Andons before any
rerun/substitute is used as evidence.
