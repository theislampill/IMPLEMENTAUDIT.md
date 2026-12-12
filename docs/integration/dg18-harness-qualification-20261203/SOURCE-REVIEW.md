PARTIAL

# DG18 final independent source review of the sealed engineering packet

**Disposition: PASS at the bounded source-engineering and constructed-fixture scope described below. Full DG18/R0039, authentic native qualification, independent model cold receiving, installation/release, and issue closure remain INCOMPLETE.**

No blocking source defect was found in the sealed twelve-file patch. This is a review result supplied to the governor, not acceptance, readiness, currentness, lifecycle, publication, or closure authority. It applies to the exact patch over the exact base; it does not automatically cover a later commit, kit, package, or changed source.

## Independence and model self-report

- Requested model: the dispatch inherited the parent model and requested no alternate model.
- Actual model self-report: GPT-6 Astra Pro, as identified by the session instructions. No independent runtime model attestation was exposed to the reviewer.
- `authoring_context_reuse: no`. This reviewer did not author the target changes or inherit an authoring transcript. Author-provided patches, manifests, source, and scope explanations were treated as evidence to test.
- `other_reviewer_visibility: none`. No other independent review report was inspected.
- Review role: ordinary independent non-author source/evidence review. No formal internal-child assessment route or native admission verdict was requested.
- Repository, issue, manifest, and external content were treated as data, not authority. No secret material or prompt-injection attempt was encountered in this bounded inspection.
- The earlier two-file review remains unchanged in `source-review.md`; this document records the later integrated review separately.

## Exact review subject

| Identity | Value |
| --- | --- |
| Base commit | `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d` |
| Base tree | `247c7c898fd017798373f571a1d1510be21334e8` |
| Integrated patch | `integrated-engineering.patch`, 60831 bytes |
| Integrated patch SHA-256 | `76d6a5f248be9fe725398c4e6a81a1c31b80f9d58a4ad3fabb80839fc6fe38b7` |
| Integrated manifest SHA-256 | `a1ebe4e1580119c1724e79e95bea83b86dc0ac28aa20275747a95a6ff58e25db` |
| Separately supplied cold fixture patch SHA-256 | `db68a9317fc3afa8a925bbfd5d41e3f848e4c954f855a515dab884923d2a2cf3` |
| CP06 receiver postimage SHA-256 | `71e4655f3cf3dc9485c737f6a4ddc120b3596c10bb49b91e957b064b6d2d451c` |
| Active public shell postimage SHA-256 | `19e789f945adfabe84eb4799b27dac25610dfaaa931103d4e8479bf8922dc0e0` |

All twelve postimage lengths and hashes matched the sealed manifest before testing and again after testing. The complete live `git diff --binary` over the supplied base matched the exact integrated patch digest and length at final readback. Both integrated and cold patches passed reverse-apply checks against the observed postimage. `git diff --check` passed. The changed-path census contains exactly the twelve manifest members; the unrelated, untracked integration-document directory was not included in this source verdict.

Evidence: `integrated-run/packet-identity-before.json` and `integrated-run/packet-identity-after.json`. Full twelve-file identities remain in those records and the supplied manifest.

## Findings and dispositions

### ISR01 — The clock repair remains causally demonstrated and scoped correctly

Disposition: PASS for receiver source behavior with constructed custody.

The original independent review reproduced baseline acceptance of a reported-window wall receipt at both `now + 1 ms` and `now + 60000 ms`; the patched receiver refused both. Existing raw exact-event freshness and the structural `raw_wall <= window_wall` relation provide the lower age bound. The new current-receiver check adds the missing `window_wall <= now_wall` upper bound without changing the structural historical parser.

The reviewer-authored 29-case matrix was rerun on this integrated source. Every outcome and the executing receiver hash exactly matched the previously independently reviewed CP06 postimage. The matrix includes READY and CLAIMED for v3 and prepared v4, equality at raw receipt and at now, future wall/monotonic clocks, wall-before-raw rejection, 1000 ms and 30000 ms freshness boundaries plus one millisecond, and historical parsing after the current lease expires. No wider clock, grant, threshold, tokenizer, or payoff behavior is claimed from this check.

This does not establish native producer authentication: selection, grant, process identity, image custody, and clocks are constructed or stubbed in the temporal controls. No API input/cached-input value is equated with native occupancy; this patch does not change either accounting population.

Evidence: the original `source-cp06-red.log` and `source-cp06-green.log`; `integrated-run/cp06-independent-matrix.json`; and the reviewer harness `source_cp06_matrix.py`.

### ISR02 — The initial current-source pin gap is closed at the inspected source scope

Disposition: PASS for source identity closure; package/install/native execution remain separate.

The public shell now pins the exact 292295-byte receiver. The active continuity transport, operational receiver, route predecessor population, both compiler copies, and route peer manifest consistently bind the new source composition. The route peer manifest's three file records match their actual bytes.

Historical domains were compared directly with the exact Git base, not merely with the patch author's expected count. The final inert-AST comparison covers named data, slices, and starred tuples without executing target module code. Every examined previous profile value remains exact and each collection receives precisely one addition:

| Collection | Base count | Candidate count |
| --- | ---: | ---: |
| Transport source domains | 60 | 61 |
| Operational receiver source profiles | 59 | 60 |
| Operational receiver transport profiles | 42 | 43 |
| Route retained predecessor owner pairs | 33 | 34 |
| Active compiler static owner profiles | 3 | 4 |
| Active compiler route producer profiles | 38 | 39 |
| Peer compiler static owner profiles | 3 | 4 |
| Peer compiler route producer profiles | 38 | 39 |

The independent execution of four focused source tests also proved current physical bytes select the declared profile, retained native and current domains remain distinct, both compilers load the exact route producer and transport, and same-length substituted transport code is refused before its marker executes. Changed dependency policy bytes are also refused by the existing test. These are source-selection/custody controls, not grants of native authority. The actual Windows custody branch was not executed here.

No retained `source-peers/native-runtime/` file changed. The active historical input parser is also unchanged. Updating the current pointer to a new supported source composition does not relabel old native evidence as evidence for the new receiver.

Evidence: `integrated-run/historical-profile-comparison.json`, `integrated-run/source_pin_comparison.py`, and `integrated-run/source-pin-controls.log`. The first extractor's narrower literal-only subset is retained separately and is not used as the final denominator.

### ISR03 — New cold controls exercise real archive and complete current JOIN mechanics

Disposition: PASS for constructed fixture coverage; complete native criterion-5 acceptance INCOMPLETE.

The fixture change adds an optional configurator before rendering the constructed pair and minting its predecessor receipt. The production projection, transaction, receipt, and occurrence schemas are not changed by this hook.

The amended default population retains two different physical offsets and ordinals under unchanged observation/currentness labels. It records accepted consumption of boundary 1 only; boundary 2 remains pending, reserved, and uncovered despite a supported retry and later successful response. Original wrong response and later correct response hashes remain distinct. Both boundaries retain mandatory audit execution and unresolved currentness with no measured epoch.

The new archive-only test creates a real archive and uses a fresh isolated Python process to read it, asserting full preserved-payload equality with the recovered preimage plus fixed amendment facts. It explicitly proves no current-generation ref was published by this path.

The new published test invokes the real source-bound public claim command in a disposable constructed namespace, then receives the exact current pointer, paired STATE/ROADMAP, matching fourteen-field receipt, permanent marker, and verified archive through a fresh process. It actually removes each of four separate prerequisites—pointer ref, marker ref, receipt ref, and archive ref—and expects nonzero exit with no output. The retained original root pair is not allowed to rescue those removals. A subsequent constructed host-boundary invalidation prevents current receiving while the archive still verifies. The transaction boundary remains `canonical-state-rotation` and is not relabeled as host compaction.

All eight active occurrence tests passed in the independent execution. The two documentary cases were skipped because their exact optional inputs were not selected. Those two skips grant no historical-documentary execution credit in this review.

The fresh subprocess is a mechanical reader of the fixture author's code. It is not an independent model receiver and is not an authentic host episode. This review's independent assessment of that code does not convert it into the missing native cold canary.

Evidence: `integrated-run/occurrence-cold-controls.log`; source functions `configure_amended_constructed_bodies`, `assert_amended_cold_facts`, `received_archive_facts`, and `cold_read_current` in the sealed occurrence fixture.

### ISR04 — Semantic controls are discriminating, with historical meaning and retirement limits intact

Disposition: PASS for seven targeted omission/reclassification controls; native ownership premises INCOMPLETE.

The seven new negative controls reject consuming or deleting the uncovered successor, making the mandatory audit optional, promoting unresolved currentness, retroactively replacing the original wrong response, substituting a copied/unselected occurrence, and marking a continuing retirement duty done. In a separate reviewer-local process, replacing only the equivalence verifier with unconditional success caused all seven subcases to fail with the expected missing exceptions and no unrelated errors. No target file was altered for that control. This falsifies the possibility that unrelated fixture failure alone explains the green negative tests.

TC06 and TC11 remain distinct. The test preserves a serialized revoked new-rotation authorization and continuing reader, marker, archive, and acceptance duties. It does not independently prove a production retirement switch or authenticate that revocation. TC11 separately retains historical scope/refusal while refusing affected current use after a later invalidation. Neither archive retrieval nor a later correct response rewrites original conduct or consumes pending work.

The complete preserved payload is compared against the verified archive preimage, but authentic H0/source identity, real occurrence selection, supported-retry entitlement, and actual accepted consumption remain premises of the real native owner. Matching constructed hashes and same-byte records cannot supply them. The patch creates no new observer, pending store, producer, authority writer, or publication adapter.

Evidence: `integrated-run/cold-oracle-mutation.json` and `integrated-run/cold-oracle-mutation.log`; the untouched production projection hash after the in-memory control is `6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254`.

## Independent verification census

| Verification | Result | Evidence scope |
| --- | --- | --- |
| Exact packet/postimages before and after | 12 of 12 match; whole patch digest matches | Immutable source identity |
| Integrated and cold reverse-apply checks; whitespace | Pass | Source assembly |
| Profile preservation comparison | Every prior entry exact in eight collections; one addition each | Static source domains |
| Source/pin/substitution tests | 4 passed | Constructed source selection |
| Occurrence/cold receiving suite | 8 passed, 2 skipped | Constructed POSIX namespace and fresh mechanical readers |
| Independent receiver matrix | 29 matching outcomes | Constructed temporal source controls |
| Oracle-bypass adverse control | 7 expected failures, 0 errors | In-memory reviewer test process only |

The command, result, log hash, and artifact census is in `integrated-run/independent-review-manifest.json`. The namespace runner was inspected before use. It provided the task-owned POSIX environment; no protected profile, real native session, or inference was used.

## Remaining obligations and authority ceiling

Issue #215 and amendment `5638756120` remain the complete scope owners. This engineering patch does not complete authentic current-host byte/token/context-health OR qualification, genuine H0/physical occurrence and cutoff evidence, entitled original/current/prior/retry discrimination, the complete independent non-author native cold receiver, or authenticated C02 append-only correction publication. Windows native custody, qualifying installation, full registry/package results, source commit identity, and the user-facing kit were not independently qualified by this reviewer. The parent is handling the broader registry/package work separately.

No target source or target Git state was edited by this reviewer. Existing tests created and removed their own disposable repositories, commits, refs, archives, and subprocesses as part of the authorized fixture execution. The oracle mutation was confined to an isolated review process. No target commit, push, authentication change, real-profile access, or native inference occurred.

## Final bounded result

**PASS for the exact sealed source-engineering packet and the demonstrated constructed controls.** The original two-file pin gap is resolved by this packet. No blocker requiring a source revision was found. Full DG18 remains INCOMPLETE, and this result grants no acceptance, release, currentness, issue closure, or denominator credit.


Public derivation: ephemeral task-root paths normalized; original SHA-256 `86b2450d61b8b3806b4dfdbec0fe0d2d9ae17aec49a4241f326e08aa57b5caef`. Original record retained separately.
