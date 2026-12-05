PARTIAL — CP08 author source and constructed offline JOIN controls; independent receiving pending

# CP08 current compiler admission repair

The current JOIN reader now requires the actual current compiler identity. Its only production change is one SHA-256 literal replacement. The fresh original eight-case bank produced seven compiler-pin errors and one broad-negative pass. After adding discriminating tests and making the one-pin repair, all 13 affected offline/source cases pass. This is constructed local receiving; it does not qualify native host/session/continuity, authorize a native JOIN or supply a whole-registry verdict.

## Exact subject and source boundary

The base record checkpoint is `671e4ca9dbad938994cceb9bbd55c097b191158b`, tree `2f0aeff24ac30138a88e12595c98f6df0b189b5c`. Both CP08 owners were unchanged from published C5 before this repair. Concurrent CP07 source is separately frozen and not part of this patch.

Independent diagnosis was read at `recovery-review/cp08-diagnosis/DIAGNOSIS.md`, SHA-256 `841f445a8b9a37c52a792af35182179c8337632bb8994266294e919e845e29d2`, with evidence index SHA-256 `8ffcde2265cb1ad53e67b468a268531193af05403ecfda94023bd3b7179a3dac`. Its six diagnostic controls were attributed evidence, not relabeled as my executions. This lane then ran the actual existing offline bank and new controls recorded below.

| Member | Original | Repaired |
|---|---|---|
| scripts/native-join-completion.py | 25432 bytes; 63419d0e40f3ec28702f494db3c5fe5656d22b1a097afb6a8f34089317f46229 | 25432 bytes; efe49588eaac91d318a18f430acbc62ab3c0e76b08f98b5d96fed7e469207152 |
| tests/native-join-completion-cases.py | 6878 bytes; bed2e28827f6d3eac201d66894f7ddb7d972e7d2b04a9fa0ef5c670712b28ea1 | 13671 bytes; 16f466bb79498e4faae446fa6abf58f68a5e66527b04ef2f8e5790fa858f4fca |

The immutable source manifest is `source-manifest.json`, SHA-256 `a28b5eb6e74614391c9315e58433013f0cf5e2ce78e9104881de3175e96d5945`. `cp08-source.patch` has SHA-256 `d27e08fc6e2306715853a0cef320aa22db49332eb5f6729c3388711e689fc09c`. Exact postimages live under `source/`; original owner/test/compiler/helper/wrapper/implicit-state preimages live under `before/`. Exact baseline28fd reader/compiler bytes are retained under `historical/` for source receiving.

## Cause and repair

`NativeJoinReader.__init__` derives one physical compiler path from its own source location, reads it through `ordinary`, and checks its digest before importing the captured buffer. The old requirement was baseline compiler `4870ebd8f3b223af65962cf11c01f7264780f8d751845fa302b9dfd6f64f2265`. The actual current compiler is `ece3ee8ba6f6c40ced9dd46f100fed9850d28507f55829c5c50c032fe14275a2`.

The repair replaces that exact literal with the current identity. A byte comparison established that every other production byte is unchanged. There is no old/current digest union, caller-supplied approval, computed approval from arbitrary current bytes, source fallback, physical-reader change, or relaxation of later run/host/custody/completion guards.

The packaged compiler remains the exact 261835-byte current source. The separately pinned host-binding helper remains unchanged at `f37015a4256d5d8eb45938b6b5ccf2a55a21750ae0f96010b100d4b23f6a1cdf`. The registered `tests/native-work-graph.test.sh` wrapper is unchanged. No extra entrypoint or wrapper amendment was warranted.

Historical source is not migrated: the new controls obtain the real baseline28fd reader and compiler, verify their exact digests, and show that the historical reader accepts that historical compiler at its source gate while refusing the current compiler. The repaired current reader separately refuses the historical compiler.

## Fresh original RED and test discrimination

Before any CP08 source or test edit, the existing bank ran in a cleared task-owned environment. Seven cases errored with `ValueError: unqualified native compiler`. `test_native_entry_refuses_unclaimed_run` passed its broad `assertRaises(Exception)` condition. The next RED demonstrates why that pass was insufficient: after strengthening the assertion, the same stale production source fails because `unqualified native compiler` does not match the required `native controller unavailable` reason.

The five new `SourceAdmissionCases` exercise the real constructor and source reader in small task-owned copies. Their positive stops at `_acquire` with an explicit sentinel, after the actual compiler hash check and import. It never performs graph acquisition, host receiving, custody creation or worker dispatch. The assertions also require absent custody, manifest and host-store paths.

The new tests discriminate current source admission, genuine historical context, old/current cross-refusal, same-size one-byte drift, unrelated valid Python, an empty compiler, symlink source aliases and multiple hard links. Source-only constructor attempts fence child-process dispatch. The alias/link case is explicitly POSIX scoped.

The repaired existing negative uses the actual current compiler to read a constructed graph through its offline input-root route. It supplies that observed graph at the compiler acquisition seam and executes the reader's real `_acquire` predicate. The predicate must reject `CONSTRUCTED_FILESYSTEM` for the exact native-controller reason. It also verifies that the acquisition boundary was reached and that no custody/manifest exists. Child dispatch and host receiving are forbidden in this case. This is a constructed negative for the real predicate, **not an actual native unclaimed-run or host qualification**.

## Actual commands and results

`run-controls.py` invokes only `tests/native-join-completion-cases.py` with the actual physical Python interpreter, `-B`, selected case arguments when present, an isolated temporary root, a small explicit environment, and disabled Git system/global configuration. It supplies no HOME, credential or profile environment. The baseline and complete offline bank use local Git to construct bundle inputs; the unchanged offline reader uses local Python workers and readback processes. No fetch, remote inference, native host session or native runtime is requested.

| Run | Actual outcome | Test time | Log SHA-256 |
|---|---|---:|---|
| original-bank-red | 8 discovered; 7 errors, 1 broad-negative pass; exit 1 | 0.099 s | 9e53cc3add65f842dc1d70e3e580d99ddeeb4db71ed82fa4e6c85a23e2b985fb |
| new-controls-red | 6 discovered; 3 passed, 2 errors, 1 failure; exit 1 | 0.169 s | 0ea7e203d113408fea03f72cae39af5a30e6181fb7d34c108d63dabb55d28f64 |
| focused-green | 6 passed; exit 0 | 0.205 s | b947f7ebb39c7d6c4a4a242d15c8f9d257b04aa1fded54c39e32122c9092d8f5 |
| offline-bank-green | 13 passed; no errors or skips; exit 0 | 2.245 s | f122aa6f954502b04425665cf0b4794aa86f1727f6421157683c7ea97897c263 |

The focused six are a subset of the full 13. The full affected module retains the original cohort, missing-member, stale/duplicate/foreign-result, duplicate-owner, worker-failure and manifest-corruption/readback controls. All of those execute on constructed graphs. `author-results.json` records per-case outcomes, exact commands, actual exits, wrapper durations and raw log identities. Every run returned with the task temporary root empty. Original REDs are retained unchanged.

No task-namespace repair was needed for this affected module. The root's separate correction of CP07 composition-environment errors is not claimed as CP08 evidence. The broader native-work-graph wrapper and whole registry were not rerun; their other modules were outside this two-file change.

## Post-state, consumers and remaining receiving

The two-file whitespace check exited 0. Exact comparison confirms the one-digest production change and unchanged compiler, host helper and wrapper. A bounded scan across `scripts`, `skills`, `source-peers`, `tests`, `fixtures`, `test-support`, `package` and `.github` found the registered wrapper/module callers and the new test's explicit historical-reader digest assertion. It found no additional production literal consumer of the old reader hash within that scope. `consumer-scan.txt` and `poststate-checks.json` preserve the query and result. This is not a universal dynamic-dependency proof.

All five CP07 postimages and all 36 members of its sealed author packet were rehashed unchanged after this work. CP07 remains independently reviewed under its own manifest; this packet neither amends nor qualifies it.

Both CP08 files are repository-only source/test members. The existing source-evidence population includes them through its scripts/tests roots. Final source evidence, exact committed package metadata and current-candidate qualification remain root-owned receiving obligations. Native controller/host/session/continuity, entitled subjects, real campaign behavior, platform-specific proof and acceptance authority remain separate. No old or incomplete whole-registry result is promoted here.

## Role and authority

I am the CP08 author and previously the CP07 recovery author. This is not an independent review, and earlier cold-review work provides no independent credit for these repairs. The independent source-review lane received the frozen CP08 manifest and patch for its own receiving. Its result is pending at this seal.

The active fresh recovery receipt was G0003 `94e0daf245b5afbdaeceb83a253c4e5f3e3254bc`, verified and required after separate STATE and ROADMAP reads. Root's source-specific repair grant followed the independently sealed CP08 diagnosis. Relevant IMPLICIT_STATES contracts were reread before mutation. Root retained controller, Git, publication and census authority.

Only the two assigned repository files changed in this lane. There was no commit, push, native dispatch, protected profile, credential access, authenticated inference, whole-registry launch, release, merge, issue closure or authority grant. Source is frozen for independent review; subsequent evidence belongs in separately identified receiving records. The scope here is corrected current-source admission and passed constructed offline controls.
