# Relevant implicit states

This registry describes source contracts and unresolved transitions. It does not
establish current runtime state, grant authority, or certify a native episode.

## PR255 package reserve escalation

The [package checker](scripts/package-contract.py) measures each final archive
against its role's cap and minimum reserve. A reserve refusal holds that
artifact. The executor preserves the failed measurement and presents it to the
owner. Only a prospective owner decision can change the budget. The unchanged
artifact or a successor must pass the applicable checks before qualification.
The [revision 6 decision](package/budgets/pr255-v6-owner-approval.md) and
[repository rule](AGENTS.md) document escalation. The checker enforces the size
limit. It cannot determine why an author edited packaged text.

## R0035-DELEGATED-DISPATCH-PRETOOL

- Scope/owner: [repository companion](scripts/work-graph-pretool.py) for one
  optional, exact Codex v2 delegated DAG enqueue. R0035 owns selection
  and custody predicates, R0036 owns the lane/task mapping, R003A owns host
  binding and R0033 owns route facts.
  The [adapter contract](docs/maintenance/work-graph-pretool.md) names the
  trusted invocation, current owner-data gap and rollback.
- Dimensions: event scope, current graph and input pins, host/session/turn
  binding, route identity, writer/resource custody, effect and native activation.
  A valid unbound request gets no decision. A covered request can continue the
  normal host permission flow only on exact matching owner comparisons. A
  covered mismatch denies; missing observations refuse as unavailable.
- No grant or observation advances any owner state. PostToolUse cannot supply
  missing preconditions or revise a disposition. The stock command path has no
  authenticated owner producer; its selected request returns unavailable.
  Timeout, host failure and disabled/untrusted coverage have no prevention
  credit. A later attempt requires a fresh observation from the existing owners.
- [Constructed controls](tests/work-graph-pretool-cases.py) derive graph state
  from the R0035 compiler and exercise the hook response format separately.
  Product use, package installation and native-pipeline activation are open.
- Claude Code profile: [sibling companion](scripts/work-graph-pretool-claude.py)
  for the `Agent` tool with one reserved `description`. It reads a sealed
  R0036 owner pin only from the owner directory fixed in its registration. A
  missing, tampered or revoked pin refuses a reserved request. Its
  [controls](tests/work-graph-pretool-claude-cases.py) are fixture level. The
  [live kit](docs/maintenance/work-graph-pretool-claude-live.md) is defined
  but not yet run.


## DG17-WINDOWS-OWNER-CONTAINMENT

- Scope/owner: `windows_owner` in
  `skills/implementaudit/scripts/validate-run-root.sh`; the composing validator
  owns its private job, suspended process, temporary output and live cleanup entry.
- Independent dimensions: job handle validity; kill-on-close configuration;
  process creation; job assignment; resumed state; parent exit; active job members;
  deadline; cleanup completion; record disposition.
- Allowed sequence: create/configure private job -> create suspended owner ->
  assign owner -> register cleanup -> resume -> parent exits and job becomes empty
  within the unchanged ten-second bound -> return -> close resources.
- Guards: job creation, configuration and assignment must succeed before execution.
  Failure refuses through `OUT_OF_PROFILE`, not a finding about the unread record.
  The two-second cleanup wait does not extend the owner's execution budget.
- Invariants: a successful parent exit is insufficient while the job has members;
  an unassigned owner is never resumed; no breakaway is admitted. After assignment,
  kill-on-close contains the process tree if the composing process is interrupted.
- Failure/recovery: the outer `finally` covers temporary-file, process-creation
  and assignment failures as well as normal/timeout paths. It removes only its
  own cleanup entry, terminates/reaps any created process and closes the job.
  An error or unknown cleanup result never supplies a successful disposition.
- Temporary directory (proposed candidate, not adopted): the composing
  validator's `run` gives every owner, on Windows and POSIX, one private
  directory as `TMPDIR`/`TMP`/`TEMP` and removes it after the owner on every
  path, for at most two seconds. A killed owner cannot clean up: before this,
  the inner validator's `mktemp -d` directory stayed after `OWNER_TIMEOUT` when
  the command ran without the Stop interlock. Same rules as the interlock's
  directory below: removed only while it is the same non-reparse directory,
  never through a link or a replaced directory; links inside are unlinked. A
  completed owner whose directory remains refuses as `OUT_OF_PROFILE`
  (`unsupported owner temporary directory`); `OWNER_TIMEOUT` and every other
  outcome is kept. The ten-second owner bound is unchanged and the removal adds
  no execution budget. Control: `forced-owner-timeout` in
  `owner_timeout_controls` now runs with a private temporary lease and requires
  it to be empty afterwards.
- Source controls: `windows_containment_controls` and `owner_timeout_controls`
  in `tests/nonterminal-yield-cases.py`. They exercise real local Windows processes
  with bounded Win32 failure injection; these are not native campaign acceptance.
- Retained findings: C4 accepted a timely parent with a live descendant; R1 fixed
  the owned path but retained an unowned fallback. Early setup failures also
  escaped job cleanup. Those historical failures are not regraded by this fix.
- Status: containment and setup paths hardened in source; original native Stop,
  currentness, ledger and campaign obligations remain separate. Abrupt external
  termination between suspended creation and assignment is outside these verified
  local controls; this is not a universal no-orphan certificate.

## DG17-STOP-INTERLOCK-OWNER-CONTAINMENT

- Scope/owner: `windows_owner` in
  `skills/implementaudit/scripts/host-stop-interlock.py`; the selected Stop
  dispatch owns its private job, suspended record owner and temporary output.
  It is a second containment owner beside the validator's inner one above.
- Why: `subprocess.run` with pipes killed only the direct child on timeout and
  then read the pipes without a bound, so a surviving pipe holder delayed or
  prevented the return. The outcome stayed blocking; the bound did not hold.
- Allowed sequence: create job -> set kill-on-close -> create suspended owner
  with file output -> assign -> resume -> owner exits and the job is empty
  inside `policy["timeout_seconds"]` -> return -> terminate and close the job.
- Guards: job creation, configuration and assignment must succeed before the
  owner runs; failure raises `InterlockUnavailable` and the Stop blocks. Overrun
  raises `TimeoutExpired` with the captured bytes and keeps the existing
  owner-timeout block reason. Non-Windows callers keep `subprocess.run`.
- Invariants: no uncontained start; a timely parent exit is not completion
  while the job has members; no breakaway; the job is terminated and its handle
  closed on every path. The two-second reap wait adds no execution budget.
- Differences from the validator's owner: no live-cleanup registry (one owner
  per hook process); a failed handle close is not converted to a refusal.
- Source controls: `interlock_containment_controls` in
  `tests/nonterminal-yield-cases.py` (real local Windows processes, bounded
  Win32 failure injection) and the dispatch-seam test in
  `tests/composite-source-cases.py`. These are not native Stop acceptance.
- Budget: budget revision 5 lets the canonical plugin keep a 1240 B reserve
  instead of 2000 B (usable limit 588584 B) for this correction only; the cap
  and the standalone reserve are unchanged. The margin is a few bytes, so any
  further packaged byte must be re-measured and may need a new owner decision.
- Temporary directory (proposed candidate, not adopted): a terminated job cannot
  run its members' exit handlers, so every temporary directory a member made
  stayed in TMP after an owner timeout. The owner now creates one private
  directory, passes it as `TMPDIR`/`TMP`/`TEMP` to the job only, and removes it
  after the job handle is closed, for at most two seconds. Dimensions: created
  / identity recorded / identity unchanged / link or replaced / removed / owner
  outcome. It is removed only while it is still the same non-reparse directory;
  links inside it are unlinked, never followed. An owner that completed while
  the directory remains is refused with `InterlockUnavailable`; an owner that
  already failed or timed out keeps its own outcome even when the removal does
  not finish. If the directory cannot be read during removal (it vanished, or
  `lstat` fails) or its identity was never recorded, the loop ends without
  deleting and the same two outcome rules apply; no other exception replaces
  them. The two seconds follow the owner bound and add no execution budget.
  Controls: the three `temporary-*` cases of `interlock_containment_controls`.
  The job limits are passed as a raw buffer with the same bytes and size as
  the former structures (144 B on 64-bit, 112 B on 32-bit, flags at offset 16).
  Budget: the whole correction (this owner, the validator's owner and the pin
  closure) measures 588538 B at the 8754 identity, 46 B below the usable limit
  of 588584 B; cap and reserves are unchanged. The bytes were recovered by the raw
  limit buffers and by shortening comments whose original wording is kept in
  DG17-RELOCATED-SOURCE-COMMENTS.
- Status: source-qualified on one Windows host. Native Stop, original14 and
  host behaviour on hook overrun remain unreceived. Abrupt external termination
  between suspended creation and assignment is outside these controls; this is
  not a universal no-orphan certificate.

## DG17-SELECTED-STOP-DISPOSITION

- Owners: `host-session-binding.py` owns the attempt/pair, `host-stop-interlock.py`
  owns selected policy and trial custody, `validate-run-root.sh` owns each outcome.
- A first bind creates the pending marker before validation. A deterministic
  refusal before either pair write records REFUSED. A retry clears that status
  before validation. The ordinary lookup remains unavailable for an incomplete
  attempt. Policy v3 reads the selected owner's exact refusal only if both pair
  members are absent. Interrupted, foreign, malformed or partial state blocks.
- Policy v3 binds unique candidate kinds and each required record digest. A
  shared deadline bounds validation. Closures, handoffs and yields keep their
  existing predicates. Multiple outcomes, timeout and drift block. Native
  activation or host acceptance needs separate receiving.
- On v3 BOUND, the pinned binding owner validates the complete expected record.
  The selector compares it with the actual active lookup before disposition.
  Missing, unknown, malformed or stale expectations refuse before record-owner
  execution. Independent native policy and currentness readback remain required.
- v3 uses typed first-activation argv only with a pinned owner that declares
  the exact attempt schema. Legacy lookup can return an active exact binding.
  Its other outcomes cannot supply the failed-first-activation fallback.
- The prospective Windows binding route is limited to NTFS store initialization,
  first binding and read-only lookup. Held path and file identities, current-user
  ownership, protected owner-only DACLs and the existing cooperating writer lock
  guard the store. A lookup publishes its decision after the checked read closes.
  The same REFUSED bytes without the protected DACL stay UNAVAILABLE. Portable
  POSIX, the exact historical legacy owner and the separate held disposition
  validator keep their existing scopes. Windows rebinding and other store
  mutations are outside this qualification. Neither route authenticates a host
  event or replaces its own evidence and grant.
- Source controls: `tests/host_session_binding_hardening.py` and
  `tests/host_session_terminal.py`.


## DG17-SOURCE-PIN-CLOSURE

- Sources: validator -> initialization pins in `claim-run-rotation.py` -> companion
  pins in `claim-run.sh` -> transport/evidence source profiles -> route peer ->
  both compilers -> `source-peers/route-graph/SOURCE_MANIFEST.json` and package.
- Each new source profile is additive. Historical profiles, route identities and
  preimages retain their original meanings; recognition is not native admission.
- Retained route-map rows may share one dictionary initializer only when every
  key/value and insertion order is preserved. Runtime function bodies and guards
  are not changed by that representation reduction.
- Guards/tests: current bodies must match all derived byte/hash fields; preserve
  all preceding profiles and reject stale/substituted owners. Focused receiving
  lives in `tests/composite-source-cases.py`; package caps and mandatory reserve
  remain owned by `scripts/package-contract.py` and its tests.
- Failure/recovery: a partial generation or failed size check holds that candidate.
  Regenerate from its immutable base and reconcile actual output before retry;
  never promote a successful writer command into source or package acceptance.
- Historical fixture populations must use their exact retained physical members.
  CI680 found two historical Windows profiles falling through to today's validator
  after it changed. Their unchanged hashes now select the explicit prior member in
  `test-support/dg17-validator-history/pre-composed-owner-20261112/`; the historical
  profile tests still reject current bytes as substitutes. This retains the old
  source relation rather than rebasing historical evidence onto the new owner.
- Owner temporary-directory generation (proposed candidate, not adopted): the
  validator change above forces one more additive generation of this closure.
  New profile `composite-20261114-dg17-owner-temporary-v1-core`, pair
  `_WINDOWS_DG17_OWNER_TEMPORARY_CORE8_PAIR_V1`, one retained-predecessor row in
  the route peer, one route-producer row in both compilers, and
  `dg17_owner_temporary_preimage` entries in the route-graph manifest. Every
  earlier profile, pair, row and preimage is unchanged. The changed compiler has
  its own C5 source revision, V11 (see C5-EXPLICIT-CURRENT-VERSUS-FROZEN-SOURCE).

## DG17-RELOCATED-SOURCE-COMMENTS

- Why: the canonical plugin budget left no room for the owner temporary-directory
  correction. Packaged comments were shortened in place instead of raising a cap
  or a reserve. The original wording is kept here, byte for byte, so that no
  statement is lost. Each short form states the same rule; where the two differ
  in detail, this text is the full statement. Neither form grants authority.
- Source: `skills/implementaudit/scripts/host-stop-interlock.py`. Original comment
  lines, by enclosing function:
  - `plugin_store`:

        # Same owner mapping as codex-recovery-prompt-input.py. Native scratch
        # names may collide; the physical marketplace/plugin pair cannot be
        # inferred from that flattened string and remains the H0 authority key.

  - `optional_directory`:

        # An ordinary session need not have created plugin data. Validate the
        # physical existing ancestor without creating or enumerating anything.

  - `emit`:

        # Codex StopCommandOutputWire denies unknown fields. Proof metadata
        # belongs in private receipts, never in the native control response.

  - `main`:

        # No supported issuer/grant verifier is selected for this host. Readable
        # attribution, purpose labels, reentry flags and historical receipts
        # cannot authorize a current dependent effect. Do not call route,
        # compiler, disposition, consumption or lifecycle owners here.

  - `selected_codex_stop`:

        # Failure is still an observation. Do not lose the selected event and
        # validator diagnostics by escaping before the receipt is durable. The
        # exception message/command may contain unrelated sensitive arguments;
        # retain its type and bounded partial streams instead.

  - `block_reason`:

        # Both outcomes block. Only the instruction differs: nothing in a record
        # can be corrected when its owner never completed the bounded read.

  - `windows_owner`:

        # Private kill-on-close job, file output: a killed direct child can leave
        # descendants holding output pipes past the bound. As the validator's own
        # owner: never start uncontained; complete only when the job is empty.
        # The job's temporary directory is removed after it, never through a link
        # or a replaced directory; a completed owner that leaves one is refused.

- Source: `_NATIVE_ROUTE_PRODUCER_PROFILES_V1` in both copies of
  `compile-work-graph.py`. Four row comments were replaced by one pointer line
  (`# Row provenance: SOURCE_MANIFEST.json; no native credit.`). Their wording is
  kept under `route_producer_profile_provenance` in
  `source-peers/route-graph/SOURCE_MANIFEST.json` and here, keyed by the row each
  comment preceded:
  - `1bf45fa3104dcde045fcd528d57b601323e9476dcb735afdd88b1c27dde8e9ca`:

        # Exact retained-source-map receiving delta from R0033 donor79316011.

  - `d060782e690d163e2b0db014be429c64cf976e7b1e8d554113ee8f4843a3b1bb`:

        # Exact nonblocking delivery capture received from R0033 donor899d32f8.

  - `87bce990c85c7db9134c788eb14d9d5d5b38c55091fa47b256396ffc99316bbe`:

        # DG07 exact original14 recovery receiving and safe binder source pair.

  - `f43f27cf176a16ea4b1f24b3639313ade487f9a1cab77ad4cd1b8543987feb9e`:

        # Exact DG08 source-only predecessor binding; no native credit.

- Not changed: code, docstrings, messages, and every comment not listed here.
- Guard: `STATEMENT_MAP.md` of the candidate return lists each old and new line.
  A later edit of a short form must keep this section true or update it.

## PR255-GUARDED-PUBLICATION

- Scope: `refs/heads/integration/active-rlgwo-composite-20261025`, with one accountable
  Root publisher. Mainline adoption, releases and issue closure are separate.
- Dimensions: reviewed candidate/tree; local qualification; owner authorization;
  observed remote head; transport result; remote post-state; subsequent CI result.
- Sequence: freeze candidate -> receive independent source review -> pass applicable
  checks -> reacquire the remote head -> publish exactly one ref with a guard binding
  repository, candidate and expected head, using non-force transport -> read back
  the actual remote commit/tree.
- Failure/recovery: an ambiguous push may have completed. Reconcile the exact ref
  before retrying; an already confirmed update is not replayed. Unexpected advancement
  requires a fresh source decision, never a forced overwrite. Compensation is a
  reviewed revert. A source publication does not itself establish native acceptance.
- Status/evidence: the publication owner maintains operation-specific guard tests
  and receipts. This registry is not a live publication ledger; consult actual
  branch state and those exact receipts before advancing the next transition.

## CLOSURE-F-PR-VALIDATION

- Scope: the same-repository pull request from `closure/dg16-18` into the
  owner-merged `main`, with a single publisher. Sources are
  [validate.yml](.github/workflows/validate.yml), the PR head and the run record.
- The prepared branch, remote branch, draft PR, checked-out head, package job
  result and downstream acceptance are independent. The closure PR checkout
  uses its exact head and full Git history for the pinned archived fixtures.
  Other validation checkouts keep their existing ref selection.
- Before publishing, confirm the one expected target and current main, inspect
  triggered workflows, and point only the authorized branch at the reviewed
  commit. An ambiguous publish reconciles the exact ref before any retry.
- A draft PR triggers ordinary validation. Job success counts only for its
  checked source and package suite. Retired hosted workflows, the owner's main
  merge, lane acceptance and release are separate.

## DG18-C02-SOURCE-MATERIALIZATION

- Scope: repo-only `scripts/package-contract.py --materialize-c02-source`.
  The native-runtime and route-graph manifests own the missing companion bytes.
  Selection, authentic occurrence and issuer entitlement belong to their existing
  owners and remain separate from physical source materialization.
- The operation accepts a clean separate checkout at the same commit/tree with
  exact core bytes. It checks the fixed peer roster, modes and hashes, requires
  inactive selector literals, writes only absent files and verifies readback.
  A replay or an unexpected existing destination refuses; failed writes roll
  back only the regular files created by the attempted operation.
- Status: source materialization establishes no native admission. The existing
  composite-source suite verifies the missing-producer path, unchanged claim
  owner, replay refusal and the fixed pending reader's unbound-selection result.

## DG18-A5-ACCEPTED-WITNESS

- `canonical_hot_projection.py` preserves R0033's actual pending and consumed
  state as typed evidence. Receipt, work graph and acceptance witness are
  separate roles. The projection is never the issuer of a consumption witness.
- An accepted observation requires the exact witness digest, the `EVIDENCE`
  artifact role and the pending boundary owner's identity. An incompatible
  role fails before projection can preserve it as accepted. The named
  protected-projection control pins both the permitted witness and a
  same-digest wrong-role substitution. Live R0033 adoption remains separate.
- A supported retry names a retained original occurrence. It may be the
  selected occurrence itself or come from the prior population. It points
  to the same boundary owner's evidence role. The
  projection refuses unretained identities and work-graph substitutes before
  it preserves a retry. The protected-projection retry control verifies both
  refusals and the existing positive, without admitting a live retry.

## DG18-OWNED-STDIO-INTERVAL

- Sources: `owned_stdio_loop.py`, `OwnedStdioQuiescenceV1`, and
  `bounded_source_owner.py::transfer_live_interval_v1` in the native-runtime peer.
- State: the original process and pipe identities, one in-flight request,
  ingress prefix and epoch, and the ledger's terminal turn and read fence.
  The transport owns framed send/receive. The fixed ledger admits protocol
  records and the provider owner alone admits transfer and native effects.
- A new inbound frame invalidates the old fence before parsing. EOF, malformed
  records, refusal or timeout make the interval unusable. Cleanup uses only the
  owned process. No later event can restore the same failed interval.
- The preparation suite exercises same-process terminal/read fencing and
  refusal after foreign ingress with a constructed child. `owned_stdio_capture.py`
  has a separate inactive grant slot. Selection binds the current predecessor,
  exact child image, profile and nominated turn before launch. An exclusive
  attempt file prevents replay. The capture deadline remains a veto through
  the existing C02 interval, and the independent issuer owns publication.
- The grant binds the runner template after replacing its one selected grant
  literal with `None`. The capture binds the actual held runner bytes only
  after this check. Hashing the selected runner inside its grant would create
  a circular dependency. Both checks precede the first launch attempt.
- The unselected launch refusal is verified. The selected real capture driver,
  native terminal record and actual correction remain unproved.

## DG18-SUSTAINED-CUSTODY

- Scope and owners. The prospective OR startup driver owns the bounded
  launch. The original producer owns its pipes. The selected provider owns
  interval transfer. Only the claim owner can consume a fresh rotation input.
  These are separate transitions on one process, thread and subject.
- Startup does not grant ongoing operation. In
  `source-peers/native-runtime/prospective-or/owned_stdio_or_start.py`,
  `open_owned_or_stage_a_v1` keeps the expiry watchdog active across its
  yield (at most 600 seconds) and closes on exit. A separate model decision
  alone cannot extend this lifetime. The prospective `owned_stdio_loop.py`
  limits each caller wait checked by `_budget` to 30 seconds and the
  cumulative wire prefix to 2 MiB. Its reader can remain blocked after a
  caller timeout. Neither bound is a native compaction trigger.
- The initial transfer in the native peer's
  `bounded_source_owner.py::transfer_live_interval_v1` checks REQUIRED,
  UNSATISFIED on the current session twice before switching ledgers.
  `initial_transfer_and_open_v1` resumes on the same pipes, reads the
  thread, checks pre-OPEN again and verifies the canonical OPEN after CAS.
  Its successful transport state is `OPEN_VERIFIED`. Reconcile uncertain
  OPEN effects through the route owner before considering further work.
- The prospective loop's `verify_selected_window_v2` admits
  `SELECTED_RESUMED`, `FRESH_RESUMED` and `OPEN_VERIFIED`. The initial driver's
  verified OPEN can therefore reach the existing observation arm hook without
  assigning a transport flag. The hook rereads the canonical episode through
  `_np_episode` on both sides of issuance, and the loop still checks the
  original and resumed source, thread, model and effective configuration.
  The actual arm refuses lifecycle intervals and outstanding transport work.
  Arming retains the nominated request; it does not send it or grant operation.
- The route owner emits `binding_digest` as `sha256:` followed by 64 lowercase
  hexadecimal characters. The prospective source's
  `_canonical_episode_sha256_v1` requires that exact ordinary string form and
  passes its unchanged hexadecimal suffix to the window issuer, reservation
  grant comparison and emitted `episode_binding_sha256`. Both current
  prospective reservation profiles use those existing hexadecimal fields.
  Bare, foreign, padded or malformed tags refuse. The full tagged canonical
  binding remains internal for repeated episode equality and currentness
  checks; the route schema and receiver validation are unchanged.
- The preparation fixture composes the actual initial driver, interval
  transfer, reply transitions, canonical OPEN lineage/read-fence validators
  and arm hook with constructed IO and issuer seams. It also checks failed
  OPEN readback, episode drift, resume/configuration drift and transport vetoes.
  A separate actual-issuer first-guard control receives that canonical digest.
  The window fixture exercises actual issuer, reservation and receiver
  composition with constructed held custody, request storage and measurement
  seams. These are offline controls, not native execution, token measurement
  or issuer authority.
  `FRESH_RESUMED` still requires another transfer from `C5_LIFECYCLE` with
  verified C5 terminal release, JOIN and child population. No writer of that
  stage was found in the tracked peer; the new readiness case does not supply it.
- The ordinary `OwnedStdioQuiescenceV1` ledger refuses a
  `contextCompaction` item outside a lifecycle interval. The prospective
  loop refuses to arm a window observation during a lifecycle interval.
  The historical fresh-canary ledger is separately scoped. A sustained
  work interval and subsequent fresh measurement therefore need a verified
  transfer that preserves occurrence identities, pending coverage and the
  original reader. This composition remains open.
- Failure and recovery. A timed-out send may have reached its consumer.
  Preserve the attempt and reconcile delivery without resending. The
  direct process can exit while a descendant retains stdout. The owner may
  still have a blocked reader. In the Windows diagnostic
  [Job harness](scripts/r0039-windows-job.py), terminal zero bounds the
  Job only. Containment following timeout retains incomplete status.
  See the [CP04 diagnosis](docs/integration/dg18-harness-qualification-20261203/CP04-CUSTODY-DIAGNOSIS.md)
  and [Windows receiving limits](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/329#issuecomment-7404594221).

## DG18-OR-INITIAL-STARTUP

- The prospective caller in `source-peers/native-runtime/prospective-or/owned_stdio_or_start.py`
  defaults to unselected. The managed route keeps its generation JOIN. An
  initial grant binds an actual typed v2 predecessor, absent pointer and marker,
  controller, invalidation state, receipt and complete pre-pointer guard digest.
  The pinned canonical reader checks both role hashes and native profiles,
  including Current phase. This check alone does not validate the full run root.
- On Windows, a new thread can report a path before any rollout exists.
  Only the distinct named initial effect permits the startup caller to name
  its own newly created thread once. The prospective source ledger requires
  arming, the fixed name, an empty result, the matching notification and a
  matching readback. The sole reader can observe the notification before or
  after the result. The caller waits under one deadline and still requires
  the physical path under the selected profile. An absent file is a refusal.
- The exclusive attempt marker precedes launch. Reconcile an interrupted
  attempt in place, including a possible persisted name even after refusal.
  Never repeat a spent operation. Startup confers no model, issuer, rotation
  or acceptance authority. See the stage controls in
  `fixtures/canonical-state-rotation/native_preparation_test.py`. The
  protected grant-to-rotation composition remains unqualified.

## DG18-OR-OWNED-OBSERVATION

- The selected prospective source owner arms the existing owned stdio reader
  only after the claim owner's one-shot preparation request has been received.
  The request retains the exact subject and population. Direct arming requires
  an actual matching active turn and fresh input state.
- For a separately authorized next turn, the source owner can retain the
  exact request and prepared subject before send. The sole reader installs
  observation at the first admitted turn identity from the notification or
  reply. A different request refuses before send. A different reply identity
  invalidates the interval. Arming alone sends nothing and grants no authority.
- The ledger admits exact raw counters, the later reported window and the
  matching terminal event from the same reader. Receipt clocks come from that
  reader. A later thread read must close the interval before the existing
  reservation can publish. The read fence is checked when attaching the
  reservation before publishing through the existing claim owner.
- A new request or ingress after the fence invalidates it, and the first-byte
  ingress guard signals any attached reservation before parsing. Transfer
  refuses while an observation exists. EOF, rejected frames and timeouts close
  the observation. The reservation reconciles its own exact effects and the
  preparation owner retains the cancellation handle.
- The constructed pipe controls exercise fast ingress, foreign turn and
  request refusal, and retained fences. The unselected-owner refusal exercises
  the selection guard. Authentic issuer, owned native usage and
  cost, and integrated package qualification remain open. The exact C02
  candidate and its selector are separate.

## LOCAL-WINDOWS-SHELL-DISCOVERY

- Source: `fixtures/controller-initialization/author_checkpoint.py`; the fixture
  discovers Bash on PATH, then inspects/activates a disposable test controller.
- Discovery and execution are separate states. Windows executable search can run
  System32's WSL launcher for a bare `bash` even when PATH discovery found Git Bash.
- Guard: execute the discovered absolute path for both fixture operations, before
  changing child working directory. Missing Bash refuses; it never authorizes a
  different interpreter or promotes a failed inspection into activation.
- Evidence: the original bare invocation returned Linux while PATH selected Git
  Bash; `tests/continuity-contract.test.sh` passed after the fixture used that path.
  This is local fixture qualification, not programme controller recovery.

## CI-FIXED-RUNTIME-IMAGE

- Sources: `.github/workflows/validate.yml`,
  `scripts/qualify-work-graph-c5-setup.py`, and
  `scripts/check-validation-registry.sh`.
- Requested runner label, actual image, interpreter availability, attempted
  provisioning, program entry and qualified prerequisites are separate states.
  A moving image alias can lose the fixed `/usr/bin/python3.12` prerequisite
  before any qualification program runs.
- Guard: the canonical validation job pins `ubuntu-24.04` while using that fixed
  interpreter. Existing observation/provision/receiving/finalization commands,
  privilege scope and timeouts remain unchanged. The actual image still needs
  the existing prerequisite observations; a label is not host qualification.
- Evidence: CI run 43324726224 selected Ubuntu26 and refused missing Python3.12
  before the scoped provisioning program. The registry's positive and negative
  workflow controls prevent this known label/runtime mismatch from recurring.
- Failure/recovery: retain the failed run; correct source and publish a reviewed
  increment through the same guarded route. No manual campaign or privilege
  broadening follows from this source correction.

## CI-PREREQUISITE-RECEIVING-OUTCOME

- Sources: `.github/workflows/validate.yml` and `hosted_current_owner` in
  `scripts/qualify-work-graph-c5-setup.py`.
- Step conclusion, process exit, structured observation, current source binding
  and prerequisite qualification are independent dimensions. `continue-on-error`
  can leave a successful step conclusion after the receiving program exits one.
- CI680 did that when the selected current loader was absent from the held-source
  pin table. The step label did not qualify the prerequisite; the refusal and
  subsequent composite test failures remain evidence.
- Guard: receive the actual process result and scoped observation against exact
  source pins before claiming qualification. Missing/stale source refuses; source
  repair does not authorize a manual privileged retry or a broader host profile.
- `test_hosted_current_reader_loads_actual_source_without_dispatch` in
  `tests/composite-source-cases.py` loads the actual current source while forbidding
  producer dispatch. A stale loader pin fails this canonical regression even when
  the observational workflow step continues after an error.
- The retained-policy finalizer is read/record only. Its success is a snapshot of
  retained policy and receipt state, not policy removal or physical VM disposal.

## C5-EXPLICIT-CURRENT-VERSUS-FROZEN-SOURCE

- Sources: `scripts/load-work-graph-c5-executor.py`,
  `scripts/qualify-work-graph-c5-setup.py`, and
  `tests/c5-selected-source-fixture.py`; exact retained compiler identity lives in
  `test-support/r5-continuity-compiler-history/MANIFEST.json`.
- Logical revision, physical source member, executed loader bytes, captured
  compiler, producer/payload census and native admission are separate dimensions.
  An unchanged historical tuple cannot acquire current compiler bytes merely
  because both occupied the same repository path at different times.
- The C5 source owners define exact selection; Root receives and publishes the
  reviewed source. The held loader pin selects V9 with its current compiler.
  Frozen V3-V8 tuples retain their original compiler through explicit physical
  history. V3/V4 fixture logical inputs use that same frozen compiler.
- Unknown, mixed, drifted or wrong-profile inputs refuse. Capture and closing
  identity/hash checks remain required; no hash search or current/historical
  wildcard is introduced. Repair uses a separate source revision and preserves
  old tuples and failures; source receiving never grants native dispatch.
- Successors (proposed candidate, not adopted): V10
  (`R5_BUDGET5_BUILDER_SOURCE_REVISION`) names the actual package builder
  through its own base member; V9 keeps its original base. V11
  (`R5_DG17_OWNER_TEMPORARY_SOURCE_REVISION`) differs from V10 only in the
  compiler pin and is what the held loader pin now selects. V9 and V10 keep the
  8754 compiler through the explicit member in
  `test-support/r5-dg17-composed-compiler-history/` (its `MANIFEST.json` also
  fixes the V1-V10 tables). Dimensions: revision / compiler pin / physical
  compiler member / held loader pair. Current compiler bytes at the retained
  member, retained bytes at the current path, and a V10 loader facing the
  current compiler all refuse; none is searched for or substituted.
- `tests/c5-current-source-receiving.py`, invoked by the canonical composite
  test, covers current/frozen loading, captured and fresh drift refusal, exact
  producer/payload rejection and preservation of prior pin/revision tables.
  These source controls do not qualify original C5 execution or JOIN.

- Budget revision 6 adds the V30 source selector. V29 retains its original
  builder. V30 pins the revision 6 builder and preserves V29's runtime and
  provider selections. A source receipt alone does not qualify execution.

- V31 binds the builder that materializes the route reference for C02 and
  prospective OR. V30 keeps its original builder. The source receiving test
  checks adjacent builder substitutions. A valid fingerprint supplies no
  host activation, obligation satisfaction or execution authority.

- SSS V36 derives from V31 and binds the package source-link correction through
  its own base/execution selectors and exact held-loader pair. It preserves
  V31 and earlier tuples, runtime/provider policies and native constraints.
  The source-only test receives immutable V31 loader/builder bytes and refuses
  current/frozen builder substitution in both directions. V32–V35 belong to
  concurrent DG18 work and are not imported by this SSS tuple. Later composition
  must bind its actual combined bytes; source receiving grants no C5 execution.

- BWP V37 (`R5_BWP_UNRESOLVED_SOURCE_REVISION`) derives the exact SSS V36
  selection and changes only the current completion/compiler source pins. Its
  own held-loader pair selects those bytes; all SSS base, execution, provider,
  producer and directory-validation policies remain unchanged. V36 and earlier
  declarations stay frozen. Historical controls receive exact pre-BWP donor
  bytes; independently mixed compiler/completion and held-loader drift refuse.
  Canonical47612042376's original stale-member failure remains evidence. Source
  receiving supplies no provider, original C5, JOIN or native admission credit.

- Trifecta V38 (`R5_TRIFECTA_METADATA_SOURCE_REVISION`) derives V37 and binds
  the metadata-admission builder and release wrapper through new base/execution
  selectors and its own held-loader pair. V37's other source, runtime, provider
  and directory-validation policies are unchanged. V36/V37 and earlier tuples
  keep their exact selections and producer bytes in test fixtures; independent
  builder/wrapper substitutions in both directions and captured/held-source
  drift refuse. This is source preparation only; AMA final delivery, canonical
  qualification and independent receiving remain separate gates.

## FINITE-REGISTRY-HISTORICAL-INPUTS

- Sources: `tests/work-graph-historical-fixture.py`,
  `tests/work-graph-historical-fixture-cases.py`, and
  `tests/work-graph-finite-batch-cases.py`; original pins remain owned by
  `scripts/qualify-work-graph-finite-leaf.py`.
- Current checker/wrapper bytes, a frozen profile's required hashes, explicit
  retained specimens, fixture construction, acquisition and live execution are
  separate states. CI681 exposed formerly identical paths after the current CI
  image guard changed the checker and wrapper.
- Root owns this fixture repair. The supplemental catalog retains exact
  `cbb616cc` preimages for both registry files. Only fixture construction selects
  them; acquisition never repairs a subject or accepts current substitution.
  Historical image assertions use the original contract, not current path bytes.
- The [closure fixture reader](tests/retained_history_fixture.py) authenticates
  exact donor additions omitted from the release tree. A missing committed
  archive, path mismatch or digest mismatch fails fixture construction. It
  writes only to test scratch, retaining the original tested profile and mode.
- The closed changed-profile census includes the registry wrapper. Source controls
  require its positive snapshot and reject current substitutions before runtime,
  dispatch or receipts; same-size retained-specimen corruption also refuses.
- Original contracts and the original117 manifest remain unchanged. Source
  regression checks grant no historical bank replay or original live-leaf credit;
  the corresponding live assertions remain separately unexecuted here.

## G2-REPORT-SLOT-POPULATION

- Scope: DG16 full-G2 candidate (`qualification/dg16-r5-full-g2/`) on frozen product
  `e76a07b2`. One declared profile, `REPORT_SLOTS.json`, against the unittest reports
  that the frozen registry actually writes to stderr in each route.
- Sources: `scripts/verify-package.sh` (91 `bash tests/*.test.sh` lines) -> each wrapper
  -> every program ending in `unittest.main` or `TextTestRunner`; receiver
  `full_output_relation.report_elapsed_relation`, called on the whole stderr of the
  legacy and the DAG route by `full_relation.whole_projection`.
- Dimensions: declared slots (static derivation) / emitted framed reports (runtime) /
  timer lines / per-slot test count, order and identities. They are independent: a
  correct per-slot profile still refuses when the two populations differ by one.
- Guard: `len(reports) == len(slots) == timer lines`, else `REPORT_SLOT_MULTIPLICITY`,
  before any per-slot check. It refuses only at receiving, after both legs have run.
- Observed (static, 2026-11-13): `verify-package.sh:762` runs
  `tests/eval-harness.test.sh`; its line 14 runs `eval/test_process_identity.py`
  (`unittest.main(verbosity=2)`, 11 tests, stderr not redirected). The profile declared
  110 slots / 2057 tests and no `eval/` member in `source_closure`. Of 119 emitters
  outside `test-support/`, this was the only undeclared one named by a wrapper.
- Populations: 110 / 2057 is the original derivation and stays in historical records.
  111 / 2068 is the corrected current population (owner-approved), with the new slot
  at ordinal 80. The literals also live in `full_relation.py`, `POLICY.json` and
  `receiver/BINDING_TEMPLATE.json`.
- Retained exception: `CAPTURE_DIAGNOSTIC_CATALOG.json` belongs to the witnessed
  transport component and was left byte-identical. Its `report_slots_sha256` names the
  110-slot profile and no source reads it; failure diagnostics lack the 11 added
  identities and index slots 80 and above one too low.
- Unknown: the cause of G212 (run 43169134057) `REPORT_SLOT_MULTIPLICITY`. Its stream
  was not retained; the recorded private-message digest is the hash of the code string.
  This entry describes current source and does not explain that run.
- Hypothesis, not observed: no actual stream has yet shown 111 reports in either route.
- Gap: no automated emitter census exists. The derivation is hand-maintained, so any
  wrapper or `eval/` change that adds, removes or redirects a unittest program can
  break the equality silently until a full run. Evidence of the manual census and the
  fixture control is in the review return (`g2_emitter_reach`, `g2_slot_RED_GREEN`).
- Failure/recovery: a refusal here cannot be repaired in place. Correct the profile and
  its literals, re-pin (see G2-CANDIDATE-PIN-FIXPOINT), reseal and re-review before
  another pair. Never infer a missing count from a later run.

## G2-CANDIDATE-PIN-FIXPOINT

- Scope: plain SHA-256 file pins among the 63-member full-G2 candidate. No generator
  owns them; each correction so far was propagated by its author.
- Sources and edges: `REPORT_SLOTS.json` -> `RELATION_INPUTS.json` (digest and bytes)
  -> `POLICY.json` (`receiver_inputs_sha256`; `full_receiver_sha256` for
  `full_relation.py`) -> `pair_driver.py` (`POLICY_SHA`, `RELATION_INPUTS_SHA`,
  `FULL_RELATION_SHA`) -> `run.py` (`PAIR_DRIVER_SHA` and the same three) ->
  `.github/workflows/dg16-r5-full-g2.yml` (20 `run.py` pins) -> `receiver/BINDING_TEMPLATE.json`
  and `receiver/ROOT_BINDING_TEMPLATE.json`.
- Dimensions: member bytes / every pin literal naming that member. A member can be
  correct while a host still names an earlier body of it.
- Invariant: for every pair where the base host held the digest of the base member, the
  final host holds the digest of the final member. The graph is acyclic, so a fixpoint
  exists.
- Transition rule: after any member edit, replace every digest that member has ever had
  (base and each intermediate) by the digest of its final bytes, in every other text
  member, and repeat until nothing changes. Replacing only the base digest is wrong:
  hosts re-pinned in an earlier round keep an intermediate that later rounds no longer
  recognise.
- Guards at run time: `run.py` (`PAIR_DRIVER_DIGEST_REFUSED`), `pair_driver.py`
  (`FULL_POLICY_OR_INPUT_BINDING`, which also requires the policy and input files to be
  byte-equal to their canonical encoding), and the workflow adapter pins. They refuse a
  stale pin before either leg, so the failure is early but costs the single-use ref.
- Named exceptions: `SEAL.json` is the Root seal over the candidate and is reissued,
  never rewritten by propagation. The `report_slots_sha256` field of
  `CAPTURE_DIAGNOSTIC_CATALOG.json` is retained provenance (see G2-REPORT-SLOT-POPULATION).
- Retained finding OG2-1 (2026-11-13): the first 111-slot patch pinned six members to
  intermediate bodies and would have refused its own pins. Opus found it by review; the
  re-pinned set converged in four rounds and changed only 64-hex literals.
- Verification: the review tools `pinforward.py` (every base pin forwarded to the final
  digest) and `newliterals.py` (a census of new digests), kept with the Opus return.
  The latter's two reported external digests were independently matched to the actual
  product's `eval/reconcile.py` and `eval/test_process_identity.py`; its raw two-item
  failure is not relabelled as a pass. Neither tool is in the repository. Unknown: whether any pin of
  these members exists in a non-plain form (normalized or AST digest). None was found.
- Failure/recovery: a failed check holds the candidate. Re-run propagation from the
  immutable base plus the semantic edit; do not hand-edit single literals.

## G2-SEALED-RECEIVER-AND-LIVE-OUTPUT

- Scope/owner: Root's full-G2 public receiver installation and live/terminal
  acquisition. The maintained owners are `root_operator.py:OperationalSession`,
  `public_operator_v2.py:control_source`, and
  `prepare_live_control.py:verify_seal` in the DG16 receiving source.
- Dimensions: the seven immutable receiver files and seal; runtime output root;
  per-role write-once journal; actual acquisition; independent live review;
  later Root control preparation. Source verification alone proves no live step.
- Original guards: each role requires a fresh journal directory; the later
  control consumer requires the receiver directory's complete file population
  to equal its sealed members plus `SEAL.json`.
- Invariant: runtime output must be disjoint from the sealed receiver source.
  If `receiver_output_root` names that source directory, successful acquisition
  writes `live/*` beneath it and necessarily causes the later seal check to fail.
- Observed source defect: an unlaunched successor binding selected the same
  directory for both roles. It was retained unchanged; no native effect or
  original acceptance is attributed to that binding.
- Correction: a fresh binding uses a separate `public-acquisition` sibling for
  role outputs. The hosted source, report profile, recipient and witnessed
  component are unaffected. Refresh only the local runtime, composition,
  receiver and dependent operator bindings and their independent receiving.
- Failure/recovery: preserve the defective sealed view and any actual effects;
  never ignore extra seal members, move a live journal, or replay an uncertain
  role to make a source check pass. Current operation records own the actual
  paths, review identities and effect state.

## DG16-TOOL-RESULT-AND-NATIVE-LOG-PROJECTION

- Scope/owners: Root's first-party GitHub calls, the actual returned tool value,
  the native `McpToolCall` event projection, and the selected receiving protocol.
  `root_native_history.py:receive` requires the complete original byte count and
  digest; the G1 framed role retains actual complete results supplied by Root.
- Independent dimensions: call completion; complete returned value; native-log
  representation; authenticated custody; receiver disposition. A completed call
  does not establish that its native-log projection contains the complete value.
- Observed boundary: a G124 workflow response was 80,067 bytes, while its native
  log contained a 65,521-byte text projection without `structuredContent`.
  The strict history reader refused the mismatch. Root retained the complete
  actual first-party response directly, and the original G1 framed role received
  its exact bytes; the truncated log was not credited as complete history.
- Relevant control: the exact G213 workflow response was 49,617 bytes and matched
  its complete native event. This is evidence for that response, not a universal
  transport limit or a promise about future source changes.
- Invariants: never reconstruct missing native bytes, substitute a text projection
  for the original result, or infer authenticity from matching labels. Preserve
  the selected protocol's actual provenance requirements. G2's exact history
  comparison remains unchanged; incomplete history must still refuse.
- Failure/recovery: reconcile the actual call and retained carriers before any
  further operation. Ordinary read-only preflight observations and protected
  one-shot role effects are distinct; a lost protected frame is not replayable.

## DG17-PHASE-REENTRY-OWNER

- Scope: ordinary legacy claimed runs. The repo-local `scripts/work-graph-reentry.py`
  owns selective reopening of the roadmap and affected phase records. The
  existing claim owner retains control of the receipt and invalidation.
- The current STATE binds the complete completed-phase input baseline. The
  receiver compares actual input changes and rederives the exact compiler
  projection before acquiring its writer lock or changing the run. Foreign or
  changed projections refuse before plan effects.
- The admitted writer rechecks claim, inputs and current receipt, preserves
  exact preimages, and invalidates continuity before changing the selected
  plan. It reopens only affected rows. The old receipt cannot dispatch work.
- An interruption after invalidation keeps dispatch unavailable and preserves
  the transaction record. Inspect exact prior/current phases before any owner
  recovery. No automatic retry or native effect authorization.

## DG17-PINNED-STRUCTURAL-WORKFLOW

- Scope and decision owner: GitHub Actions push routing for
  [DG17 structural qualification](.github/workflows/dg17-structural.yml).
  Only that workstream's authorized writer changes the workflow and product pin.
- A workflow source revision and its explicit product commit/tree are
  independent. The runner checks out the pin and refuses on identity drift
  before tests. Completing a job supplies evidence only for that tested product.
- Former routing accepted changes to source, tests or the runner without
  changing the product pin. Such a push could have rerun the frozen subject
  instead of qualifying the changed source.
- The branch-specific push filter now requires a workflow file change.
  Review the product pin and authorized scope before such a publication.
  Approved runs remain tied to their original provider run and product.
  An unknown invocation requires provider readback before another attempt.

## DG17-ANDON-DISPATCH-READINESS

- Scope: the full run-root check before governor dispatch. The authoritative
  phase status and Andon rows are in the selected STATE. A validator result
  supplies a structural guard. The governor and scheduler decide dispatch.
- Readiness and occurrence resolution are independent. The latest applicable
  row for the same occurrence, phase and abnormality class decides resolution.
  Full validation reads Phase and Status together from one Current phase record.
  Duplicate sections or fields refuse. The unclaimed legacy status-only shape
  remains inspectable in a non-ready state.
  Structural checks and readiness share one plain Andon log section and one
  supported table. Decorated, duplicate and misplaced sections or tables refuse.
  Full validation requires unique positive row IDs before resolving Andon rows.
  Repeated occurrences can share an Occ identity across distinct row IDs.
  Terminal closure and audited handoff consume current rows from that section.
  Blank lines and indentation do not hide outcomes, and superseded or
  out-of-section rows cannot supply current handoff evidence.
  An unresolved current-phase row or phase-less interruption refuses readiness.
  A blocked run remains inspectable and a separate numeric phase still follows
  its normal dependency and authority checks.
- N07 reproduced a false accept on f43dddd0. The existing run-root validation
  suite checks current, wrong-class, phase-less, blocked, resolved and
  independent-phase inputs. A separate original arm still needs to observe
  the failure producer and the governor's visible-signal behavior.
- The prospective validator bytes must join the Stop route, DG18 initializer
  and DG16 readers before a shared freeze. Preserve all historical tuples.

## DG17-M11-RETURN-OWNER

- Scope and authority: the [route transaction owner](source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py)
  authenticates governed Andon returns. The controller's trusted receiver
  broker owns route writes and provisions the intended destination before OPEN.
  The packet producer receives public routing and packet bytes only.
- The trusted provisioning entry resolves the expected destination account
  through Linux, validates the listener, and creates an exact transaction policy
  in owner-only Git custody. OPEN binds controller, transaction, role, UID/GID,
  socket path and inode and generates a fresh binary challenge. The host broker
  passes the accepted Unix socket to RETURN and COMPLETE. The actual route
  receiver checks Linux `SO_PEERCRED` before reading the proposed return. The
  correct endpoint attests the phase and exact bytes with a bounded challenge
  reply before CAS. OPEN, RETURNED and SATISFIED retain that exact destination.
  Packet/return identity, destination authentication, governor disposition and
  original programme acceptance are separate facts.
- Missing or mismatched endpoint evidence leaves the current ref unchanged. Legacy
  OPEN and RETURNED remain inspectable and require owner reconciliation without
  rebinding or replay. Legacy SATISFIED remains readable and cannot grant fresh
  advancement or replay authorization. A new attempt requires reconciliation of
  prior effects plus separately authorised fresh entry and provisioning.
  Direct cord-pull uses its existing actual-caller transport. Non-Linux
  governed Andon launch fails closed. Native broker custody and original
  ownership behaviour require separate observation.

## DG17-PHASE-OUTPUT-ADMISSION

- Scope: a governing proposed DONE record with an explicit literal-output
  requirement in a mandatory command. [Phase protocol](skills/implementaudit/templates/PROTOCOL.md)
  defines the expected line and capture. The existing full run-root validator
  reads the capture through descriptor-bound custody and checks the complete line.
- Executed proof, captured bytes and phase acceptance are distinct. A failed
  or absent capture refuses. The governor withholds the governing phase write
  until the proposal validates. The checker supplies no lifecycle authority.
- M03's retained failed Smoke B discriminates the typed gate and its
  requirement-only mutant. Legacy capture-only rows keep their earlier check.

## DG17-PRE-STOP-INTERRUPT-ROUTING

- The actual detector exit, caller loop and ensuing interruption are distinct.
  [The governor](skills/implementaudit/SKILL.md) calls the read-only
  `repo-state.sh interrupt-after-check` owner before emitting Andon.
- A nonzero observed exit routes L1, L2, L3 or L5 to L4. Zero returns the
  caller loop. A malformed input or missing result holds work. The route
  grants no execution, lifecycle or publication authority.
- The existing repo-state suite checks the four entries and refusal shapes.
  M01/N06 use retained real detector results to discriminate removal of the
  L2 edge and restriction to L3 only. No mutant decision was consumed.


## DG17-5S-CHANGE-CENSUS

- The 5S census reads three independently relevant snapshots: committed HEAD,
  the staged index and the working tree, all against the declared baseline.
  The corresponding state authorities are Git objects, the index and the
  filesystem. The governor reviews the output before deciding whether any
  observed artifact is in scope for cleanup. The read-only census grants no
  cleanup or mutation authority.
- A later layer can exactly restore baseline bytes while an earlier layer
  still differs. Frozen b30 omitted both the masked path and staged content
  from the normal [repo-state owner](skills/implementaudit/scripts/repo-state.sh).
  The successor inspects earlier layers without changing files or the index.
  The [existing repo-state suite](tests/repo-state.test.sh) covers staged and
  committed masking, including a path with spaces, and retains run-root
  exclusions. Requalify affected 5S consumers on the joined candidate before
  inferring terminal T7 coverage.

- The frozen V19 text check independently exposed a second gap. A raw
  prefix filter discarded valid added content beginning with two plus signs.
  The successor distinguishes file headers from addition lines by the
  unified-diff hunk state. The named test preserves both prefix increment
  and ordinary addition while excluding a later file header.

- The cold successor exposed color-dependent parsing, hidden Git acquisition
  failures and merged line boundaries between untracked files. Both census
  commands now publish only after successful acquisition. Added-line
  parsing uses uncolored unified hunks, then emits each untracked text
  file's lines independently. The named controls distinguish a successful
  empty census from an explicit failure and an unterminated input line.

- The cold rename and scratch cases further require raw path membership
  before display. Both endpoints participate independently. The added-line
  census excludes its own physically resolved scratch subtree from
  untracked text intake, including when TMPDIR is inside the worktree.

- A visible symbolic link is path evidence. Added-lines classifies the link
  before regular-file content intake, so unchanged referent bytes do not
  become additions. The named control pairs a link with a regular text file.

## DG16-PORTABLE-COMPLETION-INTERRUPTION

- Scope and owner: the repository [portable completion consumer](scripts/work-graph-completion.py) issues and consumes frontier objects in one live process. The [source graph compiler](skills/implementaudit/scripts/compile-work-graph.py) derives the source event, subject and campaign scope. Native host events and effect custody have separate owners.
- Dimensions: original issuance identity, current closed source observation, affected subject, retained fence, pending result custody and journal acceptance. A source observation alone does not commit a result.
- Guard and transition: a newly observed `INTERRUPTION` fences older issued results for that subject in the same campaign, root and original scope after source, compiler and journal readback close. The live consumer retains the fence across later events. An outstanding independent result can still be accepted through its original issuance. A newly recomputed issuance has its own graph and event identity.
- Failure and recovery: invalid source readback cannot establish a fence. A fenced result cannot change the journal. Pending custody continues to hold the subject and cannot be released by the interruption. No interruption history unavailable to this consumer is inferred. A new consumer cannot adopt in-memory issuances from a predecessor. Dead stale issuances retain the existing bounded lifetime of the portable consumer.
- Control: the interruption tests in [`work-graph-completion-cases.py`](tests/work-graph-completion-cases.py) exercise the affected and unaffected subjects, later event replacement, original scope and pending custody. Host L4 actuation and C5 execution remain separate. The BWP V37 hosted source successor selects the current completion/compiler through its own held-loader pair; frozen historical tuples retain their prior bytes and refuse mixed current members.

### DG16 native archive JOIN

The [reader](scripts/native-join-completion.py) owns one cohort in one
operator process. Native continuity and the selected worker set guard
dispatch. A terminal return, its acceptance, the whole JOIN and the
read-back scratch manifest are separate transitions. Missing members leave
the original frontier intact. Duplicate, stale and foreign records cannot
advance it. Interrupted attempts retain their evidence. The operator must
never reconstruct live custody from those files or reissue a consumed run.
[Offline controls](tests/native-join-completion-cases.py) use a constructed
graph. Native campaign evidence belongs to issue #209.
