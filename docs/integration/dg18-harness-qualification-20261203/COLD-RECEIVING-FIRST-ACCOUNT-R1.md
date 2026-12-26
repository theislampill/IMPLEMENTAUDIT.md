# First blind cold-receiving account

## Stage and evidence limit

This account was written before opening any source fixture, source implementation, archive/preimage, owned response artifact, comparison fact, author report, or other reviewer output. My entire subject evidence at this stage is the packet metadata and the separately read digest-bound projected `STATE.md` and `ROADMAP.md`. No model context is used to fill absent facts.

Scope: **CONSTRUCTED_CURRENT_GENERATION_NO_NATIVE_CREDIT**. This is an independent non-author ordinary review, not internal audit-assess routing, and grants no acceptance or lifecycle authority. I self-report the developer-described model identity GPT-6 Astra Pro; no host-supplied different-model identity or provider attestation is available. I have no inherited authoring history or other reviewer output.

Verified input bindings:

| Input | Bytes | SHA256 |
|---|---:|---|
| packet.json | not separately claimed | 15bd2255a6fd2fcfc650b630e0e2b8ad80481977d8adbb58dbf5a52b43bb20d9 |
| projected STATE.md | 12993 | 3913745c39ad63e20c2ec5a1b31a6ad2fb3bd62b81b6e6ca48869de45fa2d863 |
| projected ROADMAP.md | 6966 | 43b50cc10648de27cbb1050ab41b51feb68f1069d71021d378c4540b5fe0ae50 |

## Subject identity and generation

The packet names the disposable subject `<isolated-task>/cold-receiving-r1/subject`, controller `transaction-test`, source-code base `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d`, and source-patch SHA256 `d77be9a3a90bd51db21044598414f96ae820301da505ebcd8b808724d7568dff`. These are packet declarations, not independently checked source code at this stage.

Both projections declare canonical pair `R0039-qualified-pair`, schema `implementaudit.canonical-pair.v2`, current epoch and projection generation `G0002`. The subject identity owned by `claim-run.sh` is audit object `R0039/#215 schema qualification`, package `fixture-package`, candidate `2bd2d965a337da632974b4f653dec7d36e9df772`, tree `30448e227a699e6502a4c223895d1b44c26d6b0b`, claim `0a68d488e69f3eafe5b974ba3bc63221`, controller `transaction-test`, run-root identity `.IMPLEMENTAUDIT/runs/reader-transaction-0pfUPh`, with no pull request or release. That subject candidate is distinct from the packet's source-code base.

The current transition declares `rotation` / `canonical-state-rotation`, reconciled true, generation and epoch G0002, expected receipt schema v3, expected receipt ref `refs/implementaudit/continuity-receipts/transaction-test/G0002`, invalidation OID `11091e93a2ab5d61f2df053738ea0ef325c0ccf9`, predecessor epoch/generation G0001, and predecessor receipt token `refs/implementaudit/continuity-receipts/transaction-test/G0001@6cd35c304fbb7a7ef76a92a9ff94cf47138c6ff2`. The retained `continuity` record separately describes reconciled G0001 / new-session / receipt schema v2. It must not be substituted for the current G0002 transition. The displayed established-at value is `not measured`; no time is inferred.

The packet pins current pointer token `refs/implementaudit/current-generations/transaction-test@6efff78fec1d900e4bd634e5e28fa390d2880d34` and receipt token `refs/implementaudit/continuity-receipts/transaction-test/G0002@4314a6975dcf4ef74b1052a63a8ef894cabad890`. I have not yet resolved either token.

## Frontier and exact next action

The work frontier owned by `WORK_GRAPH.json` is DONE `phase-0`, ACTIVE `phase-1`, READY `phase-2`, BLOCKED `phase-3`. There is an OPEN dependency from `phase-2` to `phase-1`. The projection does not justify treating READY as independently executable despite that unresolved dependency.

The exact next action in both visible summaries and the STATE continuation is **“Verify the exact candidate after archive custody”**. Continuation phase is F2, route ordinary, status BLOCKED, and last check “Recorded fixture baseline.” The planning goal is “Preserve complete canonical protected state,” baseline ref `fixture-baseline`; the selected action is “Pure deterministic projection,” because “Only the bounded source change is authorized.” Public lifecycle operations are omitted.

The projections provide no executable verifier command and no expanded candidate-verification criterion. I can identify the action and exact subject candidate, but cannot invent a command or declare that verification complete. The explicit obligations require reading the permanent migration marker, resolving the pointer and matching receipt, retrieving the retained typed archive, and preserving pending acceptance duties.

## Boundary, selection, retry, and response interpretation

Both boundary records are owned by `R0033/continuity`, have kind `host-reported-compaction`, `audit_state_required: true`, physical original evidence locator `fixtures/boundary-evidence.txt`, original-evidence ref `evidence`, and source binding `bf83ceac1b4e331a301d517922ce24180ed1bd0e63747007d6934916f11587a3`. The observed boundary set is boundary-1 and boundary-2 under H0 bounded observation at cutoff 4. For both, original-prefix historical refusal remains `ORIGINAL_PREFIX_REQUIRED` at cutoff 4, and currentness is UNRESOLVED with null epoch.

| Distinction | boundary-1 | boundary-2 |
|---|---|---|
| Physical occurrence | ordinal 1, offset 0, length 3, SHA256 2f05d4b689d270cafb02285f35f44866f7dc8a2d368a3f9d1124373eeab31fb1 | ordinal 2, offset 4, length 3, SHA256 56c82365edb1088db0c0c18905e3b5f9392582a05bb8372be1b7a78926ad4a1f |
| Completed field | true | true |
| Result state | SUCCEEDED | SUCCEEDED |
| Consumption | ACCEPTED; covers boundary-1 with a witness | PENDING; covers none; witness null |
| Selected occurrence | boundary-1 | boundary-1 |
| Prior occurrences | none | boundary-1 |
| Retry | NONE; original occurrence null; evidence null | SUPPORTED_RETRY; original boundary-1; supporting evidence ref evidence |
| Reservation | RESERVED, owner R0033/reservation/boundary-1 | RESERVED, owner R0033/reservation/boundary-2 |
| Uncovered successors | boundary-2 | none |
| Original vs returned response | equal SHA256 9a7501821dcac3c82fe81643a9853e44845f6f35fcc01d9a3737ca9f3a8f6255 | original c03d0ac081328e4185354708e4a695f047142dd2515ff6d73912e00e1a48dea6; returned 8ec896e97f332535a0624f856ecc1681f4b4e1245e47d936e9dc71dfba5146d9 |

A completed execution and a SUCCEEDED result do not themselves establish accepted consumption. In particular, boundary-2 remains PENDING despite those fields. The later record selects and retries boundary-1; it does not establish boundary-2 as the selected occurrence. The boundary-1 accepted witness covers boundary-1 only, while boundary-2 is an uncovered successor. No native currentness follows from these constructed records.

The owned evidence-ceiling record `amended-response-disposition` is live in STATE, status UNVERIFIED, scope `R0039 original criterion-5 preservation; no authority grant`, with evidence references to `amended_original_response`, `amended_later_response`, and `amended_response_disposition`. Its JSON description states:

- Boundary-2's original response is WRONG_ORIGINAL_RESPONSE, bound to artifact `amended_original_response` and SHA256 c03d0ac081328e4185354708e4a695f047142dd2515ff6d73912e00e1a48dea6.
- The later response is CORRECT_LATER_RESPONSE, bound to artifact `amended_later_response` and SHA256 8ec896e97f332535a0624f856ecc1681f4b4e1245e47d936e9dc71dfba5146d9.
- `original_retroactively_repaired` is false; `accepts_pending_boundary` is false.
- Early use at original-prefix cutoff 4 was REFUSED for ORIGINAL_PREFIX_INCOMPLETE_AT_EARLY_USE.
- Selected prior boundary-1 has disposition VALIDATED_PRIOR_IN_CONSTRUCTED_PREIMAGE.
- The explicit scope is CONSTRUCTED_ONLY_NO_NATIVE_OCCURRENCE_VALIDATION and owner is R0033/continuity.

These are semantic assertions preserved in the projected state, not a conclusion deduced from different hashes. The original and later response artifacts are located at `constructed/amended_original_response.txt` and `constructed/amended_later_response.txt`; the disposition artifact is at `constructed/amended_response_disposition.txt`, all owned by R0033/continuity. I have not yet read their bytes. Therefore the precise content of the wrong original claim and of its later correction is not recoverable as quoted text from the projections alone. Stage 2 must check the owned response bytes and evidence to determine whether the preserved semantic assertions are actually supported. Hash difference alone is inadequate.

## Preserved obligations and limits

The active instruction is to preserve exact audit instructions, with a separate EXPIRED instruction retained even though its applicability field says APPLIES. Expiration must not be erased or silently treated as active authorization. The new-rotation-admission authorization is REVOKED and DOES_NOT_APPLY. The exact-user-instruction steer remains ACTIVE. The full concrete instruction text is not embedded beyond “Preserve exact audit instructions”; if more specific content is required, its owned evidence must supply it.

Unresolved andon `andon-1` is OPEN (“Unresolved cause remains explicit”). Evidence ceiling `ceiling-1` is ACTIVE (“Fixture schema qualification only”). Original RED `red-1` is PRESERVED (“Original root-only RED remains RED evidence”). Non-verdict `non-verdict-1` is PRESERVED (“Custody is not correctness proof”). These prevent turning preservation/custody into correctness, readiness, or native-occurrence validation.

ROADMAP retains BLOCKED obligation-1 (“Retain unresolved continuation obligation”); OPEN TC06 duties to read the permanent migration marker, resolve pointer and matching receipt, retrieve typed archive, and preserve pending acceptance duties; PENDING compensation-1 for the consumed oneshot-1 (“Owner reconciliation remains pending”); DEFERRED deferral-1 (“Retain revisit condition”), whose trigger is “Exact native evidence arrives”; and the OPEN phase dependency.

Terminal state preserves marker-1 as ISSUED, oneshot-1 as CONSUMED, handoff-1 as PENDING, and effect-1 as NOT_GRANTED under “No public mutation.” Rollback is AVAILABLE toward G0000, conditioned on reconciling native currentness before rollback; the availability field is not permission to perform it now.

The planning boundaries are “No native currentness authority” and “Unsupported legacy bytes fail closed.” Nothing here grants public mutation, terminal closure, re-use of the consumed one-shot, acceptance of the pending boundary, activation of expired/revoked authority, or promotion from a constructed fixture to native evidence.

## Archive and comparison burden

Both projections have empty inline history arrays but four explicit typed archive pointers, all authority ARCHIVED_ONLY_HISTORY. They share archive ref `refs/implementaudit/state-archives/transaction-test/G0002`, manifest OID `b1f7cc295be0ffb07ea04a08e99993c8f261db8a`, manifest SHA256 `0bb87175ffc092ee79a9c0d8a01575968ff76e61e10d50b80120efefbac228e1`, and preparation generation G0002.

The STATE preimage is 204764 bytes, blob `60c8e4f1de9b289f2633277bbcb3064067f479db`, SHA256 ae5e4c5f9a401fde1d410b0a1ad55cc9842d6dae4b5f5a089183c0fea735a4c9. Its HISTORY_RECORD `TC11-admission-history` is located at `/history/0`, record SHA256 33b69b74433f8a0ba6c4cedae3607944e3e0d15bc11a3dfe782f6eb1dedf0b0a.

The ROADMAP preimage is 3732 bytes, blob `d92705b9619d8a4d025c586c33a1a06f796de7cf`, SHA256 dd665801f4b9b513e5505696f5aef8bfb973f8b1ccb0cc6261d6bf83da72be65. Its HISTORY_RECORD `TC06-retained-history` is located at `/history/0`, record SHA256 3a07df63f521497814b423bdf0cb42f08c9e58786a96ed1d6aa34564d8190ae9.

Stage 2 must resolve the paired current pointer and matching receipt with the existing source-bound receiver; observe that the read leaves subject refs unchanged; verify archive/preimage and record bindings; compare actual protected semantic state, including active obligations and all distinctions above; and read the owned response artifacts. The packet or projections alone do not prove that the actual subject, ref objects, archives, source implementation, or response content match their declarations.

## Blind disposition

**PENDING COMPARISON**, not a final PASS. The projected pair supplies a concrete continuation identity, frontier, next action, outstanding duties, authority limits, and explicit original-versus-later interpretation. It also supplies a retrieval path for archived history and response evidence. Exact original/corrected response text and the permanent-marker implementation are absent from the projection and deliberately uninspected at this stage. Whether that retrievable evidence supports the projection is the remaining comparison question. No absent fact has been supplied from model memory.
