# SPR native baseline investigation

Report state: FINAL

Agent: `/root/native_baseline`. Read-only architectural investigation and isolated baseline qualification; no implementation acceptance or external write authority.

Bound subject: main commit `c7fe463c940e97fe543b6f46850faf75ce7afb81`, tree `02462b2e247ccd3323c92d0244ef184c68098ad6`.

Owned resources: `/workspace/scratch/a0cb08a2044c/baseline` is an isolated local clone with copied Git objects, used only for baseline reads/tests/generated local outputs. Evidence lives in this directory. Root's product checkout is never mutated by this lane. Test-created isolated resources retain their native cleanup rules; no real-home installation, release or protected principal operation is commissioned.

Scope: five SPR work families; sole governor and four bounded children; planning, phase/evidence, audit, plan/requirement and state/evidence interfaces; relevant package/qualification routes. Findings are evidence inputs for root to confirm. Source inadequacy and actual instruction-following behavior are distinct.

## Observations

Baseline verified clean before creating the isolated clone. Native AGENTS and current workflows received. Full current package qualification is required for changed runtime/package source, but its result will retain the actual host and history prerequisites.

## Qualification

Sixteen selected existing focused commands terminated with exit 0. The unchanged canonical `bash scripts/verify-package.sh` terminated with exit 1 at `continuity-contract.test: initial controller claim failed`. Earlier canonical source gates passed; later test wrappers were not reached. Exact commands, UTC start/end, elapsed durations, log sizes and SHA-256 identities are in `commands.json`; all 17 raw logs are retained. The isolated checkout is still clean at the bound main commit/tree.

This is **PREFLIGHT_RED at the canonical gate**, with focused native evidence preserved. No aggregate package PASS is claimed.

## Andon log

| Occurrence | Class | Blocker / failing check | Owner/source | Containment / next action | Outcome |
| --- | --- | --- | --- | --- | --- |
| NB-A01 | failed-criterion | Unchanged canonical verifier exits 1: continuity contract initial controller claim | `tests/continuity-contract.test.sh`; shipped `claim-run.sh` and selected host interpreter/native initialisation contract | Preserve log and complete focused results. Inspect interpreter identity, not a substitute harness. Continue independent SPR source/behavior work. | Canonical remains failed/incomplete. The selected host interpreter does not satisfy the unchanged helper's physical system-interpreter admission; no native prerequisites were provisioned or bypassed. |

### Exact canonical failure attribution

The failing test creates an ordinary disposable Git repository, then invokes the exact shipped helper with `--controller release-v0333`. `tests/continuity-contract.test.sh:298–300` suppresses the helper's stderr and emits the observed `initial controller claim failed`. This lane does not claim that the suppressed raw helper stderr was retained.

Direct host observations in `host-interpreter-observation.json` show that both default `python` and `python3` resolve to `/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12`, owned by UID 65534. `claim-run.sh`'s exact `select_claim_python()` only admits default candidates matching an existing installed physical reference under `/usr/bin`, `/usr/local/bin` or `/bin`, followed by root-owned/non-writable ancestor checks. The selected `/opt/...` interpreter is not one of those reference identities. The observed system reference `/usr/bin/python3.13` is also UID 65534, so merely selecting it explicitly would not satisfy the root-ownership check. These unchanged preconditions independently explain a refusal before controller initialization. This is source-plus-host attribution, not a rerun showing a fabricated exact stderr.

No system permission change, renamed interpreter, launcher substitution, native transport provisioning, rerun or harness weakening was attempted. The proper next gate is the authorized current canonical workflow on its supported hosted environment, retaining this local baseline occurrence. Later canonical wrappers remain unreached and unqualified by this run; successful source gates do not substitute for them.

### Focused gate roles and observed results

| Existing gate group | Observed result | Actual scope |
| --- | --- | --- |
| Action-selection checker/test | Exit 0; engineering-value 150/150, verifier-plan 15/15, security-profile 9/9, test mutation controls passed | Source clauses and typed stipulated classifiers; no LLM response or installed host |
| Acceptance-instrument checker/test | Both exit 0 | Existing Boolean state-synthesis and evaluator-policy fixtures plus mutation sensitivity; no external domain correspondence |
| Lean checker/test and semantic-preservation fixtures | All exit 0 | Owner/source presence, declared predicate/member/route fixtures and their negatives; `held_out` remains an anchor-level fixture claim |
| Package contract | Exit 0 | Current source topology/contract; no new artifact build, installed discovery or release |
| AGENTS and skill bootstrap check/tests | All exit 0; governor 21,248 bytes, reserve 752 ≥ 741 bytes | Exact source size and progressive-owner reserve; only 11 bytes of reserve margin remain |
| Dogfood contract check/test | Both exit 0 | Synthetic typed-event, contract and ordinary-control tests; no native model dogfood claim |
| Validation registry | Exit 0 | Canonical registry parity, not successful execution of every registered wrapper |
| Canonical verify-package | Exit 1 at continuity-controller initialization | Failed local complete campaign; do not relabel as package PASS |

## Disclosure carrier scope

Six present-entry carriers need coherent receiving of the current availability correction if root admits it. A dated note can supersede the older observation without rewriting historical source reports:

1. `docs/research/genealogy/current-programme/v1/families/spr/current/README.md` — current family entry, line 22.
2. `docs/research/genealogy/current-programme/v1/families/spr/current/SOURCES.md` — L1 object paragraph, retained conditions and family-wide limit (lines 13, 29, 134).
3. `docs/research/genealogy/current-programme/v1/families/spr/current/SPR-L1.md` — current account opening and earlier-review-history framing (lines 5, 9).
4. `docs/research/genealogy/current-programme/v1/families/spr/README.md` — prominent source-exception note (line 5), which links to current source owner.
5. `docs/research/genealogy/current-programme/v1/families/spr/SPR-L1.md` — prominent source-exception note (line 5); original recovery statement line 15 is historical and should remain.
6. `docs/portal/pages/research-lineage-system-identification.html` — current public source page, lines 26/41, above a historical recovery paragraph at line 47. AGENTS identifies `docs/portal/pages/**` as portal source and `dist/docs-portal/` as generated output; update source then build/verify its projection.

The exact historical qualification/subject metadata, frozen property JSON, source bodies and historical review assertions need no rewrite. No generator of those six original source prose carriers was found in the inspected native genealogy/portal builders; the portal build consumes the HTML source. Root should independently inspect changed generated consumers before delivery. A new note must preserve that recovered author bytes are not recovered final qualification, and all 19 stronger hypotheses remain unresolved.

## Review exposure and terminal scope

This analyst inherited the parent commissioning/research formulation context and did not act as a blind subject or independent final acceptor. It inspected the exact native baseline and executed the named unchanged commands. It made no product source edits, commits, pushes, issue/PR writes or principal operations. The isolated baseline clone, raw outputs, source identity manifest and host observations remain available. Product checkout was not used for verification after cloning.

Disposition: bounded native investigation and Smoke A complete; exact canonical gate remains failed at this local host occurrence. NB-01 is a source-currentness correction with intake-dependent recovery proof. NB-02/NB-03 are explicit source-contract candidates for root's substantive design and actual behavioral qualification, not invented runtime red observations. Final SPR acceptance remains with the actual entitled actor.

## Findings

### NB-01 — Current public L1 availability statements are stale

- Finding title: Current public source route contradicts the received v5 recovery fact.
- Category: Docs / handoff, currentness.
- Evidence: `current/README.md:22` and `current/SOURCES.md` under `docs/research/genealogy/current-programme/v1/families/spr/` say the complete r4 candidate is unavailable; the latter repeats it in SPR-L1 and family-wide limits. The non-current family `README.md:5`, `SPR-L1.md:5`, and portal source `docs/portal/pages/research-lineage-system-identification.html:26,41` carry the same current qualification. The historical account itself at `SPR-L1.md:15` and portal line 47 already describes recovery. Filed SPR v5 §5.3 is the later entitled correction: complete author candidate plus 6,265 payloads recovered; original final certificate, final-subject/review join and two final reviews still unavailable. This lane did not independently recover the archive; the source-intake lane must establish the exact recovery receipt before publication.
- Impact: A successor following public source routes can wrongly treat an available author source as missing, or treat contradictory observations as interchangeable. It can also accidentally overcorrect missing final proof into recovered qualification.
- Effort: Small, bounded coordinated disclosure update.
- Risk: Low for prose changes; preserve historical metadata and proof limitations, and inspect generated portal ownership.
- Confidence: High for current textual contradiction; source-intake verification is the explicit dependent premise.
- Fix sketch / implementation route: Add the dated received correction at the current source owner; update affected present-tense entry disclosures and portal source through its native generator where applicable. Keep exact earlier source/subject hashes as historical; do not edit research records to fabricate final proof.
- Repair class: product-or-skill defect.
- Owner/source: Current scientific source guide and native docs portal sources, not the frozen scientific property population.
- Acceptance criteria: Every entry claiming current availability distinguishes recovered author bytes from still-unavailable final proof; historical observations remain legible at their occurrence.
- Verification: Exact recovery digest receipt; semantic read of affected entry routes; affected documentary/portal checks and generated readback if projection changes.
- Rollback / Plan Closure: Restore the complete entry/projection set and explain the restored stale disclosure; a partial single-file revert must not leave contradictory current guidance.
- Rejected/deferred rationale when applicable: No scientific rerun or requalification follows from availability correction.
- Remaining risk: Exact archive recovery belongs to the intake lane. Missing original final proof remains missing.
- Route: DMAIC.

### NB-02 — Conditional evidence route is under-specified for packet review

- Finding title: Direct audit/packet review has no general conditional reference to the shared evidence distinctions.
- Category: Architecture / evidence routing.
- Evidence: `audit-assess/SKILL.md` sends packet assessment to `plan-lifecycle.md` and `audit-playbook.md`. The latter's Tests / Validation section demands tests and warns against fixture-only claims, but it has no material model/query/semantic-transfer/requirement/joint-evidence route to `phase-design.md`; its only phase-design reference is instrument-liveness P4-15 in Hygiene instruments. The established G→P→F path is explicit for material choices: `planning-depth.md:182–186` routes decision-governing models/joint claims to F. `audit-implement` uses `transcript-contract.md` for claim-level support, which also lacks an F route. No source claim says every reviewer must load all references.
- Impact: Review outside planning can omit the shared distinctions even though they exist in a different native route. This is a reachable source-contract omission, not an observed model failure.
- Effort: Small conditional routing clause at the actual shared review owner if root's bounded behavioral observation confirms the affected route.
- Risk: Overbroad loading would add burden to ordinary exact local checks; avoid unconditional child or F loading.
- Confidence: High for absent route; behavioral consequence remains unobserved in this lane.
- Fix sketch / implementation route: A conditional A→F/P route for consequential evidence/semantic/requirement/composition judgments, preserving packet boundary and cheap deterministic work. If a frozen packet excludes the required governing source, return a precise packet gap instead of silently expanding scope. For evidential-support returns, consider a link at T's shared semantic interpretation owner rather than copying policy into each child or changing JSON schema.
- Repair class: product-or-skill defect (source-contract candidate; no behavioral verdict yet).
- Owner/source: `audit-playbook.md` Tests / Validation; `transcript-contract.md` evidential-support semantics only if root establishes an affected consumer.
- Acceptance criteria: Supplied packet reviewer can reach applicable distinctions within its admitted read boundary; a missing boundary produces a precise gap; ordinary deterministic review does not require the reference or extra child.
- Verification: Positive/contrary/ordinary supplied-candidate observations with fixed expectations; exact route/source/package checks support only their own layer.
- Rollback / Plan Closure: Revert bounded routing clause and affected projections; retain original observation and restore disclosed route limitation.
- Rejected/deferred rationale when applicable: Do not infer a new public child, new governor, or structural schema requirement. A supplied candidate can pass even before repair through general reasoning; no red trial is invented.
- Remaining risk: Root must qualify actual interpretation/route and decide whether no-change is sufficient.
- Route: investigate / default runtime pressure.

### NB-03 — Semantic residuals belong in existing evidence reasoning, not a new validator

- Finding title: Current generic safeguards do not spell out several SPR decision-distinguishing semantics.
- Category: Architecture / evidence / requirement semantics.
- Evidence: P's decision-family rule preserves lawful alternatives and permits positive admission only if every remaining possibility allows it. F/P4-17 separates conformance, translation, correspondence/environment, result class and replay/currentness. F has CSS uncertainty, observed-versus-latent and causal-boundary rules. These are substantial protections. They do not explicitly decide: an identified query with unidentifiable nuisance coordinates; the same action across a nonempty family rather than an action per member; an empty family as inconsistency; query-preserving many-to-one transfer; suite completeness in the actual abstraction/fault domain; an adequate implicit relation without a selected branch; compatible K/S/R premises and information-order strategy; common-witness versus pairwise compatibility; useful source fields with a stronger unknown; and actual aggregate error versus a loose bound. Those distinctions are explicit in the filed SPR controls and must be evaluated at actual consumers. Their absence as literal terms alone is not a runtime defect.
- Impact: Several plausible false inferences can satisfy generic-looking evidence descriptions. Conversely blanket demands for injectivity, full identification, formal proof or all-known fields would reject permitted cheap routes.
- Effort: Bounded conditional reasoning contract at F, with P retained as the choice/policy owner, if admitted after substantive investigation and independent cases.
- Risk: Over-fitting to toy numbers, duplicating accepted SSD/CSS safeguards, or presenting tests as a general mathematical oracle.
- Confidence: High for the distinctions and source reach; runtime insufficiency remains subject to root's actual observations.
- Fix sketch / implementation route: Use one native conditional evidence section with explicit consumer query/domain, source-preserving transfer and compatible whole witness. Keep provenance/currentness/authority owner boundaries and partial claim fields. Do not introduce a research-language engine, global schema, compulsory model, JOIN system or all-property test quota.
- Repair class: product-or-skill defect (candidate semantic clarification; root decides warranted admission).
- Owner/source: `phase-design.md` Conditional evidence distinctions, reached through existing G/P and any warranted A/T conditional route. Actual policy ranking remains P.
- Acceptance criteria: A1–A5 finite positive/contrary/ordinary cases and A6-H integrated actual responses preserve narrower useful conclusions while withholding only unsupported stronger ones; adequate parent responses remain valid preservation evidence.
- Verification: Independent fixed semantic expectations and actual supplied-candidate responses. Native fixtures prove only their explicitly coded classifiers/anchors.
- Rollback / Plan Closure: Restore owner/preimages and affected shipped projections; recheck ordinary and affected cases at restored semantics and preserve failed candidate history.
- Rejected/deferred rationale when applicable: Existing SSD SYS-NC already refuses pairwise capacity adequacy as whole sufficiency; do not reopen or relabel that accepted result. A distinct same-domain/same-witness SPR refinement is narrower. Existing return schema already preserves each claim's state/limits/gaps/conditions and does not need expansion merely to hold partial inputs.
- Remaining risk: This lane supplies source analysis, not proof of behavior or independent implementation acceptance.
- Route: investigate / default runtime pressure.

## Five-family native incorporation analysis

| Family | Established native machinery | Consequential residual to qualify | Cheaper adequate alternative / protected boundary |
| --- | --- | --- | --- |
| Identification and observation | P decision family/admission; F empirical unit, uncertainty, observed-stream/latent-cause distinction; `audit-andon` proportional causal diagnosis; state child retains unresolved facts. | Target-relative identifiability, one common action, nonempty family and real inclusion premise in A1/integrated task. | A settled aggregate/action remains usable; direct authoritative file fact needs no identification programme. |
| Programming semantics and transformations | F separate conformance/translation/correspondence/tool-result/currentness; Lean source/consumer reachability; package exact-member/inventory checks; strict bounded-child JSON and typed failures. | Actual query and representation, implicit relation, same-domain fault/suite completeness; safety/progress/effect-event distinction. | Archive equality settles byte promise; no universal injectivity, theorem, parser engine or regenerated checker is required. |
| Requirement/domain/allocation | P need/outcome/acceptance separation, timing/access/response rights; L self-contained executable plans; W exact authority and outcome; children have no effects/acceptance. | Actual K/S/R consistency and causal information order, including legitimate committed requirements and unknown calibration. | Intrinsic finite query can pass without external physical evidence; existing explicit grants remain usable. |
| Partial information and composition | T claim-level support/limits/gaps, conservative summary explicitly non-semantic; P retained possibilities and useful dependent evidence; C complete context/rights; work-graph bounded JOIN plus TC07 whole-configuration limit. | Useful partial source fields alongside stronger unknown, same-domain common witness, actual total vs loose bound. | Preserve schema and owner; do not convert research directions into work graph or duplicate DG18 native JOIN. |
| Evidence/currentness/value | P/CSS empirical/design scope, P/SSD feasible alternatives and complementary bundles, LAW evaluator mutation and policy independence; exact package builders and independent receiving duties. | Policy chosen before ranking; applicability/polarity; faithful refutation vs proposition truth; L1 availability correction. | Preserve controls and negative/null findings; no empirical benefit, installed-discovery, native-host or study-count promotion. |

## No-change dispositions supported at source/mechanism scope

1. Keep governor and four child population. The complete package resolver, route/currentness/maintainer/packet gates, child return-to-governor rule and no-authority/no-closure ceilings remain explicit. SPR supplies no fifth child or blanket invocation trigger.
2. Keep `implementaudit.evidential-support.v2`. Claim-level fields already carry conditions, limits, unknowns and exact evidence references; aggregate support is explicitly a consistency rule and no semantic proof. A false joint claim must be fixed at claim interpretation/consumer, not by weakening or broadening the schema.
3. Keep native exact-byte package/inventory checks. They establish identity, bounded member/route/metadata parity and forged-source rejection. They do not claim physical correspondence or installed inference, so SPR does not require turning them into a semantic theorem prover.
4. Keep LAW/CSS/SSD and DG18 boundaries at their actual subjects. Generic whole-path capacity and resource adequacy have existing source/control evidence; the SPR remaining question concerns the claim's same actual witness/domain, not reacceptance of those undertakings.
5. Keep ordinary inspect→act→verify→done. Every investigated owner already protects a direct authoritative deterministic route; an explicit SPR refinement should reuse that escape and demonstrate it with actual ordinary controls.

These are native source/mechanism assessments, not final operative incorporation verdicts. Root must join them with substantive research receiving and required behavioral evidence.
