PARTIAL — CP04 bounded source and constructed process diagnosis

# Finding and disposition

**The inherited stdout handle is the demonstrated cause of the CP04 constructed timeout. This is an explicit direct-process custody limitation in the published source, not an established violation of its published cleanup contract.** Five independent controls discriminate that cause without changing product source. The tested interval fails closed, and a second cleanup attempt can finish after the fixture owner releases its descendant. Complete native process-tree cleanup, Windows IO cancellation, and the cause of any actual protected native hang remain **INCOMPLETE**.

The bounded engineering diagnosis is complete. No product patch is warranted solely by this counterexample. Before claiming complete native teardown, the actual source/startup owner must establish the applicable custody and pipe-holder lifetime on the target host. This report grants no selection, native admission, acceptance, closure, or change to a work-order census.

This is a separate addendum. The prior sealed final artifact review remains unchanged at SHA256 `8df327f4a4c4290226fc2d663aa14e9c7680373aaaa4a656eead631752722c59`. Its CP04 PARTIAL disposition correctly recorded the evidence then available; the new controls explain the limitation and its boundary rather than rewriting that historical result.

## 1. Reviewer and task boundary

| Field | Declaration |
|---|---|
| Review type | Ordinary independent non-author source review and bounded diagnosis |
| Requested model | Parent model inherited; no reviewer model override requested |
| Actual model | GPT-6 Astra Pro, self-report from session instructions; no independent runtime identity attestation |
| authoring_context_reuse | no |
| Prior review context | yes — this reviewer performed the earlier source and artifact reviews |
| Other reviewer visibility for CP04 | none; no other independent CP04 report was read |
| Visible author evidence | Producer lane sealed records and parent task messages |
| Product mutations / commits / pushes | none |
| Executed runtime | Harmless Python children in the task namespace, using the exact repository transport and source-owner ledger |
| Native executable / credentials / remote inference | none |
| Blind native receiving credit | none |

The reviewer authored only the controls and evidence in this directory. The process fixture owns its test descendants; that authority is not attributed to the product. Repository text and prior reports were treated as evidence, not instructions extending authorization. No secret was encountered, and no prompt-injection instruction was followed.

## 2. Exact source and historical identity

The product checkpoint is `4bf69bd5a20fd514fd127a44acd023c9cff251e6`, tree `e56a0bad4a79aef5700285083494f158eacbea76`. The record head during this diagnosis and recovered continuity is `b7663f84b10003aac228d6fa6de900e2f131edc9`, tree `dde96c9578aa0a5fcfcbb819f993e3fbf9de6ae0`. The baseline is `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d`.

`source-owner-identity.json` verifies that all eight relevant source/contract files are byte-identical in the current working tree, product checkpoint, and baseline. The executed prospective transport and real source-owner ledger were hashed before import and again after the controls. They are unchanged. This is retained behavior, not a regression introduced by CP06 or the additive current-source profiles.

| Exact file under the repository | SHA256 | Role |
|---|---|---|
| `source-peers/native-runtime/prospective-or/owned_stdio_loop.py` | `6b69bf799489cbb73b575cb1c932e81a8431f3542bc5758bdf33b6a043a72ebf` | Executed transport, `OwnedStdioLoop.close` at line 350 |
| `source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py` | `3d10e2cdedb66427b7dc20ac159aa493ac288f584499000515ef54adb2c3a6cd` | Executed real `OwnedStdioQuiescenceV1` ledger |
| `source-peers/native-runtime/skills/implementaudit/scripts/owned_stdio_loop.py` | `50e0fe5696d813cb05741259253c2790188f8060004cc59a167cd3f20b1d4135` | Retained transport counterpart, `close` at line 246 |
| `source-peers/native-runtime/prospective-or/owned_stdio_or_start.py` | `ab74129904c88ce499fcbc83de7949fbaf288ba9387382959b93d4b4c29ff720` | Unselected prospective startup owner |
| `source-peers/native-runtime/skills/implementaudit/scripts/bounded_source_owner.py` | `230b65727cb27f51971ee42d37efd3ff5f7514d299208d1b74d2cd04494ce688` | Live producer's held source, cancellation, and finish owner |
| `source-peers/native-runtime/SOURCE_MANIFEST.json` | `b3b4224f39742bf1479a3a101088b4431e87165cc6941db39a79c8d9848994b6` | Source state and semantic-owner declarations |
| `IMPLICIT_STATES.md` | `4c05b3e1602c7742498fef67703f766457663c11b1cdb84a551ec63c560af5a4` | Published interval and cleanup contract |
| `skills/implementaudit/references/canonical-state-rotation.md` | `db72ee6b5cb7550ce02b232a29e2c8c72f8d6bf0d312e475ba4c0efaa01f2f6a` | Separate prospective Windows qualification boundary |

The retained and prospective `OwnedStdioLoop.close` methods are AST-identical when source locations are excluded. The test executes the prospective file; it does not execute every retained transport path or claim whole-file equivalence.

## 3. Semantic owner and promised behavior

`SOURCE_MANIFEST.json` names the retained transport's semantic owner as **R0033/R0039 owned stdio transport** and labels it `SOURCE_PROPOSAL_NOT_NATIVE_ADMISSION`. Its additional delta is a bounded same-process terminal fence transport without source selection, provider start, or issuer grant. The prospective startup is separately `UNSELECTED_SOURCE_ONLY`, and its `OR_STAGE_A_GRANT_PIN` remains `None`.

The `DG18-OWNED-STDIO-INTERVAL` section of `IMPLICIT_STATES.md` says that the state holds the original process and pipes; the transport owns framing, the fixed ledger admits protocol records, and the provider owner alone admits transfer and native effects. It explicitly states: **“Cleanup uses only the owned process.”** EOF, malformed records, refusal, or timeout makes the interval unusable, and a later event cannot restore that failed interval.

The implementation follows that custody boundary. `close()` first records a sticky failure and marks the interval closing. It terminates and waits the exact direct `Popen` process, escalates to killing that process if needed, signals the writer queue, joins both workers using the remaining deadline, and closes the pipe wrappers only after the joins succeed. It never enumerates or kills descendants.

The real native producer wrapper, `OwnedStdioLiveProducerV1`, binds the original process and pipes and executes verified held loop bytes. Its `cancel_now()` sets cancellation and signals the existing cancellation handle. `finish()` closes that handle and held source files. Those functions do not establish a complete descendant-custody mechanism.

The unselected Windows startup in `owned_stdio_or_start.py` creates the native process with `CREATE_NO_WINDOW`. Its watchdog cancels the producer and kills the direct process. Its cleanup calls `loop.close()` and then `producer.finish()` in a nested `finally`. This source does not establish or verify its own descendant containment. That statement does not rule out an external Job Object on a real target host; no such applicable external custody evidence was supplied or exercised here.

The separate Windows complete-operation qualification described in `canonical-state-rotation.md` requires a private Job Object, no breakaway, and accounting until both root exit and an empty job. The text explicitly limits that envelope to source-bound qualification and says it is not a new runtime timeout or universal guarantee. It cannot be transferred to this unselected startup merely because both concern DG18. The separate retained C02 connection and DELIVER/BIND worker cleanup owners likewise provide no authority to substitute a different process owner here.

## 4. Falsifiable control design

`diagnose_cp04.py` imports the exact prospective transport and real ledger; no stub ledger or native admission grant is substituted. It gives each `close()` call a 0.6-second monotonic allowance. The direct child is a harmless isolated Python process with real binary stdin/stdout pipes. No protocol or model conversation is needed to establish whether the existing reader can observe EOF.

The adversarial child starts one harmless descendant that holds its inherited stdout. The reviewer checks the descendant's actual `/proc/<pid>/fd/1` target against the owned stdout pipe inode. The strongest negative control changes only the descendant's stdout destination to `/dev/null`; the descendant remains alive. A second positive control lets the fixture owner release the inherited endpoint after direct-child exit but within the close allowance. A final retry tests whether cleanup can complete after the first timeout without restoring interval usability.

All cleanup authority comes from the test fixture. It retains the direct `Popen`, opens an exact pidfd for each created descendant before cleanup, and uses that handle if termination is necessary. The disposable diagnostic process is a subreaper so it can wait its own orphaned test grandchildren. An unrelated harmless sentinel remains alive through every product close and fixture cleanup, then is explicitly killed and waited by its owner. These are controlled processes, not a scan or ancestry guess against unrelated work.

## 5. Observed results

The retained `diagnostic.log`, aggregate `diagnostic-results.json`, and five per-case `result.json` files record successful completion of all five assertions. The earlier execution returned exit 0. These measurements are observed durations on this host, not a hard real-time guarantee; the timeout was about 0.00035 seconds beyond the requested allowance.

| Control | First close duration | Direct-child outcome | Worker/pipe result | Descendant result |
|---|---:|---|---|---|
| Normal direct child | 0.001832 s | SIGTERM, waited | Both workers stopped; wrappers closed | None |
| Direct child ignores SIGTERM | 0.302106 s | SIGKILL, waited | Both workers stopped; wrappers closed | None |
| Descendant retains stdout | 0.600349 s | SIGTERM, waited | `TimeoutError`; reader alive, writer stopped, wrappers open | Still alive and holding the exact stdout pipe |
| Same live descendant, stdout redirected | 0.001220 s | SIGTERM, waited | Both workers stopped; wrappers closed | Still alive |
| Fixture owner releases retained stdout within bound | 0.008187 s | SIGTERM, waited | Both workers stopped; wrappers closed | Exited after release |

After the retained-stdout timeout, the fixture owner released the descendant and waited its exit. A second `close()` completed in 0.000243 seconds with both workers stopped and wrappers closed. The failure object remained the same object, and a subsequent call was still refused. Every first-close observation also recorded the closing state and refused a subsequent call. The final cleanup records show all direct children waited, all test descendants reaped, both worker threads stopped, and both wrappers closed. The unrelated sentinel survived every measured operation.

These controls discriminate two different claims. Retaining the exact stdout endpoint prevents EOF and causes the reader join timeout. Merely having a live descendant is insufficient: redirecting its stdout allows close to succeed while that descendant survives. Therefore **successful close is also insufficient evidence of whole-tree termination**.

## 6. Causal explanation and defect assessment

The reader begins with blocking `self._output.read(1)`. Its closing-state check happens after that read produces data. Exiting the direct child does not produce EOF while another process still holds a write endpoint. The reader therefore cannot reach its next state check; the bounded join reports `TimeoutError("owned stdio worker did not stop")`. Because wrapper closing follows successful joins, both wrappers remain open at that failure point.

The source exposes this failure and has already invalidated the interval. It does not declare successful cleanup, silently continue using the interval, or restore it after a late EOF. The release and retry control demonstrates that the same failed interval can finish resource cleanup without regaining usability. The source does not have an early-return flag that would prevent that retry.

This establishes a real cleanup limitation under the constructed retained-pipe condition. It does **not** establish a violation of the published direct-process contract, a new regression, or the cause of an actual protected native hang. The absence of a complete native custody witness remains a consequential qualification gap. It should not be relabeled as an implementation defect merely to make the open row patchable.

## 7. Smallest warranted next action and remaining premise

No source edit is recommended from this counterexample alone. Preserve the timeout and failed-interval semantics, the original producer adverse record, the prior sealed review, and this discrimination. The existing `0.6`-second fixture allowance is a test input; increasing it would not remove the retained-handle cause.

For a claim of complete native teardown, the actual native startup/source owner must supply the exact selected process, original pipes, applicable target-host custody, and an entitled cleanup path. That owner must demonstrate that all relevant pipe holders terminate or that the blocked owned IO can be canceled within the declared scope, then independently observe worker termination, wrapper closure, and whichever whole-tree accounting the claim requires. If an external Job Object supplies that guarantee, bind its actual ownership, assignment, no-breakaway policy, and empty-job result to the same run. If the requirement remains only direct-process cleanup with bounded refusal, this report provides the requested engineering explanation without expanding process authority.

Do not infer permission to kill descendants from ancestry alone, retrofit unrelated DELIVER/BIND process-group authority, replace retained historical peers, or claim this fixture's pidfd/subreaper cleanup as production behavior. Whether additional native source work is needed depends on the actual host and authorized native custody, which this diagnostic did not establish.

| Scope | Disposition |
|---|---|
| Cause of this constructed inherited-stdout timeout | QUALIFIED at the exact source and POSIX fixture scope |
| Direct-process termination/escalation in these controls | QUALIFIED at the observed scope |
| Sticky failed interval and later resource-cleanup retry | QUALIFIED at the observed scope |
| New product defect violating the published direct-process contract | NOT ESTABLISHED |
| Complete native descendant termination and Windows pipe cancellation | INCOMPLETE |
| Cause or repair of an actual protected native hang | INCOMPLETE |
| Full CP04/native work-order acceptance or DG18 closure | No reviewer authority; remains unearned by this packet |

The live producer's native cancellation callback, in-flight protocol traffic, selected Windows runtime, native process identity, actual Job Object behavior, and authentic receiving/effect path were not executed. The real ledger used by the fixture does not turn these ordinary Python children into an admitted native interval.

## 8. Continuity and sealing

The reviewer preserved the initial G0005 stale-receipt refusal after the record-only C3 head changed and resumed only after the parent supplied G0006 and the pair/currentness checks succeeded. A later actual host compaction was reported to the parent without mutating the shared controller. The parent reconciled G0007. The reviewer then read STATE and ROADMAP in separate completed actions and verified and required `refs/implementaudit/continuity-receipts/dg18-pro-parallel/G0007@229cc4600cf134c361581b267db40422711d41c2` successfully before sealing. One exec-runtime replacement during the first STATE read returned no file content; that read alone was repeated. Existing completed controls were not rerun.

`continuity-incident.json` is an ordered transcription of the observed tool outcomes, not a fabricated timestamped trace or native continuity receipt. Root's separate registry progress is outside this diagnostic's result; no full-registry PASS is inferred.

`manifest.json` seals the diagnostic scripts, aggregate and per-case results, continuity record, exact source identity, this report, and external evidence references. All eight source identities and the previous sealed artifact review are checked again during sealing. This report completes the requested non-inference diagnosis and recommendation while retaining the precise native custody premise as INCOMPLETE.
