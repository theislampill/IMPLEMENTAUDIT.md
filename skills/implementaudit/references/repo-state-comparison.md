# Repository State Comparison

Use this reference when final audit, deliverable checks, release-readiness checks, or cleanliness scans need to answer: what changed since the run baseline?

## Rule

Compare the baseline commit to the complete working tree, not just to `HEAD`.

```text
tracked changes = git diff <baseline>
untracked files = git ls-files --others --exclude-standard
invalid baseline / no git = existence-only fallback
```

`git diff <baseline>` with one revision compares the baseline commit to the current working tree. That includes committed-after-baseline, staged, unstaged, and deleted tracked changes. A two-dot range such as `<baseline>..HEAD` compares only commits and misses uncommitted work.

Untracked files are diff-invisible, so they must be listed separately.

Ignored files are intentionally not treated as untracked deliverables by `--exclude-standard`. If ignored output matters for an audit, record an explicit cleanliness or deliverable override in the phase/audit spec and cite the owner/source.

## Helper

Smoke/final: use the read-only helper in the top folder of the repository:

```bash
bash "${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/repo-state.sh deliverable <baseline> <path>
bash "${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/repo-state.sh changed-files <baseline>
bash "${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/repo-state.sh added-lines <baseline>
```

The helper is read-only. It does not mutate files, repo config, or the git index. Paths with spaces must be quoted by the caller.

## Stacked integration merge safety

For each link in a cumulative or otherwise dependent PR stack, preserve one five-link receipt before advancing:

1. **Successor retarget.** After its predecessor lands, retarget the successor to the declared next base and read back the PR base.
2. **Unchanged head.** Read back the successor head SHA and require the exact pre-retarget head; a rewritten head invalidates earlier qualification.
3. **Main ancestry.** Require authoritative main to contain the predecessor's landed commit/tree before treating it as the successor base.
4. **Logical patch identity.** Compare the successor's issue-owned patch before and after retarget (stable patch ID or byte-identical logical diff) and stop on mismatch.
5. **Resulting-tree equality or exact-tree requalification.** Compare the synthetic/landed resulting tree with the qualified expected tree. If tree equality is unavailable, qualify that exact resulting tree before the next merge instead of carrying forward metadata-only checks.

A retarget command, merge command, or green check alone proves none of the other links. Record all five, or stop the stack at the first missing receipt.

## Audit use

- `deliverable`: proves whether a path is present, missing, untracked, changed, unchanged, or baseline-unavailable.
- `changed-files`: feeds final audit and release-readiness review.
- `added-lines`: feeds cleanliness and overclaim scans, including untracked text files.

If the baseline is invalid, mark the evidence as weaker. Existence-only fallback is useful for orientation, not full release proof.

## Retry safety

Judge retry safety against the required state and effects across admitted
interleavings, restarts and late arrivals, with current authority. Repeating one
operation in isolation can be idempotent while replaying it after other work is
unsafe: set A to 1, set A to 2, then retry the first write. Identify the intent,
parameters, effect boundary and retention needed for admissible late work. An
atomic intent/result record can suppress completed-work duplicates only for
effects enclosed by its actual contract; an external effect requires its own
sufficient guarantee. The record does not by itself order a first late arrival
or grant current authority. Use the actual transaction, version, provider or
application contract where it suffices. Pure computation on unchanged inputs,
an idempotent fixed operation without conflicting intervening work, or suitably
commuting idempotent operations may need no additional journal. Preserve
required returned results and external effects as well as stored state. A
completed operation is evidence to receive, not permission to repeat it.
Unknown effect state still requires the applicable reconciliation or refusal
path. Existing stricter admission and separate readback requirements still
apply.

## Census instruments

The mechanical enumerator or explicit member list defines the claim's population. Compare its emitted member count with `population_size`; a mismatch is red, and a declared number never overrides the enumerated set.

A whole-population claim also cites a complete capture. `coverage: partial` or an explicit transport-truncation marker cannot establish the denominator. A complete capture over M of N items remains partial corpus coverage when M < N.

### Discrimination (#79)

An N-of-N claim that says enumerated items were captured as distinct bodies must record one discrimination witness per collection instrument: two known-distinct inputs and the two distinguishable results that instrument produced. A declared count or one successful row is not a witness.

Compare content hashes across the enumerated rows. A repeated hash makes a distinct-body claim red unless a collision receipt names every member sharing that hash and explains why byte equality is expected. A collision receipt documents a known equivalence; it does not turn identical content into distinct content or excuse an unrelated repeated hash.

### Parity and liveness (#85)

Instrument parity and liveness remain owned by Rules P4-14 and P4-15 in `phase-design.md`. A parity witness shows that two adjudication paths agree; liveness shows that the instrument can produce a meaningful verdict. Neither property proves discrimination or coverage.

### External identity (#88)

New records use one external-state vocabulary. Legacy rows that do not opt in to these prefixes remain valid; `external-mutation: true` explicitly opts a row into the same mutation validation.

A verified external claim declares `external-kind: observation|mutation`. A
mutation names one `external-mutation-record` and one
`external-authorization-grant`; illustrative code cannot replace either row.

```text
external-mutation-record: <id> | runner: python|bash|powershell | target-kind: issue|pr|milestone|label|release|release-asset | target-id: <token> | mutation-command: <target-bound mutating command> | mutation-exit: 0 | mutation-evidence: <id> | readback-command: <distinct target-bound read-only command> | readback-exit: 0 | readback-file: <bare-relative-basename.json> | readback-sha256: <64-lowercase-hex> | readback-field: <top-level-field> | expected-value: <scalar> | observed-value: <same-scalar> | readback-evidence: <different-id>
external-authorization-grant: <id> | record-file: <bare-relative-authorization-record> | record-sha256: <64-lowercase-hex>
```

The contained hash-bound grant uses the durable intake format, uniquely binds `host,repository,target_kind,target_id`, and authorizes the structurally parsed mutation action. Host and owner/repository are normalized case-insensitively; object kind, number, label and release tag retain their typed identity. The existing generic authorization checker receives the normalized actual values through its existing invocation interface. Extra bound parameters still require actual supplied values. A grant never supplies missing execution context. Existing literal host/repository alternatives are normalized individually; the generic owner retains its membership and default-deny decisions. Comment or flag text is not an effective target.

For a supported `gh` mutation, resolve its actual destination from a full `--repo HOST/OWNER/REPO` / `-R` selector or an object URL. A hostless repository requires the original literal `GH_HOST`; a missing selector requires the original literal `GH_REPO`. Supported context is carried by the recorded Bash prefix assignments, Python `subprocess.run` literal `env` dictionary, or PowerShell literal environment prefix. Explicit selectors take precedence over irrelevant defaults. The checker's current environment, working directory and grant declarations are not observations of the original invocation. Unknown, conflicting or executable context refuses the broader verified claim.

Join that destination to the independent read-only query and the returned object identity. Exact REST resource paths and explicit API hosts are supported; `api.github.com` denotes the public `github.com` destination, while a GHES `/api/v3` path belongs to its actual host. Ports, URL credentials, queries, fragments, descendant paths and unrelated same-number objects are not accepted as exact object identities. Encoded label/tag components remain typed values. Every recognized object/repository URL and identifying scalar in the returned JSON must agree. Release API numeric IDs join `databaseId` or a numeric REST `id`; an opaque GraphQL node ID is a different identifier.

A direct `gh ... view --json` query must request the checked scalar and the required returned object identity; captured keys cannot exceed that projection. Raw REST object JSON or identity projection `--jq .` is supported. Text/browser output, state-only capture, arbitrary JSON fabrication or shaping, pagination, headers and other unsupported envelopes cannot prove the object join. The checker parses stored commands; it never executes a recorded `gh` mutation or readback. Its structural PASS is not independent observation of a real effect.

The mutator's output is not read-back evidence. Resolve the JSON basename inside the record file's canonical directory, reject separators, traversal, absolute paths, symlinks, and non-regular files, recompute its SHA-256, parse the named top-level field structurally, and require parsed, observed, and expected values to agree. The mutation and read-back commands name the same target kind and ID; the read-back contains no mutating verb. Both recorded exits are zero, and the two evidence IDs differ.

The original same-block checked-return duty also applies to available operation
blocks. For captured Python mutations, bind the immediate check to that call's
actual result: `check=True`, its `check_returncode()`, or a nonzero-return guard
that raises, exits nonzero, or breaks the enclosing literal edit loop. The
original checked `for n in [...]` / `str(n)` edit-loop remains supported. A
different result, intervening replacement, swallowed failure, unresolved
executable/resource/action prefix, or unsupported control flow cannot supply
the check. PowerShell literal invocations, including `& "gh"`, require the
immediate `$LASTEXITCODE` failure guard; a reset or another native command in
between refuses. Unsupported mutating operation blocks refuse instead of
silently disappearing from the check.

An otherwise adequate record without an attached operation block retains the existing structural/reported-exit evidence ceiling; no universal wrapper or attachment requirement is added. Receive the authentic original operation and its checked result separately before whole acceptance. Do not remove an available unchecked block, substitute an unrelated zero, or relabel new work as legacy to evade that obligation. Historical accepted scopes and ordinary source-only paths keep their original meaning.

Before an authorized push or merge, bind its configured automatic effects to the same plan/readback boundary. Run the closure checker with `--automatic-effects <repo-root> <event> <ref> <mutation-plan>` and record:

```text
automatic-effect-preflight: event: push | ref: <branch> | workflows: <sorted-paths|none> | effects: <sorted-direct-effects|none> | post-state-readback: <sorted-readbacks|trigger-read-only> | excluded-outcomes: <truthful-list|none>
```

The checker reads `.github/workflows/*` before mutation. A matching workflow requires `workflow-runs@pushed-sha`; a directly identifiable Pages deployment also requires `deployments@pushed-sha`. The post-state probe is performed only when already authorized. No match stops after the trigger read. A configured effect cannot be called excluded or impossible, and the mutator's output never substitutes for the pushed-SHA readback. Listing an effect already entailed by the authorized trigger is coverage, not a second grant of authority. Quoted keys are normalized inside the strict structural subset; malformed or unsupported triggers, aliased/tagged/block branch-filter scalars, arbitrary text masquerading as `steps[*].uses`, and symlinked/escaping workflow paths fail closed.

Human-readable artifact names carry content identity in the same record:

```text
artifact-identity: <case-sensitive-trimmed-name> | sha256: <64-lowercase-hex>
collision-receipt: <same-name> | hashes: <complete-comma-separated-hash-set> | reason: <nonempty>
```

Repeated identical hashes are valid. Distinct hashes under the same trimmed, case-sensitive name require exactly one collision receipt whose hash set equals the complete observed set. Names are not case-folded or path-canonicalized.

Out-of-repo evidence records its original stat, liveness, intended use, and closure re-stat in one line:

```text
external-evidence: <id> | bytes: <nonnegative-integer> | mtime: <RFC3339-UTC-whole-second> | liveness: snapshot|terminal | still-producing: true|false | use: orientation|terminal | closure-bytes: <integer|none> | closure-mtime: <timestamp|none>
```

Orientation does not require closure re-stat. Terminal use requires closure bytes and mtime equal to the original pair. A still-producing snapshot cannot support terminal use even when the two stat pairs happen to match.

Consequential asynchronous work is terminal only after independent readback of the intended world effect and its terminal, failure, or reversion state; request, receipt, command exit, and local validation are not that effect. Bind evidence to the current interface, schema, configuration, environment, and authority identity. A material identity change invalidates dependent evidence until its exact applicability is requalified. Logs, correlation, and telemetry are observations, not automatic causal claims or mutation authority. Immediate local reversible work with authoritative before/after state uses the direct comparison path without an external lineage artefact.

The fenced block under `## Suggested Commit Message When No Commit Authorized` is also a claim carrier. A digit or verdict token in that block has exactly one `Evidence anchor: claim:<Claim-ID>` inside the block. That ID resolves to a verified claim row in the same record with a checkable evidence surface; an anchor elsewhere in the document does not satisfy the relationship.

## Landed post-conditions (#76)

State the intended post-condition, then put the exact mutation command inside one checker-controlled window. The checker captures the same target, executes that command without a shell, and inspects the landed file before returning. Tool success and a predicate that was already true are not landing evidence. Use one exact declaration:

```text
--mutation-window <path> --expect occurrences:<n>:<literal> -- <command> [args...]
--mutation-window <path> --expect anchor:<literal> -- <command> [args...]
--mutation-window <path> --expect hunk:<one-based-line>:<literal> -- <command> [args...]
```

Counts are exact and literals are fixed strings. The command is passed as an argument vector, not shell text. The single process rejects a nonzero command, an absent/nonregular target, identical before/after bytes, and a condition already true before the command. It validates the expectation grammar and false-before precondition before launching the mutation command, so rejected declarations cannot produce side effects. It emits canonical target, `HEAD`, command exit, and both SHA-256 identities. Former separate capture/receipt modes are rejected, so no stale, reusable, substituted, or recomputable authority exists. A whole capture from #75's verification window may carry this output; a tailed live pipe may not.

## Generated-artifact detection before edit (#76)

Inspect suspected outputs before editing. For diagnostic leads, use `summarize-repo.sh --generated-owner <path>`.
Content markers (`DO NOT EDIT`, `auto-generated`, `generated by`), output paths and
target-naming regeneration gates require inspection. A reference can invoke
the generator rather than name its output. Confirm Owner/source against actual
inputs, writes and checks. Edit the confirmed generator and regenerate its
output. Silence cannot certify authorship. A quoted JSON/YAML or unquoted
`generator: hand-authored` declaration conflicts with a marker or established output gate. Resolve mere references against the actual role before editing.

## Declared duplication sets (#76)

Declare intentional duplicates once in `.IMPLEMENTAUDIT/duplication-sets.txt`:

```text
<set-name>: <path>::<unique-line-anchor>, <path>::<unique-line-anchor>
```

`check-duplication-parity.sh` requires at least two distinct canonical regular files inside the repository, exactly one anchored assignment line per member, equal right-hand-side values, and equal immediately preceding comment blocks. Path and anchor aliases cannot count one physical file twice; symlink parents are refused. This preserves both `WINDOW_SECONDS = 30` and the prose that justifies it. The manifest admits intended duplication; it does not excuse divergence.

When `.IMPLEMENTAUDIT/duplication-sets.txt` exists, dispatch `check-duplication-parity.sh <manifest>`; divergence blocks its phase. No set means no whole-repo sweep.

## Helper dispatch (#157)

The source-only gate derives executable `scripts/**` members separately from
both canonical package-builder projections and their executable metadata.
Each full member path has exactly one row; missing, extra, duplicate, unknown
executable types and projection differences refuse. Counts and suffixes never
select membership. The invocation checkout's committed package-owner blob is
the evaluator authority; uncommitted owner changes require a reviewed rebind.
Presence, direct tests, self-reference, and wildcard discovery are not dispatch.
Fields `H|C|T|O|K|A|N` mean full member path/class/trigger/owner/caller/
args/no-event. Classes `A/R/O/S/I`: automatic/required/optional/standalone/
internal; owners `P/R/C/S/V`: PROTOCOL/this/child-agents/SKILL/validator.
R runs its declared command and blocks T; A/I need a live named K; O/S never gate.
Shell routes use Bash; Python routes use their exact typed Python command.
The resolver's I role is governor-procedural, not mechanically automatic. Its
child-resolution command runs from the loaded governor's directory; refusal
blocks the selected child. Lookup alone has no-load-credit.
Source command probes do not establish installed event, child load/use or native
authority. Selected policy/dynamic-loader consumers also bind approved purpose
and the trusted executable buffer actually used; the absent private native
adapter is not imported or qualified by this population gate.
One audit object; no event, no sweep. Phased Stage 0 runs `detect-env.sh`; run
`validate-audit-spec.sh <spec>` for a spec and `detect-stack.sh` only for standalone diagnosis.

Graphify modes: `bash <skill-dir>/scripts/validate-run-root.sh --graph-freshness
<graph.json> <repo-root>` blocks stale; `bash <skill-dir>/scripts/validate-run-root.sh
--graph-scope <catalog> <repo> <path> [path...]` selects smallest fresh; `bash
<skill-dir>/scripts/validate-run-root.sh --graph-parent <catalog> <repo> <scope>
<reason>` revalidates then broadens/falls back.

For a selected portable nonterminal-yield record check, run `bash <skill-dir>/scripts/validate-run-root.sh --nonterminal-yield <run-root>`. For the composed branch check, run `bash <skill-dir>/scripts/validate-run-root.sh --turn-disposition <disposition> <run-root>` with the explicit record and applicable plan inputs listed in PROTOCOL. This is record-only validation with no host authority. The existing governor selects it under `references/host-session-binding.md`; native Stop remains unsupported. The evidential-support values consumer is governor-procedural: its pre-load and post-return commands in SKILL.md grant no native authority.

When the native audit object opens a scarce-resource phase, `validate-phase.sh` consumes its receipt, launch, stub, hash, environment-key names, and terminal then invokes `check-authorization-binding.sh --phase <phase> --rehearsal <receipt> --launch <launch>`. The wrapper crosses a checker-owned mediator to the bounded producer; its zero exit precedes checker terminal publication. A failed rehearsal blocks launch; repair/re-run stays manual.

Before publishing a governed verification window, invoke `check-evidence-anchor.sh --window-transition <transition> <launch-intent> --entry <n> --repo-root <repo>`. Its governed-window-publication boundary serialises the prepared/open/closed identity transition with R0024 mutation; it does not claim exclusion against a non-cooperating same-principal writer.

A validated destructive mutation is required to run through `apply-observed-mutation.sh --repo-root <r> --run-root <rr> --phase <n> --step <n> <evidence>`. This destructive-mutation route binds a validated phase step, complete planned effects, the governed-writer window/lock boundary, transactional evidence and truthful terminal status; direct filesystem replacement is not an equivalent consumer route.

For a planned ordered population of ordinary replacements, run the optional `apply-observed-mutation.sh --batch-preflight <batch.json> --repo-root <r> --run-root <rr> --phase <n>`. This observation-only mode omits `--step` and single-operation evidence flags. The unique-key input has exactly `schema` and `rows`; schema is `implementaudit.replacement-batch-preflight-input.v1`. The nonempty ordered rows each have exactly `step`, `source`, `preimage`, and `candidate`: a positive integer step, the expected source path, and canonical repository-relative regular evidence paths. The input file is limited to 1 MiB, including reused captures and final rereads. Every selected step resolves through the existing phase authority owner in the same claim and phase; only `replace` with no destination is supported. Duplicate steps, aliased targets, unsafe files, mismatched source/preimage, retained same-step transactions and selected protected fences refuse the aggregate.

Preflight captures input bytes and physical identities, then re-requests each selected projection from the existing phase authority owner and requires exact equality. The owner re-evaluates its selected canonical pair, even when its ROADMAP differs from the root file. It also checks observed input drift, current controller custody through its existing owner, Git HEAD and absence of selected transaction/fence paths before returning. The separate `implementaudit.replacement-batch-preflight.v1` result is `OBSERVATION_ONLY` or `REFUSED`, always with authority `NONE` and no effect grant. Its ordered row digest evidence describes the captured population, not a simultaneous or durable snapshot, unchanged ordinary receipt token, future application or transaction-qualified batch. It creates no governed target, lock, journal or receipt state. Existing authority validators may create and remove temporary support snapshots; this is not a global zero-effect claim. Ordinary controllers remain portable inputs, not native authentication. Actual later mutation must use the original route and revalidate authority, preimage and applicable fences. ADD, RETAIN, protected merge and executor bootstrap/self-row law are outside this restricted prefix; historical EH-3 population fidelity and full batch application remain unqualified by preflight alone.

To consume that same ordered manifest through ordinary per-step authority, run `apply-observed-mutation.sh --batch-apply <batch.json> --repo-root <r> --run-root <rr> --phase <n>`. This mode excludes `--batch-preflight`, `--step`, individual evidence flags and `--require-generation-fence`. It completes the existing all-target preflight before dispatch, then calls the existing ordinary REPLACE transaction machinery once per row in array order. Each child compares the frozen claim, exact phase, authority projection, selected evidence, shared inputs, controller and HEAD before early `NO_CHANGE` or transaction effects. Its checked evidence buffers are the buffers consumed. The private restriction transport only narrows the existing grant; it cannot authorize a protected/native effect.

The helper captures its Python body once and executes those same bytes in isolated child interpreters without reopening its own path. This binds only that self-execution edge; validator source loads retain their existing boundary. Physical capture/recheck is an observed regular-file boundary, not an atomic snapshot or exclusion of arbitrary same-principal writers.

The single stdout `implementaudit.replacement-batch-apply.v1` report retains the actual preflight, initiated dispatch-attempt count, and each returned row's actual exit, lossless base64 stdout/stderr, decoded result and classification. `COMPLETED` requires exit zero and an identity-matching ordinary v2 `COMMITTED` or `NO_CHANGE` result. The latter has no transaction and empty effect sets. A valid non-success stops the batch with its ordinary exit; missing, malformed, duplicate/nonfinite or inconsistent results yield `UNKNOWN` / 78. Later rows are explicitly `NEVER_STARTED`, without invented exits, streams or transactions. An `OSError` from the complete dispatch call does not prove whether its child started: the selected attempt is counted, its disposition is `UNKNOWN`, and `dispatch_started` is null. The actual exception is retained; absent live exit, streams and decoded result remain null. This nullable v1 exception field is distinct from the false field on genuinely uncalled later rows. Preflight refusal starts no child.

The completed prefix remains intact. There is no automatic retry, compensation, aggregate atomicity, authority or durable batch receipt. Interruption after dispatch can prevent the final stdout report and leave the attempted row unknown; existing per-step journals/results require manual reconciliation. Saved results never replace missing live returns. Existing per-step auxiliary effects and their persisted-prefix/live-suffix evidence remain authoritative. This consumer covers ordinary ordered REPLACE only; ADD, RETAIN, protected merge, executor bootstrap/self-row law, historical EH-3 population fidelity and full EH-3 acceptance remain separate obligations.

When a protected effect depends on a distributed authority generation, pass `--require-generation-fence` on that same route and supply the phase/step's `<run-root>/mutation-fences/phase-<n>-step-<n>.json`. The existing conditional carrier binds schema `implementaudit.protected-mutation-fence.v1`, integer `phase`/`step`, exact `source_path`, `protected_target` SHA-256 and byte length, `controller_generation`, `authority_generation`, `protected_generation`, and `verified_resume_receipt`. Optional `controller_id` must match; a selected sink must actually support `REJECT_AND_REPORT`. Missing or unsafe required input, unknown capability, or ambiguous authority yields `UNKNOWN` and `MANUAL_RECONCILIATION`, with no retry or terminal-closure permission. Ordinary local work without this dependency omits the flag and carrier entirely.

Ordinary result, authority and journal records retain their exact v2 shapes. In both versions, persisted result and journal `actual_effect_set` rows contain only observations completed before serialization. Their own later publication is absent from that saved prefix; live output adds each publication effect only after its syscall succeeds. Successful publication therefore has an exact saved prefix plus its completed live suffix. A readable saved target disposition does not prove its file or directory sync succeeded; the returned failure governs. Refreshed matching target bytes do not settle an existing transaction for the same claim/phase/step: the no-op route retains the replay/in-progress refusal without treating journal contents as recovery authority. A different step's transaction alone does not block an ordinary local no-op. Protected records use v3 of those same schemas, with separate identity bindings, fence disposition and authority-guard evidence; protected results also deny automatic retry and terminal closure for `UNKNOWN`. Early protected refusals report an unevaluated fence and a null guard. A carrier appearing after ordinary route selection causes a v3 `UNKNOWN` result; any earlier v2 authority record remains the truthful record of the route originally selected.

The sink consumes claim-run's verified receipt token without duplicating its legacy/native receipt parser. Immediately before its first protected effect, it prepares a verify-only Git reference transaction covering controller, receipt, invalidation, migration marker, generation pointer and current Git identity. Git's current-branch verification also locks HEAD; the sink requires both locks. It rechecks currentness and holds exclusion through target effects, rollback and a durable terminal target journal. It then aborts the verify-only transaction and records observed release before its final result. No authority reference is rewritten by the guard. Its declared/observed auxiliary effects use `git-common` scope; surviving lock paths remain explicit on uncertain release. Reference-transaction hooks are disabled for this guard only. An unsupported Git files backend or unestablished exclusion refuses the protected route; it never falls back to ordinary mutation.

This is cooperation between the existing Git authority and mutation owners. It is not host-principal authentication, a general distributed runtime, external-API idempotency, consensus, or protection against non-cooperating same-principal writers. A current receipt does not supply an external grant.

helper-mode: validate-run-root.sh|--graph-freshness|<graph.json> <repo-root>|stale
helper-mode: validate-run-root.sh|--graph-scope|<catalog> <repo> <path> [path...]|smallest
helper-mode: validate-run-root.sh|--graph-parent|<catalog> <repo> <scope> <reason>|fallback
helper-mode: validate-run-root.sh|--nonterminal-yield|<run-root>|record-only-no-host-authority
helper-mode: validate-run-root.sh|--turn-disposition|<disposition> <run-root>|composed-record-only-no-host-authority
helper-mode: check-authorization-binding.sh|--phase --rehearsal --launch|<phase> <receipt> <launch>|failed-rehearsal-blocks-launch|scripts/validate-phase.sh
helper-mode: check-evidence-anchor.sh|--window-transition|<transition> <launch-intent> --entry <n> --repo-root <repo>|governed-window-publication|-
helper-mode: apply-observed-mutation.sh|--batch-preflight|<batch.json> --repo-root <r> --run-root <rr> --phase <n>|observation-only
helper-mode: apply-observed-mutation.sh|--batch-apply|<batch.json> --repo-root <r> --run-root <rr> --phase <n>|ordinary-ordered-replace

helper-route: scripts/check-authorization-binding.sh|R|auth|P|-|--auth <a> --invocation <i> --state <s>|no-param
helper-route: scripts/apply-observed-mutation.sh|R|destructive-mutation|R|-|--repo-root <r> --run-root <rr> --phase <n> --step <n> <evidence>|governed-writer
helper-route: scripts/check-closure-surface.sh|R|final|P|-|<closure-record> --state-file <selected-STATE> --superseded-plan <each-replaced-plan> --steer-dir <run-root> --plan-cycle-record <each-cycle-accounted-plan> --closure-evidence <each-declared-evidence>|inputs
helper-route: scripts/check-duplication-parity.sh|R|duplication-set|R|-|<manifest>|no-set
helper-route: scripts/check-evidence-anchor.sh|R|scope|P|-|--artifact ... --tree ...|disjoint
helper-route: scripts/check-handoff-packet.sh|R|handoff-packet|P|-|<p> --repo-root <r>|same-session
helper-route: scripts/check-lesson-lift.sh|R|final-record|P|-|<c> --repo-root <r> --state-file <selected-STATE>|closure
helper-route: scripts/check-respec-impact-set.sh|A|impact-set|V|V|impact-set|no-impact
helper-route: scripts/claim-run.sh|R|run-root|S|-|<task>|initialize
helper-route: scripts/custody-append.sh|O|authorised-mirror|P|-|<store> <run> <event> <type> <json>|absent
helper-route: scripts/detect-env.sh|R|Stage-0|R|-|none|phased
helper-route: scripts/detect-stack.sh|S|stack-diagnosis|R|-|none|not-auto
helper-route: scripts/lane-survivor-inventory.sh|O|interrupted-lane|C|-|<root> --expect <path>|unrelated
helper-route: scripts/map-pin-chain.sh|R|artefact-edit|R|-|<path> [--expect-hops N]|no-completeness
helper-route: scripts/repo-state.sh|R|Smoke/final|R|-|changed-files <baseline>|read-only
helper-route: scripts/summarize-repo.sh|S|repo/owner-diagnosis|R|-|[--generated-owner <path>]|targeted-default
helper-route: scripts/validate-audit-spec.sh|R|audit-spec|R|-|<spec>|no-spec
helper-route: scripts/strict-reader.py|I|record-validation|V|scripts/validate-phase.sh|captured-inputs|no-authority
helper-route: scripts/record_syntax.py|I|command-rows|V|scripts/validate-run-root.sh|captured-source|no-authority
helper-route: scripts/validate-phase.sh|R|phase|P|-|<phase>|exit-code
helper-route: scripts/validate-run-root.sh|R|run-root|S|-|<root>|invalid

helper-route: scripts/resolve-internal-skill.py|I|child-resolution|S#governor-routed-internal-cognition|S#governor-routed-internal-cognition|--governor SKILL.md --child <child>|no-load-credit
helper-route: scripts/validate-audit-implement-return.py|R|before-load|S#governor-routed-internal-cognition|-|--envelope <envelope>|remaining-route-gates
helper-route: scripts/resolve-durable-identity.py|S|identity-diagnosis|R#durable-identity-diagnostic|-|--canonical <identity>|no-allocation
helper-route: scripts/compile-work-graph.py|S|native-graph-diagnosis|R#native-work-graph-diagnostic|-|--inspect-native <run-root>|no-native-authority
helper-route: scripts/host-session-binding.py|R|selected-attribution|references/host-session-binding.md|-|--store <store> lookup --host-id <host> --host-session-id <session>|no-host-activation
helper-route: scripts/host-stop-interlock.py|R|selected-stop-attribution|references/host-session-binding.md|-|none|unsupported-host-effects

## Durable identity diagnostic

For an explicit identity-diagnosis, invoke the standalone-diagnostic `python -B <skill-dir>/scripts/resolve-durable-identity.py --canonical <identity>`. This resolves canonical or historical spelling only: no allocation, reservation, currentness, publication or automatic enforcement follows. To inspect the source-owned allocated range, use `python -B <skill-dir>/scripts/resolve-durable-identity.py --require-allocated <identity>`. The existing --legacy, --ordinal, --format and --validate modes keep the same read-only diagnostic boundary. Formatting a name never allocates it; allocation remains with the existing issue-ready-work-orders and identity-namespaces owners.

## Native work graph diagnostic

For explicit native-graph-diagnosis, use the standalone-diagnostic `python -B <skill-dir>/scripts/compile-work-graph.py --inspect-native <run-root>`. The no-native-authority boundary retains constructed filesystem evidence only; it does not establish currentness, routing, actual capacity, accepted JOIN or lifecycle credit. The optional `references/work-graph-contract.md` describes its supported source format and separately qualified native interfaces.

## Pin-chain map (#76)

Run `map-pin-chain.sh <path> [--expect-hops N]` once at plan time for every artifact the phase may edit. It performs read-only breadth-first discovery of consumers that name the prior hop alongside `sha256`, `--check`, `manifest`, `byte-identical`, or regeneration signals. The map is advisory discovery evidence, not proof of completeness; committed harness/checker gates remain authoritative and must be replayed after the edit.

## Stale ignored build artifacts (#76)

The default changed-files census still excludes ignored files. When the success surface is `package` or `release`, add:

```text
repo-state.sh ignored-artifact <package|release> <artifact> <published-digest-record> <authority-baseline>
```

The supplied authority is a standard lowercase SHA-256 record containing exactly one row for the ignored artifact. For package or release claims, that record must be tracked with identical bytes at the declared full-SHA ancestor; an untracked or locally rewritten digest is not publication authority. A digest mismatch is stale evidence and fails until the artifact is removed, renamed, or rebuilt to the declared identity. The same four-argument command with surface `source` is a negative control and adds no package-only obligation. Countermeasure non-target effects remain owned by #92; cross-reference them rather than duplicating that rule.

## Package and publication identity (#89)

A plain package build proves local bytes only; it is not publication proof. Before a release gate can claim a forward release or a same-version republication, run:

```text
scripts/verify-package.sh --release-identity <forward|republish> <previous-version> <release-commit>  # source repo only
```

`forward` requires the two canonical version owners to agree and name a runtime family absent from all received publication history, including older, replaced and correction-only identities. `republish` requires them to retain the prior version; both modes require the declared commit to be an ancestor of current `HEAD` and its tree to equal current `HEAD` tree, allowing metadata-only merge identity without permitting unrelated same-tree authority or byte drift. The ordinary forward predecessor comes from the committed `CHANGELOG.md` at the unique descendant-most published-tag commit, an ancestor of the candidate. The received numeric release-tag namespace and that retained history must cover the relevant publications. Reconcile this population independently; the local checker cannot discover a publication erased from both tags and history. It reads pinned objects, covers every received tag, reserves every historical runtime family, and rechecks the complete tag/object/target population before success. Three-component and zero-fourth-component numeric aliases compare equally; a nonzero fourth-component predecessor uses the existing family route. Missing, shallow, unsupported, conflicting or incompatible history refuses qualification. Candidate headings and an older caller value cannot substitute for the published boundary. A genuinely new heading may be prepared across commits or omitted; ordinary forward gains no digest-pair obligation.

Retain historical heading occurrences, order, dates and complete correction records with their original publication context; inserted annotations are permitted. The leading explicitly prepublication section may receive its dated publication update only without historical receipt/context requiring strict preservation. This source check does not authenticate publication prose: receive that exception and preserve already accepted publication facts in candidate review. Earlier records remain strict, including multiline old/new pairs and original datelines. Other release modes keep their existing selected scopes; ordinary source checks and installation gain no history requirement.

For `republish`, the previous version remains derived from the ordered current `CHANGELOG.md` headings. It also requires that commit's own `CHANGELOG.md` additions to contain distinct lowercase SHA-256 and byte-count values for `IMPLEMENTAUDIT.skill` labeled `superseded` and `superseding`. The superseding digest and byte count must equal the deterministically built candidate asset. A pair from another commit, another artifact, or fabricated bytes cannot discharge the gate.

The completed #96 v0.3.2.0 correction remains inspectable with `scripts/build-release-asset.sh --check-historical-release-record`, but that command is a pinned, nonqualifying history check. It cannot qualify a current or prospective release and `retroactive` is not a release-identity mode.

`build-release-asset.sh --check` also inspects an existing ignored `dist/IMPLEMENTAUDIT.skill`: if its digest is labeled `superseded` in `CHANGELOG.md`, package proof fails until the artifact is removed, renamed, or rebuilt. Source-only runs retain the #76 negative-control boundary and do not gain this package/release obligation.

The local cheap path retains its contained current-digest receipt; `publication-kind: local-digest` is optional:

```text
claim: <id> | surface: publication | status: verified|unverified | evidence-surface: publication | evidence-digest: <sha256>
publication-identity: <id> | live-digest-file: <bare-file.sha256> | live-file-sha256: <sha256> | live-digest: <sha256> | disposition: verified|SUPERSEDED
```

Equal evidence/current digests use `verified`. Drift cannot remain verified; retain it as `status: unverified` with disposition `SUPERSEDED`, reusing #87's vocabulary rather than inventing another terminal state.

A hosted release-asset claim is a different evidence surface. It declares
`publication-kind: hosted-release-asset` and cannot reuse the local digest-file
row:

```text
claim: <id> | surface: publication | publication-kind: hosted-release-asset | status: verified|unverified | evidence-surface: publication | evidence-digest: <sha256>
publication-identity: <id> | publication-kind: hosted-release-asset | release-id: <id> | tag: <tag> | asset-id: <id> | asset-name: <bare-name> | asset-size: <bytes> | asset-digest: <sha256> | candidate-root: <absolute-directory> | qualified-repository: <bare-directory> | qualified-commit: <git-object> | qualified-tree: <git-object> | qualified-package-file: <bare-file> | qualification-record-sha256: <sha256> | release-url: <public-api-url> | asset-url: <public-api-url> | download-url: <public-download-url> | public-readback-sha256: <sha256> | disposition: verified|SUPERSEDED
```

Operator authority supplies the absolute qualification-record path outside both the declared candidate root and evaluated record tree. Its bound SHA-256 ties the resolved commit and exact tree to the qualified package name, measured size, and digest. Operator authority likewise supplies an absolute read-only capture executable outside the candidate root (otherwise the checker uses only a fixed OS curl location, derived from `SystemRoot` on Windows). Fixed HTTPS-only arguments use no stdin, a bounded timeout, and a temporary output file. Each capture owns its full process tree: a kill-on-close Job Object on Windows or a new process group on POSIX is terminated and waited on after completion or timeout. The checker rejects captured stdout over 1 MiB before reading it. Captured JSON is strict unique-key UTF-8 and equals the row; captured asset bytes equal the qualified package. Pre-authored JSON, copied local bytes, or a local digest alone cannot establish hosted state.

## Proving a file is dead

Before archival or deletion, search by two independent methods:

1. Search the literal basename across tracked source and configuration.
2. Search the stem and dirname separately so joined paths, prefix variables, manifests, and generated references can reveal the consumer.

Where a relevant suite exists, make the candidate's absence reversible, move it out of its discovery path, and run that suite before permanent mutation. A RED result or either search finding defeats the dead-file claim: restore and retain the file. A GREEN result supports only this dead-file decision when both search methods and the suite scope are recorded. This proof does not construct or validate the broader impact set owned by #77.

## Commit Granularity

Commit only with explicit authorization. Do not commit for proof-only local RC work unless the owner separately authorizes a local commit.

When a commit is authorized, keep it atomic but not microscopic: one commit per coherent owner/source repair or proof-boundary repair. Do not split one logical fix across many commits, and do not squash unrelated findings into one opaque checkpoint.

Rule phrase: one commit per coherent owner/source repair.

Class B messages require a body. A message is Class B when its conventional type is `feat`, `fix`, `perf`, or `revert`; its subject carries `!`; its body carries `BREAKING CHANGE`; its subject has no parseable conventional type; or the authoritative run ledger links it to a finding, Andon, gate, or decision. For the last case, invoke the checker with `--ledger-linked`; do not infer decisions from verbs in message prose. Ledger linkage cannot demote a message.

Otherwise the message is Class M and its body is optional. This includes honestly typed regeneration, formatting, typo, pure-move, dependency/lockfile, and comment-only work. Mislabeling behavior as mechanical is a false claim owned by the closure truthfulness check, not a second semantic classifier here.

A Class B body names what changed, why, an evidence anchor, and finding/issue linkage when the commit affects a finding or gate. The closed anchor grammar is an abbreviated or full commit SHA, `path:line`, a check or command name with its exit status, a fixture or test path, or a landed post-condition token such as `occurrences: N`, `anchor: <value>`, or `hunk: <spec>`. A bare tally such as `18/18` is not an anchor. Existing evidence-anchor rules independently govern whether a present token is adequate for the claim.

Use the read-only structure checker before committing or proposing Class B
text:

```bash
bash "${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/repo-state.sh \
  commit-message <message-file> [--ledger-linked]
```

The checker derives the declared class and enforces body, anchor, and, when requested, linkage presence. It does not scan history or score what/why prose. Concrete-object quality and first-use expansion of codenames or internal labels remain reviewer judgments; each message must stand alone for a fresh reader.

Commit bodies should also retain owner/source, countermeasure, boundaries, and Andon/Hansei when relevant. Do not commit when validation is red, when unrelated dirty work would be swept in, when the patch is only local RC artifact generation, when the owner authorized build but not commit, or when the change is a deferred owner decision.

Rule phrase: when validation is red.

Canonical pair integration preserves the claim-run publication owner. The automatic `scripts/claim-run-rotation.py` companion is called by claim-run; its internal `scripts/rotate-canonical-state.py` library owns deterministic projection/archive work and captures the physical sibling source before load. That library captures and verifies the exact byte count/SHA-256 of `scripts/canonical_hot_projection.py` before executing its pure functions. It also captures and verifies `scripts/canonical_rotation_inputs.py` for the optional native input route; source and issuer admission remain separate gates. `scripts/read-canonical-pair.py` is automatically called by the run-root and phase validators for pointer-aware derivative snapshots. It calls the native claim owner, grants no authority, and never falls back on a refused JOIN. Its `--native-guards` views preserve the exact paired native profiles and owner-bound artifacts for original Markdown consumers; `--verify-current` rechecks the complete snapshot after consumption. Evidence-only native resume reads use the claim owner's separate boundary interface, never this adapter. Detailed triggers and consequences live in `continuity.md`.

helper-route: scripts/claim-run-rotation.py|A|canonical-currentness|references/continuity.md#canonical-generations-and-readers|scripts/claim-run.sh|<owner-command> <controller>|claim-owned
helper-route: scripts/rotate-canonical-state.py|I|canonical-projection|references/continuity.md#canonical-generations-and-readers|scripts/claim-run-rotation.py|none|no-currentness
helper-route: scripts/canonical_hot_projection.py|I|canonical-projection|references/continuity.md#canonical-generations-and-readers|scripts/rotate-canonical-state.py|none|no-currentness
helper-route: scripts/canonical_rotation_inputs.py|I|canonical-projection|references/continuity.md#canonical-generations-and-readers|scripts/rotate-canonical-state.py|none|no-currentness
helper-route: scripts/canonical_typed_pair.py|I|typed-pair-publication|references/continuity.md#canonical-generations-and-readers|scripts/claim-run-rotation.py|none|no-currentness
helper-route: scripts/canonical_custody.py|I|canonical-windows-custody|references/continuity.md#canonical-generations-and-readers|scripts/claim-run-rotation.py|none|no-currentness
helper-route: scripts/read-canonical-pair.py|A|canonical-validation|references/continuity.md#canonical-generations-and-readers|scripts/validate-run-root.sh|--run-root <run-root> --output <empty-private-directory> --native-guards|derivative-only

### Claim-owned native modes

These are exact public native operations; their mode census grants no execution authority. The continuity boundary contract supplies the actual trigger and ordered separate reads. Migrated resume requires both exact tokens; legacy resume uses its original boundary/epoch form without migrated tokens.

| Command | Boundary |
|---|---|
| `claim-run.sh --inspect-controller-initialization <controller> --run-root <relative-root>` | initialization-evidence-only |
| `claim-run.sh --activate-controller <controller> --run-root <relative-root> --expected-initialization <initialization-token>` | initialization-validated-binding |
| `claim-run.sh --current-controller <controller>` | controller-custody |
| `claim-run.sh --invalidate-continuity <controller> --boundary <boundary> --event <event>` | fresh-invalidation |
| `claim-run.sh --resume-controller <controller> --boundary <boundary> --epoch <epoch> --expected-pointer <pointer-token> --expected-invalidation <invalidation-token>` | native-resume-currentness |
| `claim-run.sh --verify-resume-receipt <receipt-token>` | receipt-verification |
| `claim-run.sh --require-current-continuity <controller>` | native-currentness |
| `claim-run.sh --resolve-canonical-generation <controller>` | native-current-read |
| `claim-run.sh --read-canonical-state <controller> --role <role> --expected-pointer <pointer-token>` | native-current-read |
| `claim-run.sh --read-current-state <controller> <role> --expected-pointer <pointer-token>` | native-current-read |
| `claim-run.sh --read-pre-pointer-guards <controller>` | native-current-read |
| `claim-run.sh --resolve-resume-generation <controller>` | pre-resume-evidence |
| `claim-run.sh --read-resume-state <controller> --role <role> --expected-pointer <pointer-token> --expected-invalidation <invalidation-token>` | pre-resume-evidence |
| `claim-run.sh --rotate-canonical-state <controller> --owner-map <owner-map>` | rotation-publication |
| `claim-run.sh --recover-canonical-state <controller>` | rotation-recovery |
| `claim-run.sh --prepare-c02-correction <controller> --expected-invalidation <invalidation-token> --decision <decision-file>` | correction-proposal |
| `claim-run.sh --append-c02-correction <controller> --expected-invalidation <invalidation-token> --decision <decision-file>` | correction-append |
| `claim-run.sh --apply-c02-correction <controller> --correction-record <correction-oid>` | correction-fresh-transition |

Rotation may additionally select `--tokenizer-encoding <encoding-file>` and `--native-input` under its exact input contracts. The C02 modes require their separate entitled source and issuer; a decision file supplies neither authority.

helper-mode: claim-run.sh|--inspect-controller-initialization|<controller> --run-root <relative-root>|initialization-evidence-only
helper-mode: claim-run.sh|--activate-controller|<controller> --run-root <relative-root> --expected-initialization <initialization-token>|initialization-validated-binding
helper-mode: claim-run.sh|--current-controller|<controller>|controller-custody
helper-mode: claim-run.sh|--invalidate-continuity|<controller> --boundary <boundary> --event <event>|fresh-invalidation
helper-mode: claim-run.sh|--resume-controller|<controller> --boundary <boundary> --epoch <epoch> --expected-pointer <pointer-token> --expected-invalidation <invalidation-token>|native-resume-currentness
helper-mode: claim-run.sh|--verify-resume-receipt|<receipt-token>|receipt-verification
helper-mode: claim-run.sh|--require-current-continuity|<controller>|native-currentness
helper-mode: claim-run.sh|--resolve-canonical-generation|<controller>|native-current-read
helper-mode: claim-run.sh|--read-canonical-state|<controller> --role <role> --expected-pointer <pointer-token>|native-current-read
helper-mode: claim-run.sh|--read-current-state|<controller> <role> --expected-pointer <pointer-token>|native-current-read
helper-mode: claim-run.sh|--read-pre-pointer-guards|<controller>|native-current-read
helper-mode: claim-run.sh|--resolve-resume-generation|<controller>|pre-resume-evidence
helper-mode: claim-run.sh|--read-resume-state|<controller> --role <role> --expected-pointer <pointer-token> --expected-invalidation <invalidation-token>|pre-resume-evidence
helper-mode: claim-run.sh|--rotate-canonical-state|<controller> --owner-map <owner-map>|rotation-publication
helper-mode: claim-run.sh|--recover-canonical-state|<controller>|rotation-recovery
helper-mode: claim-run.sh|--prepare-c02-correction|<controller> --expected-invalidation <invalidation-token> --decision <decision-file>|correction-proposal
helper-mode: claim-run.sh|--append-c02-correction|<controller> --expected-invalidation <invalidation-token> --decision <decision-file>|correction-append
helper-mode: claim-run.sh|--apply-c02-correction|<controller> --correction-record <correction-oid>|correction-fresh-transition

### Typed pair preparation and publication

These commands need `scripts/native-entry-provision.py` of this skill's repository. An installed skill does not carry it, and there they refuse.

`claim-run.sh --prepare-typed-pair <controller> --facts <facts-file> --output <empty-directory>` is a typed-candidate-preview: it re-derives the pre-pointer typed pair, owner map, WORK_GRAPH and predicted v2 receipt from explicit `implementaudit.typed-pair-facts.v1` facts plus live claim state, writes only into an empty directory outside `.IMPLEMENTAUDIT/runs/`, and prints the candidate manifest digest. `--prepare-typed-pair <controller> --check-native <run-root>` checks authored native mirrors before activation. `claim-run.sh --publish-typed-pair <controller> --facts <facts-file> --expected-candidate <manifest-sha256>` is the typed-pair-publication. Before migration it re-derives the candidate under the rotation lease, refuses `STALE_CANDIDATE` unless the digest is exact, retains an intent, replaces only owned run files from their allowed set, and makes the pair current only through the expected-zero v2 receipt CAS (INITIAL at G0001 after activation; UPDATE at the next epoch after a fresh native boundary or with the distinct `ordinary-progress` provenance described in `continuity.md`). The latter binds the prior invalidation and derives a private replacement from the exact authored facts at intent publication. It supplies no native occurrence, recovery entitlement or semantic completeness proof. After migration, ordinary-progress uses the current v3 receipt, immutable generation, pointer and permanent marker under the same owner. See the migrated input restrictions and interruption rules in `continuity.md`.

helper-mode: claim-run.sh|--prepare-typed-pair|<controller> --facts <facts-file> --output <empty-directory>|typed-candidate-preview
helper-mode: claim-run.sh|--publish-typed-pair|<controller> --facts <facts-file> --expected-candidate <manifest-sha256>|typed-pair-publication

### Retained historical link read

`claim-run.sh --resolve-retained-continuity-predecessor <controller> --receipt <receipt-token> --expected-current <current-receipt-token>` has a historical-link-only boundary. It verifies the actual current JOIN and retained genealogy before returning one original14 predecessor link. The observation grants no currentness, effect or native authority; it cannot replay, reconcile or compensate an UNKNOWN. The receiver requires the exact supporting shell/companion pair before dispatch. The separately retained native source profile does not implement this API and remains refused at that source gate. For original14, the receiver follows the owner's proved actual predecessor; a failed allocation without a receipt is retained in owner history, not replaced with an invented receipt. The receiver retains its 64-generation span bound, exact endpoint/current-tip checks and separate native18 consecutive-link rule. This historical link read does not settle an active route, pending audit or H0 binding obligation; their existing accepting consumers remain required.

helper-mode: claim-run.sh|--resolve-retained-continuity-predecessor|<controller> --receipt <receipt-token> --expected-current <current-receipt-token>|historical-link-only

Claim-owner Python selection is shared by ordinary controller updates and rotation. It checks physical `python`, then `python3`, before invocation; `IMPLEMENTAUDIT_PYTHON` selects one absolute path through the same checks. Script shims, WindowsApps/manager aliases and the `py` launcher are not runtime proof and are never invoked to discover or install an interpreter. The supported Linux path requires the same physical native Python 3 binary as an existing `/usr/bin`, `/usr/local/bin` or `/bin` installation reference with root-owned, non-group/world-writable physical custody; a renamed ELF elsewhere is refused. Windows uses the existing OS PowerShell executable to read Python 3 PE version metadata without loading the candidate and binds it to a PythonCore registered installation. Venv launchers must match that installation's exact launcher template and configured home. Unavailable metadata tooling or an ambiguous candidate fails closed. Each selected Python version still requires its own source qualification. Controller-ref updates independently read back the exact expected new ref value after a successful interpreter return; exit zero alone cannot publish a claim. Their Python startup is isolated from caller-directory and Python environment imports while retaining the selected installation's ordinary standard library. The existing ref owner uses Git's explicit start/prepare/commit transaction. When prepare fails, the owner closes and reaps that native process without ever sending commit. Only its exact ref/new/old-bound no-commit result permits cleanup of the unpublished losing claim. A generic nonzero or lost return, failure after commit submission, or unverified post-readback retains the new claim evidence and fails; pre-attempt refusals retain their existing handling. No run that may already have been published is deleted or automatically retried. The existing Linux continuity transport's exact readonly private wrapper is also accepted only with its fixed `-I -S -B` body and an underlying binary whose physical identity matches a qualified host Python 3 executable. This preserves the transport's isolation and never admits arbitrary script wrappers. Its existing user namespace can remap host ownership IDs; that route retains the transport's sealed readonly custody checks instead of inventing UID identity. The checks use the shell host's `readlink`, `od`, `tr`, `cmp`, Linux `stat` and Windows `cygpath` utilities. They install nothing and do not authenticate native host effects or defend against arbitrary same-principal replacement of trusted host executables or their installation registrations.
