# PR349 — diagnostic02 proposed canonical-reader boundaries

**Status: PROPOSED / NOT EXECUTED.** This is a bounded second diagnostic proposal, pending the separate nonauthor delta review and root's actual execution decision. It is an actual hosted diagnostic if executed; it is not an uninstrumented historical reproduction, a product correction, unchanged-source qualification, an authentic native-occurrence claim, or an acceptance/closure act.

Owner/source: the existing supplemental owner commission for the PR349 publication CI timeout, as narrowed by root to the canonical reader's `call()` and `materialize_pair()` boundaries. Root remains sole source/external writer and execution decision-maker. This author writes only proposal files here. Root owns the unchanged qualified launcher, workflow purpose/depth adjustment, final publication manifest, external branch effects, and any execution.

## 1. Concrete question

The independently received actual diagnostic01 occurrence identifies outer child 6, the recursive ordinary `bash validate-run-root.sh <run-root>`, as the timed helper. It was still running at the actual pre-kill poll; the original ten-second communicate bound expired at 10.009619002 seconds, with 10.023918947 seconds total call/cleanup. The original after-kill drain completed with return code -9 and empty stdout/stderr. The first outer canonical-pair reader took 6.388476719 seconds in communicate, 6.399607240 seconds total. These actual measurements identify the recursive-child boundary; they do not identify its inner stage or explain either original PR349 failure by themselves.

Selection evidence: `supplemental349/ci-comparison/diagnostic01-receiving/FINAL-REPORT.md`, 15,730 bytes, SHA256 `b23917234e17679e08c9e392c2dac3603afebc8faec0ca981e5f17e547d8970f`; actual run [48180854391](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/48180854391), job `147883094512`. This proposal uses that separate receiving result; it does not repeat diagnostic01.

The new observation asks which part of the recursive child's existing ordered work consumes the interval: its initial canonical-pair materialization, intervening structural work, or final currentness materialization. Within each materialization, it records the cost and outcome of the existing ordered owner calls. It does not add instrumentation to Git custody, `subprocess` internals or individual Git-object exchanges. A slower call or resource-usage delta is evidence for subsequent causal analysis, not a selected performance fix.

## 2. Exact source and occurrence boundaries

The future diagnostic02 commit must have sole parent `c9ff2aad66a82373a84207ac811c4be64fb853ac` (tree `c9e1fe540ca18eb24b0fd61862e4c4c9ef0d52d0`). That received parent must itself retain sole parent `e412a60b59ce3d1ebdece4c59c7fba9d8f0e4490` and base tree `2a07d6563ce9b436860ddba9bd3684cafb95d439`. Root's workflow checkout depth must make all three commits available. This author does not edit the launcher or workflow.

The harness preserves the existing full source gate: actual HEAD equals `GITHUB_SHA`; the complete e412-to-HEAD diff consists only of the manifest-listed added diagnostic tooling plus one added workflow; the source checkout is clean; all 59 existing frozen source/producer byte, Git-blob and materialized-mode pins match. The parent-chain checks are added before fixture setup. The original source-pins file remains byte-identical.

One original disposable fixture is set up, instrumented before `prepare()`, then the exact existing three-control sequence runs once:

1. `selected-matching-direct`, expected admission.
2. `wrong-shadow-direct`, expected refusal containing the existing `owner/policy` diagnostic.
3. `selected-matching-actual-terminal`, expected admission.

The original test class's selected sequence is AST-identical to diagnostic01. No other canonical cases, full suite, retry loop, timeout increase, parallel read, cache, acceptance change, or correction is selected. Original input/source/ref guards, assertions, capsule capture, process-group containment, and cleanup remain in place. The existing ten-second helper wait and two-second post-kill drain are unchanged.

The public harness interface remains:

```bash
python -B .github/commission03-timeout-diagnostic/diagnose_first_three.py \
  --execute --source "$GITHUB_WORKSPACE" --output "$DIAGNOSTIC_OUTPUT"
```

`DIAGNOSTIC_OUTPUT` denotes the fresh exclusive absolute output path selected by root's existing launcher under the actual `RUNNER_TEMP`, outside source. It is not an existing directory to overwrite. The root-owned launcher/currentness route is the planned execution path; this displayed interface grants no independent execution authority.

## 3. Exactly two copied source changes

| Copied runtime member | Exact baseline SHA256 | Proposed observation |
|---|---|---|
| `scripts/validate-run-root.sh` | `fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f` | Retain diagnostic01's exact existing `run()` observer template. |
| `scripts/read-canonical-pair.py` | `733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c` | Add the small reader boundary observer and apply it only to `call()` and `materialize_pair()`. |

The new reader template is 56 lines including comments and spacing. It wraps each original function exactly once; the original function bodies, original `subprocess.run` call, ordered STATE/ROADMAP reads, all predicates, source/pointer checks, returned objects and exception propagation remain intact. The original call's arguments and environment construction are not replaced. The new wrappers add observer work and traceback frames if an otherwise unhandled exception occurs; this is why the instrumented occurrence is not an unchanged-source qualification.

The harness asserts the exact complete baseline hashes and unique function signatures before deriving the copied files. It strips only the specifically named observer additions/decorators for the static AST comparison; the complete remaining reader AST must equal the original. The existing validator's non-observer `run()` comparison remains unchanged. Before and after inventories must differ in exactly those two copied files, with no population change.

Both actual originals, both actual instrumented files, both diffs, original/replacement hashes and full before/after copied-source identities are retained under `source-derivation/` and `Instrumentation.json`. This is a declared two-file diagnostic source delta. Capsule source manifests must be read with those two differences; no wholly-unchanged fixture-source claim is permitted.

## 4. Reader observation fields

Every reader boundary start/finish records its function, stable per-process call index, unique process/call ID, original command argv (or reader argv for the materialization), working/run path, output path where applicable, parent boundary ID, `native_guards`, and `verify_current`.

It also records actual reader-process PID, PPID and process-group ID. **The existing `subprocess.run` interface does not expose its child PID.** The observer does not replace it with Popen and does not invent an owner-child PID. The existing outer `run()` trace continues to record its actual child PID and kill/drain observations.

Monotonic start/end values and elapsed time show the complete observed boundary interval. Actual per-reader-process `RUSAGE_CHILDREN` before/after/delta fields are:

- user and system CPU time;
- minor and major faults;
- voluntary and involuntary context switches.

These are cumulative reaped-child statistics across the observed boundary. Materialization spans contain call spans, so the two levels must not be added together. They do not report CPU already used by an unfinished child that has not been reaped. `ru_maxrss` is deliberately not differenced because it is a cumulative maximum.

The observer logs return code or original exception type/message only after the original operation actually returns or raises. It neither constructs a successful result nor changes the original exception. Reader observations do not capture new environments, Git configuration, credentials or arbitrary file content.

## 5. Trace retention and interrupted-stage meaning

Each reader process writes its own `reader-<pid>-<nonce>.jsonl` under the already owned `trace/` directory, outside the fixture repository, run inputs, selected snapshots and source inventories. The existing outer observer file and complete available stream snapshots remain unchanged. No inherited environment override is used to route the new trace.

The harness receives every complete reader record, retaining original raw file bytes, lengths and hashes. It keeps an incomplete final JSONL fragment in the original file and records that condition; it does not invent the missing suffix. It joins a boundary to an actual outer call only when the observed reader process-group ID equals that outer call's actual child PID and the start lies within that call's actual monotonic interval. This is an observed group/time join, not a fabricated process ancestry or child-stream claim.

Preparation legitimately invokes a reader before the terminal's observed `run()` groups. Those records remain available as preparation activity and are not silently discarded or assigned to a later outer child.

SIGKILL may prevent the reader from logging its finish. An unpaired start is retained with no duration, after-usage, return value, or inferred completion. If its group/time join selects the actual timed outer call, the record points to that exact outer timeout/kill/drain receipt. The actual_outer_kill_join flag is true only for the exact sent-signal outcome, "signal sent to original owned process group". A "process group already absent at kill" outcome remains a received outer timeout boundary with that flag false. No exact kill timestamp is invented beyond the existing trace's observed interval.

Any actual outer owner timeout, unpaired reader stage, malformed record, missing boundary, or observer error prevents a `diagnostic_capture_complete: true` claim. A valid prefix interrupted at the original owner bound is reported as `PARTIAL_AT_OWNER_TIMEOUT`; the boundary evidence remains usable. The original expected-positive control failure and exit status remain intact. This status distinguishes honest partial inner observations from completion of all reader stages; it does not turn timeout into product success.

## 6. Controls, limits and receiving

The source checkout is read-only. Only the owned copied validator/reader are changed, before preparation; all later original subject-preservation checks remain. Original temporary cleanup and evidence-capsule capture still run. Any residue is retained as an observed cleanup condition; no new broad cleanup policy is added. The actual received output and artifacts are preserved regardless of outcome through the root-owned launcher/workflow route.

Observer file writes, clocks and resource samples add overhead. The diagnostic can change the exact timing relative to diagnostic01; its data must be interpreted within this instrumented occurrence. The unchanged owner deadline is not raised to compensate. A small reader-body interval or one expensive owner call does not alone establish the underlying resource/mechanism cause. Deeper instrumentation or any product correction requires root's next concrete adjudication under the existing commission.

Only static file derivation and AST/source comparisons were performed by this author. No product module or diagnostic harness was imported or executed. `Static-Derivation.json`, `Harness-Delta.diff`, and `Reader-Delta-Preview.diff` expose the changes for nonauthor review. `read-canonical-pair.diagnostic-preview.py` uses an explicitly nonactual trace-path placeholder and is not execution evidence.

The separately reviewed root launcher and its workflow are not part of this author's delta. Root may combine these six listed tooling members plus the manifest with its launcher and workflow into the final published nine-path population, preserving the exact bundle identities through independent receiving. The proposal is ready for the assigned nonauthor delta review; no automatic rerun or external effect follows from its creation.

## Root-selected diagnostic02 hosted adaptation

The received diagnostic01 bootstrap, currentness and retention procedure is reused with the actual fresh diagnostic02 controller/purpose labels. STATE and ROADMAP remain separate workflow actions; actual resume/verify/require precede one diagnostic invocation. The first and only occurrence in this new hosted job retains the existing occurrence01 output directory name. The display additionally prints the reader trace and its honest complete/partial status. No bootstrap, acceptance, time bound or cleanup mechanism is changed. The sole workflow change is checkout fetch-depth 3, providing diagnostic02, c9ff and e412 for the exact parent/base checks. The previous run is terminal; the same exclusively owned diagnostic branch is advanced only under its expected c9ff head. No product correction, main incorporation or publication payload change is selected.
