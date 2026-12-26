# Canonical current-state rotation — R0039

Status: **portable candidate; shared integration and native qualification are
separate**. Related to #215. No lifecycle, closure, release, occurrence-observation, pending-consumption or model-routing authority.

`scripts/rotate-canonical-state.py` binds `scripts/canonical_hot_projection.py` by exact bytes/hash. The claim-run companion likewise checks the projection's source-owned length/digest and executes the same captured buffer. Cache identity also binds the physical sibling path; review and update the source binding with a changed projection. This covers the companion-to-projection edge; shell entry and native effect authentication remain separate boundaries. Review, package and copy the bound sources together. The companion likewise pins `scripts/canonical_typed_pair.py` (pure typed-pair preparation); typed publication is the claim-run owner's transition, never the pure module's. The private claim-run companion is part of the existing claim-run owner, not authentication against arbitrary same-principal code execution. `/implementaudit` remains the governor, with four bounded child skills. The deterministic rotation path makes zero model calls.

## Admission and complete preimage

Input is the complete current STATE/ROADMAP pair, exact owner map and every declared artifact. Only actual claim-run currentness admits preparation; archives, files, fixture labels and pure-function results cannot.

The qualified pair grammar is `implementaudit.canonical-pair.v2`. Each UTF-8/LF Markdown frame precedes one canonical JSON body. Parsing requires byte equality with the regenerated complete file. Extra text, duplicate JSON keys, unknown states/owners, missing declarations, unsupported legacy prose, mixed pairs, omitted empty values and altered evidence hashes refuse. A native owner must explicitly migrate an unsupported large legacy pair; no heuristic summary or second authoritative event store is introduced here.

STATE owns identity, continuation, all instruction and authorisation dispositions, terminal/effect/one-shot state, Andons, original REDs, non-verdicts, evidence ceilings, steers, rollback, runtime artifacts and pending boundaries. ROADMAP owns the closed DONE/ACTIVE/READY/BLOCKED frontier, obligations, deferrals, dependencies, compensations and planning. Each group carries one declared native owner. Owner-map rows cover every JSON-pointer leaf, including empty containers, and bind owner, exact source, source digest and value digest. Artifact declarations in the pair determine the denominator; the caller cannot shrink it. One exact current receipt and one WORK_GRAPH are mandatory. Other declared evidence is read from contained, non-aliased paths and hash bound. WORK_GRAPH bytes and the closed frontier are preserved; this does not independently certify an external graph owner's semantic decisions.

The four manifest partitions are disjoint:

| Partition | Rule |
|---|---|
| PRESERVED_PAYLOAD | Exact equality of every protected value, relation, owner and evidence burden. Terminal/satisfied/revoked history-bearing dispositions remain protected. |
| MONOTONIC_TRANSITION | Exact unused projection generation, native successor epoch, fresh invalidation and actual predecessor receipt. An explicitly recorded failed allocation permits the next recovery epoch without fabricating an intermediate receipt. |
| DERIVED_BINDINGS | Recompute pair/protected/archive hashes and expected pointer/receipt scopes. Future receipt and future pointer OIDs cannot appear upstream. |
| ARCHIVED_ONLY_HISTORY | Exact typed retrieval of previous pair/history bytes; never currentness or retroactive acceptance. |

`validate_protected_payload_v2`, `parse_canonical_pair_v2`, `derive_hot_pair_v2` and `verify_projection_equivalence_v2` are pure. They expose `NO_CURRENTNESS_AUTHORITY`. Equivalence independently reparses the original inputs and recomputes the full candidate; it never trusts a caller's PASS bit. An F2 candidate has `transition: null`, with no successor envelope.

Predecessor and prepared descriptors have closed fields: unknown keys, wrong types, mismatched scopes and future bindings refuse before archive/final-file effects. Archive readback reparses the whole pair, owner map and declared artifact denominator. `archive_retention_guards` binds every ancestor and object anchor into claim-run's publication CAS.

Optional paired `native_guards` preserve original native Markdown as protected values. STATE Status/Next action exactly mirror typed continuation; only the owner transition supplies Current epoch. Adapters retain the canonical bytes and derive native validator views. Missing profiles refuse native validation; ordinary legacy roots retain their route. Readers recheck owner and snapshot before success or mutation-authority evidence.

## Required transaction and sole writer

The exact order is:

1. Claim-run admits the mechanically current predecessor and obtains its rotation
   lease. Freeze the complete pair/owner population.
2. The helper captures and verifies immutable preimage objects, anchors the
   archive and constructs an undiscoverable, independently checked draft.
3. Claim-run creates the unique `canonical-state-rotation` invalidation and
   allocates the exact fresh epoch. A rotation is never relabelled as compaction.
4. The helper finalizes the immutable generation from verified archive/draft and
   the owner-supplied transition. It computes pair/manifests; claim-run hashes the
   exact pointer blob and performs expected-old CAS plus readback.
5. Claim-run mints and verifies the v3 receipt after the pointer OID is known.
   The receipt OID stays outside all upstream pair/pointer hashes.
6. On first migration, claim-run expected-zero CASes and rereads the permanent
   marker. Ordinary work requires the complete pointer/receipt/marker JOIN.

Immutable final files reside at `.IMPLEMENTAUDIT/runs/<run>/state-generations/<Gxxxx>/`. A `draft/` child is undiscoverable and is never a final generation. The sole current selector is `refs/implementaudit/current-generations/<controller>`, whose immutable JSON blob has schema `implementaudit.current-generation.v1` and exactly these fields:

```text
schema, controller, claim_id, run_root_identity, projection_generation_id,
continuity_epoch, invalidation_oid, predecessor_receipt_ref_oid,
expected_receipt_ref_schema, projection_schema, state_sha256, roadmap_sha256,
protected_manifest_sha256, archive_manifest_sha256, exact_next_action
```

The projection schema is `implementaudit.protected-projection.v2`. Hashes are SHA-256; Git object IDs use the repository's qualified SHA-1 format. Only claim-run writes current-generation, invalidation, receipt and migration refs and verifies native identity/transition provenance; helper results cannot replace those gates.

Receipt v3 uses the original fourteen-field TSV wire, with exactly one final LF:

```text
schema controller claim_id run_root_identity continuity_epoch invalidation_oid
pointer_ref pointer_oid state_sha256 roadmap_sha256 protected_manifest_sha256
archive_manifest_sha256 exact_next_action predecessor_receipt_ref_oid
```

Actual fields are tab separated on one line. The marker is the original `implementaudit.current-generation- migration.v1` record under `refs/implementaudit/current-generation-migrations/<controller>` and binds the first terminal v3 receipt. It is permanent: later rotation/recovery never rewrites or removes it.

## Reader and migration matrix

Every reader must resolve and verify the selector before reading a canonical pair. Re-entry reads STATE then ROADMAP in separate completed host actions, binding both to the same observed pointer token. A changed token is a boundary, not permission to mix files. Human recovery uses the same verified paths.

| Marker | Pointer | Receipt | Admission |
|---|---|---|---|
| absent | absent | exact current legacy v2 | Legacy compatibility before first migration only |
| absent | absent | absent, v3, invalidated or mismatched v2 | STOP |
| absent | valid | exact current matching v3 | FIRST_MIGRATION_INCOMPLETE until marker CAS/readback |
| absent | valid | absent, v2, stale or mismatched v3 | STOP |
| valid | valid | exact current matching v3 | Pointer route current |
| valid | valid | absent, v2, stale or mismatched v3 | STOP |
| valid | absent or malformed | any | STOP, no root fallback |
| malformed or wrong controller/run/schema | any | any | STOP |

Ref absence and broken refs are distinct. An ordinary marker file does not replace the permanent Git marker. Copying a generation into a legacy root does not restore currentness. claim-run's currentness JOIN must be rechecked after every observed change; file paths by themselves carry no authority.

## Archive and retained objects

The archive authority is `refs/implementaudit/state-archives/<controller>/<preparation-generation>` with schema `implementaudit.state-archive.v1`. It binds the admitted controller, claim/run, complete predecessor identity, source pair, owner map, typed artifacts, source modes, hashes and blob OIDs. Every retained payload blob also has an expected-zero anchor under the reserved `objects/<oid>` subnamespace. This is necessary because Git does not traverse OIDs written inside a JSON blob during garbage collection. Archive manifests alone cannot retain their referenced payloads. Immutable claim-run transition records use the reserved `epochs/<Gxxxx>` subnamespace for crash recovery; neither subnamespace is an archive generation. After final bytes produce the exact candidate pointer OID, claim-run retains a separate `epochs/<Gxxxx>-publication` intent binding that OID, the expected-old selector and the prior epoch record. This is downstream of the immutable projection hashes and upstream of CAS. Recovery uses it to distinguish the owner's failed pointer from a substituted same-epoch pointer. It is neither a second current selector nor permission to mint a receipt for a failed allocation.

Typed history pointers bind the exact manifest ref/OID/SHA-256, source role, source SHA-256/Git blob/byte length, JSON pointer, record identity, record hash and native owner. Retrieval validates the complete anchored population before returning the selected raw pair or canonical history record with `ARCHIVED_ONLY_HISTORY`. Existing pointers remain supported across later rotations. Archives stay outside current-run discovery, recursive validation, fixtures and automatic cleanup. No archive/preimage may be deleted without a separately authorised retention successor preserving every typed object and genealogy.

Archive groups (`implementaudit.canonical-pair.v3`) replace the expanded pointers of one new archive with a single `implementaudit.typed-archive-group.v1` reference per body; STATE and ROADMAP references stay identical. The archive declares `hot_archive_representation`; re-derivation reads it from the archive. Preparation picks the profile from the predecessor before any archive effect. Keyed v2 keeps pointer-v2 by default; the existing claim owner accepts `--archive-profile group-v1` for an explicit migration. Compact `columns-v1` and `columns-v2` sources select group-v1 on the unchanged default owner call. A grouped predecessor stays grouped (ordinary, native resume and C02). An unknown profile, a present null archive flag or an explicit downgrade refuses; the explicit downgrade check also precedes the cheap no-trigger return. Expansion is private and machine-only. It runs after complete scoped archive verification and equals the incumbent pointers field for field (frozen by the source repo `fixtures/canonical-state-rotation/v3/expand-golden.json`). Retrieval uses `resolve_typed_archive_group_member_v1`. A v2 pointer cannot address a flagged archive. v3 may retain earlier unflagged v2 pointers verbatim; old v2 archives and readers are unchanged.

### Explicit successor output budget

For a new preparation, the existing claim owner accepts `--successor-output-profile pooled-pair-v1`. This selects one 131072-byte budget for the sum of the complete UTF-8 `STATE.md` and `ROADMAP.md` successor files; either component may use more than 65536 bytes while the pair stays within the combined budget. The inert draft and the final transitioned pair must each fit. Ordinary preparation checks the transitioned size before allocation. It requires two available epochs and generations and room for recovery with a failed receipt (91 plus the ASCII controller length in bytes per role beyond ordinary final size). This can refuse a fitting first result. Native resume uses the actual validated boundary and C02 uses its correction boundary without this reserve. Recovery checks its own exact archived derivation before allocating, including when an earlier version prepared the failed epoch. A refusal can retain archive anchors, derived maps or a failed invalidation. It does not establish currentness.

Output and source triggers are independent. A fitting successor can still reach 131072 bytes or 32768 tokens, and neither measurement establishes native context health. A subsequent trigger alone proves neither payoff nor permission to retry. An occupied archive slot remains bound to its exact preparation.

Archive representation and protected-row encoding remain separate selections.
For example:

```sh
scripts/claim-run.sh --rotate-canonical-state <controller> --owner-map <owner-map-path> --successor-output-profile pooled-pair-v1
```

The archive and prepared descriptor bind `successor_output_profile` with schema `implementaudit.successor-output-profile.v1`, profile `pooled-pair-v1` and `maximum_pair_bytes: 131072`. The generation manifest binds `limits: {"max_pair_bytes":131072}`. Immutable readback rederives the selected budget from that exact archive lineage; a caller's current default cannot change it. Native preserved-preimage preparation inherits the verified predecessor's output profile.

Omitting the selector keeps historical 65536-byte limits independently for STATE and ROADMAP. Historical archives without the profile, including completed inert preparations, retain that interpretation. Reading a completed preparation neither relabels it nor replays it under a new selection. Unknown, null, substituted or mismatched profile records refuse. This output profile does not change trigger, payoff, calibration, expansion, helper-memory, grant-expiry or I/O policies and supplies no currentness, publication or native-host authority.

### Original Windows operation allowance

The explicit `windows-deterministic-canonical-operation-v1` performance profile allows 60000 ms for the complete deterministic operation and 201326592 bytes peak aggregate Job committed memory, with no subtraction. Its outside owner starts the interval before creating the suspended root and ends it only after root exit and independently verified Job retirement. The separate helper lifetime limit remains 67108864 bytes using the applicable platform metric.

Only the controlled native caller's already-admitted operation binding selects this profile. It forwards the exact canonical string through CLAIM's private in-process entry. CLAIM and RCS do not select it from ambient environment JSON or a public command-line budget override. Every stage consumes the original published monotonic deadline; none starts a fresh 60000 ms allowance. For this selected Windows profile, that remaining operation allowance replaces the independent preparation-performance gate. Other calibration, authority expiry, containment and I/O limits retain their own scope.

The archive and prepared descriptor retain the exact `preparation_runtime_policy` and `preparation_operation_binding` together. These records describe history and cannot activate a live allowance. Reading an already complete preparation retains its original metadata. A deadline refusal after an effect preserves that effect and requires receiving; it does not establish a clean state or authorize replay. Actual complete-operation measurements and the independent helper-lifetime witness remain required; source selection and portable controls alone establish neither.

Protected row encoding is selected only by typed INITIAL facts through the optional `protected_row_encoding` member, with exactly `"columns-v1"` or `"columns-v2"`. Absence preserves keyed wire. UPDATE facts and leaf edits remain keyed semantic values and inherit the verified source profile; they cannot select or remove it. Both bodies agree on the profile. Semantic leaf owners and value digests are unchanged, while each PAIR source digest binds the whole encoded Markdown file. The protected manifest's owner map binds the preimage, not a reconstructed current wire.

`columns-v2` preserves the v1 row representation and packs only the eight fixed continuity fields and fifteen fixed transition fields. Their literal order is `_V5_ENVELOPES` in `canonical_hot_projection.py`; an absent transition remains null. Owner intake and model views restore the complete semantic maps without omitting values. Existing columns-v1 wire bytes stay unchanged. UPDATE, rotation, recovery, native resume and C02 inherit the source profile; both bodies agree. This representation change raises no byte, expansion, memory or runtime ceiling.

Owner admission charges the actual raw owner-map and artifact byte population against the unchanged aggregate expansion budget before expanding rows. The remaining budget follows parsing, retained-archive reconstruction, derivation and the independent equivalence oracle. Derived resume/C02 maps charge the exact serialized bytes the owner subsequently writes. Trigger and payoff counts continue to use exact original wire bytes; encoding savings on both sides do not earn extra rotation payoff.

Current and resume role reads accept `--model-view`. The derivative uses local column headers and enum strings, binds the exact selected wire SHA-256 and declares `NO_CURRENTNESS_AUTHORITY`. It preserves the completed owner read's snapshot cutoff. Pre-pointer model reads verify both wire hashes and the closing owner guard. Raw reads and paired native-validation snapshots remain byte-exact.

## Failures, compensation and new boundaries

| Observed result | Required owner action |
|---|---|
| Failure before transition admission | Preserve archive/preimage and undiscoverable candidate; old receipt remains subject to its ordinary currentness gate |
| CAS fails, pointer remains exact expected-old | Fresh recovery invalidation/epoch, verify prior payload, expected-old recovery CAS, fresh v3, first marker if needed, complete JOIN |
| CAS fails, pointer changed | Never restore the old projection over another writer. Require the exact winner's complete JOIN or STOP |
| CAS lands, readback/receipt/first marker fails | Only the proved recovery owner may create a fresh recovery transition and compensate from that exact failed pointer to a verified prior projection, then mint v3 and complete marker/JOIN |
| Any writer/pointer/invalidation/epoch/effect/receipt/marker uncertainty | STOP; no blind retry, old receipt reuse or root fallback |

The shared claim-run namespace gate protects each short admission/CAS. The rotation lease must not prevent a genuine newer host/session boundary from invalidating stale rotation work. A recovery cannot compensate over that newer invalidation. Failed allocations remain in immutable history even if no receipt was minted for them. A missing receipt is not manufactured to make epochs appear contiguous.

Migrated native resume uses `prepare_native_resume_draft` and the same immutable generations. `implementaudit.native-resume-transition.v1` preserves the actual native boundary/invalidation and protected payload while advancing generation and epoch. It creates no erroneous-invalidation correction grant. Separate STATE then ROADMAP pre-resume reads bind both pointer and invalidation tokens and carry no currentness authority; ordinary work requires the fresh v3/permanent-marker JOIN.

Only complete unchanged native F2 before epoch/publication allocation permits read-only reuse; partial/finalized preparations refuse. Native preparation bypasses only the rotation trigger/minimum reduction: source, output, time and memory bounds remain. Its archive declares `preparation_kind: native-resume` and retains the exact derived owner map. Shared claim-run integration remains separately owned.

## Trigger, cost and qualification limits

The retained calibration is `R0039-F1-CAL-v2`, population SHA-256 `b3df1ff07d18f8f5de145cf6d10f48a15f0a0416b392d0ca84567dce6d23e497`. Its original thresholds are 131072 UTF-8 bytes, 32768 tokens or at most 2500 remaining-context basis points, bound to cl100k_base/tiktoken0.12.0 and codex-desktop2026-08-20. Its minimum byte reduction is32768, token payoff8192, maximum runtime5000ms and memory67108864bytes.

Prospective Windows migrated native-resume preparation uses the distinct `implementaudit.native-resume-preparation-policy.v1`: a 60000ms preparation ceiling with separately required full-operation qualification at 60000ms and 201326592 bytes peak aggregate job committed memory, zero baseline subtraction, where technically applicable to the pinned population and verified owner and descendant accounting. Preparation success does not prove that envelope. The historical calibration and failures, other-host budgets, helper memory guards, security checks and test deadlines remain unchanged. This is separate from C02 preparation and supplies no authentic occurrence, observation issuer or grant. Retained archives keep their original policy when reread.

The default executable admission uses the exact byte route. Below the byte threshold it returns the ordinary cheap path without loading an owner map, writing an archive/generation or calling a model. Triggered unsupported grammar or insufficient measured payoff refuses; retained bytes are never discarded to meet a budget. Storage is retained and deduplicated; budget excess is an owner decision, never silent deletion.

The existing claim owner also accepts `--tokenizer-encoding <absolute-file>` on `--rotate-canonical-state`. This selects exact byte OR token admission using tiktoken 0.13.0 and pinned cl100k_base encoding bytes. An isolated Python worker counts the exact STATE and ROADMAP components separately, without downloads, cache changes, model calls or caller-supplied counts. Unknown dependency/version, changed encoding, invalid text or failed counting refuses. Both minimum byte and token payoffs are required. The exact encoding is retained under the existing archive object namespace and included in publication guards; prepared measurements are recomputed from the archived preimage and draft. The historical byte contract and its original calibration remain intact.

This local byte/token route reports context health as `UNAVAILABLE`. Its non-trigger result applies only to those measured inputs. It does not admit a context producer or satisfy the original full OR requirement. Configured model capacity, aggregate/estimated token usage and matching caller-authored envelope hashes cannot supply that missing observation or issuer grant.

The private native-input adapter has a distinct candidate route: version-pinned Codex `rawResponse/completed` supplies exact upstream-accounted usage. An explicit owner policy may define headroom against its configured usable operational budget at that cutoff; this is not a measurement of residual model capacity. The source owner must bind the actual binary/config/model, subject, response, cutoff and freshness, exclude other native writers, and invalidate on any later context change, uncertain stream or withdrawn grant. The current fixed resolver is unavailable. Parser, lease or constructed grant controls do not admit a producer or qualify an authentic health-only rotation.

`--rotate-canonical-state --native-input --tokenizer-encoding <absolute-file>` selects that complete OR contract through the same claim owner. It accepts no caller observation file. The owner remeasures the exact predecessor and holds the opaque source lease through preparation and every authority CAS checkpoint. Withdrawal, disconnect or uncertain publication retains an UNKNOWN outcome for reconciliation; it does not silently recover and report native success. Source revision atomicity and exclusive native custody remain producer-admission gates.

### C02 correction preparation and publication

The claim companion has separate append-only adjudication and fresh-correction interfaces. Both require the existing source owner to resolve the actual census and independently current issuer-grant revisions. Caller-supplied empty censuses, hashes or role labels confer no authority. The production resolver remains unavailable; isolated fixture grants qualify mechanics only.

Its fixed receiver selection is initially unset. The namespace registry names two distinct claim-owned revision heads, `continuity-adjudication-sources` and `continuity-adjudication-grants`, under the existing Git store. An inert revision plan allocates neither objects nor refs. Before that plan can be published, the existing owner must verify actual ordered native-source facts and the applicable issuer decision. The receiver binds the exact repository, claim, source owner and issuer, then independently rereads both heads; it accepts no CLI or environment selection. A named role, locator or source copy is not that admission.

The public claim commands are `--prepare-c02-correction` and `--append-c02-correction`, each taking the controller, exact `--expected-invalidation <ref@oid>` and bounded `--decision <file>` proposal. Preparation has no effect; append resolves the actual source and issuer again. `--apply-c02-correction <controller> --correction-record <oid>` requests the separately entitled fresh transition. None falls back to an ordinary claim or accepts a caller grant, source locator, currentness flag or native-resume label.

An append preserves the original erroneous invalidation, exact expected-old tuple, source/grant objects and correction record in the existing object-anchor namespace. It restores no currentness. A separately admitted fresh transition uses `implementaudit.c02-correction-transition.v1`, kind `c02-correction`, and private boundary `erroneous-invalidation-correction`. It preserves the protected preimage, advances generation and epoch exactly once, retains correction provenance in the owner epoch/archive, and mints the unchanged fourteen-field receipt-v3 under generation-v1/projection-v2. It is not a native resume occurrence. The public native invalidator does not accept that private boundary. A genuinely newer native event preempts correction; incomplete correction allocations remain retained and require owner reconciliation rather than automatic compensation.

The new C02-only preparation policy records the prospective 60-second Windows envelope and separate whole-operation/descendant qualification requirement. It does not rewrite the historical byte calibration or change byte/token/native resume limits, the 64-MiB helper memory guard, security checks or test deadlines. Other hosts retain the existing preparation limit; the Windows envelope is not imposed on them. Passing a preparation ceiling is not full-operation qualification or an issuer grant. Actual correction semantics, entitled publication and host readback remain required before C02 acceptance.

Triggered work checks the process peak resident set against67108864bytes before archive effects, after parsing and derivation, and before returning a prepared candidate. The process-only observation includes interpreter/caller: Linux RSS in KiB, macOS RSS in bytes, or Windows peak working-set bytes; other platforms refuse. This is not whole-process-tree memory. A conservative twelvefold source-population reserve refuses inputs before parsing when their encoded population alone cannot fit that admission envelope. Admission and observed-peak checks provide no OS hard memory limit. Measured times and RSS stay in qualification evidence, outside deterministic generation bytes. If a later budget check fails, retained evidence remains undiscoverable as current state and no currentness is authorised.

Source and output custody requires native directory-handle operations. The helper holds non-following handles from the filesystem anchor through every ancestor, accesses children relative to those handles, rechecks their identities, and applies output permissions to the opened descriptor. Hosts without this capability refuse. The Windows parent-handle implementation requires its own native qualification. These checks prevent path redirection; they do not authenticate against an equally privileged process that can modify held objects.

The canonical package remains version 0.4.1 / family v0.4.1.0, one governor and four children. Revision 11 permits 917,504 bytes for the plugin (915,504 usable) and 917,504 for standalone (915,504 usable), each with 2,000 reserved. Revision 10 of `package/implementaudit-package.json` permitted 851,968 compressed bytes per artifact with 2,000 reserved (849,968 usable). Revision 9 permitted 851,968 compressed bytes for the plugin (849,968 usable) and 786,432 for standalone (784,432 usable), each with 2,000 reserved. Revision 8 permitted 786,432 bytes per artifact with 2,000 reserved (784,432 usable). Revision 7 retained 720,896 bytes with 2,000 reserved (718,896 usable). Earlier caps and failures are historical, including revisions 1 to 3 at 327,680, 393,216 and 458,752 bytes. Both generated inventories and isolated plugin/standalone copy routes must contain the exact bound helper pair. A source or portable fixture result does not confer native Windows, host discovery, install, release or campaign qualification. Source reviews and fresh-context canaries bind an immutable candidate; they are separate from each zero-model rotation.

### Prospective Windows qualification and original acceptance

At PR #249, R0039 (#215) remained open. Its fourteen criteria, amended criterion 5, activation, occurrence/JOIN and C02 obligations were not discharged by implementation alone. Apply #215's adopted amendments. Both occurrences are evidenced. Only the first was JOINed. The second remains pending. No live C02 or accepting lease is claimed. Never replay spent work or infer authority from a merge.

The retained owner-approved prospective Windows complete-operation envelope is applicable only to source-bound qualification populations. The complete owner CLI ceiling is 60,000 ms and 201,326,592 peak aggregate committed bytes (192 MiB), with no baseline subtraction. A private Windows Job Object contains the suspended-before-assignment root and inherited descendants with no breakaway. Time starts immediately before process creation and ends after root exit AND an empty job; shell, Python, Git and in-job console/helper overhead are included. Subsequent independent readback, storage scans, token counts and model receiving are outside this interval. Missing or incomplete accounting refuses qualification. This is a candidate qualification ceiling, not a new runtime timeout, universal guarantee, or budget for other hosts. Existing helper limits, security checks and test deadlines remain unchanged.

The source-owned repo record `docs/research/implementaudit/r0039-windows-byte-qualification.json` binds the exact runtime, fixture, owner map, pre/post pairs, recorder, controls and observed host versions. It is qualification evidence, not an installed runtime dependency. PL5 measured full rotation took 25,409.039 ms and 139,272,192 committed bytes; migrated and unmigrated non-triggers took 5,293.447/3,794.531 ms and 106,127,360/138,952,704 committed bytes. Original 5,000 ms / 67,108,864-byte full-operation failures and calibration remain unchanged. The measured pair saved 188,537 live bytes and 23,662 separately counted tiktoken 0.13.0 tokens, while retaining 242,750 additional archive/run/Git-object bytes. No deletion is justified by this qualification. Exact-head review, composed CI, package receiving, separate merge approval and certification remain distinct gates; no original-DAG, whole-cell, campaign, native-currentness or full-release credit follows from the scope amendment.

## Pending occurrences and retirement

Two proved compactions under identical H0/currentness labels remain distinct. Each pending boundary retains physical/source identity, original evidence locator, offset/hash/ordinal, observation prefix/cutoff, selected prior occurrence and supported retry, reservation, actual RETURN, accepted JOIN or its absence, uncovered successors and historical refusal. A copied or unselected identical occurrence, changed physical identity or later good answer cannot repair an original wrong response. Missing epoch/currentness proof leaves the bounded R0033/continuity audit-state obligation mandatory and its result non-authoritative. R0039 preserves those facts; it does not observe, route or consume the obligation.

TC06: disabling new rotations does not retire readers, permanent markers,
archives, in-flight effects or supported-consumer acceptance duties. TC11: historical evidence remains valid at its original scope; changed semantics/grants invalidate only affected current reuse. Neither retrieval nor recovery rewrites historical conduct. Retirement requires no active transaction and a separately proved supported successor before removing any migrated reader/retention duty.
