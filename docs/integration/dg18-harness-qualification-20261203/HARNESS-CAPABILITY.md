# DG18 Claude Code capability investigation

Report state: **PARTIAL**. The commissioned local, non-inference capability work is complete with the limits below. The genuine DG18 production subject, remaining-context authority, occurrence pair, rotation, payoff, and cold receipt are not qualified by this lab. Authority ceiling: **NONE**.

Engineering investigator: `/root/harness_capability`. This is an author-side engineering record, not an independent assessment of these artifacts.

## Scope and source identity

The repository was initially clean at commit `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d`, tree `247c7c898fd017798373f571a1d1510be21334e8`, branch `pro/dg18-harness-qualification-20261203`. Governing intake was the provided issue 215 and comments 5638756120 and 7341562914. The original 11,157-byte native subject and the frozen thresholds/payoffs were preserved.

All writes in this lane were under `<isolated-task>/harness-lab`. The shared repository was only read. A task-owned independent clone was used for the clean base package build. No commit, push, publication, real-home installation, provider login, credential access, governor store, H0, rotator, or production observer was created by this lane.

The provider processes generated fixture text and fixture usage integers. They never forwarded requests. The actual Claude Code executable parsed those responses and wrote its own events, hooks, and transcripts. These are **REAL_HARNESS_CONTROLLED_PROVIDER** observations. They do not become **FRESH_AUTHENTIC_NATIVE_OBSERVATION** merely because the harness is real.

## Pinned executable and dependencies

| Item | Observed value |
| --- | --- |
| Native executable | `bin/claude-2.1.333` |
| `--version` | `2.1.333 (Claude Code)` |
| Platform | Linux x86-64, glibc 2.41 |
| Executable bytes | 414,204,472 |
| Executable SHA-256 | `d8b4eb85b7df544a72d690779048ec5eff60c1475f00cdd4f73d0c473634967b` |
| Official manifest SHA-256 | `290cedf042449aaaaa4748cfc3dbac31b78b06ea9bbd5c759bba77fd25597939` |
| Release signing fingerprint | `31DDDE24DDFAB679F42D7BD2BAA929FF1A7ECACE` |
| Manifest signature verification | GPG detached signature verified; recorded `VALIDSIG` fingerprint matches the official documentation |
| Release manifest build | `2026-11-30T17:39:51Z`, vendor commit `33658db2733e999325ea930e35305517bd435b9f` |
| Runtime dynamic dependencies | glibc loader, libc, libm, libdl, libpthread, librt |
| Node runtime | Not needed for this native executable |

The official installer was downloaded and inspected. It was not executed. The exact-version compressed native binary was acquired from `https://downloads.claude.ai/claude-code-releases/2.1.333/linux-x64/claude.zst`, checked against the compressed manifest, decompressed, and checked against the signed native manifest before execution. This is a pinned lab deployment, not a claim that the vendor installer's profile integration was exercised. See `reports/install.json`, `outputs/manifest-signature.json`, and `outputs/binary-dependencies.json`.

The official registry also exposed stable 2.1.332 and latest 2.1.335 at acquisition time. The exact admitted 2.1.333 dialect was chosen deliberately. No version admission was widened. The current official setup documentation describes pinned installation and release signature verification: <https://code.claude.com/docs/en/setup>.

## Isolation and traffic limits

Zero-network CLI checks used a private user/network namespace around a Bubblewrap filesystem/PID namespace. The visible filesystem contained system binaries/libraries, a minimal task-owned `/etc`, and the lab mount. Real home profiles and credentials were not visible. The executable mount was read-only. `auth status` returned `loggedIn: false`, `authMethod: none`, `analyticsDisabled: true`, and `/lab/profiles/cli/config` as the configuration directory.

Controlled-provider runs used the same filesystem/PID isolation with a shared network namespace. The launch environment was constructed from an allowlist, with a distinct lab `HOME`, `CLAUDE_CONFIG_DIR`, and XDG directories. It had no inherited provider credentials or proxy variables, no DNS configuration, a documented `ANTHROPIC_BASE_URL` on `127.0.0.1`, and one inert test-only bearer string. Updates, telemetry, error reporting, external connector discovery, and optional feedback/prompt suggestions were disabled. The built-in tools were explicitly empty and permission prompts were denied, with no dangerous permission bypass.

This is **not OS-enforced loopback-only networking**. Creating a private network namespace worked, but enabling its loopback interface was denied. `strace` was also denied by the host's ptrace policy. Therefore there is no exhaustive socket-attempt census and no claim that non-loopback attempts were mechanically impossible. No successful non-loopback request was observed. The server logs record 24 received POSTs, all from `127.0.0.1`: nine messages requests and fifteen token-count requests. The server implementation contains no forwarding path. Runtime output reported `served_by_anthropic: false`. Its displayed list-price cost and `modelUsage.provider: firstParty` labels do not establish Anthropic service or billing.

The original DNS-only acquisition attempt failed before execution; retaining only the supplied proxy transport variables made the official public downloads work. These transport variables were used only for downloads, and their values were not recorded. The official environment reference documents the isolated configuration directory and custom API base URL: <https://code.claude.com/docs/en/env-vars>.

## Native capability observations

| Capability | Actual observation | Evidence |
| --- | --- | --- |
| Version/help | Native version, main help, and plugin help exit 0 without network | `outputs/cli-*.json` |
| Unauthenticated profile | `auth status` exits 1 with no authenticated account, as expected | `outputs/cli-auth-status.json` |
| Source-copy plugin | A 71-file source copy is discovered as `implementaudit@inline`, version 0.4.0 | `reports/plugin-source-inventory.json`, `reports/headless-summary.json` |
| Clean canonical staged copy | Required installer copies 75 members from a clean exact-base archive into the lab sentinel root | `outputs/canonical-clean-plugin-stage.json` |
| Canonical native discovery | Native `system/init` identifies the staged plugin path and all five skills | `outputs/canonical-plugin-discovery.json` |
| Governor command expansion | Both `/implementaudit` and `/implementaudit:implementaudit` become the canonical namespaced command and a meta row containing the installed governor body | `outputs/canonical-governor-*.json`, `reports/governor-expansion.json` |
| Settings hooks | `SessionStart`, `UserPromptSubmit`, `Stop`, and `SessionEnd` receive real harness payloads | `provider/hooks.jsonl` |
| Headless status line | No configured status-line invocation during print/stream sessions | `reports/headless-summary.json` |
| Interactive status line | PTY session invokes it before and after the local response | `provider/statusline.jsonl`, `outputs/interactive.json` |
| Stream JSON | Native init, hook, assistant, partial stream, and terminal result records emitted | `outputs/print-controlled.stdout`, `outputs/headless-protocol.stdout` |
| Native context control | `get_context_usage` answers before a turn and after two turns | `outputs/headless-protocol.json` |
| Session identity/resume | Explicit native SID survives resume; original transcript prefix remains unchanged | `reports/integration-checks.json` |
| Bare mode | Explicit plugin remains discoverable; all configured settings hooks are skipped for that session | `outputs/canonical-bare.json`, session-specific hook census |
| Compaction occurrence | Zero automatic boundaries and zero compact summaries in all seven captured transcripts | `reports/transcript-index.json` |

The command-expansion observation is not a claim of model compliance with the governor. The provider returns deterministic text and requests no tools; it does not reason about or execute the injected skill. The child skills appearing in the harness inventory likewise do not demonstrate a live child dispatch or accepted result.

The CLI's ordinary plugin validation exits 0. It also reports separate directory-submission complaints about absent README/LICENSE and an icon warning. Those are catalog submission checks, not loading failures. This lane neither selected a license nor changed the package to satisfy a marketplace policy.

The official CLI and headless references describe print mode, stream JSON, session identifiers/resume, and explicit plugin directories: <https://code.claude.com/docs/en/cli-reference> and <https://code.claude.com/docs/en/headless>. The probe also relied on the exact executable's help output. The `get_context_usage` control is treated as a version-pinned observed native interface; this report makes no claim that it is a stable public API.

## Context values are different quantities

The constructed provider deliberately used distinctive token integers. In the two-turn stream session, the native protocol reported:

| Observation | Fresh input | Cache creation | Cache read | Output | Input sum | Detailed `totalTokens` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Before first turn | unavailable | unavailable | unavailable | unavailable | unavailable | 2,114 |
| After first turn, `apiUsage` | 102 | 22 | 32 | 9 | 156 | 1,963 |
| After second turn, `apiUsage` | 103 | 23 | 33 | 10 | 159 | 1,963 |
| Second result, cumulative `modelUsage` | 205 | 45 | 65 | 19 | 315 | not this field |

`apiUsage` followed the most recent message response in this controlled run. The second result's `modelUsage` accumulated both turns. The result also included a distinct `model_usage_since_last_result`. The detailed context report invoked the token-count endpoint fifteen times across the three context requests. Its category-based total was therefore a different derived view, and the fixed token-count response was intentionally not a genuine tokenizer. None of these numbers measures the original native subject.

The interactive session's first status-line payload had `current_usage: null`, null percentages, and zero totals. After one response it reported fixture input 101, cache creation 21, cache read 31, output 8, total input 153, and a built-in 200,000-token window. Integer display rounding produced 0% used and 100% remaining. Such a displayed percentage is not an authentic exact remaining-context witness. Unknown initial usage must remain unknown.

The official status-line documentation describes its input-only percentage formula and null initial fields: <https://code.claude.com/docs/en/statusline>. The lab did not set a context-window override, change any production threshold, or invoke manual compaction. The observed built-in window and autocompact threshold are capability data only, with no substitution into the existing Codex production calibration.

## Canonical package evidence

The first supplied archive, SHA-256 `10e59bacb0dfa2c123f6bc3372f0c907e97825ee5f8ca49a11ed950abdf2482f`, was retained as the refused dirty artifact. The canonical installer returned `release/install artifact source binding is dirty`. That refusal was not relabeled.

The base commit was then cloned into `base-repo`, checked out detached, and built with the owner-provided exact Zopfli environment. The clean build and required canonical installer produced:

- Archive SHA-256: `3b500084f6879fb36a23dd6f6f6f5a7b3d85a0391f53753afb71a53c7d218927`.
- Native host target: `canonical-host/plugins/implementaudit`.
- Members: 75.
- Embedded inventory SHA-256: `872250138dc4cf6ba6638fe52eed01727739a1d8298b66b3cb6aa3b44cf782ac`.
- Source state: clean at the exact base commit/tree.

The native executable then loaded that staged directory, independently of the staged-copy helper's own claim. This demonstrates local directory discovery of these exact bytes. It does not prove marketplace discovery, installation into the original protected profile, release publication, or the final candidate after the root integrates new source changes. A final candidate needs its own focused exact-archive discovery check.

## Actionable prerequisites for the native kit

1. **Keep the original production subject and source bindings.** These disposable lab sessions cannot replace the protected original session, H0, observer, work pair, or pending observations.
2. **Pin the actual executable and installation bytes.** Record exact binary version/hash, clean source commit/tree, package and inventory digests, installed path, settings file digest, and active profile path. The 2.1.333 source peer remains version-specific.
3. **Use a mode that runs the required hooks.** The configured occurrence hooks need ordinary mode. `--bare` skips settings hooks even while an explicit plugin is still discovered. Register prospective `PreCompact` and `SessionStart(compact)` before qualifying boundaries and preserve their original payloads. This lab did not exercise either compaction event.
4. **Choose the context interface deliberately.** A status-line capture requires an interactive terminal and workspace trust. Print/SDK capture must use a different observed interface. Drain protocol events continuously, associate replies with exact request/session/turn identities, and retain superseded cutoffs rather than treating a later snapshot as the earlier one.
5. **Preserve unknowns and quantity meanings.** Initial null usage, current-response counters, cumulative counters, detailed token estimates, rounded percentages, and configured windows are not interchangeable. A fake provider or operator assertion supplies no calibration or health authority.
6. **Keep custody in the actual filesystem namespace.** The lab's hook paths are `/lab/...`; they are only valid in that mount namespace. A production observer must read the actual physical transcript under the real selected profile, not a rewritten pathname or an assumed sibling copy.
7. **Establish the unchanged eligible work pair and both payoffs.** Trigger alternatives remain 131,072 bytes OR 32,768 measured tokens OR at most 2,500 basis points of authentic remaining actual context. Both payoff minima remain 32,768 bytes and 8,192 tokens. No padding, injected usage, threshold override, split-subject proof, or fabricated occurrence can satisfy the missing qualification.
8. **Leave production credentials and inference to an explicitly commissioned native run.** This lane used only an inert loopback credential and supplies no remote provider authentication, quota, model-quality, real token calibration, natural-compaction, rotation, or cold-rehydration result.

The existing Claude source peer requires an active H0 before the boundary, automatic `PreCompact` evidence, a version-admitted boundary/summary/re-entry sequence, and the existing acceptance/JOIN consumers. Standard 2.1.333 transcript rows observed here do not verify a 2.1.333 compaction dialect. The official hook reference separates automatic and manual triggers: <https://code.claude.com/docs/en/hooks>.

## Product patch recommendation

**No production integration defect was established by this lane. No owner-source patch is recommended from these observations.** The native kit should include the mode, custody, counter semantics, and authority limits above. In particular, the unqualified governor invocation worked; no namespacing repair is warranted.

## Reproduction and retained evidence

The runnable scripts are `scripts/acquire.py`, `scripts/lab_common.py`, `scripts/cli_checks.py`, `scripts/capture_hook.py`, `scripts/provider_checks.py`, `scripts/interactive_checks.py`, and `scripts/integration_checks.py`. The acquisition script fetches/verifies the pinned official artifact. The other scripts require Linux `bwrap`, `unshare`, Python, and the task-owned minimal `sandbox-etc` files. They run under the fixed in-sandbox `/lab` mount. The canonical build requires the repository's exact declared Zopfli dependency; the actual environment prefix and build/install argv are recorded in the canonical build/stage JSON files.

Commands, return codes, exact stdout/stderr, provider request digests, hook payloads, native transcript digests, package digests, and dependency output remain in the lab. `reports/evidence-index.json` binds the selected evidence files by SHA-256. Native raw transcripts, profile files, downloaded executables, and local diagnostics are retained locally and should not be copied wholesale into tracked source or publication.

The first PTY bridge was aborted after an input-mode mismatch; its failed disposition and closed listener are retained. The corrected PTY bridge completed onboarding/trust in the isolated lab, ran one local turn, and exited normally through `/exit`. GPG public-key import initially returned an agent-availability error; detached verification was completed without an agent using the downloaded public keyring. These exploratory failures were not silently discarded.

## Cleanup

Every recorded CLI/provider process handle ended. All five recorded local listener addresses refused new connections after teardown. No `.running.json` record remained at sealing. Namespace-local PIDs are not represented as stable host identifiers. The evidence and pinned executable are retained intentionally for the root's final candidate check; no lab-wide deletion was performed. See `reports/cleanup.json` and `manifest.json`.


## Publication derivation

This public copy replaces the ephemeral task root with `<isolated-task>/`. Original author record SHA-256: `1d9e911388d7e5bab7baee71b36f0e2839638777b2237d966494980732617275`. Raw profile captures and native-looking fixture transcripts are retained outside the repository; the record claims only the declared constructed or controlled-provider scope. Later integration and review dispositions are recorded separately.
