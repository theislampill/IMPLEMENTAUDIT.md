# NativeClaim fixture source-role repair

Report state: FINAL for the bounded author patch. Independent source review is PENDING. Four Windows outcomes remain OUTSTANDING / NOT EXECUTED.

## Exact object and author role

Author: `/root/kit_cold_review`, GPT-6 Astra Pro by host/developer self-report. This is authorized implementation, not independent review of my own work. The root assigned one test-file repair after the independent source reviewer's diagnosis. I received that diagnosis through root's task, independently read the actual owners and retained R3 failure log, and implemented only in a separate task-owned checkout. No sealed diagnosis report body was available at this packet's execution frontier; that absence is not represented as a completed read.

The scratch checkout was independently cloned with `git clone --no-local --no-checkout` from the root's local object store and detached at actual source commit `17a384de51992b887d98ee5edbdc7e53dd7204db`, tree `e86b593fb26265caee36bae4b9407b7f0bc4306d`. It was clean before edits. `checkout-events.json` records both actual exit-zero operations and log hashes. The root checkout, tracked source, index and controller were not changed by this author. The installed governor's current controller was read and continuity required at G0007, receipt `refs/implementaudit/continuity-receipts/dg18-pro-recovery/G0007@838ade94b49cda771f90171b7304f4d447479642`. There was no new author host-boundary claim during this repair.

## Cause and authorized correction

The existing `NativeClaim.select_fixture_owner` reads the current mechanical H0 peer with SHA-256 `5bb21eed89945a8da97857f980b1f85a06dc07df47b25475b9173f23e82ce8f8`. Its unchanged checksum assertion expects the separate historical native template SHA-256 `8d6e51fcd82ab3d236c5b6707129228a73483fcb7700825c42b0fb797cef9ebf`. The correct 133,273-byte preimage already exists at `test-support/native-preparation-history/compaction-source-owner-codex-app.py` and is selected by the existing `native_preparation_test.py` fixture. Both physical sources and their actual hashes were read; no replacement template or product pin was invented.

The one-file repair changes that fixture's source read to the existing retained native path and preserves the exact checksum and single-selector assertions. Separately, an actual `os.name == 'nt'` unittest gate marks the historical `NativeClaim` class's Windows filesystem/Git custody requirement. The current owner explicitly falls back to historical native-ref custody unless an actual fresh POSIX native-operation witness exists. This fixture does not have that witness, and the patch does not fabricate one or mock a custody acceptance. The four operation bodies, helper setup/state/wire/rotation logic and `PhysicalOwnerIsolation` remain unchanged.

Four portable controls use the real `NativeClaim.select_fixture_owner` method with physically written task-owned source-role files. They retain the real claim-owner module, checksum gate, profile construction and materialization, then deliberately raise a sentinel at `_native_selection_v1` before any native selector execution. The positive requires exact fully materialized bytes from the 8d6 template. Mechanical5bb, a same-length one-byte native drift and foreign valid source must refuse with both actual/expected digests, without selector invocation or a materialized owner file. These are source-role controls, not native admission, rotation or Windows execution.

## Exact patch

Only `fixtures/canonical-state-rotation/native_claim_test.py` differs in the scratch checkout: 87 inserted lines, one removed line. Most additions are the four portable regression controls and their task fixture setup.

| Identity | Bytes | SHA-256 |
|---|---:|---|
| Original fixture | 15340 | `8e4fc98abb4da841349710fb96a2710e41ecd1af4851a211a778c016a931ddd9` |
| Frozen successor fixture | 20410 | `7c58c9ec98ce850870db763b91a2074882216ac111e2355ee1e4fc28b507fc87` |
| Complete one-file patch | 6620 | `b89e2d42ad327034deb965d317376a40f0178495e811914adf551114b39442d3` |

`source-manifest.json`, `before/native_claim_test.py`, `before/native_claim_with_controls_red.py`, `after/native_claim_test.py` and `native-claim-fixture.patch` bind the exact source phases. The root fixture remains at the original digest above. No product owner, source pin, selector guard, retained template, Git/controller or ledger file was edited.

## Actual RED and GREEN

| Run | Actual result | Evidence |
|---|---|---|
| New source controls before selector/gate repair | Four cases: one passes, three fail; exit 1; test time 0.479 s | `runs/source-controls-red/controls.log`, SHA `8c98eef599892e1107a05281717bae9e7446a91a995f1b848dfa02c382353a03` |
| Affected successor selections | Nine discovered: five portable cases pass, four actual-Windows cases skip; zero failures/errors; exit 0; test time 0.760 s | `runs/affected-controls-green/controls.log`, SHA `b94225bf478c0df71f06a386c98ee4a06aa6031bb11fb4c607c916d0a08d46b3` |

The original positive fails on the actual 5bb-versus-8d6 mismatch. The drift and foreign negatives also fail before the fix because the real method reads the wrong source and therefore refuses for the wrong digest. This prevents a generic exception from satisfying the adverse controls. After the repair all four source controls and the unchanged portable physical-owner isolation case pass.

The four reported skips are the four existing NativeClaim operation outcomes. They are not counted as successful executions or qualification. They still require an actual supported Windows environment with the fixture's other existing prerequisites. No Windows host or native path was launched here.

Each actual command, minimal environment, cwd, start time, elapsed time, exit and log digest is recorded in its run's `result.json`. The Python executable was `/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12`; tests used task-owned temporary/evidence directories and no inherited credential environment. Test children and temporary directories ended with the bounded process; no server or provider was launched.

## Original adverse evidence retained

The root's earlier R2 native-claim bank discovered five cases, with the portable physical-owner case passing and four setup errors due to physical interpreter custody. The later R3 selection reached the four NativeClaim bodies and produced three template-digest failures plus the public native route's Windows local-drive-custody mismatch. R3 exit remains 1, with its original 5,519-byte log SHA `2a83199ae63354775e806cf9abb8ef7cc0fce18a8f4ceaaa9de4f6794e19daae`. Those original files and their supplied execution metadata/results are copied unchanged under `received/`; `adverse-evidence-identities.json` records their bytes. They were received, not rerun or rewritten by this author. The broader token bank's earlier successes and other failures retain their own root-owned records.

## Verification and remaining scope

`static-verification.json` records the complete affected AST comparison: after removing only the added import, Windows decorator and portable control class, and restoring the one declared template-read assignment, the whole fixture AST equals the original. All nine other NativeClaim methods, including all four operation bodies, are identical. `PhysicalOwnerIsolation` is identical. The checksum assertion is unchanged. All five other bound source/helper/history dependencies remain byte-identical, and the root fixture is unchanged. The one-file `git diff --check` completed with exit 0.

No token-admission bank, native-OR bank, prior seventeen-case population, package build/install, full registry, native runtime, provider, inference or protected-profile access was repeated. This test-only change is outside packaged runtime payload; its exact source/evidence and future commit identities must still be handled by root's normal receiving. It supplies no whole-registry, native or Windows qualification. Root will apply the separately reviewed patch after the documentary checkpoint; rollback is discarding this task-owned patch or restoring the one original fixture in the eventual authorized integration.

The frozen author packet is ready for the separate non-author reviewer. Root retains application, census, source-manifest, publication and acceptance decisions.
