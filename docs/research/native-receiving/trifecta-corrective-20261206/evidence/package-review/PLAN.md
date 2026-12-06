# Independent focused package receiving plan

**Plan ready; execution waits for the coordinator's exact clean published commit/tree and retained artifacts.** This receiver has read the existing build, checksum, strict-verifier, inventory and isolated-copy routes. No build, artifact verification, install/copy, source/index/ref mutation, producer-pin update or qualification has been performed in this preparation.

## Subject and governing boundaries

Receive the clean source directory, commit/tree, builder SHA-256, pinned compressor identity/build log, actual `IMPLEMENTAUDIT.plugin.zip`, `IMPLEMENTAUDIT.skill` and `CHECKSUMS.txt` paths. Record source and artifact identities before any receiving effects. Artifacts and review outputs stay outside the product worktree so verification does not dirty its source identity.

**Pending wrapper addendum received:** the coordinator and separate source reviewer identified that the previously read build wrapper performs semantic preflight and output-directory creation before guarded build admission. The sole writer is removing those redundant pre-admission operations and extending actual-wrapper negative controls within the established metadata correction. This plan does not accept that unreceived edit. Re-read and hash the corrected wrapper and its actual negative receipts on the final published candidate before executing package receiving; preserve the earlier core review and the separate wrapper addendum.

The governing contract and `package/budgets/pr255-v6-owner-approval.md` set revision **6**, a **655,360-byte compressed cap** and mandatory **2,000-byte reserve per projection**. Thus each archive must be **at most 653,360 bytes**. Record actual size, SHA-256, headroom and margin after reserve separately. A failed reserve is a held delivery, not permission to trim readable source, change compression, alter limits or claim an exception.

The existing producer is `scripts/build-release-asset.sh` → `scripts/package-contract.py --build`; it writes both projections, checks their source correspondence and writes/checks the checksum manifest. `requirements-release.txt` and `require_zopfli()` pin **zopfli 0.2.3.post1**. I will receive the actual provided producer/build evidence and will not invoke a build or import a substitute compressor. Historical producer selections and pending BWP/AMA composition remain untouched.

## Ordered receiving

| Step | Actual check | Evidence/exit |
|---|---|---|
| 1. Bind source | Read `HEAD`, its tree, clean status and actual relevant file hashes. Confirm four required metadata paths are tracked regular nonlinks before relying on shipping correspondence. Match the two corrections and reviewed CSS bytes to the supplied subject. | Exact source receipt; stop the dependent slice for a mismatch or dirty subject. No checkout/index/ref writes. |
| 2. Receive archives independently | Read both actual ZIPs with standard-library byte inspection. Check full sorted unique member population, safe relative paths, regular-file ZIP metadata/modes, each member's size/hash, complete inventory membership, embedded contract and exact clean source commit/tree. Independently derive expected membership/content from the admitted source/Git population, without calling the producer's missing-predicate logic as the sole oracle. | Per-role whole-member receipt; retain every mismatch. |
| 3. Receive topology and parity | Canonical projection: three host manifests, embedded contract/inventory, governor and exactly four child `SKILL.md` files, shared resources under `skills/implementaudit`. Standalone: flattened governor, no host manifests or nested skills, exactly four nondiscoverable `internal-procedures/*.md` projections with the established frontmatter removal/reference relocation. Compare every source-backed member byte, including the revised planning paragraph, using the existing declared LF normalization only. | Exact population and content correspondence; no repository-only test/checker/research/evidence leakage. Independently verify generated child procedure correspondence. |
| 4. Measure policy and checksums | Compute archive SHA-256 and actual compressed bytes; compare the supplied checksum manifest exactly; calculate `655360 - bytes` and subtract the 2,000 reserve. Use the existing checksum check and strict verification routes below. | Actual size/reserve table and raw command results. Both strict calls must pass on the exact clean source. |
| 5. Exercise isolated staged copy | Use existing direct helper scripts with explicit fresh absolute disposable targets: canonical Codex and Claude host roots with their regular sentinel; separate standalone Codex target home and Claude skills target. Inspect every installed member/mode against the actual input archive. Repeat each exact install to receive idempotence. | Actual copied inventories/content and idempotence receipts. No real-home, app/CLI startup or host-discovery call. |
| 6. Preserve update/recovery meaning | Where selected, use the established test pattern entirely inside disposable targets: internally valid constructed 0.3.9 predecessor with a witness, then the actual current archive. Exercise existing plugin `before-swap`, `during-swap`, `remove-staged-member` injections and standalone `remove-staged-member`, `before-swap`, `during-swap`, `post-readback` injections. Receive intended nonzero reasons, exact predecessor restoration and no owned transaction residue; a normal update must produce the exact current archive tree. | Constructed staged-update/rollback receipts, explicitly distinct from a historical released predecessor or crash/native recovery. Reuse the existing pattern; no product/test edits or archive restamping. |
| 7. Close focused receiving | Recheck immutable artifact hashes and source status, retain raw logs, exact installed census and report every PASS/FAIL/INCOMPLETE at its actual scope. | Independent focused package report and machine receipt. No supplemental acceptance or final canonical/main claim. |

Independent archive inspection will not extract paths before checking their population and path/type safety. Inventory excludes its own member by the established contract; the final archive population must equal that inventory plus `IMPLEMENTAUDIT_INVENTORY.json`. Canonical package script modes are 0755 and other members 0644; standalone applies the corresponding flattened rule. Child procedure generation is checked against its source semantics, not treated as literal child-file copying.

## Existing command routes

Once the coordinator supplies real paths, use explicit task-specific variables and arguments. These are planned invocations, not executed results:

```bash
bash "$PKG_REPO/scripts/write-release-checksums.sh" --check --all \
  "$PKG_ARTIFACT_DIR" "$PKG_CHECKSUMS"
bash "$PKG_REPO/scripts/check-package-contract.sh" --repo-root "$PKG_REPO" \
  --require-clean-source --verify-artifact canonical_plugin "$PKG_PLUGIN"
bash "$PKG_REPO/scripts/check-package-contract.sh" --repo-root "$PKG_REPO" \
  --require-clean-source --verify-artifact standalone_compatibility "$PKG_STANDALONE"

bash "$PKG_REPO/scripts/install-plugin-from-release.sh" \
  --asset "$PKG_PLUGIN" --checksum "$PKG_CHECKSUMS" \
  --host codex --host-root "$PKG_ISOLATED_CODEX_PLUGIN" --version 0.4.0
bash "$PKG_REPO/scripts/install-plugin-from-release.sh" \
  --asset "$PKG_PLUGIN" --checksum "$PKG_CHECKSUMS" \
  --host claude --host-root "$PKG_ISOLATED_CLAUDE_PLUGIN" --version 0.4.0
bash "$PKG_REPO/scripts/install-codex-from-release.sh" \
  --asset "$PKG_STANDALONE" --checksum "$PKG_CHECKSUMS" \
  --codex-home "$PKG_ISOLATED_CODEX_STANDALONE" --version 0.4.0
bash "$PKG_REPO/scripts/install-claude-from-release.sh" \
  --asset "$PKG_STANDALONE" --checksum "$PKG_CHECKSUMS" \
  --claude-skills-dir "$PKG_ISOLATED_CLAUDE_STANDALONE/skills/implementaudit"
```

The direct scripts bind strict verification to the exact clean source before copying. Always provide the explicit target arguments; do not rely on or repurpose `HOME` or `CODEX_HOME`. No URL/tag acquisition, real installation, downgrade exception or remote action is selected. The standard install-test wrappers build their own archives; they will not be run as a substitute for receiving the coordinator's retained artifacts.

## Evidence and stop rules

Retain each invocation's arguments, source/artifact identities, exit status and full stdout/stderr, plus independently measured archive/installed membership and modes. Preserve expected adverse exits with the actual refusal reason. Missing, truncated or unsuitable evidence is INCOMPLETE for its dependent claim; a complete contradiction is FAIL. Preserve failed attempts before any justified retry.

Reproducibility requires actual two-clean-build A/B evidence; one artifact cannot establish it. Receive any supplied existing-route A/B logs and retained artifacts at their own subject, or leave that limb pending for the later required composed campaign. Do not run `tests/reproducible-release-asset.test.sh` during this no-build receiving slice.

These checks can establish local archive integrity, exact source correspondence, policy compliance and the exercised isolated file-copy/update/recovery behavior. They cannot establish native catalog discovery, provider import, instruction-following, installed-host efficacy, real service safety, release publication, producer-selection succession or final canonical/actual-main qualification. Existing C5/native and historical ceilings survive. Final BWP **and** AMA delivery remains a gate for shared production integration, regardless of this focused result.

## Read owners

Read governing package identity/budget fields and revision-6 approval; build wrapper dispatch/build tail; `write-release-checksums.sh`; `check-package-contract.sh`; package-contract source admission, inventory, timestamp/modes, payload construction, strict verification, reserve and plugin-copy functions; complete plugin helper; standalone argument/strict-verification/staging/rollback spans; existing plugin and standalone positive/idempotence/predecessor/fault-test patterns; and the reproducible test's acquisition/build/retention route. Initial broad displays were narrowed to these decisive spans; no full semantic read of unrelated release-identity history or all install-test cases is claimed.
