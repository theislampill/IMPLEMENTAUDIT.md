# DG18 final isolated package and native discovery receiving

Report state: **PARTIAL for DG18**. The commissioned isolated package/install/native-discovery boundary is complete for the product checkpoint below. Authority ceiling: **NONE**. This engineering record supplies no production context authority, compaction/rotation outcome, accepted child cognition, release, or issue closure.

## Exact receiving subject

| Identity | Value |
| --- | --- |
| Product checkpoint qualified here | `4bf69bd5a20fd514fd127a44acd023c9cff251e6` |
| Product source tree | `e56a0bad4a79aef5700285083494f158eacbea76` |
| Base commit | `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d` |
| Local pre-publication candidate | `288d84d3970f7196dad21ff971ba2be8db98b5f9` |
| Local candidate tree | The same `e56a0bad4a79aef5700285083494f158eacbea76` tree |
| Source state at build/install and final readback | Clean |
| Private receiving checkout | `published/repo` under this task root |
| Investigator | `/root/harness_capability`; engineering author, not an independent assessor |

The local candidate was built and installed before the root reported publication. Those original command outputs and artifacts remain under the task root. Publication used a distinct commit identity with identical tree bytes. The affected package identity build and both install routes were then repeated under `published/`, using a separate clean clone at the published product checkpoint. Native discovery was performed once, against that final installed package.

The root later reported record-only successor `3b60dc36bd6244617ea218513059472069c252a0`, tree `243cec0277eddd6f705474a82120c638008747ed`, containing received reports/evidence/census files. Per the root's instruction, that successor did not cause another build. **The package and native evidence in this report remain bound to `4bf69bd5…`, not to the record head.** Packaged-population equality and current record-head receiving belong to the root's separate evidence.

No source change, commit, push or remote publication was performed by this lane. The shared `dg18` and `verification-candidate` worktrees were not modified. The full validation registry remained the root's lane and was not repeated here.

## Published-checkpoint artifact identities and budget

The actual canonical builder ran with Python 3.12.16 and exact Zopfli `0.2.3.post1`, selected through the owner-provided engineering environment. The generated archive budget is revision **6**, with cap **655,360 bytes** and reserve **2,000 bytes** for both projections.

| Measurement | Canonical plugin | Standalone compatibility |
| --- | ---: | ---: |
| Artifact | `IMPLEMENTAUDIT.plugin.zip` | `IMPLEMENTAUDIT.skill` |
| Final deterministic compressed bytes | **591,537** | **586,934** |
| Members | **75** | **72** |
| Cap | 655,360 | 655,360 |
| Required reserve | 2,000 | 2,000 |
| Headroom to cap | **63,823** | **68,426** |
| Headroom after preserving reserve | **61,823** | **66,426** |

Canonical plugin SHA-256:

`fa0b51dd00f9ce097c01a58e887dd078f08edcc97231b3270839d65adc4a5f04`

Canonical inventory SHA-256:

`3fcf2f5c5be6ce986b161284dc46660c098c629d3ada7c12fa451c18e6a58bce`

Standalone compatibility SHA-256:

`566e5169f33fa4a1c66b55ce627136295e8df278fb6c37a2643b9d528e57a6a9`

Standalone inventory SHA-256:

`95080d250f34fc7553b83d4505fe98461fa393e65804dc730c63aa4071bdebfa`

The builder and both installer owners exited 0. Their own required package checks were retained in the exact outputs; no additional broad package test suite was run. Both embedded inventories name the exact qualified commit, tree, and clean worktree state.

The earlier local-commit plugin was 591,538 bytes, SHA-256 `109ab677c99b48f0b6f4cc1bd5227d01495bda68954d686780b0f1d28a655c5a`. Its standalone projection was 586,937 bytes, SHA-256 `bfd3fbfccc6c8a71a6d22c2985775d3af1a74710b522b20ff056cfc097710830`. Comparing both archive populations shows that **only `IMPLEMENTAUDIT_INVENTORY.json` changed** when the commit identity changed; every other archive member is byte-identical. The old artifacts were not relabeled as published-commit artifacts.

## Bootstrap preservation

These exact files equal the base commit byte-for-byte:

| File | Bytes | Lines | SHA-256 |
| --- | ---: | ---: | --- |
| `AGENTS.md` | 15,140 | 306 | `108076187c7b700dd415ea6b552d78c64ba5243932bed6f2b5fce6f662409d6e` |
| `skills/implementaudit/SKILL.md` | 21,251 | 401 | `194dee2611b2f9fcc51048f4ecd6c69d74cb73a8fd22ff05fa8c91b0a47df5bf` |
| `scripts/check-agents-bootstrap-budget.sh` | 4,101 | 143 | `be6cb923382263f35b87a0b65f42fc57fd438fd091dc4fa2baf3533d0eb4e078` |
| `scripts/check-skill-bootstrap-budget.sh` | 8,258 | 239 | `966af6e57de7f056de40944ad64f6ce1f1c86d038cdbdf2b65d7f61d52d28c67` |

The lane made no source cuts or bootstrap-budget changes to fit the archives. The revision-6 archive budget was read from the committed owner contract and measured against the actual generated outputs.

## Actual isolated install routes and readback

The canonical route used `scripts/install-plugin-from-release.sh` with the generated checksum file, `--host claude`, and the required regular sentinel in a disposable host root. The target was:

`published/hosts/claude/plugins/implementaudit`

The standalone route used `scripts/install-codex-from-release.sh`, the generated standalone asset and checksum file, and an explicitly supplied isolated `--codex-home`. The target was:

`published/hosts/codex/skills/implementaudit`

Both routes used the source checkout at the archive's exact commit. After installation, the complete installed member sets matched their respective ZIP populations. After native discovery, a fresh readback verified **all 75 canonical and all 72 standalone members**, including their bytes, SHA-256, regular-file status, and POSIX mode against the archive. Embedded inventory source fields remained exact. The source checkout still reported no tracked or untracked changes.

This is canonical staged-copy plus the native directory-loading observation below. The standalone result is a **Codex compatibility-copy result**, not Codex CLI discovery, execution or self-dogfood. No real user home or protected profile was targeted.

## Actual native discovery and all five expansions

The native executable remained the official pinned Claude Code **2.1.333**, Linux x86-64, 414,204,472 bytes:

`d8b4eb85b7df544a72d690779048ec5eff60c1475f00cdd4f73d0c473634967b`

Its previously checked vendor release manifest SHA-256 is `290cedf042449aaaaa4748cfc3dbac31b78b06ea9bbd5c759bba77fd25597939`, signed by fingerprint `31DDDE24DDFAB679F42D7BD2BAA929FF1A7ECACE`. The exact binary hash was rechecked before this session, and native initialization reported version 2.1.333.

One actual native session, `6ae83019-bf7b-4afb-9f09-59063426ce72`, loaded:

```text
name: implementaudit
path: /lab/hosts/claude/plugins/implementaudit
source: implementaudit@inline
version: 0.4.0
```

The `/lab` path is the task root mounted inside the isolated filesystem. The observed native skill inventory contained all five names, and each command produced one host-written meta expansion containing the exact installed Markdown body after frontmatter removal:

| Installed skill | Native registered name | Installed body in expansion |
| --- | --- | --- |
| `implementaudit` | `implementaudit:implementaudit` | Exact containment established |
| `audit-state` | `implementaudit:audit-state` | Exact containment established |
| `audit-assess` | `implementaudit:audit-assess` | Exact containment established |
| `audit-implement` | `implementaudit:audit-implement` | Exact containment established |
| `audit-andon` | `implementaudit:audit-andon` | Exact containment established |

The governor was invoked with `/implementaudit`; the other four used their namespaced commands only as controlled expansion probes. This does not promote internal skills into public lifecycle authority or demonstrate that any child reasoning was performed.

The loopback fixture received **five** messages requests and supplied five deterministic responses. Five native terminal results were captured, and the native process exited 0 normally after stdin closed. The transcript is 149,284 bytes, SHA-256:

`2974d4a643231383c3955a716b4b287891fb65429a5b59fd6f5f4f250271a8cd`

It contains zero automatic compaction boundaries and zero compact summaries. No model-compliance, child-cognition, original-session, context calibration, genuine occurrence, rotation, payoff or cold production receipt claim follows.

## Environment and cleanup

The native process used a task-owned clean profile inside Bubblewrap, an explicit loopback API base URL, one inert bearer string, empty built-in tools, denied permission prompts, and disabled optional telemetry/update/connector traffic. The real executable was mounted read-only. The fixture server never forwards requests. No protected credential or profile was used and no remote inference was performed.

As in the prior qualification controls, networking was shared rather than OS-enforced loopback-only; no exhaustive socket-attempt census is claimed. The captured native initialization reported `served_by_anthropic: false`. Provider text, usage integers and derived price displays were constructed observations, not Anthropic authority or billing evidence.

The native wrapper was waited and returned 0; the provider thread ended; its listener at `127.0.0.1:35941` closed and refused a subsequent connection with errno 111. No running record remained. The exact post-native package bytes and modes and clean source state were read back after teardown.

## Receiving matrix

| Obligation | Disposition and evidence |
| --- | --- |
| Exact product commit/tree and clean source | Established at build, install and final readback; source command records |
| Revision-6 cap/reserve | Measured from both generated archives; 61,823/66,426 bytes remain after reserve |
| Bootstrap unchanged | Four owner/bootstrap files equal base bytes; digest table above |
| Canonical plugin build | Actual canonical builder exit 0; exact artifact and inventory hashes |
| Standalone compatibility build | Actual canonical builder exit 0; exact artifact and inventory hashes |
| Canonical Claude isolated copy | Actual canonical installer exit 0, 75 members, required sentinel |
| Codex standalone isolated copy | Actual compatibility installer exit 0, 72 members, explicit temporary home |
| Installed/source/archive identity | Exact member sets, bytes, inventory source identities and modes after native run |
| Native plugin and all five skills | Real 2.1.333 discovery and five exact body expansions; controlled provider only |
| Cleanup | Native return 0, thread ended, listener refused, no running records |
| Full registry | Root-owned; not repeated or asserted by this lane |
| Genuine production DG18 outcome | Not established by this evidence |

## Exact command and evidence locations

The source clone/checkout and executable-copy commands are in `published/outputs/clone.json`, `checkout.json`, and `executable-copy.json`. The actual build/install argv, environment and exact stdout/stderr are in:

- `published/outputs/canonical-build.json`
- `published/outputs/canonical-claude-install.json`
- `published/outputs/standalone-codex-install.json`

The command sequence ran from `published/repo` for owner scripts, and from `published` for the native harness driver:

```text
bash scripts/build-release-asset.sh <isolated-task>/harness-final/published/artifacts
bash scripts/install-plugin-from-release.sh --asset <isolated-task>/harness-final/published/artifacts/IMPLEMENTAUDIT.plugin.zip --checksum <isolated-task>/harness-final/published/artifacts/CHECKSUMS.txt --host claude --host-root <isolated-task>/harness-final/published/hosts/claude
bash scripts/install-codex-from-release.sh --asset <isolated-task>/harness-final/published/artifacts/IMPLEMENTAUDIT.skill --checksum <isolated-task>/harness-final/published/artifacts/CHECKSUMS.txt --codex-home <isolated-task>/harness-final/published/hosts/codex
python3 scripts/final_discovery.py
```

`published/outputs/final-discovery.json` preserves the complete native argv, sandbox wrapper, isolated environment, protocol inputs and outputs. `published/reports/native-discovery-summary.json` preserves the installed skill and expansion digests. `published/reports/post-native-installed-readback.json` contains the final complete byte/mode census.

`reports/final-receiving.json` is the sanitized structured receipt. `reports/final-evidence-index.json` seals the selected original and published-checkpoint evidence for independent receiving. Raw native transcripts, profiles, executable and repository clones remain task-local and are excluded from the sanitized receiving packet. No product source repair was made during this lane.
