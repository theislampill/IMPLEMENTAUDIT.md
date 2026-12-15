# C5 source population bound: baseline and source17a diagnosis

Report state: COMPLETE at read-only diagnosis scope. C5 qualification remains
UNQUALIFIED. This packet establishes a pre-existing source-capacity mismatch;
it supplies no source repair, native execution, independent review, or full-gate
pass.

## Finding

The baseline already exceeds both the total-byte and namespace-entry limits of
the unchanged complete-source owner. Added DG18 records and the two new fixtures
did not cause the first crossing of those limits. The candidate's observed C5
source refusal is consistent with the same capacity mismatch already present in
the baseline's hosted receipt.

| Population | Tracked files | Implied directories including root | Entries | Tracked file bytes |
|---|---:|---:|---:|---:|
| Baseline `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d` | 4,868 | 535 | 5,403 | 756,283,831 |
| Candidate `17a384de51992b887d98ee5edbdc7e53dd7204db` | 4,997 | 542 | 5,539 | 757,626,964 |
| Candidate minus baseline | 129 | 7 | 136 | 1,343,133 |
| Fixed complete-source limit | — | — | 4,096 | 268,435,456 |

These are exact Git-tree inventories and lower bounds for complete-source
acquisition: Git storage and any other actual paths are additional. Baseline
tree is `247c7c898fd017798373f571a1d1510be21334e8`; candidate tree is
`e86b593fb26265caee36bae4b9407b7f0bc4306d`. All tracked entries are blobs; the
maximum tracked path depth is 12. The largest tracked file is 30,022,077 bytes,
below the separate 134,217,728-byte single-file limit. The fixed depth limit is
40. Baseline `docs/` alone contributes 722,981,088 bytes.

The candidate delta contains 127 added DG18 record paths totaling 1,009,594
bytes, plus the two new fixture paths totaling 284,967 bytes. The seven source
milestone paths together add 304,293 bytes; the compiler fixture is 261,675 bytes
and the clock-history fixture is 23,292 bytes. Exact per-path mode/blob/size
comparisons are in `raw/tracked-delta.json`.

## Correct owner and unchanged contract

`scripts/qualify-work-graph-prefix.py:56-57` defines `SOURCE_BOUNDS`.
`snapshot_tree`, at lines 201-274, counts each directory and regular file and
sums the actual file lengths. Its line 242 error combines three possible
conditions: namespace count, single-file bytes, and total bytes. The raw message
alone does not distinguish these conditions.

`scripts/work-graph-c5-inputs.py:131-138`, `complete_source`, calls that snapshot
with `P.SOURCE_BOUNDS` and no exclusions. Its declared projection is
`ALL_ACTUAL_BYTES_NO_GIT_OR_HIDDEN_OMISSIONS`. The fixed loader supplies the
captured prefix module directly to the input reader. The setup owner calls
`current.B.complete_source(actual_source, objects)` after preparing a fresh
public standalone Git clone at the exact expected commit. The separate
1,048,576-byte `MAX_SOURCE_BYTES` in the fixed loader bounds acquisition of an
individual executable source member; it is not the whole-repository bound that
produced this receipt.

Both source-bound owners have the same whole-file bytes and Git modes at the
baseline and candidate:

| Owner | Git mode | SHA-256 |
|---|---|---|
| `scripts/qualify-work-graph-prefix.py` | `100644` | `9390df7ae1f02ca467fa6c5696c6df69ed452a99e999616d575c62e1fc19b0a4` |
| `scripts/work-graph-c5-inputs.py` | `100644` | `2befafe8c933467bd6dffbe2d4d27b09b4d6e3b52cab3e1ce680ac061a49310a` |

Captured exact source blobs, function hashes, tree records, limits, and
source-preparation details are retained in this packet. No product module was
imported or executed for this diagnosis.

## Observed hosted evidence and limits of attribution

The recovered baseline log from run `47159983726`, job `144444460004`, contains
`source_receiving.outcome=REFUSED` with reason
`source input byte/entry bound exceeded`. Its prepared source is clean baseline
`28fd0cdd...`, tree `247c7c89...`, with complete objects. Its overall admission is
UNQUALIFIED, provider imports are zero, and original19 did not start. The
top-level successful CI label did not confer source admission.

The terminal candidate packet remains separately sealed at
`../ci-17a-terminal/receiving-seal.json`, SHA-256
`01cb1eb5b43d3305e34901b6be71934eeb8375786c094968bb8680036fc0f877`.
Run `47261722582`, job `144802526664`, ended in failure. It checked out generated
merge commit `c5e5b5ebc23079a6c82f312c4466668bdff7e8c4`, whose tree equals
candidate `e86b593f...`; the merge is not the submitted head commit. Its C5
receipt has the identical source refusal, clean complete prepared source,
UNQUALIFIED admission, no provider acquisition/imports, and original19 not
started. Its later whole-gate terminal failure concerned documentary report
labels; those diagnostics and the full raw log remain in the terminal packet.

The candidate's separate host-startup outcome is `match=false` because of
`C5 provider startup/native pin changed: /etc/ld.so.cache`. The baseline had a
different startup refusal: its fixed Python path was absent. These host
prerequisites are separate from source population capacity. This diagnosis did
not inspect or repin either host input and does not resolve them.

The hosted receipt does not expose the precise file or counter that first
failed. Therefore this packet does not assert the hosted first path. The
unchanged wrapper's return policy is source-derived information: absent deadline
or descriptor-restoration failure, it returns zero even when typed admission is
UNQUALIFIED. The log did not print that outer numeric exit; an API step label is
not a substitute for the typed admission outcome.

## Local metadata observation and constructed counter model

The owned clean candidate clone contains 5,025 physical files and 560
directories: 5,585 entries totaling 853,697,995 file bytes. Its Git storage adds
28 files and 96,071,031 bytes. Status including ignored and untracked paths was
empty before and after. No unsupported file kind, multiple-link file, or
setuid/setgid file was found in this metadata inventory. This is a different
clone from the ephemeral hosted clone; Git storage identities are not
interchangeable.

`diagnose.py` contains an explicitly constructed counter/order model. It reads
sizes and structure only; it does not reproduce all product metadata checks or
create an acquisition receipt. In both tracked-tree projections and the local
physical clone, its first failure is the total-byte condition while entries
remain below 4,096. The tracked baseline model reaches 268,540,460 bytes at
1,620 entries; the tracked candidate reaches 268,547,658 bytes at 1,750 entries;
the physical clone model reaches 268,446,052 bytes at 1,182 entries. Exact model
paths are in `raw/diagnosis.json`. None of these constructed paths is presented
as a fresh hosted observation.

## Next owner obligation and retained boundaries

The full-source selection contract and its supported capacity must be reconciled
at the prefix owner before another qualification campaign can establish this
prerequisite. Omitting documentation or Git paths would change the current
complete-source contract. Raising the one constant without reviewing the
archive, memory, manifest, runtime, and execution bounds would not establish
support. No replacement numeric limit or pin is selected here. The separate
startup-cache premise still needs its own supported host explanation.

This was a metadata/Git read-only investigation. Only the assigned evidence
directory was written. No source/Git/controller mutation, remote request,
native inference, provider acquisition, CI dispatch, full test campaign,
profile/credential read, or new listener occurred. The bounded Python command
and its synchronous Git reads completed with observed exit 0. The investigator
is `/root/harness_capability`, model GPT-6 Astra Pro by self-report; this is an
author evidence packet for non-author receiving, not independent review of
itself. Prior private artifacts lost in the workspace reset remain unavailable.

The exact command, raw inventories, source blobs, extracted prerequisite
receipts, extraction provenance, output, and digest index make this diagnosis
reproducible. `raw/diagnosis.json` explicitly preserves all observation/model
scope distinctions. The original baseline log and original candidate terminal
packet were read only and remain separately sealed.
