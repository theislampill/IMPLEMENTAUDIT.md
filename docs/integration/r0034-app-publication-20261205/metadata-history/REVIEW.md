# API publication identity and historical test dependency

Report state: FINAL

Disposition: SCOPED PASS for receiving the identical-tree publication identity and reusing the completed source/test conclusions at their stated scope. No source change or repetition of the completed local wrappers is required solely because of this metadata-only recommit. Actual new artifact construction/receiving and canonical CI remain separate evidence.

## Exact subjects

| Subject | Commit | Tree | Parent |
|---|---|---|---|
| Actual completed local qualification | `1de9ced29e9e61ab150ad0000392a53baa10ef02` | `01ac1ebb3c96f9cf4be177eda5db40c6368eab9d` | `5a4f35d086ad66902d4e366bae340514d9eece7d` |
| Actual published source commit | `2ff3c94fe495a7ed2d399973f249eb06541c74be` | `01ac1ebb3c96f9cf4be177eda5db40c6368eab9d` | `b627ef29dceb92b506a9f2c2628d8b1b195e9238` |

The connected GitHub application's read-only Git commit endpoint independently returned the published commit, exact tree and sole parent. The actual local checkout `/home/agent/r0034-recovered/api-source` independently reports the same commit/tree/parent and a clean worktree. The identical Git tree binds the complete tracked file bytes, paths and modes. The reviewer also rehashed the builder, checker and newly reviewed guide at the published checkout; all retain their received identities.

- Builder: `1aa2b540adaa30bea96e7918e05737f7e61192b4e6aea7b33cb448bc1fe06ff4`.
- Checker: `b80944815930ce1312a42b614d949bdc19b235253628a4494657b5816385e86c`.
- New guide: 15,442 bytes, `f938250f830ed884483d6bdcfa4de98d0f0b54b3a37c10b912eaf67a0bde71f0`.

The reviewer authored no product change, reran no test or wrapper, invoked no constructor or product operation, and performed no GitHub write.

## Narrow dependence inspection

No literal `1de9ced` or `5a4f35` dependence was found in the inspected scripts, tests, fixtures, CI/package metadata or relevant packaged owners. The focused source reads covered the package owner's source identity, artifact creation and inventory validation, the helper checker's committed package-owner authentication, the package/helper wrapper wiring, the changed projection/source-boundary fixtures, and semantic fixture revision resolution.

`source_identity` dynamically reads the current HEAD, tree and clean/dirty state. Artifact construction incorporates that identity into each inventory; inventory verification compares it against the actual selected checkout. The helper checker reads its invocation checkout's HEAD and the corresponding committed package-owner blob. It does not pin either old commit ID. The semantic fixture references all use `WORKTREE`.

The source-bound C02 materializer requires its selected target to match the current source identity, including the commit. This is another reason that old execution records must not be relabeled or treated as a new operation. It is not a dependency on the old commit ID itself.

## Historical-object concern and explicit correction

The inspection found one concrete existing fixture dependency: `tests/ordinary-package-projection.py` unconditionally reads five files from `94d3da1931bf042e110540564e73288015a80aa6` using `git show`. These are four packaged instruction references and the full repository route-obligations reference. The package wrapper invokes this fixture, and canonical `verify-package.sh` invokes the package wrapper.

My initial local `merge-base --is-ancestor` and ref-containment observations suggested that the proposed parent did not retain that object. **That inference was incorrect.** The recovered checkout is shallow. Those local graph results did not establish the complete remote ancestry. The concern was sent provisionally, then corrected before root created the new source commit.

The independent GitHub observations resolve it:

- `git/commits/94d3da1931bf042e110540564e73288015a80aa6` succeeds. It returns tree `944d5d24710fbeea590ddaac715d8ae1627b763d` and parent `9353d04fd707fd83fb0238eac79baffe4dc0743d`.
- GitHub's comparison with base `94d3da1931bf042e110540564e73288015a80aa6` and head `b627ef29dceb92b506a9f2c2628d8b1b195e9238` returns `status=ahead`, `ahead_by=3`, `behind_by=0`, `total_commits=3`, and merge base exactly `94d3da1931bf042e110540564e73288015a80aa6`.
- Therefore the existing first parent `b627…` already retains the required historical object. The selected workflow uses `fetch-depth: 0`, so full history for the new published branch includes that donor ancestor.

The correct recommendation was to retain the single `b627…` parent. An additional `94d3…` parent or source/bootstrap change is unnecessary. The actual new commit follows that recommendation.

The preserved `candidate-540a.bundle` advertises `540a34ad32198e8149f68bd5cd1dc69f98a289cb HEAD`; GitHub's commit endpoint returns 404 for that candidate. Its preservation as bundle content is distinct from direct publication of the Git object. That does not block the fixture: the fixture requires `94d3…`, whose remote existence and ancestry are independently established. A read-only local attempt to inspect the absent `540a…` object triggered the partial clone's lazy fetch and exited 128; no source file or ref was changed, and the command is closed.

`receiving.json` records the exact remote comparison, commit identities, local readback and the correction. No unresolved historical-object finding remains within this scoped inspection.

## What evidence is reusable, and what is not

The completed local build, eight preflights, package wrapper and helper wrapper remain actual executions at `1de9ced…`. Their code-level and fixture conclusions can support the identical tracked tree now published at `2ff3c94…`; the execution logs must continue to identify their actual original subject. They are not newly executed results at the API commit.

The new published commit requires its own actual artifact build and independently received inventory identities, source bindings, archive hashes and budget measurements. That work is separate from this report. The planned path is `recovery-after-outage/api-publication/artifacts`; this review does not claim those artifacts have been built or received.

Canonical CI remains pending and must be reported at its actual checked-out commit. In particular, the workflow's whitespace gate uses `git diff --check HEAD^ HEAD`, so its comparison is parent-relative even when the final source tree is identical. This report does not assume the new parent-relative CI result from the old local wrappers, nor claim that the old runs executed the full canonical registry.

No currentness receipt, run-root state, owner grant or prior initialization authority transfers through tree equality or Git ancestry. The completed historical initialization remains at its original subject and ceiling. Account installation, runtime admission, ordinary transactions, native lifecycle, merge, release, acceptance and R-0034 closure remain separate decisions and evidence.

## Resources and closeout

Owned outputs are this report and `receiving.json` under `/workspace/scratch/34f8ffa007da/helper-review/api-publication-2ff3`. They are retained for root receiving. No earlier review record was overwritten. All reviewer-owned calls and processes are complete; there is no active operation, external mutation or pending cleanup.

Final gate: PASS — metadata/history receiving and bounded reuse of identical-tree source conclusions only.
