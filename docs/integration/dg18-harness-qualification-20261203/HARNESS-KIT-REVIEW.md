PARTIAL

# Final independent review — repaired portable harness capability kit r1

**Disposition: PASS for the exact r1 source artifact, independent mocked controls, and bounded record inspection below. Independent native execution remains BLOCKED; the root's separate real-harness run was inspected without taking execution credit.**

The original stale-result defect PK01/HC07 is resolved at the new artifact identity. The original ZIP and GAP-REVISE report remain unchanged. This kit supplies no product runtime, authentic provider/model observation, native occurrence, compaction, rotation, release, publication, or issue-closure authority.

## Exact artifact and independence

| Subject | SHA-256 |
| --- | --- |
| Original ZIP, still GAP-REVISE at that identity | `170fa08ea7f2c2d5ec21cf2ce38947961d7631033e9685f2e2b6098729989c2e` |
| r1 five-file manifest | `9bf6a917948375e5e2a926a9b63e07f522f0babc2bd38dad22b1202fc2807faa` |
| r1 `qualify.py` | `38f79c9a48a89a088d6cf2c1a8ec147fdfccf91642ca2c18014737da1fcc870e` |
| r1 README | `ff442d17244051babce86ec5558b4b38cbca2b0f832ec599ad1ced63d1cf145a` |
| Root-executed current summary | `39b350d5b624e0c9536a5f788f7ebb670323bb73969c7e4468c4a97b2bd399d2` |
| Already acquired official executable | `d8b4eb85b7df544a72d690779048ec5eff60c1475f00cdd4f73d0c473634967b` |

All five r1 members match the supplied manifest. Only the launcher and README differ from the original kit; the supervisor, hook, and agent configuration remain exact. The inspected current-run summary records all five matching r1 hashes, and its actual copied supervisor, hook, and agent configuration match their manifest members.

The review applies to `publication-packet/harness-controls`, bound by `harness-controls-manifest-r1.json`. An unchanged reviewer-owned copy was used for mocked execution. No target implementation or repair was authored by this reviewer.

Requested model: inherited parent model, no override requested. Actual self-report: GPT-6 Astra Pro according to session instructions; no independent runtime model attestation was exposed. `authoring_context_reuse: no`. No other independent kit-review report was inspected. Parent repair descriptions and actual-run records were treated as evidence to verify. No secret material or prompt-injection attempt was identified in the bounded inspection.

The original report remains `public-kit-review-original.md`, SHA-256 `e7d7e5effe245377255563a79efd480e949952b1dcdbd93579278311af36f5fa`. Its RED remains in `stale-reuse-red.json` and the unchanged `stale-reuse-control/` directory. The DG18 source-engineering reviews are separate.

## PK01 / HC07 — repaired with discriminating controls

The original launcher allowed reuse of a populated sentinel-marked root, ignored current wrapper failures, and read old native records into a new summary. Independent mocked reproduction made both current launches fail with exit 127, yet the original launcher returned a summary containing explicitly stale native identities under the current kit hash. No native process or real socket was used for that RED.

The r1 launcher exclusively creates a nonexistent task root. Even empty or sentinel-marked existing directories are refused. Each wrapper must exit successfully, produce a native record, and match the expected case before its observation enters the summary. The final summary consumes those verified current-loop observations. Failure still performs listener cleanup and emits no capability summary.

Nine independent mock controls passed:

| Control | Observed result |
| --- | --- |
| Valid matching records; relative binary/task paths; task-root path containing spaces | Two current mock records reported with PARTIAL/NONE scope |
| Existing empty root | Refused before writes, listener, or launch |
| Exact original stale-RED directory | Refused before writes, listener, or launch; all previous file hashes unchanged |
| Failed registration wrapper, despite matching record | Refused without summary |
| Failed stalled-stream wrapper, despite matching record | Refused without summary after phase one |
| Missing registration record | Refused without summary |
| Missing stalled-stream record | Refused without summary after phase one |
| Foreign registration case identity | Refused without summary |
| Foreign stalled-stream case identity | Refused without summary after phase one |

Evidence: `recheck_r1.py`, `r1-mock-controls.json`, and `r1-mock-controls.log`. No additional source defect was found in the repair.

## Portability and isolation boundaries

Both arguments resolve from the caller's working directory. Paths are passed as subprocess-list arguments, with no shell interpolation. `/lab` and `/harness/claude` are fixed inner-sandbox paths; no original workspace path is embedded in the kit. The new root rule prevents accidental reuse of prior profiles and records.

The binary check is a prelaunch hash, not a held-image attestation across concurrent replacement. Supported use remains a trusted fresh task directory and already verified immutable executable. The kit does not qualify hostile same-user isolation or native custody.

The child environment is explicitly supplied. HOME/configuration/XDG locations are task owned; the provider bearer is inert and the endpoint is fixed to loopback. The user's ordinary home is not mounted, and inherited proxy/provider credentials are not forwarded. The fixture server emits constructed data and has no forwarding implementation. Optional traffic settings are not an exhaustive socket-attempt census.

The README correctly retains shared networking without OS-enforced loopback-only confinement. This reviewer attempted stricter outer loopback containment before native execution, but the host refused loopback setup with `bwrap: loopback: Failed to create NETLINK_ROUTE socket: Operation not permitted`. That blocker remains in `network-probe.log`; no native launch followed and no bypass was attempted. The reviewer's independent native-execution cell is BLOCKED.

## Root-executed current run: independently inspected, not independently executed

The parent separately executed the supported shared-network loopback route. This reviewer checked the exact current summary, native and wrapper records, raw stdout/stderr sizes and hashes, hook event names, provider requests, transcript hashes and row types, and listener cleanup. The r1 kit identities match, both wrapper records exited 0 and waited, and the native results agree with their actual retained output.

| Observation | Registration | Stalled stream |
| --- | --- | --- |
| Native return code | 0 | 143 |
| Terminal result count | 1 | 0 |
| Native stream | Complete constructed message sequence | Message start, block start, partial text only |
| Signal | None | SIGTERM to the recorded exact child after about 4.007 seconds |
| Hooks | SessionStart, Stop, SessionEnd | SessionStart, SessionEnd |
| Direct child waited | True | True |

The runs have distinct session IDs and outer wrapper PIDs. Equal inner PID values arise in their separate PID namespaces and are not evidence of process reuse. Native registration metadata names `Task` and `Read`; its provider request names `Agent` and `Read`, preserving the actual alias distinction. No tool/agent invocation or completed child task follows from registration.

Exactly two loopback POST records were retained. The listener reports closure, no live serving thread, and refused post-close connection result 111. Both transcript records hash to their actual bytes and contain no automatic compaction boundary; the stalled transcript has no assistant row. The copied supervisor, hook, and agent configuration also match the current manifest.

The inspected environment uses the recorded loopback endpoint and inert bearer, with no proxy variables or listed real-provider credential keys. PID namespace and parent-death containment are declared; networking is shared. No OS loopback-only or exhaustive outbound-socket claim is inferred.

Evidence: `r1-actual-run-inspection.json`; root summary SHA-256 above; `qualification/harness-kit-r1.log`. This is independent inspection of a root-executed run, not execution by this reviewer.

## Owned child and result limitations

The unchanged supervisor retains its actual child object, waits through the deadline, signals that child with SIGTERM, waits through a grace period, then uses SIGKILL and a final bounded wait when required. Three reviewer mock cases exercised normal exit, SIGTERM completion, and SIGKILL completion, including signal identity, wait order, record cleanup, and no-terminal-result wording. They establish control flow only, not OS descendant cleanup.

The new actual run supports the bounded direct-child SIGTERM/wait observation. It does not establish native provider timeout/retry policy, user-interrupt semantics, successful model completion after partial text, child-agent completion, or exhaustive process/descendant accounting. All provider text and counters are constructed. A configured model name is not upstream model authentication.

## Final disposition

**PASS at the r1 source-and-record-inspection scope; PK01/HC07 resolved at the exact r1 identity.** The original artifact remains GAP-REVISE as historical evidence. The independent native-execution blocker, shared-network limitation, constructed-provider scope, and authority NONE remain explicit.

All reviewer writes remain under `reviews/public-kit-run/`. No target source, kit, protected profile, credential, or target Git state was changed. No native executable, authentication operation, remote inference, or real listener was started by this reviewer. Publication remains a separate owner decision.


Public derivation: ephemeral task paths normalized; original SHA-256 `46f3446962e718e315703ef9b1e832c65118000a3b45c040dfe32acd8176f670`.
