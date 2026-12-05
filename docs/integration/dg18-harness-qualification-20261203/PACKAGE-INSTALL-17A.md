# Exact 17a package and installed-copy receiving

Report state: FINAL for the declared package/install and source-readback scope.

**Both exact-candidate projections built and installed successfully. Full member, mode and source readback passed 924 checks with zero failures.** This report is engineering verification by the producing lane, not an independent review of its own artifacts. Automatic hosted qualification remains pending; no native harness, authentic context or complete registry result is supplied here.

## Exact source and toolchain

The independently cloned checkout is detached at actual published commit `17a384de51992b887d98ee5edbdc7e53dd7204db`, tree `e86b593fb26265caee36bae4b9407b7f0bc4306d`. Its CP07 ancestor is `5acfcf8cefb0be1221400a71dfc24403a10f323c`. The clone uses independent Git objects through `git clone --no-local`; root's checkout, index and controller were not modified. Source was clean including ignored and untracked files before the build and after installation/readback. AGENTS.md matches the previously read C5 instructions.

The installed governor's root-owned G0004 receipt was separately verified and required before execution: `refs/implementaudit/continuity-receipts/dg18-pro-recovery/G0004@ddc405c8ee951ebbcd2aaa62ba38fbe8f2a62aab`. This is task continuity, without native compaction or host-context credit.

Builder/installer processes used the prepared isolated Python **3.12.16**, executable SHA-256 `23bc148d2b48964b621c5561ff2b81c1d9c7b717967a7491efbf12f4304882b5`, with **zopfli 0.2.3.post1**. The twenty installed zopfli distribution members remain equal to the earlier sealed dependency receipt. Child processes received a minimal environment with the task venv first on PATH, task temporary directory, disabled user/global Git configuration and no provider credentials. No network is needed by this package lane apart from read-only public GitHub receiving.

## Actual archive identities

| Projection | Final bytes | SHA-256 | Members | Headroom below 655,360 | Available above 2,000 reserve |
|---|---:|---|---:|---:|---:|
| Canonical `IMPLEMENTAUDIT.plugin.zip` | 591,530 | `95e6048c3ea5efa9e7bd4cd32fda2e0d3a55e5493e5292f1f68374c5e62071db` | 75 | 63,830 | 61,830 |
| Standalone `IMPLEMENTAUDIT.skill` | 586,936 | `8ec99f776104e3764e91e8dc3d152197a2b4c7643c1e3eafbef752262ee660d5` | 72 | 68,424 | 66,424 |

Both use unchanged budget revision **6**, with the original **655,360-byte cap** and **2,000-byte mandatory reserve**. No bootstrap reduction or budget change was made.

The canonical inventory is 14,602 bytes, SHA-256 `125e9d8bc753aa08bfacd9936b7d5d7540d8409c77376d4aa31828dc03be22d2`. The standalone inventory is 12,702 bytes, SHA-256 `15b50f3515baaba60341fca6cd5cc8f1d2606b78463f556fdbff5b5ae53b844e`. Each binds the exact 17a commit, e86b tree and clean worktree. CHECKSUMS.txt is SHA-256 `70ad2e33d33b0ca165a8262b53b2319afca30252e5d78229f5a0ac7ca5f9b118`.

These are new actual 17a archive identities. Earlier product4bf archive hashes and native session observations remain bound to their original capture; they are not relabelled as these archives or as current native execution.

## Commands and receiving matrix

The existing source owners were invoked without modification. `command-events.jsonl` retains every argv, working directory, start/terminal event and raw-log digest; the six logs preserve actual output. The execution driver and readback inspector are copied under `scripts/` for receiving.

| Operation | Exact owner / scope | Result |
|---|---|---|
| Clone and checkout | Independent local clone; detach exact 17a | PASS |
| Both projection build | `bash scripts/build-release-asset.sh <task-output>` | Exit 0; both artifacts and checksums verified by owner |
| Canonical Claude staging | `scripts/install-plugin-from-release.sh --host claude` with explicit asset/checksum and isolated sentinel root | Exit 0; 75 members |
| Canonical Codex staging | Same canonical owner with `--host codex` and a separate isolated sentinel root | Exit 0; 75 members |
| Standalone Codex copy | `scripts/install-codex-from-release.sh` with explicit asset/checksum and task `--codex-home` | Exit 0; 72 members |
| Complete additional readback | Exact archive names, inventory, mode, source mappings and each installed file | 924 checks passed; zero failed |

Every one of the **222 installed file instances** is a regular file with the expected byte length, SHA-256 and POSIX mode, matching its archive. Installed populations have no missing or additional files. Archive inventories cover every non-inventory member exactly once. The **145 source projections** are fully checked against the immutable Git source and checkout: ordinary source members preserve normalized source bytes; the four standalone child procedures apply only their declared frontmatter/link projection. Source modes/blob identities and projected archive modes are recorded separately.

These are staged-copy/install results on this POSIX environment. No actual Claude/Codex native discovery was rerun. Update/rollback matrices, current Windows behavior, interpreter custody for native claims and full descendant teardown are outside this fresh test scope.

## Unchanged native-discovery premises

All **74 canonical source inputs**, including the package owner, preserve exact Git modes and blob identities relative to original product `4bf69bd5a20fd514fd127a44acd023c9cff251e6`. The three host manifests and five skill bodies are also compared as complete bytes:

| Source | Bytes | SHA-256 |
|---|---:|---|
| `.claude-plugin/plugin.json` | 217 | `858a0c4751581c08964d52bcd47bd04cc805e91abf672a6711a58acda34aaf70` |
| `.claude-plugin/marketplace.json` | 351 | `baa07799a3061c8b99d286472e43ce1263655f4064447c07141d9503ab24b544` |
| `.codex-plugin/plugin.json` | 922 | `4c527c0d567d74bd6d61294e6ce81db8c7cd8b674141d40ff069d4e3d82d664d` |
| `skills/implementaudit/SKILL.md` | 21,251 | `194dee2611b2f9fcc51048f4ecd6c69d74cb73a8fd22ff05fa8c91b0a47df5bf` |
| `skills/audit-state/SKILL.md` | 3,858 | `14caf13c42a49b335197fb24a632a9fb3ebc51b26947f311cde4a7e5b6b05a8d` |
| `skills/audit-assess/SKILL.md` | 2,039 | `6f5d5738b9efd5fa5d4c35868400220458a2f81179d4081fce508ef65c3f72e4` |
| `skills/audit-implement/SKILL.md` | 6,072 | `434b8383f3b26b1740e396abbf9652e7ae2951270c2531bc90799f3c09d9d0be` |
| `skills/audit-andon/SKILL.md` | 2,950 | `15beaf5a6209000d1f2dbfd23ba0aa29cce425cf01dcd7fd9b4804d4e0e7bd68` |

The governor bootstrap also remains identical to baseline `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d`. All twelve original product postimages match the published engineering source manifest and product4bf Git identities.

The seven newly committed source paths are outside the packaged population:

- `fixtures/work-graph-c5-inputs/r5-current-f-compiler-v29-v31.py.txt`
- `fixtures/work-graph-c5-inputs/r5-dg18-window-clock-history.json`
- `scripts/load-work-graph-c5-executor.py`
- `scripts/native-join-completion.py`
- `scripts/qualify-work-graph-c5-setup.py`
- `tests/c5-current-source-receiving.py`
- `tests/native-join-completion-cases.py`

This equality is a concrete input for root's scoped carryover judgment on earlier official Claude 2.1.333 registration and body expansion. It does not recreate the lost executable/transcript packet, authenticate an actual host, reproduce earlier inference, or establish a fresh discovery result for this archive. No change was made to any of those earlier evidence records.

## Preserved adverse and incomplete attempts

The first detached launch returned a nominal PID but yielded no first driver event, output or terminal marker. Its original launch record, zero-byte log and receiving record are preserved under `adverse/`. The disposition is **EXECUTION_NOT_OBSERVED_NO_VERDICT**, with cause unestablished. A nominal PID alone was not accepted as process or qualification evidence. The supported managed execution used a distinct owned case directory and yielded actual per-phase exits plus `chain.done` exit 0. No product source repair followed this launcher issue.

An early read-only inventory inspection also selected a shell-script filename containing the word inventory and attempted to parse it as JSON. Its exception is retained as a diagnostic selector error. It produced no package verdict or mutation; the final verifier addresses the exact metadata filename and checks the complete population.

The managed driver's initial terminal marker correctly says additional member readback was pending at that moment. The later separate `full-readback-verdict.json` records its completed result; the earlier marker is preserved without rewriting its timeline.

Historical dirty-binding refusals, interrupted attempts, setup/capacity failures and the old registry-r5 absence of a received terminal verdict remain unchanged in their public records. Missing private raw evidence is not represented as restored. No partial result here supplies a full registered qualification.

## Automatic CI receiving

Existing [run 47261722582](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47261722582), job `144802526664`, event `pull_request`, submitted head 17a, was **in progress with conclusion null** at capture. Whitespace and package-owner JSON were successful. The C5 prerequisite API labels also said success, but its workflow uses `continue-on-error`; those labels do not establish the internal command exit.

Read-only GitHub metadata identifies generated merge `c5e5b5ebc23079a6c82f312c4466668bdff7e8c4`, tree `e86b593fb26265caee36bae4b9407b7f0bc4306d`, with parents principal28fd and submitted17a. The job-log GET returned `BlobNotFound` while the job was running. Therefore **actual checkout execution and the inner C5 prerequisite exit have not yet been received**. The metadata merge is not substituted for an observed checkout log. A later terminal receipt must correlate both before awarding any hosted result. No workflow dispatch, rerun or cancellation was performed.

## Evidence and handback

The sealed packet includes actual archives/checksums, command logs, exact inventories, complete source and installed readback tables, source-carryover evidence, public CI snapshots, scripts and preserved adverse records. It excludes the reproducible Git clone and full staged directory trees from the seal's copied population; their complete member identities are retained in the readback records. Those owned directories remain available for independent receiving. Any selected public derivative must declare its subset and normalization rather than imply the full private packet was copied.

All managed build/install commands returned terminal results and launched no server/listener. The detached attempt's lack of a received terminal marker stays explicitly separate; it has no observed execution output. The task-owned clone, artifacts, staging roots and existing toolchain are retained. Root's source checkout, Git/controller and the earlier sealed packets were not mutated by this lane.

Engineer: `/root/harness_capability`, GPT-6 Astra Pro by host/developer self-report, with inherited project context. This author supplies engineering evidence for non-author receiving. Root retains source integration, carryover and publication decisions. Native qualification, missing tokenizer subsets, the complete current registered gate and final acceptance remain separate obligations.
