# Independent terminal receiving — canonical 47583685033

## Verdict and review scope

**The complete supplied terminal record confirms FAILURE of canonical run47583685033, validate801, attempt1, job145873691978.** The corrected R000B–R001E heldout completed successfully before a later maintained-document identity refusal. The complete log contains one uncaught top-level error, with that documentary diagnostic immediately before it. C5 prerequisite refusals remain separately visible and unqualified; successful workflow-step metadata does not convert them into native PASS.

This is independent receiving by a separate analytical agent in the same team and workspace. Root supplied the proposed documentary diagnosis and successor identity before the review, so this is corroborating review rather than blind discovery. I directly read the full supplied log and companion JSON, decoded its long C5 record, inspected the exact source command sequence and one-file successor diff, and independently recomputed the received Git commit/root-tree IDs. No product test, controller, initialization, native operation, account write or external publication was performed. The only writes are this report and INDEPENDENT-RECOVERY-REVIEW.md.

The original GitHub records were received into these local files by root. I did not rerun the workflow or reconstruct missing logs. All 555 supplied lines, including post-job cleanup and the final warning, were accounted for; the long JSON prerequisite record was additionally parsed to enumerate all reported mismatches and command outcomes. There is no literal log-truncation marker in the supplied file. This proves the contents and internal consistency of the received terminal packet, not the success of commands the failed verifier never reached.

## Exact received inputs

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| canonical-47583685033.log | 92,810 | 714f7c86c213c8af75996e83bee2219711114303de9b0ab06459a373c90e3726 |
| canonical-47583685033-run.json | 16,504 | 5691f189281419d2e91df07268c5ca95bf32c55209bd106b87c71642dc832b44 |
| canonical-47583685033-jobs.json | 2,357 | da4bc7bbe2cba3552f5394ddea1fa95c55bc887c1e636476f42479d4f7048895 |
| canonical-47583685033-artifacts.json | 21 | 9bba734cfefbfdebcabf11c917e1f4e44d5c0a83e85449e943f34aa4e36a57dd |
| canonical-47583685033-c5-scope.json | 458 | f8a06589593b3166675712a57f2ffb05f43e32b445e9ce15a58f722e86e7e667 |

The log has 555 lines including its initial UTF-8 BOM. Run metadata reports completed/failure; the single package job reports completed/failure. Its Verify package contract step is the only failed step. The artifact response is an empty list: **zero received Actions artifacts**. The run began at 2026-12-05T23:40:30Z and its metadata was updated at 23:48:47Z. [Run](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47583685033) · [Job](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47583685033/job/145873691978)

## Actual checkout and tree identity

| Identity | Received value |
| --- | --- |
| Event and PR | pull_request; PR335 |
| Authored PR head | 5d2f746c20191252733f625289929053386979ed |
| Received base | e8019e861e547e620f4ec81785692e51e8836d80 |
| Actual checked-out merge | 142b9a2738cf82ddabfdf7dd4e59f6daeec8567f |
| Actual checkout tree | f4a8f8ac7e682dd0184147c2920cebba4a11b489 |
| Ordered merge parents | e8019e861e547e620f4ec81785692e51e8836d80; 5d2f746c20191252733f625289929053386979ed |

The checkout is established by raw log evidence, not inferred solely from the PR snapshot: line37 selects 142b9a27; lines134–144 fetch and check out that exact object; line217 identifies the resulting HEAD; lines219–220 run git log and return the complete SHA. The C5 source-preparation receipt at line248 independently records source_commit142b9a27, source_treef4a8f8ac, the ordered parents, clean=true and complete_objects=true.

I read the already received raw Git commit and root-tree objects and recomputed their Git SHA-1 identities, including the Git object header and byte length. Both equal the declared IDs. I also recomputed authored head5d's object/tree identity: its tree is the same f4a8f8ac. Therefore the hosted test subject is the actual merge commit142b, with the same product tree as5d; it is not relabeled as a direct run on5d. The expected source command's complete identity-output hash and source preparation are retained in raw line248.

## Terminal sequence and failure boundary

| Raw log location | Direct observation | Supported conclusion |
| --- | --- | --- |
| 253 | SUPPORTED_CONSTRUCTED_TRANSPORT | Constructed continuity transport supported; no authentic event claim. |
| 397–419; 422 | Actual-description PASS, all 22 targeted REFUSED controls, then continuity-contract.test: ok | Earlier continuity correction reached its maintained terminal positive on this exact checkout. |
| 482 | Scarce-resource rehearsal reports F1–F10 and zero metered calls | Its recorded bounded result; no reserved Codex inference consumption inferred. |
| 483 | Maintained heldout success terminal, using its preserved legacy output label | The maintained R000B–R001E heldout completed successfully. |
| 484–532 | Registry/allocation positives and documentary-identity 46/46 cases passed | These preceding checks completed; they do not erase the subsequent repository scan failure. |
| 533 | Stale maintained-label diagnostic at docs/integration/r0034-readable-continuation-20261205/README.md:15; the historical census belongs to R001E | Concrete maintained-source identity failure; the exact diagnostic remains in the raw log. |
| 534 | Process completed with exit code1 | Uncaught Verify package contract failure. |
| 535–555 | AppArmor observation, checkout cleanup, orphan-process cleanup and Node deprecation warning | Terminal suffix received; no second uncaught top-level error appears. |

At exact commit142b, scripts/verify-package.sh has set -euo pipefail and invokes tests/R000B-R001E-review-heldouts.test.sh immediately before tests/durable-identity-contract.test.sh. The former's terminal success string is the legacy label actually printed at raw line483. The latter runs its documentary cases and then the maintained-source identity checker. Its terminal success message is absent in this failed run. The next verifier commands, beginning with convergence-mode-contract and later gates, were not reached by this invocation. **There is no complete package-verifier PASS.**

The error census over the complete supplied file finds exactly one GitHub error annotation at line534. All other reported refusals were read in context: controlled negative cases or the C5 prerequisite limitations below. The terminal Node20-to-Node24 deprecation annotation at line555 is a warning. This review found no unreceived second logged verifier failure; it makes no claim about latent failures in the unexecuted suffix.

## Raw prerequisite ceilings preserved

The short c5-scope JSON faithfully retains the top-level admission ceiling but does not enumerate every raw host refusal. The full line248 must remain with the terminal packet.

- **Source input refusal:** outcome REFUSED; reason source input byte/entry bound exceeded.
- **NSS refusal:** match=false; actual passwd NSS is not files-only.
- **Startup refusal:** match=false; startup/native pin changed for /etc/ld.so.cache. Expected 38,836 bytes and SHA-256 b6068d0301c8b1c9b1cde616fe33aff858dd3fe4bd72ebf0d196a4b7be9312d3; observed 38,396 bytes and e70987876889374de327e050a0fa554e5db6110271af39d19c84c1d4ce5e1f0b. All other listed pin and system-alias match booleans are true; the cache mismatch also drives the full-startup false result.
- **Admission ceiling:** overall_admission=UNQUALIFIED, authority=NONE, native_admission=false, provider_acquired=false, provider_imports=0 and original19_started=false. Loader: 99,150 bytes, SHA-256 87a2f528ea03b359c8f20eaa1bca12bb12b414dcb5e6f80c6b6e21d38a04d033.
- **Setup scope:** the intentionally absent target at line237 returns child exit1 with SETUP_REACHED_ABSENT_TARGET; its observation instrument exits0. That expected probe is not the verifier's later failure or native admission.
- **Source preparation:** all eleven recorded source-preparation subprocesses return0; receipts report no timeout, overflow, cleanup exception or unreaped owned process. Source clone/checkout receiving does not override the separate source-input bound refusal.
- **Final policy observation:** line539 retains ACTIVE_POLICY_AND_RECEIPT_RETAINED until ephemeral VM disposal. kernel_policy_unloaded=false and receipt_unlinked=false; the limit is SNAPSHOT_ONLY_NOT_LAUNCH_EXCLUSION. Do not describe this as policy removal or guaranteed exclusion of later launches.

Workflow steps 3–6 returning success mean their observation instruments completed. They do not certify the enclosed C5 predicates. The native scope remains UNQUALIFIED, and the constructed transport remains constructed. No host repinning, bound inflation or trust waiver is justified by this ordinary documentary correction.

## Narrow successor and remaining action

I independently inspected local commit **581fb32514c28576336e0b06dad503a9adabcf77**, parent5d, and recomputed its root tree **7955e3cf458ba6e708c71b17550755391879fad1**. The full commit diff contains exactly one modified file: docs/integration/r0034-readable-continuation-20261205/README.md. It replaces the ambiguous maintained historical reference with the exact R30_ORDERED_REPLACEMENT_MODES census for R001E and preserves the recorded prior failure, subject, log hash and limits. The diff is three added/two removed lines; no test, checker, runtime owner, native profile or acceptance predicate changes.

This establishes the scope and direct relation of the proposed documentary correction to the observed diagnostic. It is not a hosted qualification result for581, an accepting decision, or authority to install/operate. Local targeted validation belongs to its separately recorded actual subject. Required next action remains exact final source/evidence receiving, authorized publication/PR advancement and receipt of the resulting canonical terminal campaign, followed by the separately prepared installation and ordinary-operation decisions described in INDEPENDENT-RECOVERY-REVIEW.md. No already qualified broad engineering bank was repeated for this review.
