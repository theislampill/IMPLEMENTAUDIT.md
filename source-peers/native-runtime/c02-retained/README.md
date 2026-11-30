# Retained C02 connection observation

This directory contains an unselected, repository-only Linux source component.
It observes a bounded interval on an existing child. The caller owns admission,
the original launch and its first outcome. The frozen allocation caller remains
a distinct subject with terminal cleanup semantics.

The [raw-cutoff observer](RAW_CUTOFF.md) is a separate, unselected producer-metadata facade.

## Interface

| Call | Observed result |
| --- | --- |
| `RetainedConnection(process, workspace, **limits)` | Adopt the original live child and three binary pipes, open a pidfd, and begin continuous input observation. |
| `allocate()` | Send initialize, initialized and thread/start. Wait for both the exact allocation reply and thread/started in either order. Return immutable thread identity and keep the connection running. |
| `read_thread()` | Send thread/read with the observed thread ID and includeTurns false. A matching reply creates a revocable observation of that reply. |
| `observation.current()` | Check whether this very read observation still describes the observed prefix. A later byte, request, deadline, failure, handle change, disconnect or close cancels it permanently. A fresh read produces a different observation. |
| `snapshot()` | Copy current identity, pending method, send state and written/total bytes, independent reply and announcement obligations, partial stdout byte count, status count, first failure, stream evidence and cleanup state. |
| `close()` | Cancel observations, stop the reader, signal and reap through the held pidfd, collect a bounded unparsed tail and release owned handles. Repeated calls return the first immutable cleanup record. |

A successful adoption requires exclusive custody, an exact live
`subprocess.Popen`, and its original separate, unbuffered `io.FileIO` pipes.
Adopt before any other party sends, reads or buffers protocol bytes. The
constructor checks the pipe inodes against the child's three descriptors via
Linux procfs. It keeps the original objects and private duplicate descriptors
for nonblocking I/O. It checks the original objects, descriptor numbers,
inodes, process PID and nonblocking state throughout the interval. The idle
worker and public observation checks compare each child descriptor's procfs
link text with the held anonymous pipe name. A match permits a bounded read of
the kernel's procfs fdinfo record to check inode and access direction. A
replacement link is refused at the link comparison, without following it to
the peer's filesystem. Input monitoring
also watches the stdin writer for disconnect. These checks observe the
attachment at their sampling points. A transient change restored entirely
between observations is outside their evidence. A process
already adopted by this module cannot be adopted again. Exclusive process-wide
custody remains the supplying caller's obligation. This interface cannot
isolate arbitrary code running in the same interpreter.

The caller must arrange `close()` in a `finally` block after successful
adoption, including after timeout or refusal. Pre-adoption validation failures
leave child cleanup with the supplier. Linux procfs access and working
`pidfd_open`, `waitid(P_PIDFD)` and `pidfd_send_signal` are necessary.
Python 3.10+ is required by the source. Buffered or text pipes, merged
streams, non-child processes, and unsupported hosts or kernel operations
cannot establish the required custody.

## Wire and evidence limits

Only one call may be outstanding. Concurrent or out-of-order calls fail the
interval. The first adopted-interval failure remains available. A worker
polls while the caller is idle and reads and writes in nonblocking mode.
Strict UTF-8 JSON objects end in LF. Duplicate keys, nonfinite numbers,
unsupported envelopes, unexpected IDs and methods, stderr, partial EOF, and
size or time limit breaches invalidate the interval. A server error reply
is a refusal. The original received bytes remain available within the
configured cumulative capture limit.

The admitted schema subset uses the r3 initialize and allocation fields and
the pinned ThreadReadParams, ThreadReadResponse and ThreadStatus fields.
Result and event envelopes use exact supported member sets, with optional
JSON-RPC version 2.0. Allocation requires read-only policy, network access
disabled or absent, and the selected cwd. Thread payloads must be
non-ephemeral, idle, and have empty turns. The source subset supports the
five pinned string forms of SessionSource. It refuses optional or richer
object shapes outside this subset. The only additional accepted event is an
idle thread/status/changed for the allocated thread. From request registration, snapshots record `awaiting_reply` and
`awaiting_announcement` independently. `send_state` reports writing, written
or no pending send. An announcement may arrive before or after the reply.
Active turns, items, hooks, server requests and other unsupported lifecycle
messages fail the interval. An apparent empty queue has no evidentiary role.

Thread ID and session-tree ID are separate observed strings. Path absence,
JSON null and a nonempty absolute string have distinct representations.
The allocation announcement and every subsequent read must agree on all
three. Paths are protocol data. The observer never opens a reported path.

`raw` holds the actual bytes recorded per stream, including refused input.
`seen` counts bytes actually read or written, including bytes beyond the
retention limit. `retained_all_seen` describes that measured prefix only.
`eof_seen` exposes actual EOF observations for each input stream. Release may
capture up to 64 KiB per input stream within its remaining time budget.
`cleanup_bytes` counts those unparsed bytes, including any truncated from raw
retention. Missing EOF or an unparsed release tail is recorded as uncertainty.
Cleanup reports the held child's wait status only if confirmed by pidfd wait.
The caller can inspect `actions` and `uncertainties` even when reaping succeeds.
An exit observed before the first release signal is an interval failure.
A signal listed among cleanup actions records successful issuance. The wait
status records the observed outcome.

| Constructor limit | Default | Maximum |
| --- | ---: | ---: |
| `frame_limit` (bytes, including LF) | 262,144 | 1,048,576 |
| `capture_limit` (bytes across all three streams) | 2,097,152 | 8,388,608 |
| `request_limit` (numbered requests, including initialize and allocation) | 64 | 1,024 |
| `request_seconds` (per complete public operation) | 5 | 30 |
| `lifetime_seconds` (entire adopted observation) | 120 | 600 |
| `cleanup_seconds` (release budget) | 1 | 5 |

Source, completed turn, census and terminal fields always report `UNBOUND`.
There is no supported outgoing turn/start, physical rollout/header
association, genuine completed-turn/read association, accepting lease,
publisher, native selection or launch interface. A current token supplies
no disposition on any of those matters.

## Focused synthetic control

Run from the repository root on Linux with the required pidfd and procfs support.

```sh
python -B source-peers/native-runtime/c02-retained/test_retained_connection.py -v
```

The controls exchange literal test frames with inert local Python children.
They exercise this unselected component only.
