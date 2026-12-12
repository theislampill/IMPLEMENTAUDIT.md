PARTIAL

# Independent review — committed portable harness kit r2

**Disposition: PASS for the exact five-file R2 artifact, its formatting-only delta, the independent mocked controls, and inspection of the parent-executed R2 run. Independent native execution remains BLOCKED. Full DG18 and authentic native occurrence qualification remain INCOMPLETE.**

No new defect was found. The original PK01/HC07 stale-result defect remains repaired in R2: existing task roots are refused, and a current successful wrapper with a matching current case record is required before a capability summary is issued. The original defective ZIP and its GAP-REVISE report remain preserved at their original identities.

This is an ordinary independent non-author artifact review. It does not grant product acceptance, native admission, release, publication, or issue-closure authority.

## Exact reviewed identity

The reviewed kit is `docs/integration/dg18-harness-qualification-20261203/harness-controls` in `<isolated-task>/dg18`.

| Subject | Exact identity |
| --- | --- |
| Committed candidate | `288d84d3970f7196dad21ff971ba2be8db98b5f9` |
| Candidate tree | `e56a0bad4a79aef5700285083494f158eacbea76` |
| R2 five-file manifest SHA-256 | `cbb23e8346a0371244138bdf9801d8562df99b452db9008d2f2480fe87acd8ac` |
| Reviewed R1 manifest SHA-256 | `9bf6a917948375e5e2a926a9b63e07f522f0babc2bd38dad22b1202fc2807faa` |
| Parent-executed R2 summary SHA-256 | `e21a5387f3dbf1c9b5ac6aa91db731ab8c63254fa99e3b5549ae7070dd6de01c` |
| Previously acquired official executable SHA-256 | `d8b4eb85b7df544a72d690779048ec5eff60c1475f00cdd4f73d0c473634967b` |

All five source files match both the R2 manifest and their exact committed blobs:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| README.md | 5672 | `ff442d17244051babce86ec5558b4b38cbca2b0f832ec599ad1ced63d1cf145a` |
| agents.json | 489 | `f40fcd46ccebfee5aef85e637ec6fd97c81dd8223d651acffa04475d72711ac7` |
| capture_hook.py | 505 | `1956c366c12b4c77c3e6e8ace8b27feee62a7e08f0758a50e13aee0c7a2928b7` |
| native_supervisor.py | 3844 | `14b0a229a1eda945d3875bd9719899e0c2d41a17967eaba5f2710dd1a37c065b` |
| qualify.py | 13458 | `308fc0683303f97801febb932ab2583ec2c4a3d0940c2b17153b22cbe8e898ac` |

Evidence: `r2-review/identity-and-ast-comparison.json` and the final `r2-review/review-manifest.json`. The latter binds the retained report and supporting reviewer evidence.

## Independent delta review

Direct comparison with the reviewed R1 artifact found three changes to output statements: two in the qualifier and one in the supervisor. Each the prior flushed JSON output call becomes `sys.stdout.write(json.dumps(...) + "\n")` followed by `sys.stdout.flush()`. The qualifier imports `sys`; two extra EOF blank lines are removed from the supervisor and hook. README and agent configuration are byte-identical to R1.

An independent AST comparison normalized only those three write/flush pairs back to their original print expressions and removed only the qualifier's added `sys` import. The complete remaining AST is identical for all three Python files. This supports the claimed formatting-only delta; it does not substitute for the independent execution controls below.

No task-root, binary-path, process-control, result-selection, fixture-provider, credential, network, or reporting-scope logic changed. No product runtime is supplied by this kit.

## Independent controls on R2

The nine previously discriminating mock controls were run once against the exact committed R2 qualifier. Launch, listener, and socket operations were mocked; no native process or real listener was created.

| Control | Observed outcome |
| --- | --- |
| Valid current records with relative binary/task arguments and spaces in the task path | Both matching mock records reported; PARTIAL/NONE retained |
| Existing empty task root | Refused before writes, listener, or launch |
| Exact preserved original stale-RED task root | Refused before writes, listener, or launch; old file hashes unchanged |
| Failed registration wrapper despite matching record | Refused without summary |
| Failed stalled-stream wrapper despite matching record | Refused without summary |
| Missing registration record | Refused without summary |
| Missing stalled-stream record | Refused without summary |
| Foreign registration case identity | Refused without summary |
| Foreign stalled-stream case identity | Refused without summary |

These controls retain the original falsifiable distinction: the defective original accepted old records after failed current launches, whereas R2 refuses the exact old root before any launch. Failure in either current phase cannot manufacture a capability summary from that phase's unavailable or mismatched record.

Four focused output controls cover the changed launcher function and supervisor paths bypassed by the nine main-function mocks. The actual launcher function with a fake wrapper emits one newline-terminated JSON record and flushes once. The exact current supervisor with a fake child does the same after normal exit, SIGTERM completion, or SIGKILL completion. The three supervisor cases confirm wait sequences of `[4]`, `[4, 5]`, and `[4, 5, 3]`, respectively; signals target the retained exact child object, the final record appears after the last wait, and the running marker is removed. Partial results retain the explicit absence-of-completion wording.

All 13 bounded controls passed. These are mocked process/control-flow observations, not operating-system process or native admission evidence. The valid main-function control also exercises the changed final CLI summary output. Evidence: `recheck_r2.py`, `r2-mock-controls.json`, `r2-mock-controls.log`, and `r2-review/output_controls_r2.py`, `output-controls.json`, and `output-controls.log`.

## Actual R2 run — independently inspected, executed by the parent

The supplied completed run is `<isolated-task>/harness-kit-r2-run`. Its summary matches the exact SHA-256 above and records all five current kit hashes. The actual copied supervisor, hook, and agent configuration also match the committed files. The reviewer ran only the retained read-only `r2-review/inspect_actual_r2.py` against those records.

Nineteen inspected files were hashed and rechecked for stability. The wrapper and native records agree with the summary and actual raw stdout/stderr lengths and hashes. Parsed native events, terminal results, hook names, transcript rows, and transcript hashes agree with the retained reports.

| Observation | Registration | Stalled stream |
| --- | --- | --- |
| Outer wrapper return code | 0 | 0 |
| Native return code | 0 | 143 |
| Terminal result count | 1 | 0 |
| Native stream | Complete constructed response sequence | Message start, content start, partial delta only |
| Signal | None | SIGTERM to recorded exact child after about 4.004 seconds |
| Exact child waited | True | True |
| Hook sequence | SessionStart, Stop, SessionEnd | SessionStart, SessionEnd |
| Supervisor stdout | One JSON line | One JSON line |
| Automatic compaction boundaries | 0 | 0 |
| Assistant transcript rows | 1 | 0 |

The phases have different session IDs and outer wrapper PIDs. Their equal inner PID values are within separate PID namespaces. Registration metadata exposes `Task` and `Read`, with the canary agent in inventory; the corresponding provider request exposes `Agent` and `Read`. Registration does not establish agent invocation or completed child work.

Exactly two loopback POST records were retained, one for each phase. The listener reports closure, a stopped serving thread, and post-close connection refusal code 111. Its classification remains CONSTRUCTED_PROVIDER with `os_network_confinement: false`. The child environments use task-owned profile locations, the recorded loopback endpoint, and the inert test bearer. No inherited proxy variables or additional credential-like environment keys appeared in the inspected records.

Evidence: `r2-review/actual-run-inspection.json`, `actual-run-inspection.log`, and the retained read-only inspector. This is independent inspection of a parent-executed run. It is not independent native execution by this reviewer.

## Limits retained from R1

The kit's networking is shared. A fixed loopback provider, explicit environment, omitted real user profile, and server without forwarding code do not establish OS-enforced loopback-only confinement or an exhaustive socket-attempt census. The README continues to state that boundary accurately.

The reviewer's stricter namespace probe was previously blocked before any native launch by `bwrap: loopback: Failed to create NETLINK_ROUTE socket: Operation not permitted`. The blocker remains preserved in `network-probe.log`; it was not retried or bypassed for R2. Independent native execution remains BLOCKED. The parent independently chose and executed the kit's documented shared-network route.

The binary identity check occurs before launch and does not hold the executable image against hostile concurrent replacement. The supported scope remains an already verified immutable binary and a trusted fresh task directory. This kit does not qualify hostile same-principal isolation, all descendants, native context custody, real provider timeout/retry behavior, remote inference, natural compaction, native occurrence, or a successful model turn after incomplete text. All provider content and usage counters are constructed; a configured model name authenticates no upstream model.

## Independence, preservation, and disposition

Requested model: inherited parent model; no override requested. Actual self-report: GPT-6 Astra Pro according to session instructions; no independent runtime model attestation was exposed. `authoring_context_reuse: no`. No other independent reviewer report was inspected. Parent summaries of another cold reader's findings concerned the separately reviewed source fixture; no other kit-review findings were supplied. Parent change descriptions and run results were checked against exact artifacts rather than accepted as authority.

No target source, kit member, target Git state, credential, or protected profile was modified by this reviewer. All new reviewer writes are under `reviews/public-kit-run/`. No native executable, remote provider, authentication operation, real listener, or publication action was started by this reviewer. No secret material or prompt-injection attempt was identified in this bounded review.

`public-kit-review-original.md` and the exact stale RED remain preserved, as does `public-kit-review-r1.md`. Source-engineering assessments remain separate, including the occurrence-fixture R1 addendum. This R2 review does not extend their product scope or silently qualify the original defective artifact.

**PASS at the exact R2 formatting/source, independent-mock, and parent-run record-inspection scopes. PK01/HC07 remains repaired at this identity. Independent native execution is BLOCKED; full DG18, native occurrence, authority, and closure are INCOMPLETE.**
