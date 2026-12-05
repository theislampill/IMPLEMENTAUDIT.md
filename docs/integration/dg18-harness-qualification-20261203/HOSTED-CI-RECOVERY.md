# Recovery hosted CI and package prerequisites

Report state: FINAL for this receiving snapshot. This is read-only receiving of existing automatic CI plus isolated public build-dependency preparation. No workflow was dispatched, rerun or cancelled. No source repair, native execution or complete new qualification run was performed by this lane.

## Current branch identities

Fresh GitHub GET readback first received C5, then independently confirmed the reviewed recovery record checkpoint at PR329: **open, draft, unmerged**, head `671e4ca9dbad938994cceb9bbd55c097b191158b`, tree `2f0aeff24ac30138a88e12595c98f6df0b189b5c`, parent C5 `feebef7d2513e5eaa204e7239defe990d11cdb02`. It targets `closure/dg16-18` at `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d`. PR258 is also open, draft and unmerged at that principal head, targeting main `3d06020951fc567d7303c190d252c0659b83dc75`.

Sources: [PR329](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/329), [PR258](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/258), and the captured Git-commit/API responses indexed in `raw-evidence-index.json`. These are time-bound receiving snapshots, not a promise about later PR heads.

## Existing automatic qualification

| Bound population | Run / job | Received terminal state | Actual checkout evidence |
|---|---|---|---|
| Principal baseline `28fd0cdd…` | [47159983726](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47159983726) / `144444460004` | **Completed / success**; package command reports `verify-package: ok` | Exact `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d`, tree `247c7c898fd017798373f571a1d1510be21334e8` |
| C5 submitted head `feebef7d…` | [47197140921](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47197140921) / `144578283577` | **Completed / failure**; full package step fails HCI03 | Generated merge `61b0935c2eb086f65d86c7b8ab679a41e98af0b9`, tree `ac57984cd828657362a65827baa38d56cdbd3a0d` equals C5 |
| Recovery record submitted head `671e4ca9…` | [47259775662](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47259775662) / `144796059496` | **In progress**, conclusion null at capture; whitespace and package-owner JSON succeeded | No terminal job log received. Current PR merge metadata is not treated as observed checkout execution |

All three runs use the single `ubuntu-24.04` package job and `pull_request` event. The received completed logs identify Ubuntu 24.04.5, runner version 2.338.2 and image 20261129.29.1. The workflow uses full history. For the same-repository `closure/dg16-18` PR only, its checkout expression selects the exact submitted head; other PRs use the generated merge SHA. Thus the C5 run's merge checkout must not be called the submitted C5 commit merely because its tree matches.

The baseline package step ran from 17:14:45 to 18:57:03 UTC on 2026-12-03 and ended with the package success marker at log line 6968. This is useful existing Ubuntu baseline qualification and reduces uncertainty about that exact historical environment and source. It does not close affected C5/CP07/CP08 successor tests, prove current Windows behavior, or provide authentic context/rotation/acceptance evidence. The same baseline log explicitly retains the unsupported external-writer witness boundary at line 485; a top-level successful command does not erase that limit.

The baseline also contains skipped fixture banks. The workflow does not configure `R0039_TOKENIZER_ENCODING`; `token_admission_test.py` skips without the exact encoding or optional tiktoken dependency, the native-OR fixture delegates that setup, and NativeClaim also skips without the encoding. The baseline log includes a six-test all-skipped bank at lines 1061–1063. The registered command success therefore does not qualify those accepting/refusal paths. A separately commissioned task-only tokenizer prerequisite preparation is now in progress; no such bank has been run or credited by this receiving lane.

C5 whitespace and package-owner JSON steps succeeded. Its package step failed at the R8 exclusion sentence, log line 363, then exit 1 at line 364. Independently, the C5 current-input prerequisite logs a fixed-C5 compiler admission `ValueError` at line 227 and exit 1 at line 228. That API step is labelled success because the workflow explicitly uses `continue-on-error`; it is not evidence that admission succeeded. This is the existing CP07 source premise. The record-only HCI03 correction received under the R2 review does not repair or qualify that source premise.

The workflow provisions task-scoped hosted launch/AppArmor prerequisites using `sudo /usr/bin/python3.12 -I -S -B`. Its final policy observation says retention until ephemeral VM disposal, with a snapshot-only observation limit. This hosted setup is not a general local-host custody qualification. No runtime authority is transferred by these reports.

## Fresh capture identities and loss boundary

The C5 decoded job log is **35,903 UTF-8 bytes**, SHA-256 `3f8de6d577033a1dc16d82b286c1895c98138bd694339bbd1d2b72d1f6015c58`. The principal decoded log is **684,716 bytes**, SHA-256 `36cd2e03fcec172478f3728a3690ebceccf96aafc56cf832b74721e8ee04b97a`. Its one literal NUL is preserved as returned by the connector; it belongs to an existing adversarial test output, not an omitted text region. The receiving record documents the bounded transfer interruption and successful exact continuation.

Sixteen new API/log captures are retained under this receiving packet's `raw/` directory. Their byte identities are indexed. The capture format is connector-returned decoded content saved as UTF-8, not HTTP wire bytes. These are new receiving artifacts after the workspace reset; they do not restore the old private receipt container or all previous local logs. The old private evidence, toolchain, profiles, unpublished C6 and former runtime remain unavailable. Historical report hashes remain identity references.

A public copy of this report may be selected without publishing every raw input. Such a copy must preserve that population limit and record any normalization. The independent R2 publication review is separately sealed; it is not folded into a claim of current source qualification.

## Package prerequisites prepared

The task-owned `package-recovery/venv` now provides **Python 3.12.16** and exactly **zopfli 0.2.3.post1**. The copied Python executable SHA-256 is `23bc148d2b48964b621c5561ff2b81c1d9c7b717967a7491efbf12f4304882b5`.

The public PyPI wheel is `zopfli-0.2.3.post1-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`, **851,127 bytes**, SHA-256 `9ba214f4f45bec195ee8559651154d3ac2932470b9d91c5715fc29c013349f8c`. Fresh [PyPI release metadata](https://pypi.org/pypi/zopfli/0.2.3.post1/json) confirms the filename, size and digest. This is an HTTPS public artifact identity check, not a separate signature attestation. Installation used the downloaded wheel with `--no-index --no-deps`; twenty installed distribution files are enumerated. Its only declared extra dependency is pytest for the optional test extra, which was not installed. A bounded compression/decompression canary returned the original bytes.

The first download used an empty inherited environment and failed DNS because platform network routing was omitted. Its command, exit 1 and output are retained. A bounded retry using standard platform network transport, an explicit public PyPI index and no provider credentials succeeded. All preparation commands terminated; no server or listener was started. The venv, downloaded wheel and setup records are retained for the commissioned next step.

Current package-owner source still specifies **revision 6**, **655,360-byte cap** and **2,000-byte required reserve** for each projection, so an accepted artifact must be at most 653,360 bytes. `requirements-release.txt` pins zopfli 0.2.3.post1. Bash, Git, Python, ripgrep, ZIP utilities and the required builder/installer owners are available. This preparation does not validate strict native interpreter custody or assert that every full-suite host prerequisite is available.

## Remaining exact-candidate gates

After root publishes the separately reviewed CP07/CP08 source, use a clean isolated checkout at that exact commit. Preserve its commit/tree and clean-source receipt, then invoke the existing `scripts/build-release-asset.sh` with the prepared venv first on PATH and an output directory outside the checkout. The owner builds and verifies both `IMPLEMENTAUDIT.plugin.zip` and `IMPLEMENTAUDIT.skill`, produces CHECKSUMS and enforces both projection budgets. Capture archive, inventory, source and bootstrap identities at that candidate.

Run `scripts/install-plugin-from-release.sh` with explicit asset/checksum, `--host claude` or the separately selected canonical host, and a disposable host root containing the regular `.implementaudit-isolated-host-root` sentinel. Run `scripts/install-codex-from-release.sh` with explicit asset/checksum and a disposable `--codex-home`; never use its implicit real-home fallback. Both routes must execute from the clean checkout at the archive inventory's exact `source.commit`. Verify complete installed member/source identity and preserve refusal evidence if any premise fails. Staged-copy success is not native harness discovery.

No package has been built in this preparation, and no affected source or complete new registry result is claimed. Native harness or full-suite reruns are omitted until an affected premise requires them. Root owns source receiving and the eventual exact-candidate qualification decision; existing automatic CI is received without a redundant dispatch.

Reviewer: `/root/harness_capability`, GPT-6 Astra Pro by host/developer self-report. This is an engineering receiving lane with prior project context, not a blind native acceptance reviewer. Current continuity was read and verified at G0003 before dependency preparation. Product, Git and controller state were not mutated by this lane.
