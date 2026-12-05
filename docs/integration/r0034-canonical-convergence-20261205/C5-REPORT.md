# R-0034 C5 source-binding repair — final receiving

## Disposition and exact subject

The C5 binding repair and its affected local source/offline controls pass on clean commit `05e67bb8ee1e4c080c6c0310ac5d7491c037f5da`, tree `e4eb19cf873d9e2204c40fe03112fdddb232e5af`. All 14 C5-owned source files and the received 106,047-byte builder are unchanged after the final controls. There is no pending C5 test session.

These results are bounded source and constructed offline evidence. They do not qualify the installed Pro route, provide authentic host events, grant account replacement or operational trust, relabel canonical run 47570367371, or complete R-0034.

The complete scoped source patch is `CORRECTED-FINAL-SOURCE-PATCH.diff`: 468,309 bytes, SHA-256 `e649cb67b039d698b6ca5aa7df781eef208b7cec2c5837510be996ffc9951059`. Its baseline is public commit `2ff3c94fe495a7ed2d399973f249eb06541c74be`; the final source includes actual merged SPR main `e8019e861e547e620f4ec81785692e51e8836d80`. `CORRECTED-FINAL-SOURCE-FILES.json` records every exact C5 file identity. `FINAL-RECEIVING.json` binds terminal statuses, logs and the closing source receipt.

## Cause and correction

Canonical run 47570367371 selected the older V37 profile while its tree contained the newer readable compiler. V37 expected 261,835 bytes with SHA-256 `f38775639b47d60451236728ad6fd4620bfb1169ccf993db59bf79b08770102a`; the actual compiler is 261,995 bytes with SHA-256 `873654f68ee074029df44b6bc04e1d296d40d3ec7ea25282e22c9ed4bd91d334`. The exact 160-byte compiler delta adds two exact native route producer hash/length pairs; it is preserved in `CAUSAL-COMPILER-DELTA.diff`.

The older profile also inherited the SSS builder, expected 75/72 archives and 66 governor paths. The current implementation needs its own reviewed builder identity, expected 77/75 archives, 69 governor paths and the existing projection's three route-peer/manifest inputs. Correcting only the compiler pin would have left these dependencies inconsistent.

A separate exact revision, `R5_HOSTED_UBUNTU24_R0034_READABLE_SOURCE_20261205_V38`, now binds the current compiler and new base/execution fixtures. Its runtime/provider, directory and ACL, correspondence, continuity and execution policy fields remain identical to V37. Authority remains `NONE`. The execution fixture changes only its base selection origin and authoring annotation. The new base fixture changes the producer-builder pin, expected archive counts, six explicit payload additions and authoring annotation.

The final production chain is:

| Binding | Bytes | SHA-256 |
| --- | ---: | --- |
| Full current compiler | 261995 | `873654f68ee074029df44b6bc04e1d296d40d3ec7ea25282e22c9ed4bd91d334` |
| Approved package builder | 106047 | `ddf082c90981a3e15f4e142c3d3c6577d020a64aab50d47236f84da21e4462f5` |
| V38 base fixture | 8682 | `6f9b84e780c41fa942626967d7a6a4416bcf9e8f90b2ee276baec76ec494c7e0` |
| V38 execution fixture | 9727 | `ec52b36c8f3f56b2dd90ba962f63af141fffb0b8290bf16f3e5a5fc4bf26929f` |
| Source loader | 99150 | `87a2f528ea03b359c8f20eaa1bca12bb12b414dcb5e6f80c6b6e21d38a04d033` |
| Held setup reader | 92358 | `faf21dbeb0bda287305cf0ed3ee64beb0143d55bd8f9a07028e2eb33e056fbda` |

The three exact V37 source preimages—loader, compiler and builder—remain physically available under `test-support/r0034-readable-c5-history/`, with a manifest naming public source commit `449fdfdf09950321df268ae60fcb03e67824a34e`. Existing profile tables and historical source bindings are unchanged. The new loader uses an explicit retained compiler path only for its matching historical digest. The held setup owner adds one exact length/hash and one explicit branch. There is no wildcard source admission or search for a convenient matching digest.

The native JOIN reader adds the one reviewed current compiler digest to its exact historical entries. Its following host, currentness, continuity, worker, RETURN, JOIN and custody checks are unchanged.

## Dependency closure and SPR

V38 declares 80 payload inputs, including all 69 actual governor files. The six additions over the old selector are the governor's `host-runtime-view.py`, `route-ordinary.py`, and `route_request_policy.py`, plus the route peer's `SOURCE_MANIFEST.json`, `route-transaction.py`, and `route_request_policy.py`. The final builder adjustment reads an existing governor owner and adds no input path.

All six modified SPR packaged paths are in the declared payload set, including `resolve-durable-identity.py`. They are not separately pinned execution members or producer programs. Five equal the received SPR component bytes; the combined transcript contract preserves both contributions and is 41,488 bytes, SHA-256 `adab9acb1abe756860708a8f749cd4b5a553d92c5f254fde7fb39c8b15a02c5b`. `SPR-INPUT-INTERSECTION.json` and `INTEGRATED-PREBUILDER-RECEIVING.json` preserve the inspected dependency relationships and actual combined source receipt.

`ALL-LITERAL-CONSUMERS.json` preserves the initial compiler, builder and loader dependency census. `FINAL-LITERAL-CONSUMERS.json` rechecks the final worktree, classifies every active match, and confirms that the superseded R-0034 builder digest has no stale active consumer. The current builder chain is the V38 fixture/loader/setup chain and the separate semantic-preservation fixture maintained by the package owner. Historical SSS profiles and historical source/evidence records retain their original identities. `CHANGED-OWNER-PIN-CLOSURE.json` records that the previous setup, native JOIN and affected test-owner digests have no further active literal consumers; the previous loader digest is consumed by its held setup reader.

## Received final controls

All three final commands ran sequentially in the distinct disposable scope `/home/agent/r0034-recovered/test-tmp-after-reconnect/c5`, against the same clean commit and tree. Each exited with code 0, and its complete raw log and terminal JSON were received before the next command began.

| Gate | Received disposition | Raw log SHA-256 |
| --- | --- | --- |
| C5 source bank | 29 PASS, 2 explicit optional SKIP; 31 total, 14.042 seconds | `82a466eca55bc46c55899ea26a09b0d4dbf2ae953d5ae5a7e0c882c5b477e036` |
| Actual current composite reader | 1 PASS, 2.457 seconds | `5e0fcd0531b03df4521f48e6bbd1e380f39dd43eb52d236c2b413d3384584a50` |
| Native JOIN offline bank | 9 PASS, 2.232 seconds | `f4641e3f8be8cd66cfa8343d1a451d19df0a54612fd2081605afc0e7cfa6a380` |

The source bank checks the current exact inputs, all old declarations, intended current/retained compiler and builder substitutions, every missing payload entry, an extra governor path, altered fixture bytes, wrong profiles, and captured-source drift. The positive current test compares the declared governor set with the actual worktree. The current composite reader receives the active source while fencing producer dispatch.

The native source control checks three real compiler preimages and each preimage plus one added byte, stopping before compiler execution. The remaining JOIN tests use constructed offline graphs and disposable test children; they exercise missing, stale, duplicate, foreign, changed, truncated, whitespace, worker-failure and unclaimed-run behavior.

Two older controls remain unexecuted: `test_stale_v9_loader_cannot_claim_the_actual_builder` needs `--baseline-loader`, and `test_stale_v10_loader_keeps_its_exact_tuple` needs `--baseline-v10-loader`. They are explicitly SKIP, not PASS. No optional investigation was added to obtain those inputs.

## Adverse and interrupted results retained

The initial provisional five-case source attempt failed before any test because fixed historical Git objects were absent locally. Read-only object recovery preserved the fixture's prohibition on lazy fetch. Its later provisional five-case run passed, as did the provisional nine-case offline JOIN bank; those remain bound to their earlier source subjects.

The first three final runs were interrupted by an execution-server disconnect. Their surviving logs are partial and their terminal JSON receipts are absent. They remain UNKNOWN. `SESSION-RECONCILIATION.json` preserves the exact partial log bytes/hashes, missing exits, missing former workspace and limited process visibility. Fresh attempts were explicitly authorized only after source recovery and receipt reconciliation. No old test outcome was inferred from silence or replaced by a new result.

The recovered source bank on commit `44b60b62029e5a1188a0232e578c79d6a3136d5d` then ended with 27 PASS, 2 ERROR and 2 optional SKIP. The common setup had incorrectly added V38's three governor files to an older pre-F fixture. Both affected negative controls therefore stopped at the population guard before their intended guard. The exact repair removes four setup lines; the V38 helper still independently constructs all its declared inputs. `HISTORICAL-FIXTURE-POPULATION-FIX.diff` and its receipts preserve this correction. The later clean candidate above passed those intended controls.

Canonical run 47570367371 remains FAILURE. Its original compiler refusal and continued workflow step remain adverse evidence. This lane launched no replacement canonical campaign, initialization trial, installation, account replacement, product/native operation, Git publication, merge or release. The actual installed Pro route, authentic host-event gap, owner decisions and remaining A1–A12 work remain Root's separate duties.

## Final C5-owned source identities

| Path | Bytes | SHA-256 | Mode |
| --- | ---: | --- | --- |
| `IMPLICIT_STATES.md` | 56713 | `bcf886fa82b842910df5aa42ae2a0048517a8fbdf083f1fe14a59815e0fc9465` | `0644` |
| `scripts/load-work-graph-c5-executor.py` | 99150 | `87a2f528ea03b359c8f20eaa1bca12bb12b414dcb5e6f80c6b6e21d38a04d033` | `0644` |
| `scripts/qualify-work-graph-c5-setup.py` | 92358 | `faf21dbeb0bda287305cf0ed3ee64beb0143d55bd8f9a07028e2eb33e056fbda` | `0755` |
| `scripts/native-join-completion.py` | 25681 | `98c057ee526ba0348b9352028e94b7004883668f444800d44a84d7db0f77f907` | `0644` |
| `tests/c5-current-source-receiving.py` | 64360 | `ec04b4c533d96cf78e5acc451c3d0aff53413eb69535d48a45d1d629387a293a` | `0644` |
| `tests/c5-selected-source-fixture.py` | 19195 | `f5c08da7ace2028c6bef94cbe0bfee15555254deeeed130fa4d95c613ab7113b` | `0644` |
| `tests/composite-source-cases.py` | 216599 | `22cfabfa0e58417d180e2343de04c9d0413ffd0c60570d0389b4351985be648a` | `0644` |
| `tests/native-join-completion-cases.py` | 8922 | `fe8f2d4d99840c8de6b78b40357f6d12b8912f834ff999d5f2ef6abc2115c72a` | `0644` |
| `fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-r0034-readable-python312.json` | 8682 | `6f9b84e780c41fa942626967d7a6a4416bcf9e8f90b2ee276baec76ec494c7e0` | `0644` |
| `fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-r0034-readable-execution-profile.json` | 9727 | `ec52b36c8f3f56b2dd90ba962f63af141fffb0b8290bf16f3e5a5fc4bf26929f` | `0644` |
| `test-support/r0034-readable-c5-history/MANIFEST.json` | 1353 | `f4ad421caf46fa60ed2a8468126bc6bdfb39b23089846089845936d37392c2c3` | `0644` |
| `test-support/r0034-readable-c5-history/v37-source/scripts/load-work-graph-c5-executor.py` | 97178 | `a8e12a37db48a8a49acab47a8738ffc846008dfaf2f7ac3588c38ceeffc86fb7` | `0644` |
| `test-support/r0034-readable-c5-history/v37-source/scripts/package-contract.py` | 53998 | `b1084a674308790bf106419f43c330203f7e4d2e826458fc889eacbab61c666f` | `0755` |
| `test-support/r0034-readable-c5-history/v37-source/skills/implementaudit/scripts/compile-work-graph.py` | 261835 | `f38775639b47d60451236728ad6fd4620bfb1169ccf993db59bf79b08770102a` | `0755` |
