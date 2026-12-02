# R-0001 / R-0006 current-build qualification

This is a source qualification and repair milestone for [PR #326](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/326). It preserves two separate acceptance obligations: [R-0001 / #259](https://github.com/theislampill/IMPLEMENTAUDIT.md/issues/259) and [R-0006 / #264](https://github.com/theislampill/IMPLEMENTAUDIT.md/issues/264).

**Recommendation for both issues: repair PR open with named remaining gates.** The demonstrated local defects are repaired. Package integration is not qualified; neither issue is recommended for unconditional closure. No historical result is inherited as current acceptance.

## Exact subjects and authority

| Subject | Commit | Tree / state |
|---|---|---|
| Starting default `main` | `a0c3542409e393461b164c90198c38b17c1c6a62` | `c98cf137f024a95986587241d4d358ae9a6e42c2`; clean, 4,771 tracked files |
| Initial repair C1 | `0b92f56f66d40e0c78814a645fd1f7b314a1b958` | `b42af45ec0ee6c7c1192304cb65b1b2fdf806b56`; preserved intermediate failures |
| Independently reviewed local C2 | `40e45daf3ace6756503818008f8f3374ffc246e8` | `3c08bdf02b2f197b76ca3703bcd27d591b5e10ba`; clean |
| Published and freshly tested source | `f1b57038fdeb870aeb49ba8eb03bf0fdb04c016c` | `3c08bdf02b2f197b76ca3703bcd27d591b5e10ba`; exact C2 tree, clean during the published-source gates |

The later documentation commit adds this report, matrices, receipt index and checkpoint. The final PR head and its independent review receipt belong to the PR's read-back evidence comment; they are not represented by a self-referential hash in this file. Product-source equivalence is mechanically checked across that documentation delta. Package metadata depends on commit identity, so final-head archive identity is separately recorded in the PR.

The task branch is `pro/r0001-r0006-current-qualification-20261201`. The user's current commission authorizes scoped source/tests/docs, commit, branch publication, draft PR and technical comments on the assigned issues. Earlier documentary-only limits do not cancel it. Merge, release, issue acceptance/closure, Encore designation and privileged host/programme actions remain with their entitled actors. Existing DG16–DG18 branch and PR #258 were inspected and left untouched. No acceptance-role transfer was inferred.

Full normalized bodies, provenance continuations, historical bodies and all four currently retained comments on each predecessor were read. The source-currentness read before publication matched both current bodies and their sole provenance comments; exact digests and retrieval receipts are retained in the evidence packet. Later observations belong to this report and the assigned-issue progress comments. Historical #74/#79 and PR #112 remain history.

## Repairs and observed behavior

| Defect freshly reproduced | Canonical repair | Discriminating result |
|---|---|---|
| Explicit empty `coverage` passed phase and closure validation | Validate presence separately from enum value; retain absence-only legacy handling | Empty one-row/all-row declarations and malformed/duplicate closure fields reject; untagged legacy and orientation controls pass |
| Closure validation searched only row text, missing truncation in the actual cited file | Inspect existing local evidence files and explicit captures; resolve relative paths beside the record; reject unavailable explicit full captures | Inline/relative/absolute/backticked truncated captures reject; complete files, partial diagnostic records and manual prose/URL routes retain their stated behavior |
| E5d accepted contradictory fields and records assembled across responses | Opt-in strict ordered `record` predicate in the existing scorer; E5d uses it on both scorer paths | Duplicate/conflicting/mixed records reject; paired valid controls pass; existing rule kinds and frozen primary 14 remain unchanged |
| Dead-file fixture claimed a miss while literally containing the searched basename | Construct the consumer from stem plus extension and execute real searches and consumer calls | Literal search misses; stem/directory search finds the consumer; consumer exits 0, then 1 after a reversible task-owned move, then 0 after restoration |

E5f is a new prospective, separately versioned supplementary authoring deliverable. Its actual producer emits 257 failure records, including 64 on stderr, in a 259-line/7,489-byte whole capture, with producer exit 23. Tail windows 1/10/20/60/100 retain 0/9/19/59/99 failures while their consumers exit 0. The 43 deterministic controls distinguish those observations, stdout-only capture, missing status/citation/order evidence, correct prose with wrong observations, equivalent verdict wording and polarity inversion. No model is called.

**E5f's native host integration is explicitly UNWIRED.** Its five observation flags cannot presently be derived by the standard native adapters/replayer with the required negative-exit and ordering authority. The concrete [adapter handoff](../../../../eval/fixtures/E5f-lossless-evidence-capture/HOST-INTEGRATION.md) identifies the existing owner seams and retained-evidence requirements. A new after-the-fact producer run or a model-written status file cannot stand in for the evaluated action. This is an implementation/evidence residual for the accepting actor to receive; authoring does not create a compulsory model campaign or authenticate a historical one.

## Complete criterion coverage

- [R-0001 matrix](R-0001-matrix.md) maps F1–F7, all originally delivered extras, added local-file/empty-field controls, supplementary authoring, downstream consumers, original-event custody and non-trigger paths.
- [R-0006 matrix](R-0006-matrix.md) maps C1–C7, F1–F11, actual enumerations and artifact populations, downstream consumers, dismissed observations, cheap paths and retained historical scope.
- [Receipt index](receipts.json) binds exact commands, subjects, complete capture hashes/lengths, producer exits and terminal status without committing raw diagnostics.
- [Source manifest](source-manifest.json) records the exact 21 product/test paths at the published source subject.

PASS in these matrices applies only to the named local instruction, template, checker, fixture or actual subprocess observation. Full capture does not establish full population coverage, correct interpretation, external liveness, a native model result or an accepting act. A real six-member enumeration contradicts a declared four-member whole claim even when a command-shaped phase declaration is syntactically valid. The syntax pass is never promoted to actual enumeration or governor acceptance.

## Fresh qualification

All commands below completed on clean published source commit `f1b57038fdeb870aeb49ba8eb03bf0fdb04c016c`; complete stdout/stderr, producer exits, source identity and start/finish are retained. `published-` locators resolve through the receipt index.

| Check | Fresh result | Evidence |
|---|---|---|
| Lossless capture and nested E5f authoring | PASS, 46/46 and 43/43; zero model calls | `evidence/published-lossless/` |
| Phase validation | PASS, 53/53 | `evidence/published-phase/` |
| Closure contract and adjacent liveness/effect controls | PASS | `evidence/published-closure/` |
| Evaluator discovery/scorer/dry-run | PASS, 34 fixtures; zero model calls | `evidence/published-eval/` |
| Census source controls and real F9/F10 consumer | Controls pass, but aggregate FAIL: 1/37 at artifact projection binding because package reserve fails | `evidence/published-census/` |
| Agents/skill budgets and their tests; dogfood-bootstrap checker/tests; canonical registry | PASS; registry has 91 tests and one CI route | `evidence/published-*-budget*/`, `published-dogfood-bootstrap*`, `published-registry` |
| Helper reachability and regressions | PASS; 31/31 members, 27/27 modes; bounded projection/custody controls | `evidence/published-helper-reachability*/` |
| Broad package verifier | FAIL / later stages INCOMPLETE: lean17/17 passes, then initial native controller claim fails | `evidence/published-package/` |
| Canonical build | FAIL: plugin 589,168 bytes; 656 spare versus 1,240 required at cap 589,824; shortfall 584 | `evidence/published-package-build/` |

The automatic [source-candidate CI run](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/46659413160) also completed with **failure**, on synthetic PR merge `856e5602533ddbdbd27e1aca627098604bb0b233`, whose tree is the same `3c08bdf02b2f197b76ca3703bcd27d591b5e10ba`. Its ordinary continuity contract passed; its package gate then rejected a 589,177-byte plugin with 647 bytes reserve. The different metadata subject explains why this is recorded separately from the local source archive. The hosted C5 prerequisite observation remained `UNQUALIFIED`, with native admission false, original19 not started, and source receiving refused. Those observations do not confer DG16–DG18 acceptance or authority. Raw job logs remain at the GitHub job; the packet carries only safe metadata and failure locators.

Fresh candidate C3/C5 and denominator controls additionally regenerate and read actual file bodies at the published commit: 28 distinct bodies pass; two distinct witnessed bodies plus 26 repeated others fail; valid dismissed-observation record passes while missing falsifier/wrong observation fail. Seventy subprocess captures include 56 body captures, actual six-file enumeration, five classifier checks and eight adjacent phase controls. These new published-subject observations are at `r6-probes/published-controls/`; they do not borrow a candidate PASS from unchanged baseline source.

The environment was task-owned Linux scratch with Bash 5.2.37, Git 2.56.1, Python 3.12.14 and task-local pinned Zopfli 0.2.3.post1. Native controller checks selected `/usr/bin/python3` (Python 3.13). Its physical ancestry does not satisfy the protected root-ownership prerequisite on this host. No ownership, guard, credential or real-home installation was changed. The selected executing skill's identity is retained separately from the target source and generated archives; a receipt-time identity is not represented as an initial-time measurement.

Generated plugin/standalone artifacts were rebuilt from canonical source. They are failed/unqualified candidates, not installed releases. Their exact metadata, inventories and SHA-256 identities are in the packet and receipt index. No copied installed bytes, fixture, static validator or selftest is reported as native execution.

## Adverse evidence and repairs retained

1. Baseline focused capture25/25, census36/36, phase and closure suites passed, but extra real discriminators exposed the four gaps above. A broad baseline stopped at the native continuity-controller prerequisite.
2. Root's capture regressions first failed 11/39 against the old implementation. After the repair, one test still failed because its edit targeted an explanatory row. The test target was corrected to the actual mandatory command row; the real defect already had an independent baseline witness. The erroneous test attempt remains retained.
3. R6's dead-file and record regression blocks failed before repair and passed after it with identical test-block digests. Their expected property was independently dictated by the normalized contract; no model outcome was rescored to obtain green.
4. C1 broad verification stopped at lean16/17: the additive reference edit invalidated a WORKTREE document hash. Independent review confirmed unchanged guarded sections, consumers, evaluator, cases and expected outcomes. Exactly 17 source pins were rebound; lean17/17 passed afterward. The old failure remains intact.
5. Independent review reproduced the new test's unsupported `python3`-only dependency on a Python-only PATH. The actual corrected `python`/`python3`/`py -3` selector and invocation passed the same control. No native Windows execution is inferred.
6. Package reserve failures remain failures at each named subject. The reviewed cap and reserve were unchanged. Advisory measurements of local consolidation alternatives did not supply enough room; none was applied merely to force a green package result.

## Independent review

A fresh non-author reviewer read the complete governing bodies/comments and every changed file, inspected actual oracle consumers and retained red/green receipts, and ran bounded independent positive/negative controls. It authored no candidate source or author-side evidence. Its C2 report is 30,764 bytes, SHA-256 `677685b6e9ec7908b8740863ef8f46602380f8e520c81bbc1d048fb31556afb6`.

The review reproduced and then verified the Python portability repair; it separately justified the 17 pin changes through unchanged guarded-section bytes and unchanged case outcomes. It found no remaining source-correctness defect in the bounded repaired slice. It retained package reserve as an open integration finding. Its 14-command/24-scorer-probe record and 128/128 receipt byte/hash check support their exact scopes. They do not grant issue acceptance. A separate follow-up reviews the published identity and final documentation delta; its exact receipt is linked on the PR.

## Issue verdicts and next actors

| Issue | Recommendation | Next action and actual actor |
|---|---|---|
| R-0001 / #259 | Repair PR open; not ready for unconditional entitled closure | Package owner/integrator resolves reserve without dropping safeguards; supported-host gate actor runs the exact resulting broad verifier; adapter owner receives the E5f integration handoff; entitled accepting actor reconciles the complete current scope and original accepting-scope residual |
| R-0006 / #264 | Repair PR open; local instrument/consumer repairs supported, package acceptance incomplete | Package owner/integrator and supported-host gate actor qualify the exact resulting package; entitled accepting actor receives C1–C7/F1–F11 evidence and preserves authoring-versus-model-occurrence distinction |

Existing prerequisite behavior is used at the exact consumed scope; a related issue need not be administratively closed to supply valid evidence. These reports do not take over an existing programme, renew a spent grant, or replay an UNKNOWN/SPENT operation. Private original accepting material remains with its actual custodian. Fresh retained-record inspection establishes public history/custody and missing evidence; it cannot manufacture an original observation.

**Proposed present disposition wording:** “Current-build repairs and bounded deterministic evidence are available in PR #326. Source-level findings are repaired and independently reviewed at the stated candidate; package reserve, complete supported-host integration and the explicitly assigned residual/accepting-scope decisions remain open. Keep this normalized issue open pending an entitled decision against the complete criterion matrix. No historical PASS, model/native qualification or Encore designation is inferred.”

**Conditional eventual closure wording:** “The entitled accepting actor accepts [exact integrated commit/tree] against this issue's complete matrix and names the fresh package/integration receipts and any explicit scope disposition. Original private/historical limits remain as stated. This closure does not designate an Encore.” Do not use this wording as an actual closure until that actor supplies the missing evidence and decision.

## Encore readiness and next assignment

No positive Encore designation is warranted now. The reusable candidate method is complete producer capture, strict claim-record interpretation, actual census/artifact controls, retained adverse evidence and exact-subject review. Durable *accepted* scope still requires the entitled receipt and resolution of material residuals; any later Encore artifact needs its own independent review and designation. Issue closure alone would not confer that status.

Recommended next assignment after this handoff: R-0002/#260 and R-0003/#261, the normalized verification-window and landed-postcondition consumers identified by both assigned orders. This is a dependency-based recommendation; no additional externally supplied assignment sequence was available in this task. Neither issue was started.

## Recovery, custody and rollback

The compact [checkpoint](checkpoint.md) identifies the source, completed work, preserved failures, pending effects and next actor. Complete fresh task captures and reviewer probes are retained in the owner-held `R0001-R0006-qualification-evidence-20261201.zip`; packet-relative locators in the matrices resolve there. Public reports carry safe routes and limits. Restricted original native evidence stays in its existing entitled custody and is not republished here.

On interruption, inspect live main/task refs, PR #326, assigned-issue comments, actual process completion and exact capture hashes before resuming or retrying any write. The shell push failed before authentication and created no ref. The first API tree response was lost; actual tree/ref reads were reconciled before bounded tree publication. The successful tree, commit, branch and PR effects were independently read back. Do not repeat satisfied effects from a reconstructed summary.

Rollback is a reviewed revert of this task-owned change with its associated claim withdrawal. Removing the new scorer also affects E5f; reconcile that consumer. Preserve the failure/evidence records and requalify affected restored claims. Do not revert unrelated main or DG16–DG18 work.
