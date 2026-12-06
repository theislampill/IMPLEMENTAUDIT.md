# RETRO-SSS-001 — independent frozen metadata patch review

**Disposition: PASS for the bounded metadata admission source and focused fixture change. No material source or behavior gap found within this reviewed boundary.** This is nonauthor technical review, not final composed qualification, integration approval or any of the four supplemental SSS accepting judgments.

Reviewer: `/root/sss_receiving`. I previously authored the independent prospective oracle and received the historical finding; I did not author this product patch or its native regression fixture. The independent probe here imports no helper from the author's test fixture. No production source, pins, loaders, issue, comment, acceptance record or integration state was changed by this reviewer.

## 1. Exact subject and read coverage

| Reviewed file | Bytes | SHA256 |
|---|---:|---|
| `scripts/package-contract.py` | 55,181 | `8e25f4bfda586c36b8df7031c38eefdf9c5f79b7a9ff1bb055f75ca4b7b399d0` |
| `fixtures/package-contract/source_boundary_test.py` | 27,738 | `335051ffa235d20b48a348c2aa0035d336c44f13ac28b4b4e5680c17a243c229` |
| `tests/package-contract.test.sh` | 15,089 | `5df28eb89dc5fd0640e51a18326d1c534d585cc5d174d5f1b1c5078ce4591398` — unchanged |

Comparison baseline: `61cd36886d3857f9897f15b4b80185257396834f`. The original builder is 53,998 bytes / `b1084a674308790bf106419f43c330203f7e4d2e826458fc889eacbab61c666f`. The independent probe observed checkout HEAD `597bf832e3a3388246d93ffddf0d90ce69616157`; the file identities above are the exact reviewed subject. This report does not substitute that checkpoint for a later complete composed commit/tree.

I read the entire two-file diff, the affected live metadata intake/derivation/build/verification/install call paths, the inventory format, the unchanged shell fixture owner, relevant actual standalone strict-caller spans, author red controls and complete terminal focused-gate log. Source and fixture hashes were checked before and after independent execution and remained equal. The original recovery evidence and exact scientific/accepting scopes are already received in `../sss-receiving/RECEIVING-REPORT.md`; they are not re-adjudicated here.

## 2. Source semantics and adequacy

The product adds one fixed four-path metadata population and one source-admission function. That function obtains actual Git membership, then checks each required pathname with `lstat`: direct symlinks refuse and all nonregular types refuse. It does not follow the required path before establishing its type. Missing paths receive an attributed contract error.

The guard is called at three necessary boundaries:

1. Shipping CLI dispatch before `validate_contract` can read any metadata for build, artifact verification or plugin installation.
2. `artifact_payload_entries` before collecting payload or reading metadata. This protects direct derivation and `build_artifacts` calls that already hold a contract.
3. The entry to `verify_artifact`, before artifact processing. A caller-provided or previously validated contract cannot bypass source admission.

All four metadata inputs are guarded for both roles. This matters because standalone packaging does not embed the three manifests but still consumes them as required semantic package inputs. The guard is independent of semantic agreement among those files. `validate_contract` remains useful for structural/non-Git semantic validation; that availability supplies no shipping escape because the actual producer and verifier endpoints re-establish admission.

The unchanged actual standalone installers request `--require-clean-source --verify-artifact standalone_compatibility` before destination operations. The canonical plugin callable invokes strict verification before creating the plugin transaction directory. The new admission error therefore reaches those existing effect boundaries without adding an alternate install route.

The patch does not impose a repository-wide link ban, hard-link-count rule, ancestor containment or race-hardening promise. The existing governor collector and child admission logic remain unchanged. Tracking does not become a blanket clean-worktree requirement: admitted tracked dirty developer input remains allowed at its existing local verification scope.

## 3. Native fixture and original adverse controls received

The native fixture adds independent real Git identity observations and explicitly labeled standard-DEFLATE adversarial transports. After mutation, it does not call candidate payload derivation or the candidate inventory constructor to create its negative archive. It rebinds known healthy members to the actual negative fixture's identity, recomputes hashes, and checks the resulting inventory independently. Thus an old commit/tree mismatch cannot masquerade as the missing admission predicate.

Per-path direct-link, ignored, ordinary-untracked, directory and FIFO cases cover both roles, callable payload/strict-verifier and CLI strict-verifier routes, callable/CLI producer refusals, absent/existing build outputs, actual standalone installer destinations and plugin CLI destinations. Expected errors contain the metadata category, particular path and intended reason. The FIFO subprocess guard kills the process group on a timeout and treats a timeout as a test failure; it does not turn a hang into a passing refusal or create a retry cap.

The coordinated witness includes original and changed contents for both the four-link and four-ignored constructions. Its nested marketplace description changes consistently. Fixture identity remains fixed; direct strict verification and actual build dispatch refuse. The retained ordinary regular, dirty, semantic mismatch, nonshipping README and existing governor-link controls remain meaningful. The first metadata fix fixture log has 13 tests; the final frozen fixture adds the coordinated case and its complete focused log has 14. These are different retained subjects, not a revised claim about the earlier run.

Author evidence received:

- `../metadata-engineering/red-linked-metadata.log`: all four directly linked payload cases failed their expected-refusal assertion against the original producer, demonstrating the old omission.
- `../metadata-engineering/red-strict-metadata.log`: all eight path-by-role linked archives were accepted by the original strict verifier at their actual negative source identities.
- `../metadata-engineering/source-boundary-first.log`: first 13-test candidate pass retained separately.
- `../metadata-engineering/package-contract.log`: terminal `package-contract.test: ok`; final 14 source-boundary tests all OK; existing budget/semantic controls, 45 modeled installed-mode controls and 11 build-local compression checks remain successful. The installed-mode Windows observations are explicitly modeled metadata tests, not native Windows qualification.

These received author results support the exact fixture review. The independent observations below supply a separate execution and expectation check rather than simply repeating their assertions.

## 4. Independent candidate probes

Execution: `python3 evidence/metadata-review/independent_probe.py`, 6 December 2026, from 10:19:43 to 10:20:14 UTC. Complete observations are in `independent-results.json`; console is `independent-console.log`. The harness copies the actual source into an isolated real Git fixture and loads the exact original owner from immutable baseline for selected differential controls. It does not mock source identity, membership, physical file types or the candidate guard.

The independent test transport is assembled with ordinary ZIP DEFLATE from healthy member bytes, using an independently constructed inventory at the actual fixture commit/tree/status. Every transport's source object and full byte/hash membership are read back. This is a test input, not a new shipping implementation or canonical compressor proof. Temporary fixture and transport files were removed after the run; their identities, actual source/index records, outcomes and reconstructible harness are retained. Final canonical candidate archives remain the coordinator's distinct qualification deliverable.

| Observation population | Observed result |
|---|---|
| Four paths × seven kinds: direct link, ignored regular, ordinary untracked regular, directory, FIFO, missing, broken link | All 28 controlled states established using actual Git membership, index and physical type observations |
| Original verifier on direct-link and ignored regular states, each path × both roles | 16 actual strict acceptances. These are discriminatory old-owner controls, not candidate successes. |
| Candidate strict verifier on all 28 states × both roles | 56 attributed metadata refusals |
| Candidate direct payload derivation on all 28 states × both roles | 56 attributed metadata refusals |
| CLI and direct build on all 28 states, each with absent and existing outputs | 112 attributed refusals; all complete output snapshots unchanged |
| Candidate default verifier for ordinary untracked metadata, all paths × both roles | 8 metadata refusals even without strict clean-source mode |
| Selected actual direct plugin and shell standalone callers, both host names, direct-link/ignored/FIFO contract variants | 12 attributed refusals; actual existing destination snapshots unchanged |
| Healthy tracked regular source | Both role transports strictly verify |
| Semantically valid tracked dirty metadata | Both role transports default-verify; both strict checks refuse specifically for dirty source |
| Independently admitted regular metadata mismatch, each required path | All four refuse semantically before build output creation; no admission failure masks the semantic control |
| Unrelated committed root README link | Both roles strictly verify and exclude README |
| Legitimate non-Git semantic fixture | Semantic validation passes; shipping build refuses absent Git identity and creates no output |

The counts above are call/case populations in this one bounded fixture exercise, not statistical samples or independent scientific replications. They were recounted from the actual observation records after execution. No case timed out. The longest recorded negative subprocess took 0.1868 seconds on this host; that is a local observation, not a performance claim.

Actual reasons included:

- Direct and broken link: `required package metadata must not be a symlink: <path>`.
- Ignored and ordinary untracked regular file: `required package metadata is untracked: <path>`.
- Directory, FIFO or missing file: `required package metadata is missing or non-regular: <path>`.

For every negative state, the actual source identity and metadata index were equal before and after the attempted operations. The before-read FIFO requirement is supported by both the inspected `lstat`-before-read implementation and the actual prompt nonregular refusal through callable verification/derivation/build and shipping CLI routes. No stale inventory, JSON parser failure or dirty-source error was credited as a metadata-admission success.

## 5. Findings and scope decisions

**No material repair finding is raised against these frozen source/fixture bytes.** They satisfy the independent prospective metadata predicate at the exercised local boundary and preserve the cheap controls. No production revision is requested from this review.

The following apparent alternatives do not justify expanding the patch:

- Requiring tracked metadata in every semantic-only call would break the legitimate non-Git validation use without adding protection at already guarded shipping endpoints.
- Restricting only direct links would leave the ignored regular witness; the implemented membership guard correctly covers it.
- Treating nonshipping root links as errors would exceed the fixed package-input population; the positive control survives.
- Requiring hard-link counts, arbitrary ancestor containment or race-resistant snapshots would add a boundary not commissioned or established by this finding.
- Removing repeated entry-point guard calls merely because the CLI already checks would leave independently callable derivation/verification endpoints dependent on caller behavior. The bounded duplication serves those real consumers.

Historical evidence remains intact: the earlier linked governor-source repair, earlier strict installer correction, original ordinary artifacts, four original SSS accepting acts, scientific dispositions, C5/host/provider limits, E2 partial result and developmental nulls are not reversed or upgraded.

## 6. Pending delivery gates and report limits

This PASS releases no integration or accepting gate. The coordinator still needs:

1. The final combined BWP/AMA delivery receipt and its actual qualified source/commit/tree, complete qualification, independent receiving, actual-main and accepting/remaining-scope records.
2. Exact additive producer/source selection, fixture/profile and held-loader succession on that received base. Preserve historic V36/V37 meanings; reconstruct historical tests with historical builder bytes; demonstrate mixed old/current producer refusals in both directions and held-loader drift. This reviewer changed no pin or loader.
3. Actual canonical pinned-compressor candidate build and artifacts, both projection inventories/parity, measured cap and mandatory reserve, and all applicable composed checks. Standard-DEFLATE fixture verification does not satisfy these artifact/compression duties.
4. Required canonical terminal qualification at the exact composed candidate and actual main, with current source identity, artifacts, inner skips/admission limits and independent whole-delivery receiving.
5. Four distinct supplemental SSS accepting judgments, ordered constituent-first then synthesis after receipt of published complete constituent bodies, plus the separate CSS Safety scope and later authorized manual closures/readbacks.

Observed execution is Linux/POSIX in isolated local Git fixtures. No native Windows run, native Codex/Claude discovery, real-home installation, provider campaign, C5 native admission, arbitrary filesystem/race guarantee or comprehensive host equivalence is asserted. C5 native-admission UNQUALIFIED and the original source-bound/NSS/startup-cache/provider/original-cell limitations remain unchanged.

If a reviewed source/fixture hash changes, retain this result and receive only the consequent delta before transferring this bounded PASS. A later unchanged-file match can establish source-review applicability; it cannot replace required composed or actual-main qualification.
