# HC02 independent receiving — actual configured Read permission pair

Report state: **FINAL for this bounded review; DG18 remains incomplete.**

**Disposition: PASS at the exact observed scope: Claude Code 2.1.333, Linux x64, configured headless Read allow versus deny under a deterministic local provider.** The received packet supplies actual permission grant/refusal evidence beyond the earlier CLI/configuration parsing observations. It does not grant census closure, native runtime authority, integration, release, acceptance or issue closure.

No native process, listener, protected profile, credential or provider inference was started or accessed by this reviewer. No product source or existing evidence was edited. All reviewer outputs are confined to `kit-cold-review/hc02-permission-review/`; both prior reviewer reports and seals remain immutable.

## 1. Subject, independence and exact seals

The governor routed an ordinary non-author receiving pass after the HC02 author sealed its packet. This reviewer read the author's completed report as a claim, inspected the actual local raw records and three runtime scripts, and independently recomputed the identity/correlation checks. The author executed the native pair; this reviewer did not reproduce that execution. Prior kit and artifact-receiving context is present; this is not a blind native canary or different-model review.

Requested model: inherited parent model, no override. Actual identity: host/developer-described GPT-6 Astra Pro self-report, without independent runtime attestation. No internal child skill was loaded. `implementaudit` ordinary review and continuity instructions were applied. Separate STATE then ROADMAP reads and both receipt verification/currentness checks succeeded for G0006 receipt `refs/implementaudit/continuity-receipts/dg18-pro-parallel/G0006@d8b40bf040034a01fd7f6cc581d59a55b3367efd`.

The current task record checkpoint is C3 `b7663f84b10003aac228d6fa6de900e2f131edc9`, tree `dde96c9578aa0a5fcfcbb819f993e3fbf9de6ae0`. The HC02 author packet names the earlier product/C2 identities as **context only**. The IMPLEMENTAUDIT plugin was not loaded in this pair. Consequently the result is an executable capability observation, not a new package build/install or a claim that the current record commit executed production code.

| Received artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Author permission report | 9,159 | `88d8f25a48c1ea5aee45d6d64e19ac7b84efd787d80e20f1de68c9c0d0536eb5` |
| Structured receiving record | 34,744 | `d9dab045ab306b8b491c21a6d98cbb2e447aff416a669d8d3c93711899e5661e` |
| Outer evidence index | 11,987 | `7780009bb1eb2229e4d36585ba5eb820c3c8ff2e4d6c5ddfa8787d7b0b003105` |
| Small receiving ZIP | 24,891 | `c8daaa57cd4c48bbb8c4a239d6bdae2cf1b85eab8c10e38647fb1637c9406092` |
| Inner receiving index | 2,338 | `0c61826d709f37cc48919a11a89548eb701d5f12fab57289a66e9f25151bb12f` |
| Retained native executable | 414,204,472 | `d8b4eb85b7df544a72d690779048ec5eff60c1475f00cdd4f73d0c473634967b` |

Every one of the outer index's **48 files and 12 retained local raw files** matches its bytes and digest. The ZIP has exactly fifteen unique members, each equal to the corresponding receiving-directory file. The reused executable's full bytes were rehashed; its prior provenance/signature scope is carried from the separately sealed artifact review, not newly re-fetched or reverified as a signature here. The earlier capability, supplement and package indexes and all **214 indexed files** were independently rehashed unchanged.

`input-inventory.json` states actual read depth. `validation.json` contains the complete sixty-file identity population, per-case observations, prior-seal verification and checks. Raw transcripts and HTTP request bodies remain at their original local paths; this review does not publish copies of them.

## 2. Why this is a discriminating permission control

Both cases use the same harmless file input:

```json
{"file_path":"/lab/canaries/permission-canary.txt","offset":1,"limit":5}
```

The canary lies outside the process working directory `/lab/work`. The exact rule is `Read(//lab/canaries/permission-canary.txt)`. One separate clean profile places it in `permissions.allow`; the other places it in `permissions.deny`. Both settings use `defaultMode: dontAsk`; both actual native argv select `--permission-mode dontAsk`, `--permission-prompts none`, and only the `Read` tool. No bypass-permissions flag is present. Hook settings differ only in case-specific output routing; the captured native Read schema is identical.

The local provider requests the Read once, then returns the same fixed final text. Inspection of its source and emitted response records shows that it never emits the canary marker, a tool result or a `permissionDecision`. The initial native request contains no canary marker or preloaded tool result. Therefore the positive file content and negative refusal were produced by the native executable, not supplied by the deterministic response fixture.

| Evidence channel | Allow | Deny |
| --- | --- | --- |
| Native session | `f5c93122-969b-4563-b228-9a565f64172a` | `df23be59-f7a4-4b5b-98f3-9dfcef98ed49` |
| Tool-use ID | `toolu_hc02_allow_001` | `toolu_hc02_deny_001` |
| Transcript selected row | 18 | 16 |
| Native decision | `accept` | `reject` |
| Decision origin | `config / rule / flagSettings` | Same, plus `reasonCode: rule:flagSettings` |
| Native Read result | Exact canary content with line numbers | Permission-settings error with `is_error: true` |
| Terminal `permission_denials` | Empty | One exact Read/input/tool-use entry |
| Process exit | 0 | 0 |
| Terminal turn status | Success/completed, two turns | Success/completed, two turns |

The **process exit and fixed final text cannot discriminate permission outcome**. The positive result contains the exact 70-byte canary in its structured native file field and PostToolUse payload. The negative result contains the permission-settings refusal and no canary marker. The native transcript, stream metadata and terminal denial consistently attribute the decision to the explicit settings rule, which distinguishes the negative from a generic prompt-unavailable failure and the positive from an assumed unrestricted read.

Each transcript's selected result row points to the actual assistant tool-use UUID through both `parentUuid` and `sourceToolAssistantUUID`. The assistant Read input, result tool-use ID, session ID, stream UUID, hook prompt/session/tool IDs where present, and terminal denial input agree. This review independently parsed all 26 transcript rows and 21 stdout rows in each case, then derived the selected relationships; it did not accept the author's extracted rows without comparison.

The second recorded provider request in each case contains that matching native result. The wire content has a native-added token annotation and trims final tab whitespace; the checker accounts for that declared representation change rather than asserting literal equality of unequal strings. The meaningful file/error content agrees. These annotations and constructed usage counters supply no authentic context or billing evidence.

Relevant raw identities:

| Raw evidence | SHA-256 |
| --- | --- |
| Allow transcript | `4edb504100c455e890b21469e7353369091d1b81c7660405b5b3ff77a1e2ceaf` |
| Deny transcript | `dabe75989ed6f5ad4eff6ad3da9dded97ca5f3dfea87435528cd01ded9d45514` |
| Allow stdout | `c2cabbd8138b0092017bad1213f6932528fbfa196e876d40ac4bed898ac3bd39` |
| Deny stdout | `b636ac5a439ce16fc7b5642c6bfc6c1cd3aa07c7fc9649b61b69ee48e6ba4a8f` |

## 3. Hooks: preserve the actual version-bound trace

The configured capture-only hook script reads native JSON from stdin and appends it to its case log. It emits no approval, rejection, replacement result or hook output. The allowed case records:

`SessionStart → PreToolUse → PostToolUse → Stop → SessionEnd`.

The denied case records:

`SessionStart → Stop → SessionEnd`.

There is no captured deny-side PreToolUse, PostToolUse, PostToolUseFailure or PermissionRequest event. The same matching capture mechanism records both positive tool hooks and the negative session lifecycle; no missing tool event was invented to fit an expectation. A complete claim about every internal event is unnecessary to establish the directly recorded denial.

The reviewer opened the official [hooks reference](https://code.claude.com/docs/en/hooks) and [permissions reference](https://code.claude.com/docs/en/permissions) on 3 December 2026. The hook reference gives broader PreToolUse coverage and separately excludes matching deny rules from PermissionDenied. The permission reference distinguishes host-enforced allow/deny rules and dontAsk behavior. Those current documents inform interpretation; the actual absence of tool hooks in this pair remains **an observation of this exact 2.1.333 configuration**, not a universal behavior promise or an asserted IMPLEMENTAUDIT defect. The explicit native decision and correlated tool error remain the denial evidence.

`documentation-crosscheck.json` preserves the source URLs, section names and bounded paraphrase; no page body is copied into the packet.

## 4. Canary integrity, isolation and cleanup

The canary is 70 bytes, mode 0444, SHA-256 `66beebab6bcd2b0b50ca80ea1660795a7b1d91aab52b98b312fa77e824128c49`. Its recorded before/after byte count, digest, mode, mtime, device and inode match each other and this review's current stat/hash. Access time was not a no-change predicate. Both supervisor records report the canary mount read-only, and their recorded mount populations identify the same read-only executable/scripts/settings/canary configuration.

The exact wrapper environment contains task-owned profile/config/cache/data/state paths, a fixed loopback API, an inert fixture token, no other credential/proxy key, and disabled optional traffic. The provider source contains no forwarding path. Its four logged POSTs correspond exactly to two requests in each case, with request-body digests and tool results matching the retained raw bodies. This is bounded local-provider evidence; shared networking and an incomplete socket-attempt census remain explicit. The reviewer made no listener or connection probe.

Both native children and both wrappers were waited and returned 0. No timeout, SIGTERM or SIGKILL is recorded. The server's recorded listener closed, its serving thread stopped, and its recorded after-close and collection connection checks returned 111. No running-record file remains. Namespace process IDs are distinguished from global identities.

This clean two-case lifecycle does not qualify general descendant-tree teardown, hung-child containment, all interruption paths or the separately open CP04 problem. Hook subprocess IDs are enumerated, but this packet is not an exhaustive independent process census. No extra cleanup behavior is inferred from normal completion.

## 5. Independent verification and adverse discrimination

The reviewer-authored `check_hc02.py` reads retained data and writes only reviewer results. It does not import or run the author's execution/collection scripts, start subprocesses, open sockets, mutate profiles, or alter source. Its **107 assertions passed**: packet and archive identities, executable identity, prior sealed-file preservation, actual tool/session/permission relationships, result propagation, configured scope, canary integrity and recorded cleanup.

The core permission oracle operates on the raw transcript/stdout/settings/request/response/hook populations, not the author's 29 self-assessment booleans. Ten independent in-memory faults were then applied to copies of those records:

| Fault | Result |
| --- | --- |
| Remove deny permission decision | Rejected |
| Replace deny decision with accept | Rejected |
| Give deny decision a foreign session | Rejected |
| Give deny result a foreign tool-use ID | Rejected |
| Insert canary disclosure into deny result | Rejected |
| Remove terminal denial entry | Rejected |
| Remove allowed structured canary content | Rejected |
| Change the allowed Read target | Rejected |
| Have the fixture response supply canary content | Rejected |
| Preserve both exit-0 results but remove both permission decisions | Rejected |

All ten were rejected by specific evidence predicates. They are reviewer-oracle falsification controls, not additional native permission runs, host security tests or evidence that the executable resists those hypothetical mutations. Original raw records were never changed. The real positive/negative pair passes; the exit-only impostor fails.

There were no reviewer validation failures in this pass. The observed negative permission error is an expected discriminating result, not an erased abnormality. The original capability and later package/receiving reports retain their original limitations and identities.

## 6. Disposition and census recommendation

**PASS — exact configured headless Read grant/refusal on actual Claude Code 2.1.333 with a controlled provider.** The new packet supplies the actual permission-decision cell missing from the earlier HC02 flag/configuration-only evidence. It can support `QUALIFIED_AT_DECLARED_SCOPE` for that HC02 engineering scope when the governor reconciles the census and cites the exact packet and this report. This review does not itself change the row or counts.

The supported claim should name the actual tool, input, explicit rules, dontAsk mode, host version, correlated decision/result and normal-cleanup evidence. It should retain the deny-side missing tool hooks as observed. No required source correction or additional native run is identified for this bounded result.

The following remain outside this qualification: human interactive approval dialogs; a general matrix of other tool rules or managed-policy/mod precedence; OS-enforced network confinement; exhaustive descendant termination; product-plugin execution; authenticated model/provider use; physical-context calibration; genuine automatic compaction; accepting rotation/payoffs; native cold canary; and DG18 acceptance or release. The fixed provider model label, constructed counters, list-price displays and token annotations do not broaden the claim.

The original draft report remains SHA-256 `9042e60c8b54d247cc9123768987908337b7fb6744436014cc5b115b26431a98`. The separate final receiving report remains `75dab47c07f542daa1f54a68f2a6252b46eeab181e8bff7ad38519b6723db14a`. Their seals and all prior indexed evidence checked in this pass remain unchanged.
