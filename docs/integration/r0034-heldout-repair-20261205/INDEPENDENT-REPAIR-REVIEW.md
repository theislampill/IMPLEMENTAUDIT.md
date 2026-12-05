# Independent review — R-0034 heldout fixture and oracle repair

## Disposition

**PASS for the exact one-file correction and received focused qualification. No blocking finding in this scope.** Canonical qualification and installed-route acceptance remain outstanding. The reviewer inspected source, fixture subjects and existing terminal evidence; the reviewer ran no test or production command and made no source, Git, GitHub, CI, account or operational mutation. Only this report was written.

The terminal failure that prompted the correction remains preserved in `INDEPENDENT-TERMINAL-REVIEW.md`. This review neither replaces that failure nor converts inherited C5 native refusals into passes.

## Exact subject

| Binding | Received value |
| --- | --- |
| Changed file | `tests/R000B-R001E-review-heldouts.test.sh` |
| Frozen file length | 22,488 bytes |
| Frozen SHA-256 | `65ea06d7a52e2c7d15c952d58339bb5afc8badcbb3136c8f3fa3681d55b25519` |
| Mode | 100644 |
| Parent | `b73e435dbe4ef0cc1325c44e088ff217dc17ffe7` |
| Received subsequent clean commit | `76c70905828a343107b2d6ebc57ae04ba70886eb` |
| Received subsequent tree | `f4a8f8ac7e682dd0184147c2920cebba4a11b489` |
| Patch | `heldout-repair/FIXTURE-AND-ORACLE.patch` |
| Patch length / SHA-256 | 9,399 bytes / `2eacc830dff5d1839f4f9618fd97d283467243b01a220e95f1b8c64989a39db3` |

The full focused test ran with HEAD held at the parent and only these frozen test bytes modified. Its terminal receipt verifies that those bytes remained unchanged. After that terminal, the root committed the exact correction. Independent receiving confirms the new clean commit has the same sole parent, exactly one changed path, no mode change, and the same frozen physical test bytes. The test's actual precommit execution subject is retained; it is not falsely described as having run at the later commit ID.

## Dependency closure and authority separation

The correction adds exactly the three source-peer files required by the actual unchanged ordinary collector, before staging and committing each disposable candidate:

| Peer | Bytes | SHA-256 | Mode |
| --- | ---: | --- | --- |
| `source-peers/route-graph/SOURCE_MANIFEST.json` | 19,383 | `1726374dfbfa1804369878af34131b126c0d371791c553588234b840aebfde51` | 100644 |
| `source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py` | 448,752 | `ec6a266d96e0118158b07f3fb993bcb035fb16cd592b8d99e44ea66974e6b506` | 100755 |
| `source-peers/route-graph/skills/implementaudit/scripts/route_request_policy.py` | 5,191 | `ea69123930803e428630b51565b6c7f58d079262f3feda34d95c31f0fdd6375f` | 100755 |

These are 473,326 existing source bytes in test fixtures, not installed payload additions. The manifest path uniqueness, byte/hash checks and generated ordinary-source equality remain enforced by the unchanged builder. No native-runtime closure or complete repository copy is introduced.

Independent physical comparison received all **84 files** in the diagnostic baseline against the current unchanged inputs: exact bytes and modes, no differences. Every retained candidate has that same file population; only its declared mutation path or paths differ. The stalled consumer is unchanged. The candidate-owned-probe case changes precisely the authorization helper and its candidate test probe. The dead-copy case changes precisely the phase consumer. The independently rooted stalled authority's checker and package owner equal the unchanged selected source exactly.

The selected checker still authenticates its own committed package owner. Candidates remain data. The F10 probe remains rooted in the separate invocation authority, including in the candidate-owned-success-probe negative. No authority check, manifest requirement, role projection, helper membership or dispatch rule was removed.

## Oracle review

The repair strengthens the existing discrimination:

- A new unmodified seeded baseline must return success through the full checker and emit `HELPER_REACHABILITY=PASS`; census-only success is insufficient.
- All ten previously generic negative cases now require the actual candidate-bound rehearsal-probe failure, the actual native-phase consumer failure and the case-specific diagnostic.
- The dead-copy negative additionally requires the real rehearsal-probe failure plus the missing-helper-invocation diagnostic.
- The stalled-authority case requires the actual **20-second** outer timeout diagnostic and the injected diagnostic. The existing child-PID creation/absence check remains unchanged; a missing PID is still UNVERIFIED and fails.
- The inert lambda, unconsumed generator and empty-list-comprehension positive still must succeed through the full checker and emit its PASS marker.

No timeout was extended. No child-cleanup criterion or negative case was dropped. No production checker, collector, rehearsal helper or phase consumer changed. The pre-existing direct rehearsal controls and archive reserve checks remain intact.

The diagnostic driver received all **12 negative outputs** at their intended finite failure states and both positives. The detailed negative evidence is grouped below:

| Cases | Received discriminator |
| --- | --- |
| Missing parser arm; candidate-owned success probe | `unknown rehearsal arg --rehearsal`, within the real native consumer/probe failure |
| Optional, dead, reordered, deferred and handler-only start | `cannot join thread before it is started`, within the real native consumer/probe failure |
| Rebound stub; decorated no-op | `wrapper did not traverse mediator`, within the real native consumer/probe failure |
| Deleted stub | `name 'run_bounded_stub' is not defined`, within the real native consumer/probe failure |
| Copied terminal with dead invocation | `R001E native phase route did not invoke the declared helper` |
| Stalled authority | Actual 20-second timeout plus `outer-timeout-diagnostic`; child PID recorded and cleanup check passed |

Both positive outputs report **34/34 helpers, 27/27 modes, two projections**, with the exact selected parent package-owner identity. The driver exits 0, its stderr is empty and its recorded cleanup-failure list is empty.

These are bounded mutation subjects, not a claim that diagnostic substring matching proves arbitrary hostile-program correctness. The unchanged trusted checker and independently received actual outputs support the stated finite guards.

## Actual terminal qualification and exact evidence subjects

The diagnostic collection is intermediate evidence: `diagnostic-driver.json` names source SHA-256 **`e4d8e08581fdcc44fc9af3c92c8bbd788ff03368c940d35cce27b0aadfce75af`**, the closure repair before the final oracle improvements. Its **177.629-second exit 0** and individual outputs establish the actual diagnostics used by the final oracles. They are not relabeled as a run of the final 65ea source.

The complete final heldout run then executed the final frozen **65ea06d7…** file itself:

- Command: `bash tests/R000B-R001E-review-heldouts.test.sh`.
- Exit **0**, elapsed **213.975380552 seconds**, no timeout.
- Source unchanged during the gate; HEAD remained b73.
- Actual Python: pinned build environment, **3.12.16**.
- stdout: exactly `r11-r30-review-heldouts: ok` plus newline; 28 bytes, SHA-256 `bc72362f8ca844749558a9527bf86d158dc1f71a68994bad834dfeaa89ce2015`.
- stderr: zero bytes, SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
- Terminal receipt: 951 bytes, SHA-256 `c864cd33b3836454d8a027e82380411a9495d06bb9b4661cc39be7792f49eddb`.

The reviewer independently reread the receipt and both raw streams and recomputed these hashes. The final source byte identity and mode also match the patch and subsequent clean commit. The complete final gate's exit 0 requires all strengthened discriminators, both positives, recorded timeout-child cleanup and both archive budget checks to pass.

## Required final receiving and limits

The correction changes only an unpackaged test. The parent production owners, substantive instructions, helper checker, builder, compression settings and revision-6 budget contract are unchanged. This does not justify replaying all parent behavior qualification locally.

A clean-source build and normal required preflights must still be received at the final candidate. The published commit must then be received and the artifact inventories rebound to its actual commit/tree. Compare all 150 noninventory payloads and modes with the qualified parent; expect exact equality. Actual archive bytes may vary with inventory identity and must still leave the required 2,000-byte reserve under 655,360 bytes per role. The focused precommit run's dirty inventory is not a substitute for that final clean/publication build.

The stopped canonical registry still requires a replacement terminal result. The full installed ordinary route, account-replacement and operational-trust decisions, actual governed child return, fresh governor decision/atomic completion and authentic host-event evidence remain separate and incomplete. The old successful initialization grant is spent and was not repeated. The inherited C5 full-source/NSS/startup limitations remain UNQUALIFIED at their exact subjects; no bound inflation or native acceptance is proposed.
