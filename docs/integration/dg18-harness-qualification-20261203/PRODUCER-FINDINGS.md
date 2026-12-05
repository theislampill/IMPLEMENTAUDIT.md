# DG18 producer inspection — PARTIAL

Scope: read-only engineering inspection plus constructed offline controls on
commit `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d`, tree
`247c7c898fd017798373f571a1d1510be21334e8`. No native producer admission,
acceptance, currentness, release or closure is established. The reviewed original
checkout was not edited by this lane. A separately authorized CP06 candidate is
held in a scratch clone; integration and exact-source review remain pending.
No native inference, protected profile, credentials, remote
inference, commit, push or external publication was used.

## Findings requiring an engineering disposition

### P1. The current receiver accepts a future reported-window wall receipt

**Observed RED, fixture/offline only.** The unchanged current
`skills/implementaudit/scripts/claim-run-rotation.py::_validate_native_revision_v1`
accepted a constructed otherwise-current source whose
`reported_window.received_at_unix_ms` was **60,000 ms after the receiver's current
wall clock**. The exact raw-response receipt and reported-window monotonic
receipt remained current. An otherwise identical control passed first.

Reproduce with `python3 -B producer_adverse_controls.py` from the evidence
directory. The independent test owner and physical-process checks are stubbed
only in this fixture; no stub is installed into production. See
`producer-adverse-baseline.log` and `producer-adverse-results.json`:
`test_future_reported_window_wall_time_must_be_refused` fails because the receiver
does not refuse the changed field. The test does not change usage counts,
context capacity, thresholds, source bytes or source tokens.

**Cause and owner.** `canonical_rotation_inputs.py::validate_reported_window_v1`
(core lines 121–138) requires the reported wall time to be no earlier than the
raw exact receipt. It is a structural/order validator and has no upper wall-time
comparison. The current claim receiver (lines 2395–2410) checks current grant
time, exact-response wall age, observed monotonic age, and reported-window
monotonic ordering, but omits reported-window wall time versus `now_wall`.
The whole receiver function is byte-identical in the retained native peer
(peer lines 2259–2317). This does not make the peer the current repair owner.

**Requirement and impact.** Issue 215's additional requirement 1 explicitly
requires unknown/stale/future observation failure behavior. The module's live
`NativeInputState.observe` itself rejects future callback clocks; the durable
current receiver should not weaken that check when restoring the same records.
This is a temporal consistency gap, not a demonstrated bypass of native source
selection, grant authentication, receipt authority or the rotation threshold.
The raw usage and computed health are unchanged by this counterexample.

**Smallest adequate prospective action (CP06).** At the current claim receiver, require
the reported-window wall receipt not to exceed the already sampled `now_wall`,
and retain a positive control plus this one-field adverse control. Keep the
historical structural parser free of a new freshness requirement. The principal
executor is already changing this receiver for R2 transfer/restoration, so the
recommended action is to hand over the counterexample and test rather than
publish a competing producer implementation. The root integrator subsequently
authorized the narrowly bounded v1 repair in an isolated scratch clone. Its
two-file patch is `CP06.patch`, SHA-256
`ce323f83e1388cb03dafe90e4838fee096cbcd2fba4ed2e7160afd5697912abf`.
The test first failed at `now + 1 ms` and `now + 60,000 ms`, then passed after the
upper wall-time comparison was added. `now - 1 ms` and `now` remain accepted;
six controls preserve stale/future raw receipts and window clock ordering.
The structural historical parser is called unchanged in the positive control.
Any integration still needs normal source-pin, independent review and package
closure. **CP06 is not closed.** Do not blanket-edit the retained peer:
its input module is explicitly marked
`RETAINED_EXACT_PEER_DEPENDENCY_NO_NEW_NATIVE_ADMISSION`.

### P2. Process-only close is bounded but cannot finish when a descendant retains stdout

**Observed limitation, constructed Python-process harness only.** With the real
published prospective `OwnedStdioLoop` and ledger, an ordinary child stopped in
0.0012 s; a child that ignored SIGTERM was killed and reaped in 0.3016 s. Both
reader/writer threads stopped and both pipe wrappers closed under a 0.6 s bound.

For a child with a descendant retaining stdout, `close` raised
`TimeoutError("owned stdio worker did not stop")` at 0.6002 s. The direct child
had exited, but the reader remained blocked, both wrappers remained open, and
the descendant remained alive. The harness subsequently killed only the
dedicated process group it had created and joined/closed the resources.
All controlled process groups were cleaned by the harness.

**Cause and owner.** The source closes only its direct `Popen` process, joins the
reader, and closes the pipe wrappers only after both joins succeed
(`source-peers/native-runtime/prospective-or/owned_stdio_loop.py`, lines 350–377).
The corresponding retained C02 transport has the same close sequence. The
actual prospective Windows startup uses `CREATE_NO_WINDOW`; no process-tree
custody is established by that flag or this harness.

**Disposition.** No indefinite hang in `close` was reproduced. Its bounded
failure is correctly visible and cannot be called complete teardown. This
does not identify the cause of the separate protected Claude probe 08 hang.
If native launch permits descendants that retain the pipes, its existing
process owner must prove an entitled containment/cleanup mechanism and test
that actual mechanism. Do not kill descendants merely by guessing ancestry,
add a new rotator, or imply that a POSIX fixture supplies Windows custody.

## Published architecture and unpublished overlap

The active canonical input module is a 524-line v1 configured-operational-budget
adapter. Its docstring and `HEALTH_SEMANTICS` explicitly distinguish configured
headroom from physical model capacity. Its ordinary binding admits pinned
Codex 0.153.4; a separate 0.166.0 emulated-provider canary has distinct labels.
The active `rotation_input_lease_v1` accepts an exact `NativeInputState`, and the
default physical receiver refuses absent source selection. A caller mapping or
successfully parsed record has no admission authority.

The prospective Codex source owner requires the existing preparation request,
exact subject/population and owned producer before arming observation. The
single stdio reader binds the actual turn, admits raw usage/window/terminal
events, and requires a later read fence. New ingress invalidates a held fence
before frame parsing; a bound reservation receives immediate cancellation.
The reservation and claim receiver retain their existing publication and
consumption ownership. These source controls do not grant a native issuer.

The published Claude compaction owner is an occurrence/pending-boundary owner;
it is not a Claude context-health reader. No published `claude_window_v2`,
`apiUsage`/category accounting, `rawMaxTokens`, or `WindowStateV2` implementation
was found in the inspected current owners. The supplied executor attachment
describes **unpublished** R2 work covering exactly those surfaces, including:

- Codex current-window raw/last correlation and physical capacity;
- Claude outbound user UUID, command queued/started/completed, exact echo,
  final API response and subsequent control-request identity;
- separate API-counter and host-category accounting, rejecting unknown reserve
  categories and post-terminal traffic;
- revision replacement for repeated control reads, compaction invalidation,
  live callback clocks, frozen readback and active-lease checks;
- producer payload transfer and claim-owner restored `WindowStateV2` checks.

The attachment ends with a new `guard_checks.py` RED around transferred leases.
Its earlier consumed-observation RED and subsequent recheck must remain
preserved. This lane did not reconstruct, duplicate or edit that unpublished
implementation.

In particular, the native occupancy **2,323** and API input including cache
**2,175** are not interchangeable quantities. Two controls returning 2,323 for
the same terminal/model call with different control IDs support repeatability
of those observations; they do not establish independent corroboration,
freshness, issuer entitlement or a production lease. The later revision must
supersede the earlier cutoff. The original disagreements and refusals retain
their original scope.

## Verification performed

All test evidence is offline/constructed unless explicitly identified otherwise.
The pinned OR rerun is recorded separately in `manifest.json`; the original
skip-only run is preserved.

| Existing suite | Observed result | Scope limit |
|---|---|---|
| `native_input_adapter_test.py` | 32 discovered, 31 passed, 1 skipped | Retained real native probe was not selected. |
| `native_preparation_test.py` | 55 discovered, 25 passed, 30 skipped | Actual Windows process/Event custody is unavailable in this Linux lane. |
| `native_or_rotation_test.py`, initial run | 11 skipped | Pinned tokenizer encoding was not yet selected. |
| `native_or_rotation_test.py`, pinned rerun | 11 passed | Constructed OR input with real pinned offline tokenizer; no native admission. |
| `producer_adverse_controls.py` | 4 run, 3 passed, 1 RED | Constructed receiver and Python child processes; no native host/grant. |
| CP06 boundary regression, unchanged source | 1 test, 2 failing subcases | Genuine RED at `now + 1` and `now + 60000` wall milliseconds. |
| CP06 boundary regression, scratch candidate | 1 passed | Includes just-before/at-now, temporal rejection controls and unchanged historical parsing. |
| `native_preparation_test.py`, scratch candidate | 56 discovered, 26 passed, 30 skipped | Windows custody remains unproved. |
| `native_input_adapter_test.py`, scratch candidate | 32 discovered, 31 passed, 1 skipped | Retained native probe remains unselected. |

The existing adapter controls cover default resolver refusal, source/subject
binding, foreign/duplicate/replayed responses, unknown events, missing windows,
stale/future exact receipts, grant withdrawal, nested/consumed leases, immediate
revocation during publication, and sticky UNKNOWN after uncertain effects.
Portable preparation controls cover inactive startup, nominated request/turn
substitution, fast ingress, read fences, retained scope and source bindings.
No skipped case was counted as passed.

## Native prerequisites that remain exact and open

1. Finish and independently receive the principal R2 source change, with exact
   producer, consumer, semantic-contract, host executable/version/model,
   effective configuration and tokenizer pins. Preserve the old calibrated and
   emulated-provider scopes instead of relabeling them physical-window proof.
2. Establish the authentic existing issuer/grant and its selected source owner,
   episode, activation, canonical subject and one-shot preparation. The
   observation must occur after the accepted preparation request and within the
   authentic bounded grant interval; caller JSON and matching hashes cannot
   supply that entitlement.
3. Establish the actual owned process/connection and continuous reader's
   request/response/terminal/control correlation. Carry live wall/monotonic
   receipt clocks, source cutoff/revision and complete frame census. Reject
   incomplete frames, changed session/model/config, stale/future receipts,
   unknown events, post-terminal context traffic, compaction and superseded
   cutoffs. Prove actual termination and cleanup under the native host owner.
4. Establish actual physical-window semantics for that host. For Claude,
   correlate the API counters separately and validate the host category
   accounting, including treatment of the auto-compaction reserve. Do not
   impose occupancy = API-input equality or import a Codex denominator.
5. Use one genuine current canonical subject with complete protected-state
   obligations and enough authentic removable history to satisfy **both**
   payoff minima. The frozen trigger is `bytes >= 131072 OR tokens >= 32768 OR
   actual-window remaining <= 2500 bp`; the frozen payoff is at least **32768
   bytes AND 8192 tokens**. The prior 11,157-byte pair cannot satisfy the byte
   payoff even if a health arm later fires. The separately reported oversized
   legacy subject does not acquire current-format entitlement by copying it.
6. Exercise the accepting existing `claim-run.sh --rotate-canonical-state`
   route on the eligible single subject with an authentic observation and
   grant. Retain publication/cancellation/UNKNOWN readback, exact refs and
   canonical-file effects. No detached parser or synthetic fixture result can
   supply that outcome.
7. Perform independent cold rehydration of the actual successor on the same
   subject, preserving the first accepted compaction's exact coverage, second
   uncovered boundary, mistaken reservation, original refusal, physical
   identities/cutoffs and acceptance witness. Retain TC06 readers/markers and
   TC11 historical scope/applicability distinctions. The prior cold export
   receipt remains narrower than a nonexistent rotated successor.

No new service, authority store, currentness writer, observer, rotator, threshold
override, synthetic volume, session reset or historical replay is proposed.

## Current versus retained source-pin impacts

The scratch candidate changes only the active claim receiver and its existing
`native_preparation_test.py` fixture. Active claim bytes change from **292218**
(`d7595f6f6c8f8fdad76c202b188c68ed8ccba60d49fb3ab8085650de629150f7`)
to **292295**
(`71e4655f3cf3dc9485c737f6a4ddc120b3596c10bb49b91e957b064b6d2d451c`).
The immediate paired loader in active `skills/implementaudit/scripts/claim-run.sh`
still pins the old byte count and digest. It must be updated by the integrator
before any runnable public-route claim; the resulting shell digest also changes.

Existing supported-source populations containing the old active pair include
`scripts/operational-evidence.py`, `scripts/work-graph-continuity-transport.py`,
and the route peer's `_R0039_RETAINED_PREDECESSOR_OWNERS_V1` in
`source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py`.
Any required new current-source entry must preserve the exact historical rows,
and any edited peer needs its current manifest bytes/digest refreshed. Generated
package inventories are rebuilt through their owner, not edited as source.

The native-runtime peer claim, its `claim-run.sh`, its retained input module,
`SOURCE_MANIFEST.json`, the prospective stdio transport and the Claude occurrence
owner are untouched. Their native admission and historical scope are not
expanded. `canonical_rotation_inputs.py` is unchanged, so its direct helper pin
does not change. No threshold, payoff, health-semantic or tokenizer pin changes.

Native kit premises are the existing authentic issuer and process custody, the
completed R2 integration, an eligible single subject, the unchanged trigger and
both payoffs, and the actual successor's independent cold receipt. The local
CP06 patch supplies none of those premises. The 30 Windows skips, original
native-probe skip, native pipeline unavailability and transport descendant
limitation remain in the evidence census.

## Evidence inventory

- `manifest.json`: PARTIAL runtime/test record and source subject.
- `native_input_adapter.log`, `native_preparation.log`: existing-suite originals.
- `native_or_rotation.log`: original skip-only outcome.
- `native_or_rotation_pinned.log`: separate tokenizer-equipped offline rerun.
- `producer_adverse_controls.py`: reproducible adverse harness.
- `producer-adverse-baseline.log`, `producer-adverse-results.json`: unchanged
  source RED and bounded lifecycle observations.
- `CP06.patch`, `CP06-patch-manifest.json`: two-file prospective candidate and
  exact before/after source descriptors.
- `CP06-red.log`, `CP06-green.log`, `CP06-verification.json`,
  `CP06-preparation-regression.log`, `CP06-input-regression.log`: preserved
  test-first and focused post-change evidence.

The final per-file hashes and any additional pinned OR result are maintained in
`manifest.json`. This report grants no acceptance or closure credit.


## Publication derivation

This public copy replaces the ephemeral task root with `<isolated-task>/`. Original author record SHA-256: `52d1dba5f930441222e007d48eaa8bb98caf23a72368d79b49fb18ed052b6e60`. Raw profile captures and native-looking fixture transcripts are retained outside the repository; the record claims only the declared constructed or controlled-provider scope. Later integration and review dispositions are recorded separately.
