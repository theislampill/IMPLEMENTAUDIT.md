# RETRO-SSS-001 — shipping-wrapper corrective successor

## Disposition and preserved predecessor

**Prepared wrapper repair; focused gate PASS (local source/fixture proof only).** This supplements the initial metadata engineering handback. Its report, manifest, patch, red observations and test logs remain unchanged in the parent directory. The coordinator and independent reviewer identified a material same-scope shipping-wrapper gap after the core owner/fixture review: a default release build created its requested output directory and ran semantic-only metadata validation before reaching the guarded native builder. The earlier core results remain valid at their actual tested entry points; they did not qualify that omitted wrapper path.

Root explicitly extended this lane's ownership to `scripts/build-release-asset.sh` and the existing source-boundary fixture. No core-guard, producer pin, loader, acceptance record, Git index/ref or publication changes were made by this successor. The coordinator checkout was HEAD `597bf832e3a3388246d93ffddf0d90ce69616157` when this handback was bound; the received integration baseline remains `61cd36886d3857f9897f15b4b80185257396834f`.

## Minimal native change

The release wrapper removes only these two redundant pre-admission operations:

- `mkdir -p "$out_dir"`
- `bash scripts/check-package-contract.sh`

The existing `scripts/package-contract.py --build "$out_dir"` already checks metadata admission before semantic validation and only creates output parents when writing archives after admission. The wrapper still uses that same producer, checksum writer and artifact-verification route. No replacement validation path was added.

`--check` retains its stale-artifact checks and temporary allocation/EXIT cleanup. Those stale checks read existing artifacts and their changelog, not the four required metadata inputs. The temporary directory remains a legitimate disposable allocation; an admission refusal cleans it up without writing archive outputs. The obsolete semantic-only metadata read has been removed from both default and `--check` build flows.

## Frozen source identities

| Owner | Current bytes / SHA256 | Change from initial frozen handback |
|---|---|---|
| `scripts/package-contract.py` | 55,181 / `8e25f4bfda586c36b8df7031c38eefdf9c5f79b7a9ff1bb055f75ca4b7b399d0` | None |
| `scripts/build-release-asset.sh` | 29,348 / `af427508b62e5de8235b98d04f14ecb24bf4e7b38b9104a90ff79d0f890a5909` | Two deleted lines; previous wrapper `ff22936cb014647e3ea6884e88de65c6cd97a1d9930171fdae205be300adf708` |
| `fixtures/package-contract/source_boundary_test.py` | 28,849 / `8d3f9e580db650d0e2ea7265644d73e1a10fd7997b90efa0e4b63648215224b3` | Adds actual wrapper and temporary-cleanup coverage; previous fixture `335051ffa235d20b48a348c2aa0035d336c44f13ac28b4b4e5680c17a243c229` |
| `tests/package-contract.test.sh` | 15,089 / `5df28eb89dc5fd0640e51a18326d1c534d585cc5d174d5f1b1c5078ce4591398` | None |

`SOURCE-MANIFEST.json` binds the files and raw results. `successor.diff` is the exact delta from the initial frozen handback, SHA256 `d78d93614287651abac5f80b8d9d423905072003d37a3969ba28589b69e80c80`. The previous fixture was reconstructed from the retained baseline and original patch, then its hash was checked against the untouched previous manifest before forming that delta. `source.diff` contains the complete three-file correction relative to the received baseline, SHA256 `e3ad06663b78649da2660989ddc66c1dfb73fdce2ca01e691028c22a15d01fab`.

## Changed fixture and results

The existing 20 metadata cells (four paths × direct symlink, ignored regular, untracked regular, directory, FIFO) now copy and invoke the actual shipping wrapper. Each cell adds:

- One requested-output wrapper call with an absent output and one with existing sentinel artifact bytes: **40 wrapper calls** total, all with the attributed metadata refusal and unchanged output snapshots.
- One actual `--check` call with an isolated `TMPDIR`: **20 calls** total, all with the attributed refusal and unchanged temporary-root and repository `dist` snapshots after EXIT cleanup.

The existing 15-second process-group deadline also bounds these wrapper calls. A timeout is a failed instrument observation, never a passed refusal. The FIFO cells completed with the intended nonregular path diagnostics; no deadline was reached. Prior direct derivation, strict-verifier, direct/CLI build, plugin-install and actual standalone-install controls remain present, as do the actual-identity adversarial archives and healthy/dirty/mismatch/nonshipping/structural controls.

| Executed check | Actual result | Raw evidence |
|---|---|---|
| `PATH="/workspace/scratch/28f6f8f7c32b/build-env/bin:$PATH" bash tests/package-contract.test.sh` | Exit 0; **14 tests passed in 52.406 seconds**, including all 60 additional wrapper calls; **45/45** modeled installed-mode cases and **11/11** existing compression unit controls; terminal `package-contract.test: ok` | `package-contract.log` |
| `bash -n scripts/build-release-asset.sh` | Exit 0 | `syntax-diff-check.json` |
| `git diff --check -- scripts/package-contract.py scripts/build-release-asset.sh fixtures/package-contract/source_boundary_test.py tests/package-contract.test.sh` | Exit 0 | `syntax-diff-check.json` |

The material adverse observation in this continuation is the wrapper gap itself; it is preserved as a correction to the predecessor's tested entry-point coverage. The coordinator owns the independent original-wrapper reproduction and successor review receipts. No failure occurred in the successor focused run. This lane did not repeat the completed scientific/developmental investigation or run unrelated broad qualification.

## Producer dependency and remaining gates

The wrapper is an existing bound producer input. Explicit execution rows, including `fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-sss-package-python312.json` and `execution-current-composite-python312.json`, retain the old wrapper SHA256. `scripts/qualify-work-graph-verifier.py` includes it in `RELEASE_SOURCES`; `scripts/repro-event-capture.py` identifies it as `BUILD`. The eventual justified source/producer successor must therefore account for both the changed core package owner and this changed wrapper. Historical rows, held-loader selection and old pins must retain their original meanings. This lane did not select or fabricate a successor.

Final BWP/AMA delivery has not been received by this lane. Producer/source succession, final composed and actual-main canonical qualification, package reserve/reproducibility, independent supplemental acceptance and closure remain with the coordinator and their existing owners. The standard-DEFLATE transport fixture still does not certify governed canonical compression or release output. No new native-provider, Windows, host-discovery, C5/ original-cell or installation-into-real-home credit is claimed.

No additional source edit is planned. Independent review may now bind this exact wrapper/fixture successor. Before integration, recovery is the bounded reverse successor diff under the coordinator, preserving the material wrapper observation and all predecessor/successor evidence; restoring source alone does not erase those observations or external history.

## Independent wrapper receipt received

The nonauthor reviewer completed and retained `evidence/metadata-wrapper-review/wrapper-results.json`, SHA256 `aa03741a816671dc5d5db1f134cfa824efa7a08dcdd207a7c49e0525a40e0437` (493,156 bytes), status `PASS_SUCCESSOR_WRAPPER_WITH_PRESERVED_ORIGINAL_GAP`. Its inspected top-level source bindings match the unchanged core builder and this successor wrapper.

The receipt preserves **16 original-gap observations**: four FIFO paths under both explicit-output and `--check` flows timed out in the old semantic preflight; four linked and four ignored metadata paths refused only after the old wrapper created the requested empty output directory. It separately records **60 successor attributed refusals** (four paths × five kinds × absent/existing/`--check`) with unchanged requested/dist snapshots, complete temporary cleanup and no candidate timeout. This is independent source/entry-point review, not producer succession, canonical packaging or supplemental acceptance. The earlier independent core review remains unchanged.
