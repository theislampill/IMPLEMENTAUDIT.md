# Planning Depth

Use this reference for goal/action depth or a material feedback, outcome or control choice. These choices can arise during direct execution without goal synthesis or a phase plan. Apply only the relevant conditional guidance below; untriggered bounded work keeps its ordinary execution and evidence path.

## Native integration support reference

Planning depth supports native audit-object integration by routing read-only audit-object closure requests, repo-content-as-data security boundaries, and handoff planning into the audit object. The primary integration contracts live in
`audit-category-matrix.md`, `plan-lifecycle.md`, and
`terminology-integration.md`; this file decides whether those contracts close
directly, through a run-root phase plan, or through a bounded handoff.

## Invocation shapes

### Embedded governance

The user has already supplied a host goal, task, plan, or `/goal` runner target. ImplementAudit inherits that run's audit object and applies auditing actions inside it. Do not print a second `/goal`.

Use when the prompt already contains:

- the repo or worktree
- the target artifact or finding set
- the intended outcome
- safety boundaries
- enough verification shape to begin

### Direct governance

The user invokes `/implementaudit` with a concrete audit, handoff, checklist, review, or bounded implementation plan. Normalize the artifact into a ledger and execute with Smoke A/B, owner/source patching, and terminal audit-object closure.

### Goal synthesis

The user gives an idea, gap, incomplete target, or asks for the next best implementation prompt. Do enough Gemba and strategy alignment to return a bounded, evidence-aware Kaizen handoff. If the host should continue under a goal runner, construct the audit object and print one ready-to-paste `/goal Using /implementaudit ...` line. This is plain strategy alignment, not Hoshin Kanri / policy deployment vocabulary.

### Governed casual-build intake

The user supplies natural-language repo-build intent (e.g., "add a login page", "wire up CI", "ship the CLI tool") without an audit object, plan, or structured goal. ImplementAudit synthesizes a `tdqyq-audit-object` from the intent before routing.

Use when the input is:
- a natural-language description of a repo-build goal
- not yet structured as a handoff, checklist, or implementation plan
- not empty, unsafe, non-repo, or impossible

**Casual-build planning bar:** at minimum, clarify scope, owner/source
candidates, acceptance criteria, and rollback path before mutation. Ask up to four batched questions when material gaps remain. Do not proceed until the audit object is defined. Do not skip the input gate, Smoke A/B, or the final audit.

IMPLEMENTAUDIT is an audit-governed implementation skill that routes natural- language build intent through the same audit contract as any other invocation mode. Casual-build intake is not a bypass; it is a synthesis step.

## Depth rule

Use the smallest planning layer that makes the work safe:

- single finding, clear owner/source: direct ledger row
- multiple dependent findings: phase plan
- unclear objective or missing evidence: synthesize a bounded goal first
- conflicting repo policy: OWNER DECISION

Do not add a planning layer merely because the work is large. Add it when the extra structure improves evidence, sequencing, rollback, or owner decisions. Do not add external terminology merely because it is familiar. Add VOC/CTQ/SIPOC, FMEA-lite, STRIDE, Strangler/ACL, Bounded Context, or Poka-yoke/Control Plan wording only when it changes a native route, required field, Andon trigger, evidence boundary, or Plan Closure control. SOLID/GRASP remains a checker/fixture negative guard only in v0.3.0.0; do not add it as a planning depth reason or design lens.

For high-risk, release-affecting, package-boundary, provenance, or public-claim work, the planning layer must preserve the double-audit pattern: create or normalize the audit object, act against it, then verify terminal object closure.

## Action-selection contract

Every ordinary task-shaped invocation derives the warranted
`ydqyq-audit-action` set from the live factors of the request and repo:

- scope
- uncertainty
- risk
- dependencies
- evidence gaps
- authorization state
- intended executor

Depth never requires an activation keyword. Do not wait for wording such as "deep", "plan", or "review" before selecting reconnaissance, dependency analysis, planning depth, or decomposition actions; the factors alone decide. The same factors also bound restraint: when a narrow, already-bounded owner/source repair gains no safety, evidence, sequencing, or executor reconstructibility from deeper structure, stay direct.

Selection is recorded, both ways. Write an action-selection record into the
audit object: the `## Action selection` section of the run-root `THINKING.md`
when a run root exists, otherwise an equivalent transcript row. The record
names:

- input shape and intended executor;
- uncertainty, dependency density, and evidence gaps;
- authorization state;
- selected `ydqyq-audit-actions`;
- considered-but-omitted actions with the reason each was not warranted;
- why deeper planning was or was not warranted.

Reference loading follows selection. The selected action set names the owner/source references it needs: load `phase-design.md` when decomposition is selected, `child-agents.md` when bounded specialist review is selected, and
`plan-lifecycle.md` when a handoff artifact will be emitted. A weak or
fresh-context intended executor, material dependency density, ambiguity, or risk deepens the action set automatically; request size alone never does.

An absent or hand-wavy action-selection record is a plan-quality defect, not a style preference.

### Conditional systems-security selection

The same live factors select the conditional profile in
`audit-playbook.md` when there is a material protected consequence, an exposed
or untrusted capability, a changed trust, privilege, or delegation boundary, consequential security authority, a provenance-dependent claim, adaptive-adversary or common-mode risk, weak detection or recovery, or a consequential security, privacy, safety, availability, or usability decision. Record why the profile was selected or omitted and the cheapest sufficient evidence layer. It remains attached to the current audit-object owner, with no separate security mode, workflow, or planning artifact.

Low-exposure reversible work inside a current proven envelope stays on the
cheap path: record the protected consequence, one plausible-abuse or trust
check, exact current identity, and rollback. If neither a profile trigger nor that cheap-path condition exists, record the omission reason and retain the ordinary security pressure; do not manufacture a profile.

### Verifier-plan selection

For a proposed change, derive the verifier plan in this order: exact change identity -> authoritative changed semantic owners and effects -> affected evidence obligations and consumers -> cheapest sufficient verifier plan -> escalation or omission rationale. Record the affected generated, runtime, package, registry, release, public, and external consumers; the evidence layer; residual risk; rollback; the cheapest sufficient decision-changing verifier; and the equivalent-protection evidence and current owner authority for every omitted verifier.

A trivial local reversible change with a current owner, effect, consumer, evidence layer, residual, rollback, and equivalent protection stays on the serial cheap path. A generated, transitive runtime, package, or public/external consumer selects the verifier for that affected consumer. Do not select full verification from diff size, a fixed command count, or a generic review mandate; select it only for the named owner, consumer, or risk that needs it.

Unknown owner or relation, a changed registry, package or release ambiguity, or a stale projection invalidates a narrow plan: stop, reclassify, and escalate conservatively. Do not create a permanent graph, worksheet, model call, or second action-selection owner for ordinary cheap work.

Existing contribution-policy mandatory gates remain required until equivalent protection is proved and independently reviewed under current owner authority. If a current relation owner supplies operational-evidence relations, treat them as inputs only and revalidate them at their native owners before consequence; neither a relation nor an earlier PASS waives a gate. R0013 remains the narrower owner for repeat verification after a prior PASS.

For a decision-governing measurement, evaluator, empirical comparison, model or joint-system claim, load the applicable evidence distinctions in
`phase-design.md` even without phase decomposition. A direct authoritative
predicate remains cheap; a dormant study trigger creates no study or worksheet.

## Material feedback, outcome and control choices

Apply the relevant distinction when it can affect a consequential decision or the adequacy of its evidence; use the existing action-selection, finding or continuation record. This includes direct product work as well as process controls. It does not by itself activate an R0022 diagnostic, a phase plan, new inquiry, field exposure, authority or worksheet. Unknowns remain unknown; hold only the dependent claim or exposure and continue independently authorised work. A direct readback inside a proven low-consequence envelope stays cheap.

For a material product or process choice, state the actual decision, consequence, useful horizon and feasible alternatives before ranking a supplied shortlist. Include an adequate incumbent, no action, deferral or staged action when genuinely available; retain material exclusion reasons and binding duties. A fixed authorised contract or hard constraint may settle the choice directly. Do not invent unavailable options, require exhaustive search or turn a narrow sufficient choice into a worksheet.

For feedback, cadence or temporary option choices, identify the decision the information can inform or support, its next consequential commitment or option expiry, and whether observation, receipt, interpretation, decision and the permitted response can finish in time. Check usable response capacity, access and the actual actor's rights; an available executor slot is not that proof. Valid evidence can confirm an unchanged choice. When timing or feasibility is unknown, do not label the information actionable on that basis. Credit a reserve only for the function, usable duration and exposure it actually protects; retain its reliability, carrying cost and exit conditions. A reserve may make slower, better evidence usable but does not supply evidence quality or authority. No universal cadence, buffer size or clock estimate follows.

Do not infer that further inquiry has no value solely because each check is
individually uninformative: a credible complementary bundle can inform the
same decision. Apply the existing total-burden, authority, response-capacity and timing constraints to that bundle. An adequate direct discriminator or justified stopping bound remains sufficient; no exhaustive subset search follows.

For intended-use or outcome claims, reuse routing.md's existing need, CTQ acceptance criteria and supplier-to-customer boundary. Identify whose need and which population, outcome and horizon the available observation represents, and material unobserved interests. Distinguish technical conformance, entitled acceptance, intended-use fit and an observed beneficiary outcome. If a proxy supports a delayed or different outcome, state the evidence connecting the actual intervention, population and horizon; otherwise retain that inference as unverified. An owner's explicit internal interface requirement and a directly representative acceptance example can settle that narrow requirement without interviews or field study. They do not prove a broader unobserved benefit or grant permission to operate.

For a claimed end-to-end improvement, bound the actual demand-to-beneficiary path and include material pre-entry waiting, rework, handoffs, qualification, response/recovery and shifted work that could defeat the claim. A ready-cell census measures its stated occupancy/admission boundary. A correctly scoped local-efficiency claim need not become a whole-system time study; keep its boundary and material transferred burden visible. For selected controls that share evidence, resources or protected consequences, compare the package's actual marginal protection and total burden with credible alternatives. Count common setup/evidence once and actual marginal uses separately; retain overlap, common failure, waiting, upkeep and retirement/transfer costs. Preserve each independently binding duty and its authority even when evidence is shared. Use adequate qualitative evidence when exact quantities are unavailable. No universal formula, minimum batch, utilisation target or duplicate control follows; retain the existing lifecycle and retirement owners.

For a claimed rescue benefit from an added check, alternate or redundant path, identify the cases where it can preserve the same required function when the existing route fails, including how its result is accepted or the path becomes effective. Dependence can coexist with that bounded rescue benefit; an independence-based probability or corroboration claim requires supported independence at its claimed boundary. Compare actual shared failures, transfer/state/capacity constraints and the failure paths, maintenance and recovery burdens introduced by the change. Charge a new serial failure path only when the compared architecture actually adds it; a gate common to both alternatives is not a proposal-only loss. An adequate direct check, single route, manual fallback or accepted interruption may suffice. Additional layers require justified marginal benefit.

## Engineering-value admission and control lifecycle

Preserve the gate or engineering obligation where warranted, while omitting candidate work inside it that has no discriminating payoff for the current state. When proposing, repeating, or standardising process work, reuse the action-selection or Muda/Mura/Muri record. No retain, admit, or owner-decision disposition is complete unless it names the live driver; authoritative owner; consumer existence and authoritative consumer; protected consequence; cheapest sufficient discriminator; expected evidence and material marginal cost; activation and non-trigger path; and stopping, retirement, or reclassification condition. Incomplete evidence defers the lifecycle mutation and leaves the controlling gate intact.

For an initial decision or reuse in a successor decision, declare the operative decision family in the existing action-selection, finding/repair or continuation record. Justify unchanged decision-relevant meanings or an explicit evidence-transfer relation, including scope, permissions, ownership, prohibitions, activation conditions and evidence limits. Keep remaining possibilities requiring different lawful actions distinguishable. Positive admission is permitted only if every remaining possibility permits that admission; otherwise defer the affected admission and retain its first missing discriminator. Establish a nonempty
admissible family: an empty family requires premise reconciliation, not
vacuous permission. A query or one common lawful action may be settled while nuisance states remain unidentified; require only the distinction the actual consumer needs. A digest, earlier PASS or handoff label supplies neither present sufficiency nor authority. Keep richer evidence accessible for later questions; justified unchanged meaning permits reuse without replay.

Compare total received benefit and lifecycle cost against credible alternatives, including manual coordination, conventional code, bounded analysis, non-use and retirement. A local saving or increased activity is not an end-to-end gain. Use the existing Lean retirement owner to preserve pending descendants, supported older products and transferred obligations; no new worksheet follows.

Activate for a proposed permanent gate or artefact; repeated unchanged evidence, planning, or reporting; unclear artefact consumption; unexplained process-heavy work; avoidable serialisation; live-control retirement; or IMPLEMENTAUDIT self-modification. No activation factor means no R0022 diagnostic or artefact. Ordinary bounded work keeps its existing minimum Smoke A/B and self-check path without a worksheet, meta-work ratio, or per-command defence.

Select feedback cadence, finite slack or buffers, sustainable recovery capacity, temporary option preservation, and control depth proportionately to variability, information value, actionability, consequence, reversibility, recovery need, and carrying cost. Protective slack or a buffer is not waste when it has an authoritative consumer, protects a named consequence, and its benefit exceeds its bounded carrying cost. Feedback value depends on actionable information rather than frequency alone. Temporary option value is retained only while expected information value exceeds carrying cost and an exit or reclassification condition remains live. Preserve sustainable recovery capacity instead of treating maximum utilisation as value.

For conflicting objectives, expose consequences and who gains, waits, pays or bears risk. Preserve hard constraints and unresolved stakeholder disagreement; an aggregate score cannot settle legitimacy. Use consequence, dominance and sensitivity checks before optimisation; interacting choices must justify the model's cost. Inspect binding/conflicting constraints and actual implementability. Interpret solver gaps/tolerances by whether their bounds change the real action; model uncertainty may dominate. Dual/shadow prices are local model-relative signals: test finite changes when discreteness, instability or strategic response matters. Noisy selection needs independent out-of-sample confirmation against a simple baseline; predictive accuracy does not establish decision benefit under deployment feedback. Service/reserve choices state shortage, delay/service and holding/carrying trade-offs; do not fit an unidentified cost curve. Track only decision-changing indicators, margins/trends, uncertainty and response/reclassification rules. A hard constraint, dominating option or direct experiment can end analysis.

Material retry, recovery, or redispatch admission is conjunctive. Require semantic retry eligibility from the durable `FAILED_NO_EFFECT` state, a live deadline, queue age within policy, downstream capacity for the requested work, and recovery headroom for the requested work. Unknown effect state or any missing input refuses admission. Host/free executor slots and queue depth are observations, not downstream/recovery capacity or retry authority. Definitive, untriggered local work remains the serial cheap path and creates no retry queue.
`CHEAP_PATH` requires canonical `NOT_STARTED`, no semantic retry eligibility,
and zero requested work, deadline, queue-age, downstream, and recovery fields.

No universal rule makes shorter feedback, lower work in progress, smaller batches, higher utilisation, more slack, or less slack correct. Stronger control depth is warranted by material consequence or hard-to-reverse action, not by a methodology label. Reuse the native action-selection record; do not add lifecycle ceremonies, mandatory buffers, sprint machinery, traceability matrices, or methodology-specific modes. When no proportionality pressure is live, create no R0022 artefact.

Assess consequential/degraded work for coordination/peak-attention burden, information/recovery capacity and current intervention capability/authority. High consequence needs a current target state, feedback, containment and recovery; nominal override or labels are insufficient. An authorised, capable restricted/degraded mode is eligible when it meets all binding duties and its degraded envelope is bounded and observable, with current state, feedback, capacity, containment, scope/expiry, intervention and recovery established. Select among adequate permitted alternatives by their consequences and total cost, retaining an adequate cheaper safe stop. Hazardous stopping can make bounded degradation necessary; it is not a universal prerequisite for an already adequate restricted service; this guidance grants no operating authority. An authorised safe stop and no material trigger make a bounded control `CHEAP_PATH` although the material proposal is `BLOCK`; they differ. Retire the control when its consumer/driver ends. Reversible low-consequence work with direct readback is the serial cheap path.

When a consequential role relies on rapid recognition or prior-experience judgement, identify the cue–expectation–action relation and actual use context. Credit that recognition only when the cues are sufficiently informative for the task and relevant learning and adequate feedback support the claimed competence. Confidence, rank, familiarity or training completion alone does not establish validity, retained capability or authority. Material changes to cues, task or feedback reopen only the dependent recognition claim. If its premises are unestablished, use a direct check, deliberate analysis, capable consultation, an aid or a bounded safe alternative. Existing adequate evidence and stable familiar low-consequence work need no new proficiency exercise.

## Conditional delegation and work-conserving execution

Use **conditional planner/executor separation** when material engineering judgement would otherwise be confirmed by the same role that mutates it and self-confirmation risk, a contested interpretation, or a high-consequence change is live. Freeze the planning/adjudication role against source mutation, dispatch a separately bounded executor, and require an independent reviewer to reread the resulting source and evidence. Executor output is candidate evidence, not acceptance authority. If the independent execution or review route is unavailable, block or obtain an owner decision; do not silently collapse the roles. Ordinary narrow, reversible work with one obvious route stays on the same-root cheap path.

When several authorised executor routes are valid, select the least-cost sufficiently capable route after checking context completeness, privacy, tooling, authority, and acceptance needs. Compile the necessary owner/source, scope, constraints, acceptance, rollback, and STOP conditions into the durable handoff. A delegate that encounters missing context or insufficient capability stops and escalates; cost never overrides correctness or evidence.

For three or more material cells with closed dependency, write, acceptance, resource, and authority boundaries, maintain a work-conserving ready-cell frontier. Activate worthwhile independent ready cells up to safe host capacity and any positive **operator-supplied ceiling**; recompute after a cell completes or blocks, capacity or authorization changes, or drift is observed. Unknown independence, shared boundaries, and irreversible external work serialize until proved safe. An unchanged reminder is not a scheduling transition and does not justify redispatch. Fewer than three material cells, unavailable parallelism, or an effective capacity below two uses the serial cheap path. The ceiling is a maximum resource envelope, not a fixed agent quota or utilization target, and does not replace factor-derived depth or marginal-value stopping.

Before activation, reconcile every governed cell exactly once into an evidence-current DONE, ACTIVE, READY, or BLOCKED state. Unknown or stale state defers dispatch. READY requires its actual dependency edges satisfied; compute free capacity only after subtracting ACTIVE occupancy.

Evidence-based omission preserves the controlling obligation, establishes the current decision with a narrower discriminator, records the residual, and retains escalation when risk changes. Omission for convenience or cost alone is optional-by-whim and does not waive a warranted gate.

## Unit independence and change class

At three or more enumerated work units, record:

```text
unit_independence: independent | ordered(<reason>)
change_class: <approved class>
```

Independent means no unit needs another's uncommitted output; ordered names the dependency. Batch independent units to host concurrency and rollback margin, then run the class-earned ceremony once per batch. Fewer than three units use ordinary planning. Scaling never waives review, rollback, or external gates.

For a materially decomposable run, distinguish actual dependency, write, acceptance, resource, authority, and composed-only boundaries before scheduling. A shared issue, milestone, branch train, eventual package, or public surface is not itself a dependency. Route known-independent units to the work-conserving ready-cell frontier in `child-agents.md`; unknown or overlapping boundaries remain ordered. This adds no frontier artefact to the ordinary serial path.

| `change_class` | Ceremony floor |
|---|---|
| `reversible-local` | Smoke A/B + Stage 6; no repetition-only cold review. |
| `reversible-local-multi` | Smoke A/B + phase validation; one review/batch. |
| `reversible-deployed` | Local floor + P4-3 recovery evidence + one cold review/batch. |
| `irreversible-local` | P4-3 characterization + recovery/containment evidence/unit. |
| `irreversible-external` | Full ceremony/review/external gates + P4-3 recovery/containment proof or rehearsal/unit; no amortization. |
| `unknown` | Treat as `irreversible-external` until evidence narrows it. |

Apply P4-3 in `phase-design.md` to these recovery floors even without phase
decomposition: evidence must cover the affected state/effects and actual
authority. A rehearsal's occurrence, clean source tree or named fallback alone does not establish an adequate response; preserve legitimate authorized alternatives and unrecovered effects.

The most consequential action sets the class; external mutation forbids a local class. On change, stop, reclassify, and re-plan.

For local classes, validate-phase checks each live mandatory command as data.
It selects literal executables and verbs across pipelines and lists, skipping
assignments (including append and indexed forms after timing prefixes),
simple file redirections and the explicitly enumerated options
of env, sudo, command, time and supported tools. It checks Git and Docker push,
Docker image push and stack deploy, kubectl and Terraform apply, gh release
changes, Cargo and Poetry publication, Twine uploads, Make, Maven and
Gradle publication goals, and package publication including npm, pnpm and yarn run scripts
named publish, deploy or release.
In every other program too, the words `deploy`, `publish` and `release`, alone
or joined to other words by colons or hyphens as in `deploy:prod`, and the
phrases `docker push`, `kubectl apply` and `terraform apply` are an external
action. So is a program, script, playbook or workflow of such a name, in any
letter case, that the command runs, such as `./deploy.sh` or `Deploy.ps1`. In
the name of a workflow or a playbook such a word counts anywhere, as in
`gh workflow run npm-publish.yml`. It makes no difference if a shell, ssh or a
launcher such as `sudo`, `npx`, `docker exec` or `poetry run` starts it. An
option, a branch, another word with a capital letter and the name of a file
that is only read have no such meaning, and programs that only read or arrange
files, such as `cat` and `ls`, are exempt. The refusal names the command row.
The check knows the usual launchers and options, not every one. Classify a
phase by what its commands do, not by what this check lets pass.
Unsupported selector options, dynamic verbs or build goals and opaque forms such as env -S
and sh -c fail local admission. Before consuming an option value or a build
assignment, require one stable argument. Quoted scalar operands can retain
spaces. Literal quoted or escaped dollar signs do not expand. An attached
short-option value must retain a literal component if a quoted scalar
vanishes. Indirect name and array splices are unresolved. Expansion that
could introduce or remove selectors requires
reclassification. Supply a directly checkable declaration or
reclassify. Ordinary named scripts still require separate inspection.
A shell runs a named script only as one relative path
inside the tree. The path may have spaces and letters of any language, then in
quotation marks. The scripts of this skill are the one exception: they pass by
the paths that these documents print, such as
`bash "${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/<name>`, and
by a relative, absolute or home path that ends in
`skills/implementaudit/scripts/<name>`. A device, an absolute, home or parent path, and a wrapper
option that moves the directory (`env -C`, `sudo -D`, `--chdir`) leave the
script unknown and fail local admission like `sh -c`. Each shell family
has its own command line. The options `-e`, `-u`, `-x`, `-eu`,
`--noprofile` and `--norc`, spelled so, are read past only for a POSIX
shell (`sh`, `bash`, `dash`, `zsh`, `ksh`), and `--noprofile` for `pwsh`;
under PowerShell `-e` takes encoded code. A named script still requires independent review of its arguments and
effects. Windows PowerShell (`powershell`) joins its operands into command
text. For local classification use a relative path with a directory and
no space, beginning with a letter, underscore or a dot not followed by a
digit. Write `./` before a numeric or `@`-leading directory to mark a path
rather than an expression. A backslash path must end in `.ps1` ignoring
case because an unqualified spelling may select a module command.
Forward slashes permit ordinary extensions such as `.cmd` or no extension.
File lookup is host-dependent. Absolute and parent paths, internal dot
components and drive-relative executables do not establish a local script.
This includes drive-relative wrapper paths such as `C:tools/env.exe`.
A drive-rooted program path such as `C:/tools/git.exe` has a different
meaning. Its action still needs normal classification and authorization.
Each later word must be nonempty and contain only ASCII letters, digits
or `_ . / \ = : -`. These are permitted spellings, not a promise of
argument fidelity. PowerShell can consume `--`, split `-x:1` or bind common
parameters. A row uses POSIX quoting, so quote a word with backslashes.
Do not paste that spelling into `cmd.exe` and assume equivalent quoting.
Git Bash can also translate path arguments. `cmd` reads standard input
unless `/c` is given. The local rule admits neither form, nor the
PowerShell `-File` form. Check the actual host, selected file, arguments,
effects and runtime authorization separately.
These words also fail local admission, because what follows them runs unseen:
`if`, `for`, `while`, `source`, `.`, `eval`, `exec`, and the launchers
`timeout`, `nohup`, `nice` and `xargs`. So do `$(...)`, `<(...)`, a here-string,
a shell with another option such as `bash -n`, and a known tool with an option
before its verb that this check does not know, such as `git --version`. Put such
a command into a script of its own in the repository and name the script in the
row.
After an end-of-options delimiter, remaining build arguments are goals
or assignments through the end of that invocation. A dollar without an
expansion introducer remains literal, as does quoted or escaped data.
Command-to-metadata boundaries require an unquoted dash or em-dash introducing
a supported metadata tag (or a semicolon before `property`, `coverage`,
`capture`, or `expected`); literal dashes followed by unknown words or
assignments stay inside the command, while malformed tag separators or
unresolved quoting before evidence tags fail closed. Single-quoted literals,
double-quoted strings with POSIX escapes, flat parameter expansions (`${...}`
without nested quotes, escapes, or substitutions), single-word command
substitutions, and plain Markdown-wrapped simple commands are tracked as
command data; nested-quote or nested-substitution expansions, compound command
substitutions, shell backtick substitutions, ANSI-C `$'...'` quoting, and
comment-hidden quotes or boundaries fail closed. Canonical em-dash boundaries
take precedence over earlier ASCII dashes, and metadata tails must contain only
supported tag declarations without shell operators or nested metadata dashes.
Decide field extent before ranking separators, and read each later
canonical separator as command text too. Inside a whole quoted capture
value after a legacy boundary it is that path's data only when the initial
legacy boundary declared an evidence contract (`property`/`coverage`/`capture`/`expected`),
every semicolon-separated segment before the separator starts with a recognized
metadata `<tag>:`, that capture's opening quote also opened in the command reading,
no shell control, redirect or substitution appeared before it, no zero-semicolon
same-stage apostrophe split added command words, the command prefix has no
unresolved/unstable or classified build/external/interpreter/shell/launcher tool, the
superseded tail holds no external action/goal word, and the name before it holds
nothing a command could run: no operator, expansion, substitution, glob, escape
or comment mark (use double quotes otherwise). Otherwise it is live,
so a quote or escape in an earlier value cannot invert quote parity or hide
a command behind it. A
later canonical boundary cannot replace an earlier region that already
states `property`, `coverage`, `capture` or `expected`; such a row is
ambiguous.
An em dash within a literal such as `Ready—done` remains data. A new
section ends any previous command continuation. Only actual top-level
capture operators can support a full-capture declaration. Quotes, escapes
and flat parameter data can contain operator characters. A hash inside a
word remains literal. To migrate a legacy inline shell substitution, use
an independently reviewed named producer and declare its actual capture.
This boundary applies to declaration checking and grants no runtime rights.
Before tee, separate the stderr descriptor from the preceding argument
with real whitespace. The capture field names the literal path produced
after shell quoting. A quote inside an enclosing pair belongs to the name.
Put metadata outside command comments and avoid attached redirections
in its fields. A comment alone cannot declare a mandatory command.
This finite screen cannot infer arbitrary program effects, aliases, config,
script contents or remote targets. Verify actual effects, authority and
evidence independently before relying on any command.

#### Mandatory declaration grammar

Each live bullet starts one record. Fold its indented continuations with a
space until another bullet, level-two heading or section divider. A new bank
starts with no current bullet. Use UTF-8. The following rules describe data
on the page. They neither execute shell syntax nor attest to runtime results.

* A command is a sequence of simple stages. Space and tab separate words.
  Juxtaposed literal runs, escaped characters, single and double quotes
  form one word. Preserve empty quoted words. Only an unquoted word start
  can introduce a comment, assignment prefix or descriptor. Recognize
  `&& || |& | & ; ( )` as controls and file redirects with an optional
  decimal or named descriptor. Bind each redirect to its following operand
  before testing selectors. A plain initial Markdown code span is display
  syntax for a simple command. Use a named script for compound shell code.
  Quoted scalar arguments occupy one slot. Word splitting, splicing, globbing
  and substitution cannot prove a fixed selector or option operand.
* Full capture takes one named producer, optionally preceded by assignments,
  simple input redirects or timing, with its arguments. Use `> FILE 2>&1`,
  `1> FILE 2>&1` or `&> FILE`. Other words may follow the complete redirect.
  Alternatively use `2>&1 | tee FILE` followed by zero or more simple display
  stages. Use leading `set -o pipefail;` (other option letters may stand before
  the o, as in `set -Eeuo pipefail;`)
  or immediate `; exit ${PIPESTATUS[0]}`. An immediate assignment of that
  expansion followed by exit of the same variable also carries status.
  Double quotes can protect either expansion. A saved status reports the
  producer only. A display that stops reading early ends the recorder and
  the file is cut short, and that status cannot show it. Behind a saved
  status a display must therefore read all of its input: `cat` with no
  operand, or `tail` with a positive 32-bit line count (`1` through
  `2147483647`) such as `tail -20`, bare or behind plain `env` or outermost
  builtin `command` only (`command` cannot follow `env`, `sudo` can decline
  and `time` can be missing). A saved status still reports only producer exit
  and discards `tee` failures, so prefer direct redirection or `set -o pipefail`
  without a trailing saved status whenever recorder-exit binding is needed,
  and confirm recorder completion independently at runtime when a saved status
  is used. Use `set -o pipefail` with every other display. A second writer, another
  redirect, negation, compound producer or substituted filename cannot prove
  this shape. The exact decoded operand must equal the declared path before
  checking logical aliases. Quote a path with spaces or operator punctuation
  in both places. The literal prefix `<run-root>/` names the run root.
* Use semicolon-separated `name: value` fields after the boundary described
  above. Names are unique ignoring case. Use property, scope, expected,
  coverage, capture, range, omission, claim, acceptance or the named census
  and behavioral controls below. Values consist of printable prose, quoted
  literal data, run-root paths, the template's exact enum choices and numeric
  comparisons such as `3 > 2`. Outside those forms, bare angle brackets,
  pipes, ampersands and command substitutions cannot establish inert text.
  Use a whole quoted capture field to include a semicolon in a filename.
  A literal quote within the outer pair remains part of the path.
  Elsewhere write no further semicolon in a field, and put quotation marks
  around a pipe, an ampersand, an angle bracket or an arrow.
* The log of a command stands below `evidence/` in the run folder, and the
  capture field spells it as the command does. A relative path without
  `.IMPLEMENTAUDIT` in it is read as a path below the run folder. A log outside
  the run folder, in another run, behind a link, or named by commands of two
  finished phases refuses. Program text that is handed to a shell, as in
  `bash -c "npm test | tail -20"`, cannot show a full capture when it has a
  pipe, a semicolon or a lone ampersand in it. Write no redirect to a file into
  it either: the check does not see that the log stays empty.

Use a hyphen followed by space or tab for a new bullet. Indented `-q`
and `--quiet` lines continue the current row, including a literal expected
line. Initial Markdown display delimiters leave assignment and selector
roles intact. A comparison uses complete whitespace-delimited signed or
unsigned decimal numbers, with spaces around the operator. Digits inside a
word or filename are data and cannot turn a redirect into a comparison.

A pipeline connects stdout before the producer's explicit redirects.
An input on descriptor 1 (also `01`) displaces that connection. A later
direct output redirect can restore it before `2>&1` copies the destination.
An ordinary stdin redirect leaves both output streams alone. A display has no
redirection, negation or second recorder and takes one of two forms.
Every part of a display stage is read. Name the recorder, each display
wrapper (`env`, `sudo`, `time`), and the display program plainly (with exact
case; `Rscript` keeps its capital `R`) or from `/bin` or `/usr/bin`; name
builtin `command` plainly only. Every wrapper option operand must be fixed
and valid (no expansions, empty values, leading `-` on `env -u`/`sudo -u`/`sudo -g`, or `=` in `env -u`; `time -f`/`--format` format strings are data and may start with `-`). A display takes an
assignment only of a presentation setting with a plain value, never a
path from the root or through a parent: `CI`,
`COLUMNS`, `LANG`, an `LC_` name, `LINES`, `NO_COLOR`, `TERM` or `TZ`,
as a shell prefix or as an `env` or `sudo` operand. Any other variable
can change which program runs or what it loads. Before a filter, `env`
may also carry an operand with a plain value whose name is no variable
name, such as `CI-BUILD=1`. No loader reads such a name, and a plain
value cannot define a shell function.
The wrappers `env`, `sudo`, `time` and `command` may stand before the
program with these options only:

- `env`: `-`, `--`, `-i`, `--ignore-environment`, `-u NAME`,
  `--unset=NAME`.
- `sudo`: `--`, `-n`, `--non-interactive`, `-g GROUP`, `--group=GROUP`,
  `-u USER`, `--user=USER`.
- `command`: `--`, `-p`.
- `time`: `--`, `-p`, `--portability`, `-f FORMAT`, `--format=FORMAT`.

Any other wrapper option refuses the display. That includes a directory
change such as `env -C` or `sudo -D`.

The first form is a filter that can only read: `cat`, `cut`, `egrep`,
`fgrep`, `fold`, `grep`, `head`, `nl`, `rev`, `tac`, `tail`, `tr` or `wc`.

The second form runs one fixed script file. Program text belongs in that
file. A language interpreter or `sh`, `bash`, `dash`, `zsh` or `ksh` names
the file as its first operand. `awk` and `sed` name it once with `-f FILE`
or `--file=FILE` and take no other operand. The file is a literal relative
path that has a directory or an extension and no `..` segment. Each
segment starts with a letter, digit, `_`, `.` or `@` and continues with
those, `+` or `-`. A scheme such as `data:`, `file:`, `https:`, `jsr:` or
`php:` is not a file. Only these options may precede it:

- Python: `-B`, `-E`, `-I`, `-O`, `-OO`, `-P`, `-S`, `-b`, `-bb`, `-q`,
  `-s`, `-u`. The `py` launcher also accepts a version such as `-3`.
- Shells: `-e`, `-u`, `-x`, `-eu`.
- `sed`: `-E`, `-n`, `-r`, `-s`, `-u`, `-z`, `--posix`, `--quiet`,
  `--silent`.
- `awk`: `-F` with its separator and `-v name=value`.
- `deno` and `bun`: the word `run`.

Every other display is refused. That includes any other program or
launcher, a program named by another path such as `./cat`, a script run
by its own path, `sort`, `uniq` and `jq`, a code or module option, an
inline program, a bare subcommand such as `eval`, a scheme, an absolute,
home, device or stdin path and an expanded script name. Run a shell
script as `sh FILE`. Confirm what the script does separately. A bare
program name still resolves through the caller's `PATH`. The declaration
does not decide which binary that is.

A marker alone may introduce a command on the next indented line.
It starts a separate record even when trailing blanks are absent. An
empty record cannot supply a command. A quoted capture field closes at
its first matching quote. Inside single quotes, an apostrophe between two
letters, digits or underscores is part of the name. Only blanks may follow
the closing quote before the field separator or the end of the row. Any
other remainder makes the row ambiguous. Semicolons and tag-like path text
inside the quotes remain literal. One case is refused. A single-quoted
name that holds an apostrophe can also be read with a stray quote, and
then a semicolon followed by a field name inside it would be a field of
its own. Such a row is ambiguous. Write that name in double quotes. In an
evidence row the capture names the file without its quotes, and an empty
name is no capture.

Resolve `env` operands by the utility's `name=value` rule after decoding,
including names with punctuation. Keep shell assignment prefixes distinct.
Until `--`, a bare `-` or a first literal assignment, an operand that
begins with an expansion may still become an option, so it cannot bind the
producer. `sudo` accepts options again after each assignment. An
option-shaped word after a wrapper's operands is never the program, and
`env -0` takes no command.
Bare group prefixes cannot establish a simple producer or display. Count
every recognized file writer, including timing `-o` or `--output` options
and producer-side `tee` file arguments. A full declaration permits only
the designated recording, even when a second destination differs.
Timing format operands are data. Use a lower-case name such as `rc` or
`status` for a saved exit status: a lower-case letter, then lower-case
letters, digits or underscores. POSIX reserves names with lower-case
letters for applications. Bash keeps its own variables in upper case,
except `auto_resume` and `histchars`, which cannot carry status either.
No other name carries it, except `IFS` in a quoted expansion: Bash reads
`IFS` and never writes it. That refuses `PIPESTATUS`, a bare `$IFS`, `HISTCMD`,
`PATH`, every `LC_*` name, an ordinary upper-case name such as `STATUS`
and any name a later Bash defines. Runtime variable attributes, shell
setup and the actual exit record still need independent inspection.
A single-quoted or escaped dollar in the recorder operand names a literal
file. Only an actual expansion can invoke historical variable compatibility.

DONE checks full declarations against the same operand and stream rules
before relying on a recording. An unresolved historical variable path
without a required output line may be retained as an unresolved reference
only. It supplies no observed file or new-phase capture proof. With or
without a coverage field, this applies only when a live output redirect or
`tee` names that exact word as its file. An argument, an input or a
descriptor duplication keeps the literal lookup. A repository-relative
`.IMPLEMENTAUDIT/` spelling may name only the selected run. A sibling run
or another repository is an unsupported external read dependency. So is a
capture that a link at the file or on the way to it places elsewhere, a
capture file with a second hard link, and a phase file (or `phases/`
directory or subdirectory, including symlink+`..` traversal, `phases/phases/` shadowing, NTFS junctions, and broken or file symlinks at `phases/` or any entry under `phases/`) that is a link or carries a second hard link (enforced symmetrically by `validate-phase.sh` via `realpath` correspondence against the selected run's `phases/` anchor and by `validate-run-root.sh`). Metadata tails enforce whole-tail POSIX quote parity left-to-right (use double quotes when combining apostrophes with single-quoted operators, and avoid `&|<>$(` inside backtick-quoted `capture:` names).
Phase validation applies the logical boundary to every declared capture,
with or without a coverage field and in evidence rows too. A run under
`runs/` is another run even when a flat legacy root contains it.

When validating an authenticated copy, the initialization and typed-view
owners keep the original run as the logical root for capture names. The
structural readers check physical evidence in the retained copy only.
Use the first column of either supported ROADMAP phase table for the
phase number. An additional issue-number column cannot select a phase.

Regardless of planning depth, execution continues phase-by-phase until terminal audit closure (`AUDIT_COMPLETE`) or an explicit audited handoff (`AUDIT_HANDOFF`). Blocked work ends in handoff, not fake completion.

## Native planner stage rule

When goal synthesis or phased audit closure is selected, the stage contract in
`SKILL.md` is load-bearing:

```text
Stage 0 - Context/tool/repo-state detection
Stage 1 - Audit-governed intake and routing
Stage 2 - Recon / Gemba
Stage 3 - Deep think / risk and dependency analysis
Stage 4 - Phase decomposition
Stage 5 - Write .IMPLEMENTAUDIT/runs/<task-slug>-<id> runtime artifacts
Stage 6 - Plan review and self-critique
Stage 6.i - Independent cold review
Stage 6.ii - Pre-flight smoke
Stage 7 - One ready-to-paste /goal handoff when not already embedded
```

New first-party artifacts use `6.i` and `6.ii`. Historical `6.2` and `6.5` normalize as aliases for those same two substages; they do not create extra stages or change order or semantics.

The stages are native IMPLEMENTAUDIT behavior. They do not import another package's identity, artifact paths, or completion markers. The execution spine still governs the actual work inside each phase.

## Planning artifacts

When phase planning is selected, do not leave the plan only in chat. Create or
update:

- `.IMPLEMENTAUDIT/ROADMAP.md`
- `.IMPLEMENTAUDIT/STATE.md`
- `.IMPLEMENTAUDIT/THINKING.md`
- `.IMPLEMENTAUDIT/PROTOCOL.md`
- `.IMPLEMENTAUDIT/phases/phase-N.md`

For new planned runs, prefer a namespaced run root claimed by
`"${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/claim-run.sh`:

```text
.IMPLEMENTAUDIT/runs/<task-slug>-<id>/ROADMAP.md
.IMPLEMENTAUDIT/runs/<task-slug>-<id>/STATE.md
.IMPLEMENTAUDIT/runs/<task-slug>-<id>/THINKING.md
.IMPLEMENTAUDIT/runs/<task-slug>-<id>/PROTOCOL.md
.IMPLEMENTAUDIT/runs/<task-slug>-<id>/context.md
.IMPLEMENTAUDIT/runs/<task-slug>-<id>/tools.md
.IMPLEMENTAUDIT/runs/<task-slug>-<id>/sidecars.md
.IMPLEMENTAUDIT/runs/<task-slug>-<id>/applied-context.md
.IMPLEMENTAUDIT/runs/<task-slug>-<id>/repo-map.md
.IMPLEMENTAUDIT/runs/<task-slug>-<id>/phases/phase-N.md
```

Flat `.IMPLEMENTAUDIT/*` files remain legacy resume/audit compatibility, not the preferred target for new run artifacts. Namespacing protects planning artifacts from clobbering; use separate git worktrees for true parallel source editing.

`THINKING.md` is reviewable planning evidence: objective, route, owner/source,
risks, dependencies, rollback, evidence strategy, generated-artifact plan, sidecar boundaries, and owner decisions. It is not private chain-of-thought. When terminology integration fires, `THINKING.md` must attach it to native parent, phase, route or lens, owner/source, inputs, outputs, evidence boundary, Andon trigger, and fixture/checker or justified non-mechanical boundary.
