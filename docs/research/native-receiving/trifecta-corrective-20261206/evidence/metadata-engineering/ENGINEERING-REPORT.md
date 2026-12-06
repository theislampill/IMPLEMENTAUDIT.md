# RETRO-SSS-001 — metadata engineering handback

## Disposition and exact subject

**Prepared repair; focused gate PASS (local fixture/source-boundary proof only).** Final BWP/AMA receipt, producer/source selection, final composed candidate and actual-main qualification, independent supplemental acceptance and closure remain held with the coordinator. This report is an authoring/verification handback, not an independent accepting act.

The assigned integration baseline was `61cd36886d3857f9897f15b4b80185257396834f`, tree `804317bcbc30b4437eef8a7014f55caf565527a7`, branch `fix/trifecta-retrospective-20261206`. At handback the coordinator's separately committed CSS change is HEAD `f741a532433962cfbd22ae9d6e1328a822b051e1`, tree `7c7bb49e353f113609679368e9c3a99fe3199286`; this lane's two changed files remain uncommitted. This lane did not mutate the main checkout's Git branch/index, publish, modify issues, or change producer pins/loaders.

The production builder is frozen at SHA256 `8e25f4bfda586c36b8df7031c38eefdf9c5f79b7a9ff1bb055f75ca4b7b399d0` (55,181 bytes), replacing baseline `b1084a674308790bf106419f43c330203f7e4d2e826458fc889eacbab61c666f`. The fixture is frozen at SHA256 `335051ffa235d20b48a348c2aa0035d336c44f13ac28b4b4e5680c17a243c229` (27,738 bytes). `tests/package-contract.test.sh` is unchanged; its existing registration already runs this fixture and preserves non-Git structural validation. `SOURCE-MANIFEST.json` binds these hashes and the raw evidence. The exact two-file patch is `source.diff`, SHA256 `d213323e1441bfb3261374c50dcea579a1166f7537969836765f3ab8c64aea4f`.

## Native correction and rationale

The change adds 25 lines to `scripts/package-contract.py`, with no source deletions. A single fixed-population `require_metadata_sources` helper uses the existing Git-output owner to establish tracked membership and `lstat` to establish a regular direct non-symlink at each required pathname:

1. `package/implementaudit-package.json`
2. `.codex-plugin/plugin.json`
3. `.claude-plugin/plugin.json`
4. `.claude-plugin/marketplace.json`

The helper runs before CLI semantic intake for build, verify and plugin installation. It also runs first in `artifact_payload_entries`, which covers direct producer calls, and first in direct `verify_artifact`. All four inputs are checked for both projections, including standalone's nonembedded manifest prerequisites. The guard precedes JSON reading, archive writes, strict-verifier source-state checks and installation mutations.

`validate_contract` remains available for legitimate structural/non-Git semantic checking. The nonshipping budget and pinned C02/OR source-materialization routes retain their existing behavior. Dirty tracked regular inputs remain usable for local derivation/default verification, while strict installation retains its truthful clean-source requirement. There is no new builder, validator or shipping bypass, no repository-wide link rule, no hard-link restriction and no ancestor/race-resistance claim.

## Independent expectations and decisive fixture design

This lane received `evidence/sss-receiving/PROSPECTIVE-ORACLE.md`. Its expectations are distinct from this authoring report. The source-boundary fixture now covers all four paths against five actual filesystem/membership conditions: committed direct symlink, committed ignored regular input, ordinary untracked regular input, directory and FIFO. Each cell independently records/asserts Git membership, `lstat` type and actual clean/dirty source state.

Before each mutation, known healthy member bytes are captured. Adversarial standard-DEFLATE archives are then constructed outside the mutated candidate payload derivation. Their inventory source uses the real mutated fixture commit/tree/status, and every inventory member byte length/hash is recomputed independently. Both rebuilt inventories are read back. No source identity, membership or metadata type is mocked. This prevents a stale archive identity mismatch from masquerading as metadata refusal.

For every one of the 20 path/type cells, the actual supplied-contract payload callable, supplied-contract strict verifier and shipping CLI verifier must reject the selected metadata path for the relevant `symlink`, `untracked` or `non-regular` reason. Direct and CLI producer calls must refuse before creating or overwriting either output projection. Actual Codex/Claude standalone installers and both plugin-install CLI host selections must refuse before changing absent or existing temporary destinations. Outputs/destinations are snapshotted around each call. All subprocess calls have a 15-second instrument deadline; a deadline hit fails the test. FIFO cases completed with attributed nonregular refusals, with no deadline reached.

A coordinated control links or ignores all four inputs, then changes every consistent description, including the nested marketplace description, while the real source identity stays fixed and clean. Both original and changed variants refuse through build and strict verification. The preserved original recovery witnesses remain separate; the completed historical investigation was not rerun.

Controls also retain healthy regular sources, real clean standalone installs, both projection source checks, semantically mismatched admitted metadata, existing linked governor-reference/broken/directory/root refusal, unrelated linked root README allowed and excluded, and truthful dirty metadata/payload developer verification with strict installation refusal. The existing shell suite continues to validate non-Git semantic fixtures.

## Command results and retained adverse observations

| Command / instrument | Actual result | Evidence and meaning |
|---|---|---|
| New linked-metadata regression against unchanged baseline owner | Exit 1; four per-path failures because direct payload calls accepted the links | `red-linked-metadata.log`; intentional red result, preserved rather than relabeled |
| Independent actual-identity strict baseline probe, all four linked paths × both roles | Exit 0; all eight strict calls accepted their internally consistent real-identity adversarial archives | `red-strict-metadata.log`; demonstrates the verifier oracle is discriminating and not a stale-source refusal |
| `python fixtures/package-contract/source_boundary_test.py` on initial corrected guard | Exit 0; 13 tests passed in 46.034 seconds | `source-boundary-first.log`; preliminary fixture before coordinated-witness addition, not final fixture qualification |
| `PATH="/workspace/scratch/28f6f8f7c32b/build-env/bin:$PATH" bash tests/package-contract.test.sh` on the frozen source/fixture hashes above | Exit 0; 14 source-boundary tests passed in 48.145 seconds, 45/45 installed-mode controls, 11/11 existing compression unit controls, final `package-contract.test: ok` | `package-contract.log`; final focused gate, including all 20 metadata cells and coordinated original/changed controls |
| `git diff --check -- scripts/package-contract.py fixtures/package-contract/source_boundary_test.py tests/package-contract.test.sh` | Exit 0, no output | `diff-check.log`; whitespace/diff check on the frozen bounded patch |

The first two retained results are expected demonstrations of the original omission. No material candidate implementation failure occurred in this lane. The first raw read attempted recovery paths relative to the repository rather than its workspace parent; it was corrected before source mutation and is not product evidence. A read-only filename glob for an absent canonical-plugin test family likewise returned no file; no validation gate was skipped as a result.

## Proof limits and remaining owner actions

The transport archives intentionally use the established test-only standard DEFLATE path. They prove source admission, inventory consistency, payload/source and install boundaries; they do not qualify governed canonical compressor output, budget reserve, release artifacts or reproducibility. The existing compression fault suite uses its declared unit provider. The installed Windows metadata rows remain modeled metadata, not native Windows qualification. No native provider, C5 execution, original-cell, JOIN, host discovery, release or real-home installation credit is supplied.

The changed builder requires a justified exact producer/source successor after receipt of final combined BWP/AMA delivery. No historical selection, held loader, source pin, native policy or old acceptance was overwritten. Independent source review and the coordinator's pinned actual build/probes can now use the frozen source hashes. Final composed and actual-main qualification must still wait for the applicable dependency and pin succession; no partial green test substitutes for those gates.

Rollback before integration is the bounded two-file reverse diff under the coordinator's ownership, retaining this evidence and any already-published continuation history. Restoration must not reset another writer or erase the original metadata defect's evidence. No additional source change is planned by this lane unless independent review identifies a material gap.
