# Diagnostic06 — actual close-scoped wait and sleep costs

**PROPOSED / NOT EXECUTED.** Root selected one next diagnostic after complete receipt of diagnostic05. This proposal observes the existing implementation. An event-driven wait correction is not selected here, and no product qualification or CI836 historical inner trace is claimed.

## Source and execution carry

Keep cfd7a6523e49de3621b141bdfd6ec65f45c24bf6/tree64025334a07df99af5335d6436f3be073ec132f2 as the exact product baseline. The next diagnostic has ordered parents [2bc31f4cc0e9c62f15731df868388a17b986aedf, cfd7a6523e49de3621b141bdfd6ec65f45c24bf6]. The received diagnostic05 parent tree is e19e1681a5e0039021ad5376f41bbec957022fca. The baseline's sole e412 parent and tree remain fixed by the existing source gate.

The complete baseline-to-diagnostic diff must still contain exactly ten tooling/workflow additions and no changed baseline paths, modes or blobs. Checkout depth3 supplies the selected parents and cfd7's parent; no older diagnostic history is required. All 59 Source-Pins.json records are byte-identical to diagnostic05. Root separately assembles its launcher/workflow with this author's seven payloads; no external effect is delegated to the author.

Carry the original three controls, one fixture setup, original execution/cleanup, source/input/ref preservation, outer helper trace and reader boundaries. The actual 10-second helper deadline, two-second outer drain, original object info/content exchanges, both five-second close waits and worker handling are unchanged. There is no replication of ordinary CI preparation history or additional test family. The four modified disposable copies remain validator, pair reader, claim companion and public shell; the public shell's two literals bind the actual copied companion at runtime. Product source is not changed.

## Selected observation seam

The existing compact owner census is preserved. Add only three wall-only categories, separated into first-wait and subsequent-wait phases:

- `Popen.wait`: original call count, actual five-second argument count and requested timeout total, returned zero/nonzero and actual timeout exceptions.
- `Popen._try_wait`: original reached calls, supplied WNOHANG/other flags and returned-running/owned-child/other outcome counts.
- `Popen.wait.sleep`: actual original sleep calls, requested sleep seconds and elapsed wall time.

The close wrapper holds the identical existing Popen object in thread-local context before the original close sets its process field to None. The wait wrapper observes only that object's original wait on the current thread. The _try_wait wrapper additionally requires that same active wait. The sleep wrapper additionally requires the bound original `_wait` code object as its immediate caller. No extra process operation is issued.

The observer changes only the subprocess module's own `time` reference to a read-through proxy. Other attributes delegate to its original time module; its sleep delegate forwards the original arguments once. The real shared time module is not patched. Calls outside the selected close/wait context pass directly to the saved original methods and sleep function. Context is restored in finally, including exceptional exits. Attribution or binding failures record bounded observer errors and preserve the original call/result/exception; they do not become a product refusal or manufacture measurements.

First/subsequent is an ordinal within one close, not an invented observation of an unwrapped kill. The underlying original source determines when the second wait follows a timeout and kill. Capturing an exception does not retry the original operation. No added wait, poll, waitpid, sleep, kill, child, Git read, cache, deadline extension or acceptance-predicate change occurs.

## Actual runtime identity needed for interpretation

Before measured owner main, read and hash the actual `/proc/self/exe` file through its opened descriptor, recording its selected link and sys.executable. Read the physical subprocess.py source, with descriptor/path before/after identity. Retain one content-addressed source carrier per actual source hash, shared by all owners observing those same bytes.

Compile the captured source as data without executing it. Bind the saved public `wait`, internal `_wait` and reached `_try_wait` code objects to their exact compiled source code, qualified name and first line. Confirm the selected inner wait exposes the direct `_try_wait` / `time.sleep` seam. Preserve actual method/file identity, bytecode digest, source hash and the binding's elapsed time. A source/binding mismatch or an unavailable seam disables the new wait observers, preserves the original owner behavior and explicitly makes diagnostic receiving incomplete.

Bounds are 64 MiB for executable hashing, 512 KiB for subprocess source, four distinct retained source bodies and 512 compiled code objects. Reading is incremental for the binary; no binary body or environment is retained. These are byte/population limits, not a claim of a hard wall-clock I/O deadline. The measured binding elapsed time is outside owner main and remains part of enclosing process/helper latency. Its cost cannot be silently subtracted to invent an uninstrumented result.

The executable receipt does not establish every shared-library mapping or all runtime/host state. The captured source and executing method-code comparison establish the stated method binding only. No host census, native-host qualification or new authority is produced.

## Bounds and receiving

Preserve 48 aggregate buckets, 16 active spans, eight error details, eight prefix snapshots, 32,768 bytes per row and at most 11 rows / 360,448 bytes per owner. Prefix stride remains 32 completed objects or 128 completed subprocess calls. New wait observations use those same aggregate and snapshot limits, not per-call JSONL emission. CPU remains unmeasured for the new subboundaries; receiver summaries omit unmeasured CPU totals.

The updated receiver requires the recorded runtime binding and exact retained source carrier, preserves monotonic counters, validates the actual five-second argument accounting, and exposes additional wait totals. Schema v2 explicitly distinguishes these records from diagnostic05. It still uses only the latest snapshot of each process, retaining an unmatched/killed prefix as incomplete. A blocked wait after the last sparse snapshot may have an unmeasured tail; no completion or zero cost is invented.

Main, subprocess, object, close, wait, nonblocking attempt and sleep measurements are nested. Do not add them as disjoint cost. Sleep elapsed time does not prove that the whole interval is removable: child exit work and scheduling can overlap it. Method counters are original reached calls, not a manufactured host-wide census. The earlier population categories remain underlying subprocess calls and ref-argument occurrences, not logical function invocation counts or unique references.

## Static proof and use

Static derivation compares the unchanged selected source pins to exact cfd7 Git objects/modes, proves original validator/reader/companion inverse bytes and AST after erasing declared observers, checks the actual copied-shell pin derivation, and confirms the harness execution function is unchanged. Only `source_cut` and the owner receiver change among harness function definitions. No product helper, observer, fixture, test or diagnostic is executed to prepare this proposal.

Actual independent receiving must preserve the full original artifact/log, actual source derivations, completed or partial wait records, control outcomes and whole recursive deadline margin. A positive diagnostic does not qualify the unchanged candidate; an adverse result remains adverse evidence. The output can justify a narrowly selected correction and prospective qualification without reconstructing CI836's absent inner history. No correction, source-cohort update, CI rerun, C3 resumption, DG18 amendment or issue action is authorized by this proposal itself.
