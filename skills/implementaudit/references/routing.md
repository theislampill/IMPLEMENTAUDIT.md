# Greenfield / Brownfield Routing

Use this reference when an ImplementAudit run needs to decide whether work is
new governed surface, existing repo repair, or both.

Routing is part of audit governance. It does not authorize mutation, commit,
push, release, publication, provenance, Graphify indexing, or ActiveGraph
export.

## Executing package selection and physical host aliases

Bind the executing package separately from the repository under audit. Use the
host-supplied selected governor, its complete package, and the applicable source
and caller record. A displayed runtime version, current directory or matching
child name cannot select a different package. Preserve the canonical
source/plugin route and its existing upstream identity/currentness gates.

For an admitted canonical source/plugin or canonical-named standalone, use its
existing package-local invocation from the selected governor directory:

```bash
python -I -B scripts/resolve-internal-skill.py --governor SKILL.md --child <child>
```

For a host-assigned standalone directory, receive the independent selection
below before the first resolver call. The canonical command does not select an
alias or silently invent its pin.

A host-assigned outer directory name can represent the **existing complete
standalone compatibility projection**. It is not a sixth skill identity or a
map to independently installed sibling children. The selected directory must
contain `SKILL.md`, its shared resources, all four `internal-procedures/*.md`
children, `IMPLEMENTAUDIT_PACKAGE.json` and `IMPLEMENTAUDIT_INVENTORY.json`.
The standalone generator owns child-reference rewriting; do not transplant an
old helper, manually rewrite a child, or assemble versions from separate roots.

Receive the expected inventory SHA-256 from the independently verified selected
build/archive and retain its source commit/tree/worktree-state and artifact
identity. This receiving happens before inspecting the candidate as an expected
answer. **Do not calculate the expected pin from the installed inventory being
checked.** Repinning payload and expectation together selects a different
subject requiring fresh receiving; self-consistency proves no provenance.

For an admitted standalone selection, invoke its own resolver:

```bash
python -I -B <skill-dir>/scripts/resolve-internal-skill.py --governor <skill-dir>/SKILL.md --child <child> --expected-inventory-sha256 <independently-received-inventory-sha256>
```

Use Python's isolated mode (`-I`) so a package-local module or `PYTHONPATH`
cannot execute before inventory inspection; `-B` avoids adding bytecode files.
The selected resolver itself must already be source-verified through upstream
package receiving. A running verifier cannot authenticate its own prior code.

The pin is required for a noncanonical outer name and can also verify a
canonical-named standalone. It is never silently ignored on another layout.
The resolver compares the exact inventory before parsing, verifies its complete
package-local content and five-skill semantics, and rejects missing, extra,
mixed, aliased, changed or ambiguous members. It requires the executing resolver
in that same package; a checkout resolver cannot certify a different installed
target. Reserved canonical sibling/plugin populations cannot silently lose
precedence. Unrelated sibling skills are not searched or loaded.

This content check does not require archived executable mode bits: the explicit
Python/Bash callers retain their own executable/runtime requirements. It does
require exact file membership. Host-added adapter/icon files, removed metadata,
or other ingestion transformations need their own source-bound projection and
actual receiving; they are not silently ignored or whitelisted. A successful
local extraction is not an observed supported host installation. Preserve
same-version/different-source installer refusal and use only an authorized
coherent update or fresh selection, never an in-place historical/current mix.

Successful resolution returns a path after a bounded read/population check. It
does not hold a lease over later reads, authenticate a host, load a child, prove
a live return, establish currentness or grant authority. The admitted carrier
must still receive the exact full child/packet bytes, correlate the live return,
recheck applicable currentness and supply a fresh governor decision. An
unselected repository-only route engine or another host's adapter is not that
carrier. Failure holds the dependent route; do not try checkout or sibling
fallback. Cheap ordinary work with no due child retains its governor-only path.

### Initialization, boundary and recovery use

For a new task that actually needs a controller, use the selected package's
existing `claim-run.sh --controller <id> <task>` and the prepare, author,
validate, inspect and activate procedure in `continuity.md`. Check eligibility
through that real route before depending on sustained continuation. There is no
independent capability-success inference from `--current-controller` or a fake
controller identifier. An absolute `IMPLEMENTAUDIT_PYTHON` selects an interpreter;
it does not relax eligibility or paired-source verification. Preparation and
activation are distinct from a fresh continuity receipt.

New controller allocation first applies the existing physical-interpreter
selector before creating coordination or run custody. Its explicit
pre-allocation refusal leaves no new claim. This early check does not lease an
interpreter or replace the later paired-source check; a later refusal or
interrupted response can still leave durable pending effects.

If initialization refuses or its response is interrupted, inspect actual
claims, refs and files before considering a retry. A retained partial
`.claimed`/`.controller` root with no published controller is not proof of no
attempt and cannot be treated as cheap ordinary absence. Preserve the attempt
and its uncertainty; do not edit markers, invent custody, or select an older
helper to suppress a current duty. A genuinely never-activated nontrigger task
still uses the ordinary no-controller path without a universal preflight.

At a real context boundary follow `continuity.md`: discover exact custody,
invalidate the actual boundary, complete STATE and ROADMAP reads in separate
host actions, reconcile repository/external effects and remaining authority,
then resume, verify and require currentness. A schema pass or old receipt cannot
replace reconciliation. Withhold completed, spent, revoked or uncertain effects
until the actual effect boundary permits the next action. Retained exact
custody and explicitly new initialization after loss are different subjects;
neither can certify an unavailable historical event. Required completed-boundary
cognition retains its exact nonauthorizing exception and occurrence duties.

After any package change or rollback, receive the complete compatible package,
applicable instructions, current route availability and evidence statement
together. Mark old receipts historical at their original subjects; disclose any
restored known defect. If normal selection, initialization, currentness or
actual delivery is unavailable, retain that incomplete claim and its responsible
receiver. A separately granted repair-session exception may support only its
enumerated work; it is not a product fallback or evidence that this route passed.

## Definitions

**Greenfield audit-governed work** introduces a new governed artifact, fixture
family, checker, reference doc, sidecar contract, workflow, runtime capability,
or validation surface where no established repo owner/source/contract exists
yet.

**Brownfield audit-governed work** mutates, repairs, verifies, or closes findings
against existing repo artifacts, owners, tests, generated outputs, sidecars,
fixtures, contracts, or documented invariants.

**Mixed-mode work** occurs when a new artifact is introduced inside an
established repo. The outer shell is brownfield: inspect existing owners,
contracts, tests, generated artifacts, sidecars, and regression surface first.
The new artifact then receives greenfield intake before creation.

**Governed casual-build intake** occurs when the user supplies natural-language
repo-build intent (e.g., "add a login page", "wire up CI", "ship the CLI tool")
without an audit object, checklist, or plan. The skill synthesizes a
`tdqyq-audit-object` from the intent at Stage 1 before routing to greenfield,
brownfield, or mixed work. Empty, unsafe, non-repo, and impossible inputs still
fail the input gate. Natural-language entry does not bypass Smoke A/B, final
audit, or authorization gates.

**Process-history (transcript-corpus) audit-governed work** occurs when the
audited surface is a corpus of session stores, transcripts, rollout files,
thread exports, or repo history inspected as process evidence rather than a
repo tree inspected as code. The `tdqyq-audit-object` is the corpus and its
declared window. The deliverable is a set of cited findings and, when
authorized, amendments to the governing contracts. Route as brownfield (DMAIC)
because the corpus is existing evidence with existing owners. Load
`audit-playbook.md` section Transcript-Corpus And Process-History Audits before
the surface census. Mutating the audited corpus is out of scope by construction.
A run that also repairs a repo is mixed-mode.

Default to brownfield when an existing repo is present. Do not use "new file" as
an excuse to skip existing repo contracts.

LANE-ENTRY TRIGGER: audit, plan, review, or direction requests with no explicit
implementation authorization route to the read-only `plans/` output lane.
Implementation, repair, migration, package, or release-adjacent requests route
to the governed `.IMPLEMENTAUDIT/runs/` lane. A read-only run still binds a
`tdqyq-audit-object`; it simply never performs a mutating
`ydqyq-audit-action`.

## Greenfield Intake

Before creating a new governed artifact, define:

- owner/source of truth
- scope and non-scope
- constraints and invariants
- acceptance criteria
- rollback or removal path
- evidence plan
- generated artifact plan: source-owned vs derived
- Graphify / ActiveGraph sidecar status: applicable, optional, not applicable,
  or forbidden
- canonical-vs-sidecar statement: live repo files, docs, checkers, fixtures,
  smoke output, and audit ledgers remain correctness proof; a repo may require
  sidecar status or custody for maintenance, but sidecars never replace live
  evidence

Greenfield question batches may contain at most four material questions at a
time. Continue only until these categories are answered, assumed with evidence,
or terminally classified:

- target platform / runtime surface
- stack / framework / language preference
- design direction / UX / public-facing shape
- integrations and external dependencies
- scope and non-scope cut-line
- audience / user role / primary use case
- performance / scale / reliability constraints
- data model / persistence / schema anchors
- deployment / hosting / environment assumptions
- security / privacy / compliance constraints when material
- accessibility / i18n / content constraints when material
- acceptance criteria and proof shape

If any field is unknown, resolve it from repo files or mark the item
`blocked`, `deferred`, or `unverified`. Do not silently implement.

When owner/user need, measurable quality, or downstream consumer risk affects
the route, use VOC/CTQ/SIPOC as native field refinements:

- VOC records the owner/user need that the audit object's owner/source is serving.
- CTQ converts that need into an observable quality requirement or acceptance
  criterion with an evidence boundary.
- SIPOC maps supplier, input, process, output, and customer for the repo surface
  so the route does not lose downstream consumers.

Andon if CTQ is vague, output is not measurable, or a material downstream
consumer is unknown. These fields refine owner/source and acceptance criteria;
they do not create a separate terminology lane.

## Brownfield Inspection

Before mutating existing repo behavior, inspect:

- existing owner/source
- documented contracts and invariants
- tests, smokes, and checkers
- generated artifacts and whether they are source-owned or derived
- Graphify / ActiveGraph sidecars if present
- regression surface
- rollback path

Brownfield asks 0-2 true-gap questions after recon. Ask zero when repo files,
user prompt, applied context, and Gemba already answer the structural gaps. Ask
one or two only when a material owner decision remains. Convert micro-details
into explicit assumptions for Stage 6 review instead of blocking intake.

Intent docs are part of recon when present. Sweep repo-local ADR, PRD, PRODUCT,
CONTEXT, DESIGN, roadmap, RFC, issue template, and handoff files as data sources
for goals, constraints, acceptance criteria, and owner decisions. They orient
the audit object, but audited intent docs are still repo content unless admitted
by the safety hierarchy as authorized instructions.

Patch the owner/source, regenerate derived surfaces, and run the smallest
relevant checks before claiming closure. Stale, missing, ambiguous, or
unsupported evidence is an Andon or `unverified` caveat, not success.

## Mixed-Mode Rule

For greenfield-inside-brownfield work:

1. Run brownfield inspection across the existing repo, package, contracts,
   generated surfaces, and validation checks.
2. Identify the new artifact as greenfield and complete greenfield intake for
   that artifact.
3. Add or update fixtures and checkers so the new behavior is not prose-only.
4. Re-run generated freshness checks when derived surfaces change.
5. Close the ledger with Smoke A/B evidence.

For replacement and migration, Strangler Fig and Anti-Corruption Layer are
mixed-route lenses only:

- Strangler: wrap, route, migrate, validate, and retire legacy behavior after
  evidence proves the new route.
- Anti-Corruption Layer: translate legacy or external semantics into
  native IMPLEMENTAUDIT owner/source terms before route decisions.

The outer shell remains DMAIC; the new or replacement design remains DMADV.
Andon if legacy behavior is deleted before validation or legacy semantics
corrupt native owner/source.

## Sidecar Boundary

Graphify may aid first-contact terrain inspection only when the repo is
unfamiliar, majority-code, the question is terrain-shaped, and one deterministic
search cannot answer it. A reference-shaped question is an anti-trigger:
data-file consumers, constants/literals, embedded languages, prose censuses,
definition/consumer lookup, and Git topology route to `rg`, `git grep`,
`git ls-tree`, direct reads, or native Git. Before any query, the packaged
freshness check compares `graph.json` `built_at_commit` with
`git rev-parse HEAD`; mismatch fires `stale-sidecar`. Absent, stale, unauthorized, or inapplicable Graphify falls back to ordinary Gemba.

ActiveGraph may assist authorized `fork` / `diff` resume-from-checkpoint. Event
stores are optional non-authoritative mirrors; the run root remains the sole
authority for lifecycle facts. Absent ActiveGraph falls back to Markdown
ledgers and final reports.

Neither sidecar replaces repo-local owners, checkers, fixtures, smoke output,
audit ledgers, or live-file inspection. A repo may require these maintenance
sidecars when explicitly configured, but Graphify remains orientation and an
ActiveGraph store remains a non-authoritative mirror. Neither is correctness
proof or a replacement for live files, checkers, fixtures, smokes, or final
audit.

This narrowing is dogfood-only and qualified as tested on two repos, one
Windows host, pinned 2026-08-05 versions. Broadening requires the recorded
read-only trial on an unfamiliar third-party repo; it is not a shipping gate for
the narrowed contract.

Ownership split: this routing reference owns intake/status and the
canonical-vs-sidecar boundary. `lean-operating-discipline.md` owns
Graphify/ActiveGraph behavior and custody-sidecar discipline. README and
AGENTS summarize those owners; they do not redefine them.

## DMAIC — Brownfield improvement routing

Use DMAIC when work is an existing repo defect, regression, release repair,
package-bloat issue, stale docs, or broken checker.

- **Define**: state the defect/gap, owner/source, scope, user/consumer impact,
  and acceptance target.
- **Measure**: capture baseline evidence (Smoke A), current behavior, failure
  rate or count when available, and complete working-tree state.
- **Analyze**: identify root cause, dependency surface, generated-artifact owner,
  Muda/Mura/Muri class, and regression risk.
- **Improve**: patch owner/source, regenerate derived artifacts, run checks,
  and record countermeasure.
- **Control**: add or verify sustain mechanism — Poka-yoke, Standard Work,
  Control Plan, tests, templates, AGENTS.md rules, CI gate, or package gate —
  so the defect cannot regress silently.

Evidence boundary: DMAIC is a routing and evidence-shaping pattern for
audit-governed repo work. Do not claim sigma level, DPMO, statistical process
control, or Six Sigma certification unless those values are actually measured
and verified in the run.

## DMADV — Greenfield / replacement routing

Use DMADV when work introduces a new governed artifact, new workflow, new
runtime capability, new package surface, or is a replacement design.

Inputs such as "what next?", "features", "roadmap", "where should this go?",
or product/direction requests route through DMADV direction/design when they
ask for future capability rather than defect closure. They must be grounded in
repo evidence, separated from defects, and closed as spike / phase / defer / reject
or owner decision. They are not generic roadmap prose.

- **Define**: define the new capability or artifact, users, constraints,
  non-scope, owner/source of truth, and success boundary.
- **Measure**: define Critical-to-Quality-style acceptance measures, evidence
  types, baseline absence or starting state, and risk measures.
- **Analyze**: compare design alternatives, dependencies, package/runtime
  boundaries, rollback/removal path, and sidecar status.
- **Design**: create the bounded implementation plan, phase specs, templates,
  fixtures, and validation path.
- **Verify**: run Smoke B, final audit, deliverable checks, package/sidecar
  boundary checks, and obtain owner acceptance where needed.

Evidence boundary: same as DMAIC — routing pattern only, no statistical claim.

## Terminology Integration Guardrail

Use `terminology-integration.md` only when an external term strengthens native
routing, risk analysis, security pressure, architecture/design review, migration
control, final audit, or Plan Closure. A term must name its native parent,
runtime phase, route or lens, inputs, outputs, evidence boundary, Andon
condition, and fixture/checker or non-mechanical boundary.

- FMEA-lite may strengthen Analyze, but it does not replace Hansei, 5 Whys, or
  Andon and must not invent numeric RPN scores.
- Bounded Context and Ubiquitous Language may protect repo-native terms, but
  they must not create a terminology subsystem.
- STRIDE/trust-boundary/repo-content-as-data may strengthen mandatory security
  pressure, but they do not create a security mode.
- SOLID/GRASP are not routing hooks in v0.3.0.0; source repo fixtures/checkers
  reject generic design-principle advice rather than creating a design lane.

## Governed Casual-Build Intake

When natural-language repo-build intent is the input:

1. Confirm the input names a recognizable repo-build goal (not empty, unsafe, non-repo, or impossible).
2. Clarify scope, owner/source candidates, constraints, and acceptance criteria through up to four batched questions before mutation.
3. Synthesize a `tdqyq-audit-object` from the normalized intent.
4. Route to greenfield, brownfield, or mixed-mode work as appropriate.
5. Continue under the same audit gates (Smoke A/B, final audit, authorization boundaries) as direct or goal-synthesis governance.

Do not proceed with vague, unsafe, non-repo, or impossible intent. Do not skip
Smoke A/B, the final audit, or any authorization gate because the input was
casual.

## Mixed DMAIC/DMADV

Mixed work runs DMAIC for the brownfield outer shell and DMADV for any new
governed artifact introduced inside it. Run brownfield inspection first, then
greenfield intake for the new artifact.

## DMAIC/DMADV routing decision

| Trigger | Route |
|---|---|
| Existing defect, regression, release repair, broken checker, stale doc | DMAIC |
| New governed artifact, new runtime capability, new workflow, replacement design | DMADV |
| Both (brownfield + new artifact) | Mixed |
| None of the above / simple single-owner fix | PDCA |

## Positive Identity

IMPLEMENTAUDIT is an audit-governed implementation skill. It routes work through
repo-local owner/source discovery, acceptance criteria, rollback/evidence
planning, fixtures and checkers, and smoke-before-claim closure. It can help
implement changes, but only through the audit contract; it is not a generic
autonomous build runner.

IMPLEMENTAUDIT also accepts natural-language repo-build intent through governed
casual-build intake, which synthesizes a `tdqyq-audit-object` before routing to
the appropriate work mode. Casual-build intake does not bypass owner/source
discovery, evidence planning, Smoke A/B, or the final audit.

## Ordinary R0033 decision and transaction carrier

The selected normal package's `scripts/route-ordinary.py` is the readable
ordinary projection of the existing R0033 owner. It uses the selected resolver,
continuity and H0 owners; it introduces no alternate authority or continuation
store. Its complete instruction binding is this reference, `SKILL.md`,
`continuity.md`, `transcript-contract.md` and `host-session-binding.md` under
their actual filenames. Source changes expire bound routes. The full
repository composition retains its own `route-transaction.py` and reference;
do not load that unselected composition as an installed-package fallback.

Run the selected helper from the actual repository through an already eligible
interpreter, using isolated Python (`-I -B`). Independently authorize and capture
the selected physical source first. Transfer its complete bytes through stdin;
do not put the source in an argument. The fixed caller sets the physical
`__file__`, real command `sys.argv`, and `_R0033_RECEIVED_SOURCE_V1` to the immutable
`(path, raw_bytes, (dev, ino, mode, nlink, size, mtime_ns, ctime_ns))` capture, then
compiles and executes those exact bytes. Retain that original capture through
closing verification. This tuple proves transport consistency, never source
authority; a fresh disk read cannot replace the independently received source.
Bare file loading alone cannot prove prelaunch comment-byte identity. Read the
selected `--help` and command help for literal argument syntax.

The Pro private-view adapter is present in standalone and the source/Git
population; the canonical plugin retains default eligible host selection and
refuses any selected optional profile, including an empty one. The Pro profile
requires a separate exact source/constructor/operation grant; a profile flag or
inspection receipt supplies none. Both ordinary artifacts preserve currentness,
history and reconciliation while holding new native-input/C02 acquisition for
the separately admitted full repository owner. Retain the actual controller,
H0 store, host-supplied session and binding generation, never substitutes from
labels, remembered paths, the newest run or copied receipts. Initial standalone
selection also carries the independently received inventory pin described above.

Continuity alone does not discharge a due cognition obligation. The durable
decision is exactly `PENDING`, `NOT_REQUIRED` or `REQUIRED`. Missing, malformed,
stale, contradictory or incomplete evidence holds advancement. Model prose,
STATE, a mirror or child output cannot issue or satisfy a canonical decision.
Judgement always requires cognition. Only the owner's exact recognizer can
establish one of the five closed nontrigger classes:
`MECHANICAL_CURRENTNESS_ACTION`, `PURE_BOUNDED_READ_OR_VALIDATION`,
`EXACT_PACKAGE_OR_TOPOLOGY_VERIFICATION`, `SAFE_STATUS_OR_CONTAINMENT`, or
`EXACT_ALREADY_BOUND_DETERMINISTIC_ACTION`. Request class labels, guessed
currentness and lexical similarity are not evidence. Preserve the actual
executable, environment, complete input set, currentness and H0 predicates;
there is no universal ceremonial child on the mechanically admitted cheap path.

### Inputs and command discipline

The request schema is `implementaudit.route-decision-request.v1`, predicate
`R0033.route-predicate.v1`. Its exact members are `schema`, `predicate_version`,
`boundary` (`kind`, `event_id`, `digest`), `scope` (`identity`, `digest`), `action`
(`identity`, `digest`, `class`, `argv`) and nonempty `inputs`, uniquely sorted
by identity with exact `identity`, repository-relative `path` and `digest` rows.
The optional `presentation` has only `parent_holon` and `consuming_frontier`;
supply their actual names for the required normal no-child admission notice.
Use real observed identities and canonical `sha256:` digests. The readable
`route_request_policy.py` defines complete shape/bound checks; the route owner
independently obtains the evidence. A schema-valid proposal creates no currentness.

Binding arguments are `--controller`, `--store`, `--host-id`,
`--host-session-id` and `--binding-generation`. Request-bearing commands also
take `--request`; initial standalone receiving uses
`--expected-inventory-sha256`. The default requester is `governor`. Repeated
`--writer-key` and `--dependency-key` carry real typed admission requirements;
they do not replace resource, effect or host-capacity owners.

| Operation | Required operands beyond binding/request | Meaning |
| --- | --- | --- |
| `decide` | `--expected-record` | Controller-scoped decision; no action execution. |
| `check` | none | Revalidate the exact current controller decision; no execution permission. |
| `consume` | `--expected-record` | Consume one exact admitted nontrigger receipt and execute only its bound action. |
| `decide-transaction` | `--expected-record` | Create/receive the exact REQUIRED transaction and its obligation. |
| `open` | `--expected-record`, `--packet`, `--logical-task`; exact `--route-transaction-id` for transaction custody | Preserve full child/packet bytes and OPEN custody; no inferred model load. |
| `return` | `--expected-record`, `--return`; same transaction selector | Receive the unchanged correlated live child return as buffered evidence. |
| `complete` | `--expected-record`, `--packet`, `--return`, `--decision`; same transaction selector | Revalidate and bind one fresh governor decision to the actual return. |
| `replay` | `--expected-record`, `--event` | Apply the source-event replay law in `continuity.md`; no new issuance from copied text. |
| `observe-current`, `admit-current` | binding; optional exact `--route-transaction-id`; no request | Respectively observe, or apply the current controller/selected-transaction effect gate. |

Receive returned record OIDs, transaction and obligation identities at every
step. `none` means expected absence for a new decision; it is not a reset or
retry shortcut. Later writes use the exact observed predecessor OID. The owner
performs immutable-record validation and expected-old CAS under its shared
namespace lock. Never edit route refs, STATE or markers to advance. Preserve
the exact record and inspect current custody after a refused or interrupted
response; absence of a success line does not establish absence of effects.

Immediately recheck before cheap `consume`. Its first CAS makes the receipt
`PENDING/action-in-progress`; only then can the exact action execute. Normal
completion records `PENDING/action-completion` and returns `ACTION_COMPLETE`.
Loss after the first CAS means UNKNOWN completion: reconcile the retained ref
and actual effect before any further decision. No spent/uncertain action may be
automatically retried. Expiry includes next action, scope, read set, binding,
continuity, package/child source, owner, authority, dependencies and effects.

### Required cognition and subsequent admission

The reserved action `argv` has exactly `route-trigger` and one mapped reason:

| Reason | Sole child |
| --- | --- |
| `STALE_CONTEXT_RECONSTRUCTION` | `audit-state` |
| `IMMUTABLE_INDEPENDENT_REVIEW` | `audit-assess` |
| `MAINTAINER_QUALIFICATION` | `audit-implement` |
| `NONTRIVIAL_ANDON_DIAGNOSIS` | `audit-andon` |

Unknown reasons and surplus arguments refuse before issuance. The separate
three-element `route-trigger QUERY_HISTORY_THEN_RESUME iaevt-v1-<64 lowercase hex>`
form requests bounded R0038 history receiving; it remains REQUIRED and neither
executes nor satisfies the query. Routine hot-authority recovery does not
enumerate or hydrate history. A missing history receiver stays a capability gap.

For transaction custody receive `decide-transaction`, then OPEN the sole mapped
child with the exact packet and record. Deliver the complete actual child and
packet through the supported host tool, preserve the correlated live return,
receive currentness afresh and reason as governor before COMPLETE. Follow
`transcript-contract.md` for the exact evidence and decision joins. One child is
the limit per transaction, not permanently per controller; retain distinct
disjoint transactions and typed conflict/admission ownership. A failed or
uncertain attempt cannot release unrelated admission or satisfy another route.

`observe-current` is evidence only. Ordinary governed effects require the
applicable current effect gate. After transaction completion, use
`admit-current --route-transaction-id <exact completed transaction identity>`
with the current binding. That locator selects only existing child-bound REQUIRED
custody; the owner derives the request and repeats its complete currentness,
source, ordinary-schema and opening/closing ref checks. It cannot admit a native
recovery record, relocate a NOT_REQUIRED blob into a child transaction or mint
permission from the selector. Success requires that exact current SATISFIED
transaction. Default `admit-current` still selects the controller route and
admits only its current NOT_REQUIRED or REQUIRED/SATISFIED state. No operation
copies/promotes transaction refs or releases another transaction. Hold a stale,
unsatisfied, foreign or unavailable result. Invoke the selected route helper;
the normal claim helper has no repository-only `--require-current-route` wrapper.

The ordinary projection retains explicit unavailable boundaries for the
repository native recovery composition and C03 acquisition. These are capability
limits, not exemptions from due recovery, native occurrence, Andon, currentness
or JOIN obligations. Apply `continuity.md` and `host-session-binding.md` when
those duties arise. Source reads, protocol completion and local construction do
not establish installation, host activation, native lifecycle, READY/JOIN,
whole-run completion or acceptance. Preserve each historical result at its
original subject during package change or rollback.

### Captured ordinary procedures

For an ordinary-route command, run the source-authorized stdin bridge for
scripts/route-ordinary.py below. Its path, expected_bytes, expected_sha256,
original seven-field identity and command arguments are
fixed by independent receiving before launch; stdin supplies only source bytes.
Keep the original capture and current-source closing checks described above.
--help is a separate non-authorizing diagnostic, never proof of owned effects.

```python
import hashlib, sys, types
raw = sys.stdin.buffer.read(expected_bytes + 1)
if len(raw) != expected_bytes or hashlib.sha256(raw).hexdigest() != expected_sha256:
    raise SystemExit("selected route source differs")
module = types.ModuleType("__main__")
module.__file__ = path
module.__package__ = None
module.__spec__ = None
module._R0033_RECEIVED_SOURCE_V1 = (path, raw, identity)
sys.modules["__main__"] = module
sys.argv = [path, *arguments]
exec(compile(raw, path, "exec", dont_inherit=True, optimize=sys.flags.optimize), module.__dict__)
```

For a separately granted-pro-profile procedure, scripts/host-runtime-view.py
is a standalone-only R helper with an external governed API caller. Capture and
authorize that constructor as host_view; its selected source and actual
operation grant fix command, source_roots, data_roots and absolute repo string.
Use its context-managed API, join the child, then withhold output, error and
status until context exit and every original source capture closes unchanged:

```python
with host_view.prepare(command, readonly_roots=source_roots,
        writable_roots=data_roots, cwd=repo, profile="chatgpt-pro-private-root-v1") as view:
    process = view["spawn"]()
    output, error = process.communicate(input=received_stdin)
    status = process.returncode
```

This supplies no-runtime-grant. Missing or uncertain return holds effect
reconciliation; neither an automatic retry nor a fabricated completion is
permitted. The canonical role has no constructor. Reachability/census checks
parse these procedures; they never activate a profile or invoke this API.
