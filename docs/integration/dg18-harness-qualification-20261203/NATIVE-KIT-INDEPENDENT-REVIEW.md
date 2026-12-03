# Independent cold review: DG18 draft qualification kit

Role: non-author Stage 6.i cold reader and weak executor, bounded to draft quality.

Reviewer attestation:
- reviewer_identity: /root/kit_cold_review
- requested_model: not separately specified; inherited by host
- actual_model: GPT-6 Astra Pro (host/developer-described self-report; no independent runtime-model verification)
- authoring_context_reuse: no
- other_reviewer_output_seen: no
- base_sha: 28fd0cdd16accef996e3d44dcbb3b07ffa2b206d
- head_sha: 288d84d3970f7196dad21ff971ba2be8db98b5f9

Report state: FINAL

Verdict: **PASS at authored-draft quality scope.** No required correction was found in the three sealed documents. This is not final executor readiness, native qualification, package qualification, acceptance or issue closure. The unresolved candidate/package/install and native-authority fields are appropriate in this draft and are not supplied by this review.

The governor must reconcile this evidence before using it. The formal requested/actual model-pair binding for any later prospective ready-artifact gate was not supplied. This report claims neither different-model review credit nor satisfaction of an unspecified future readiness attestation.

## 1. Immutable subject

The reviewed packet is `kit-lab/kit-manifest.json`, SHA-256 `cfad279cd3ededc1d5c424fb4571cba45a691dc35484c2348b2c5ba5fd4c8ea2`. The three documents match both the manifest and their committed copies under `docs/integration/dg18-harness-qualification-20261203/`:

| Document | Bytes | SHA-256 |
|---|---:|---|
| DG18-NATIVE-QUALIFICATION-KIT.md | 32,377 | `145cc41c887ab25a1ccc6e4ccd2ed5e0c021fd2c47d6a1ac9cc6c6881dadea12` |
| DG18-REQUIREMENT-EVIDENCE-MAP.md | 36,040 | `08530ab5fea4711cf9cf902b77e8be2710d0a704e925f3a6ba3f161636df3be8` |
| candidate-bindings.template.json | 3,482 | `4ad1e428d2e82e62ae4a6897cee89c7e99bf38ae68adb324d583d442831cb5ed` |

Head tree: `e56a0bad4a79aef5700285083494f158eacbea76`. The full base resolves and precedes the head. Initial and post-check source status were clean. The reviewed identity remains this commit/tree; no later publication identity is inferred. A different publication commit with the identical tree needs independent identity readback and binding.

At final sealing, the parent was concurrently publishing and adding documentation/evidence: the shared checkout HEAD had advanced to `4bf69bd5a20fd514fd127a44acd023c9cff251e6` and its status was no longer clean. The exact changed/untracked path inventory is retained in `review-seal.json`; only filenames, not other reviewer contents, were observed. This later checkout state is not the reviewed candidate, and this report does not qualify it. The immutable reviewed commit/tree and three sealed document hashes above remain the review subject.

Evidence: `packet-bindings.json`, `validation.json`, and `input-inventory.json`. The input inventory binds 23 packet/intake/source inputs and all 199 issue-comment records, distinguishing semantic reading, targeted excerpts, AST-only validation, and hash-only inspection.

## 2. Independence and exact reading scope

The governor expressly selected ordinary Stage 6.i cold review. I read the installed implementaudit spine, `references/plan-lifecycle.md`, `references/child-agents.md`, and `templates/child-agent-report.md`. I did not load `audit-assess`: its separate executing-package/route envelope was not supplied, and the governor chose the ordinary review route.

The governor states this reviewer was created with `fork_turns=none`. The capsule supplied the immutable subject, questions and authority boundaries, without authoring rationale. The three deliverables themselves, including their self-check text, are the review subject. File inventories exposed names of other reports; their contents were not opened.

Primary requirement inputs read in full:

- `intake/issue-215.md`, SHA-256 `221593ebd60a703593daf5b6a9ce25dd041d954e983c1dc3d3bbab1820f0b697`.
- Eight complete primary comment bodies: **5638756120, 7207873520, 7225944671, 7294580389, 7294659581, 7300021965, 7308669725, 7341562914**. Corpus file SHA-256: `1377485782539f7080e33fc9cd10cc62ade53d56599e1842ee3a23b3ad2f8b75`.
- Repository root `AGENTS.md`.

All 199 comment records were structurally inventoried by ID, heading, size and body hash. I do not claim a full semantic reading of all 199 bodies. The full issue and the eight governing/current primary comments establish this review's acceptance comparison. Historical primary comments summarize earlier receiving; I did not open their linked reviewer reports or adopt those reports as this review's verdict.

Comment 7308669725 names normalized successor #320, but later comment 7341562914 expressly says #320 was closed as a duplicate of #215. I rejected a possible stale-record finding on that evidence rather than treating the superseded migration notice as current scope.

Excluded contents: `SOURCE-REVIEW.md`, `HARNESS-KIT-REVIEW.md`, other linked/current reviewer reports, author working notes and current author conversation history. The author's two validation JSON files were hashed only for the seal; their logic or findings were not consulted. E01–E20 evidence bodies were not independently re-adjudicated here. The draft correctly treats them as scoped/received/historical or still requiring retrieval and final binding.

Source inspection covered the actual CLI dispatch/parsers, public installer, trigger/payoff and calibration contracts, current native receipt-clock validation, reported-window/host binding, selected fixture setup and amendment controls. The exact files, hashes and reading depth appear in `input-inventory.json`. This was not a full source-code audit.

## 3. Findings and dispositions

| ID | Status | Evidence and finding | Remaining boundary |
|---|---|---|---|
| K01 | PASS | Kit §1 and map §§1,3–5 retain all fourteen numbered criteria, five additional items, and four conjunctive amendment controls. TC06 old-consumer duties and TC11 historical validity/current-use invalidation remain distinct. | The complete live canary remains open; a fixture result does not erase any predicate. |
| K02 | PASS | Item 1 follows ruling 7294580389: live telemetry on `7b555d70…`, consumers at fixture scope on F, live accepting rotation NOT_EXERCISED, unavailable producer/issuer/grant/tokenizer fields unclaimed. Replay is forbidden; no further native item-1 run is required. | Prospective producer/calibration work does not reopen the award; actual product custody and lease guards still govern an effect. |
| K03 | PASS | Historical numbered 1–4 and 6–14 and additional item 3 retain their subjects. Map §7 requires exact-F checks, owner comparisons and honest missing-body records; numbered 11 requires registry/package/isolated-install/current-consumer proof. Both item-3 proof limits remain. | No original award was fabricated or received census promoted to an award. Final carryover remains unresolved. |
| K04 | PASS | Kit §§5–6 preserve actual same-subject/H0 chronology, entitled first-only JOIN, second uncovered/pending, an eligible accepting rotation, and independent derivation sealed before comparison. Ruling 7294659581 remains live. The 11,157-byte non-trigger and incompatible 252,020-byte historical pair remain adverse facts. | Two genuine events or a JOIN alone cannot supply a projected successor. Padding, forcing, replay and synthetic migration remain prohibited. |
| K05 | PASS | Source dispatch and parsers match the public rotate/read/resolve/recover/C02 argv. Separate STATE/ROADMAP reads use the same pointer. Package/materializer/install options match their owners. The kit correctly warns against shell `claim-run.sh --help`. | These are supported shapes with unresolved principal inputs, not executed effects. |
| K06 | PASS | Source confirms OR boundaries 131,072 bytes / 32,768 tokens / 2,500 bp, both payoff minima 32,768 bytes and 8,192 tokens, pinned tokenizer/encoding, and bounded current freshness. The current receiver rejects future reported-window wall receipts. Configured headroom is distinguished from physical remaining context. | Historical archive interpretation is not a current lease; unavailable health is not fabricated. |
| K07 | PASS | Sixteen named `file::class[.method]` test selectors resolve against exact candidate source, including dynamic crash-test registration. Eight pure input tests and the one selected current-window regression passed. | No full registry, package, public-claim, native or complete mutation-bank rerun is claimed. |
| K08 | PASS | Kit §7/map §6 preserve applicable W-FULL accounting and 60,000 ms / 201,326,592 bytes, product-caused correction and affected rerun, bounded non-product second attempt, original failures, cumulative storage and distinct technical/owner N/A. | Prior subjects are not F measurements; missing applicable measurements are not N/A. |
| K09 | PASS | The template is explicitly not product input, leaves fields null/UNRESOLVED and sets runtime authority NONE. The kit appoints no producer, grant, store, observer, currentness writer or protected-profile operation. C02 retains genuine event, complete census, independent issuer and host readback. | No authority fabrication was found; this review grants no effect or acceptance. |
| K10 | BLOCKED — final receiving, correctly disclosed | Final package/install/current-consumer evidence, exact-F carryover census and final decision are unsupplied in this sealed draft. Later root registry work was not consumed as a pass. | This blocks final readiness, not draft quality. Supply immutable evidence and verify affected identity/source changes. |
| K11 | BLOCKED — native inputs, correctly disclosed | No supported naturally eligible authentic subject with both payoffs, selected producer where needed, complete live same-subject rotation/canary, or actual C02 publication is supplied. | These are genuine evidence/host/owner dependencies, not document defects that can be filled with invented values. |

No required patch is raised. No new material owner decision belongs to this reviewer. The existing owner decisions are applied; final exact-subject acceptance remains separate.

## 4. Minimum scarce-inference path

The path is reasonable: finish source freeze, source comparisons, needed deterministic controls, registry, package/install readback and deterministic subject eligibility before an accepting native attempt. Accepted work carries through source/premise checks. Item 1 needs no extra native run; unchanged item-3 sources do not require recreated historical occurrences.

The actual subject is the controlling blocker. An 11,157-byte pair cannot save 32,768 bytes, regardless of more model tokens. The kit preserves that arithmetic and forbids padding. It does not claim that further source-only turns will enlarge frozen canonical bytes. Any different/later authentic supported subject must establish its own eligibility and same-subject occurrence bindings. Exact byte/token admission avoids inventing unavailable physical-window authority while retaining both payoff minima and currentness/custody gates.

The indispensable live work remains the genuine natural occurrences, exact H0 relationship and first-only JOIN, accepting rotation of that eligible same subject, then separate cold semantic receiving. Rotation itself remains zero-model. C02 proceeds only with its own actual event, entitlement and complete census. The kit does not schedule speculative inference merely to obtain volume.

Optional editorial improvement, not a gap: when filling final bindings, repeat the deterministic eligibility/payoff feasibility gate immediately before live step 2. This makes the existing §2 dispatch stop and §5 admission requirement especially visible to a literal executor; it creates no new requirement or authorization.

## 5. Checks actually run

| Check | Observed result | Retained evidence |
|---|---|---|
| Seal, committed-copy equality, ancestry and tree | All three files match; base precedes head; tree matches | `packet-bindings.json` |
| Sixteen named test selectors | All exist; one is dynamically registered | `validation.json` |
| `python3 -B fixtures/canonical-state-rotation/input_contract_test.py` | Exit 0; 8 tests; no skips | `logs/input-contract.log`; SHA-256 `79f572d778c13803ae2fc154bf0e8f55cd79880834fcde0f6c13c5a23ab8b130` |
| `python3 -B fixtures/canonical-state-rotation/native_preparation_test.py PortablePreparationShapeControls.test_current_revision_checks_window_wall_receipt_without_refreshing_history` | Exit 0; 1 test; no skips | `logs/current-window-receipt.log`; SHA-256 `d0f1e19a9fc2c6be1d6fe29c0bad01f1e99e75f01cc9cf013d7dc82a760babb7` |
| Package Python CLI help | Exit 0; expected flags | `logs/package-cli-help.log` |
| Claim companion Python CLI help | Exit 0; expected parser | `logs/claim-companion-cli-help.log` |
| Source status before and after | Empty | `validation.json` and recorded initial check |

`validation.json` records actual interpreter, cwd, argv, outputs, exit, duration and log digests. Temporary files were directed into `kit-cold-review/tmp/`; bytecode writes were disabled. No native process, network inference, account action, install, publication, source commit or protected profile was used.

## 6. Adverse evidence and limits

The draft preserves original cost/calibration failures, incomplete accounting, refused same-version updates, source/custody/identity/ref failures, skipped or timed-out checks, the environmental public-claim refusal, the original seven-mutant result distinct from two later added mutants, mistaken reservation and denied dispatch, wrong-original-response history, native non-trigger and incompatible historical large subject. This review does not replace those with its nine passing constructed tests.

No required validation failed or was retried in this lane. One report-authoring `apply_patch` request was rejected because it combined delete/add operations on the same report path. It made no mutation; the report was then written directly to the authorized task directory. This authoring-tool incident is not a product/test result. The first substantive disposition is this FINAL report; the earlier skeleton was PARTIAL.

Later source/package work described by the parent was not promoted from second-hand status. In particular, the parent-reported interrupted registry has no terminal PASS here; its restarted run needs its own final evidence. The E01–E20 raw evidence bodies, full historical source correctness, full package/install, native observation/producer admission/currentness/rotation and W-FULL are outside this bounded confirmation.

## 7. Terminal disposition and next action

Draft quality is checked. Final-candidate/package receiving and native acceptance inputs are explicitly blocked. Full semantic review of all 199 comment bodies and full historical evidence re-adjudication were not performed and are not claimed.

Next smallest safe action: root retains this report with the exact packet, supplies final immutable candidate/package/install evidence and the F census, and obtains affected-only receiving before native dispatch. Changed document meaning needs a new digest and affected review. An identical tree under a new publication commit requires identity readback and binding.

Read-only confirmation: source, intake, sealed packet and existing reports were unchanged. All review-created files are under `kit-cold-review/`. Owned resources are that directory, retained logs, validator, JSON records and a pure-test temporary root. No external resource was acquired or remains owned.

AGENTS_UPDATE_DECISION input: no new durable repository rule is proposed. Existing rules already cover the reviewed boundaries; no recurring source defect was found here.

Evidence boundary: review evidence only. No edit, commit, push, merge, install, index, export, release, publication, native effect, acceptance, lifecycle transition or issue closure is authorized. No currentness or completion marker is issued.

PASS
