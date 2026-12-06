# Independent release-wrapper receiving addendum

**Disposition: material old-wrapper gap confirmed; minimal successor wrapper PASS at the exercised boundary.** This adds an actual shipping caller to the earlier independent metadata review. It does not replace that frozen report, qualify a canonical artifact, approve producer succession, or supply an accepting judgment.

Date: 6 December 2026. Reviewer: independent nonauthor SSS receiver. The production patch was made by the assigned metadata author after the coordinator identified this call-order concern. This reviewer changed only evidence and disposable fixtures.

## 1. Subjects and preservation

The prior bounded review, `../metadata-review/REVIEW.md`, its manifest, and every evidence file bound by that manifest were independently rehashed and remain byte-identical. The manifest SHA256 remains `f1d402b5b66e01b5558e20de8e3caea7846fbf2083e819b305c3ae928126d3a2`; the report remains `47769f0807cfeace9f22dcdfad21a40b610c06e98103b1c5e0d42c064fca64ba`. Its executed core-owner observations remain valid. Its no-revision conclusion cannot be extended to the previously unexercised wrapper: this addendum records the additional material finding and its successor correction.

| Subject | Bytes / SHA256 | Meaning |
|---|---|---|
| Original wrapper from immutable `61cd36886d3857f9897f15b4b80185257396834f` | SHA256 `ff22936cb014647e3ea6884e88de65c6cd97a1d9930171fdae205be300adf708` | Existing wrapper used alongside the first corrected core owner in the adverse differential fixture |
| Successor `scripts/build-release-asset.sh` | 29,348 / `af427508b62e5de8235b98d04f14ecb24bf4e7b38b9104a90ff79d0f890a5909` | Exactly two redundant pre-build lines removed |
| Unchanged corrected `scripts/package-contract.py` | 55,181 / `8e25f4bfda586c36b8df7031c38eefdf9c5f79b7a9ff1bb055f75ca4b7b399d0` | The same admitted metadata owner already independently reviewed |
| Successor `fixtures/package-contract/source_boundary_test.py` | 28,849 / `8d3f9e580db650d0e2ea7265644d73e1a10fd7997b90efa0e4b63648215224b3` | Extends the existing negative matrix through the actual wrapper |
| Unchanged `tests/package-contract.test.sh` | 15,089 / `5df28eb89dc5fd0640e51a18326d1c534d585cc5d174d5f1b1c5078ce4591398` | Existing focused gate owner |

The source checkout HEAD observed during the independent probe was `597bf832e3a3388246d93ffddf0d90ce69616157`; the reviewed files were working-tree changes. Per-file hashes, not a claim that this HEAD includes the correction, identify the candidate. Builder and wrapper hashes were asserted both before and after the run.

The adverse old-wrapper fixture intentionally combines the captured old wrapper with the corrected builder. It demonstrates a remaining caller-order gap after the first core fix. It is not described as a complete build of the original `61cd368` tree.

## 2. Why this is in scope

The commission requires every shipping derivation consuming the four fixed metadata inputs to establish tracked membership and a regular, directly nonlinked file condition before packaging effects. The normal release wrapper was an actual shipping caller, not a standalone structural-validation use. Before its guarded `--build`, it performed:

```sh
mkdir -p "$out_dir"
bash scripts/check-package-contract.sh
```

The no-argument checker executes the package owner without a shipping flag. That legitimately remains semantic-only for independent structural/non-Git uses, but here it could read a required metadata FIFO before the guarded producer was reached. The early `mkdir` also changed a requested output path even when the later builder correctly refused linked or untracked metadata. The wrapper is called by the existing package/release/install test routes and the package verification owner; this is the same commissioned metadata-admission obligation.

The corrected wrapper deletes those two lines and calls the already guarded `package-contract.py --build` directly. That CLI establishes the fixed metadata predicate before semantic reads, and the existing archive writer creates its parent only after the guard and payload preparation. The existing semantic validation still runs in the builder. No new validator, CLI flag, source predicate, clean-worktree restriction or link policy is introduced.

### The `--check` boundary

`--check` retains its existing stale-artifact checks and then creates a temporary empty directory. The stale checks read existing generated artifacts and `CHANGELOG.md`; they do not consume the four required source metadata files. The corrected build then refuses invalid metadata, and the existing EXIT trap removes the temporary directory.

This review distinguishes temporary workspace allocation from the package bytes and caller-selected output effects at issue. It does **not** assert zero filesystem activity before admission. The observed successor leaves no temporary output, changes no existing requested output or dist contents, and reaches neither archive writing nor checksumming. No additional predicate or preflight mechanism is justified merely to eliminate the existing temporary empty-directory allocation. Failure to remove that workspace, writes of package bytes before admission, or another required-metadata read before the guard would falsify this bounded disposition.

## 3. Independent adverse and successor observations

Command: `python3 evidence/metadata-wrapper-review/wrapper_probe.py`.
Execution: 10:28:19.557571–10:28:52.001265 UTC on 6 December 2026.

The independent harness imports no author fixture helper. It creates a real Git fixture from actual tracked skill source, all four metadata paths and the real scripts; the healthy semantic check passes before mutation. The four metadata paths are changed one at a time. Source commit/tree/status and metadata index are observed before and after every wrapper attempt. The old wrapper is recovered from immutable Git bytes. Calls execute the actual shell wrapper with shell traces, not a replacement entry point.

Output comparisons include path populations, file type/mode, and regular-file content hashes. Absent requested paths and populated existing outputs are both checked. For `--check`, the independent fixture includes existing ignored dist files and a regular changelog, so the existing stale-artifact read path runs; its contents are preserved. An isolated `TMPDIR` provides an observable cleanup boundary. The test's three-second process-group deadline converts an unexpected FIFO hang into recorded failed behavior, not a passing refusal or a retry limit.

| Population | Observed result |
|---|---|
| Old wrapper, each of four required paths made FIFO, explicit absent requested output | Four hangs in semantic preflight; guarded `--build` not reached; requested empty output directory already exists |
| Old wrapper, each FIFO path, `--check` | Four hangs in semantic preflight; process-group kill required; temporary directory remains after forced termination |
| Old wrapper, each path directly linked to unchanged valid JSON | Four attributed later metadata refusals, but requested empty output directory already created |
| Old wrapper, each path untracked and ignored with unchanged valid JSON | Four attributed later metadata refusals, but requested empty output directory already created |
| Successor, four paths × direct link / ignored regular / ordinary untracked regular / directory / FIFO × absent requested / existing requested / `--check` | 60 prompt attributed metadata refusals; all requested, temporary and dist snapshots unchanged after return |

All successor errors name the required metadata class, exact path and intended reason: symlink, untracked, or missing/non-regular. None is credited merely for being nonzero. No successor call timed out; maximum observed duration was 0.1606 seconds, a local observation rather than a performance guarantee. All 76 source/index comparisons remained unchanged. For successor calls the traces reach `package-contract.py --build`, do not invoke the semantic-only checker, and do not reach `write-release-checksums.sh`.

The 16 old-gap observations and 60 successor observations are retained separately in `wrapper-results.json`, with complete outcomes and traces. The disposable fixture was removed after the run. These are caller-order controls. They do not produce canonical archives or add native-host, compressor or installation evidence. The previous independent strict-verifier and identity-correct adversarial archive controls remain in their original report and have not been rerun or reinterpreted here.

## 4. Native fixture delta received

The previous frozen fixture was independently reconstructed from the immutable baseline and its preserved reviewed patch, and its original SHA256 was checked before computing `WRAPPER-FIXTURE-DELTA.diff`. The new delta adds the real release/checksum scripts to the fixture, an actual wrapper invocation, optional subprocess environment selection, wrapper calls for absent/existing output cases, and `--check` with isolated temporary-output snapshots. It retains the existing process-group timeout and intended path-specific refusal assertions.

The author-reported terminal focused gate is supported by the actual successor log, `../metadata-engineering/wrapper-successor/package-contract.log`: all 14 source-boundary tests are OK, and the complete gate ends `package-contract.test: ok`. The added wrapper observations cover 40 requested-output and 20 cleanup calls over the 20 existing metadata states. This received author gate is distinct from this reviewer's separately implemented 60-call probe. The old author gate and old independent report remain separate historical subjects.

## 5. Finding record and disposition

| Required field | Record |
|---|---|
| Finding title | RETRO-SSS-001 additional actual-wrapper call-order gap |
| Category | Required metadata admission in the existing shipping derivation |
| Evidence | Immutable old wrapper hash; 16 retained adverse observations; code order through the semantic-only checker; 60 successor observations and exact two-line delta |
| Impact | Nonregular required metadata can block shipping before the guard; rejected linked/ignored metadata can still create the caller's requested output directory. No accepted malformed archive or broader exploit is claimed by this addendum. |
| Effort | Two production-line removals and bounded extension of the existing fixture |
| Risk | Low local change risk: guarded build already performs semantics and creates needed output parents. Actual healthy canonical wrapper build remains a separate final-source duty. |
| Confidence | High for this Linux/POSIX caller-order gap and tested successor refusals |
| Fix sketch / implementation route | Remove early requested-output mkdir and semantic-only checker; retain the existing guarded builder and checksum/verification order |
| Repair class | product-or-skill defect |
| Owner/source | `scripts/build-release-asset.sh` calling `scripts/package-contract.py`; existing tests in `fixtures/package-contract/source_boundary_test.py` through `tests/package-contract.test.sh` |
| Acceptance criteria | Each fixed path with linked, ignored/untracked regular or nonregular content refuses for source admission through the actual wrapper before required metadata consumption or package-output changes; `--check` cleans temporary workspace and preserves dist; retained positives/dirty/semantic controls continue through the existing owner. |
| Verification | Static call-order review, immutable-old-wrapper differential probe, 60 independent successor calls, received terminal focused gate; previous core review retained |
| Rollback / Plan Closure | Retain this finding and old evidence. Reverting the two-line removal restores the observed defect and cannot inherit the successor PASS. Coordinator-owned source recovery and final qualification must identify the actual restored tuple. |
| Rejected/deferred rationale | No new validator or broad link/race policy is needed. Existing empty `--check` temporary workspace allocation is retained with observed cleanup; no claim of zero filesystem operations is made. Canonical build and composed producer qualification remain separate pending gates. |
| Remaining risk | Native-host/race/ancestor ceilings unchanged. Final published clean source, canonical archives, cap/reserve, final BWP/AMA delivery and exact additive producer succession still need their commissioned evidence. |
| Route | DMAIC correction within existing RETRO-SSS-001; no new campaign or reopening scope |

The earlier fixture's omission of the wrapper was a coverage limitation: its direct/CLI producer controls could not observe this caller's preflight. The successor extends that same fixture owner. No historical PASS is rewritten into a wrapper result.

## 6. Producer dependency and handback

The wrapper is already a program in `fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-sss-package-python312.json`, pinned there at the old `ff22936c…adf708` hash. Its changed bytes therefore join the actual builder change in the later additive producer/source succession. Preserve the historical tuple; do not update a historical pin in place or borrow the old producer's qualification. This reviewer edited no profile, loader or pin. Final qualified BWP/AMA receipt remains a prerequisite for that dependent work.

Authoritative addendum set: this report, `WRAPPER-REVIEW-MANIFEST.json`, `WRAPPER-PRODUCT-DELTA.diff`, `WRAPPER-FIXTURE-DELTA.diff`, `wrapper_probe.py`, `wrapper-results.json`, and `wrapper-console.log`. `PARTIAL.md` is retained as the initial checkpoint and bound by the manifest. There is no disposable fixture tree to persist.

**Handback:** the material old-wrapper finding is corrected in the exact successor bytes above at the independently exercised boundary. Continue with the coordinator's published clean-source pinned-compressor build and later dependency-gated composed qualification. This result grants no publication, integration, acceptance, native-host or universal filesystem claim.
