# C5 finite-domain and hosted-cache contract assessment

Report state: COMPLETE at read-only contract-assessment scope.

## Disposition

**The observed source refusal is correct fail-closed behavior for an input
outside the selected finite profile. No portable guard defect or workflow-order
regression is established by this refusal.** Current-repository C5 admission
remains unsupported and unqualified. The separate ordinary serial registry can
be assessed on its own actual result; a successful registry would not turn this
prerequisite observation into C5 qualification.

The smallest warranted present action is a precise disposition in the receiving
record: retain the source-capacity refusal and host-tuple mismatch, preserve the
ordinary full-gate result separately, and make no limit/pin change. If the owner
requires successful C5 execution over this entire current repository, that is a
larger portable resource-and-host qualification obligation. It needs a coherent
supported domain and measured end-to-end controls. It is not resolved by
changing one constant, deleting inputs, calling it native-only, or treating
portable engineering as exhausted.

This assessment adds contract interpretation to the separately sealed source
population diagnosis. It does not revise its counts, logs, or seal. The prior
report's next-owner resource obligation applies **when full current-source C5
admission is required**; it is not an extra prerequisite imposed on the ordinary
serial package registry.

## Exact contract and CI separation

The source is candidate `17a384de51992b887d98ee5edbdc7e53dd7204db`, tree
`e86b593fb26265caee36bae4b9407b7f0bc4306d`. Twenty exact source/contract blobs and
their Git modes, blob identities, byte lengths, and SHA-256 values are retained
under `raw/source/` and indexed in `raw/source-index.json`.

The contract has two simultaneous conditions:

1. **Completeness is mandatory for admission.** `complete_source` captures all
   actual ordinary files, hidden/Git members, and empty directories without
   exclusions. The actual executor additionally requires that its source root
   be its own full captured candidate. The selected public execution fixture
   explicitly excludes a source projection, archive omission, substituted
   interpreter, or mock provider.
2. **Admission is bounded.** The C5 input-capture contract explicitly says the
   complete population must be within unchanged prefix acquisition bounds. The
   portable-verifier contract publishes those limits and says they describe
   that profile, not every canonical unit. Neither promises admission of every
   future repository size. The provider-input contract likewise requires a
   refusal when the complete union exceeds a bound and forbids dropping files
   or discounting bytes to obtain a pass.

The actual `--receive-hosted-prerequisites` entry is an observer. It initializes
`overall_admission=UNQUALIFIED`, `authority=NONE`, no provider acquisition/import,
and original19 not started; even a `SOURCE_INPUTS_RECEIVED` result retains
`runtime_complete=false`. It catches ordinary source/host refusals and retains
their reasons. Its numeric return is nonzero for deadline or descriptor
restoration failure, not for every typed prerequisite refusal. This is an
intentional observation/result distinction in the code, not inferred from a
green API label.

The workflow independently makes that receiving step `if: always()` and
`continue-on-error: true`, with a five-minute step cap. It later runs
`bash scripts/verify-package.sh` in its own required step. No success assertion
on C5 admission is present between them. The ordinary reproduction test runs
its original commands directly when optional capture variables are absent.
The verifier test family clears ambient C5 capture variables and creates its
own independent fixtures. The documented canonical fallback remains serial
without reuse until wider acquisition/currentness requirements are met.

This distinguishes a known profile-capacity blocker from a contradictory
promise that the regular CI job must first admit the entire repository through
C5. It does not count the current failed whole gate as a pass or close any
owner-held acceptance criterion.

### Decisive source references

| Contract point | Exact candidate owner |
|---|---|
| Complete actual source within unchanged bounds | `docs/maintenance/R0035-C5-INPUT-CAPTURE.md`, Available input observations and Resources and remaining gates |
| Complete runtime union must refuse on overflow | `docs/maintenance/R0035-C5-PROVIDER-INPUT-CAPTURE.md` |
| Published finite source/runtime/execution limits and serial fallback | `docs/maintenance/R0035-PORTABLE-VERIFIER.md`, bounded composed-prefix section and Opt-in reproduction invocation handoff |
| No source exclusions | `scripts/work-graph-c5-inputs.py`, `complete_source` |
| Own full captured candidate required | `scripts/work-graph-c5-executor.py`, `GenuineC5Session.__init__` |
| Prospective selection, no whole-runtime qualification | `fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-route-ref-execution-profile.json` |
| Typed observer, source refusal retention, explicit return policy | `scripts/qualify-work-graph-c5-setup.py`, `receive_hosted_prerequisites` |
| Optional observation versus required serial gate | `.github/workflows/validate.yml` |

## Complete resource chain relevant to a larger source domain

The following catalog covers the selected receiving/executor/capture chain.
It distinguishes active constraints from an inherited archive limit that the
current C5 source-staging path does not use. These are source-derived ceilings,
not measured successful capacities. The exact values are also in
`raw/resource-catalog.json`.

| Layer | Fixed bounds and semantics | Owner |
|---|---|---|
| Executable source acquisition | 1 MiB per fixed executable member | `load-work-graph-c5-executor.py`, `MAX_SOURCE_BYTES` |
| Complete source snapshot | 128 MiB per file; 256 MiB total; 4,096 files/directories; depth 40; every actual Git/hidden byte included | `qualify-work-graph-prefix.py`, `SOURCE_BOUNDS`; `complete_source` |
| Hosted receiving observer | 1.5 GiB address space; 120 CPU seconds; 256 MiB file size; 256 descriptors; 240-second whole-observation alarm; 2 MiB emitted JSON; each Git operation bounded by 60 seconds and 4 MiB per captured stream | `qualify-work-graph-c5-setup.py`, `receive_hosted_prerequisites`, `hosted_git` |
| Runtime image | 32 MiB per selected file; 128 MiB total/mounted/unique budgets; 4,096 entries; depth 40. Hosted accounting uses one file per closed resolved path while retaining all aliases/topology | prefix `RUNTIME_BOUNDS`; provider `runtime_budget_v1`; selected runtime-accounting fixture |
| Complete source custody | A held descriptor for every source file and directory, plus ancestors and support; descriptor numbers must remain below 4,096 | `CapturedSourceStage`, `_image` |
| Private original workspace | `/c5-work` 512 MiB, selected by `TMPDIR`; separate `/tmp` 32 MiB; both actual original checkouts remain until cleanup | C5 executor `LIMITS`, `_image`; original reproduction test |
| Actual C5 child | 90 CPU seconds; 1 GiB address space; 4,096 descriptors; selected task file limit 64 MiB; watchdog 120 seconds; 16 MiB per outer raw stream | prefix limits plus `execution_limits_v1` task policy |
| Manifest/bootstrap/arguments | 4 MiB per retained manifest and bootstrap configuration/observation/reply; fewer than 8,500 bwrap argument elements | C5 executor `MAX_HEADER`, `_image`, inherited `MANIFEST_BOUND` |
| Retained objects/evidence | 1 GiB retained unique input objects; 2 GiB aggregate evidence, including retained objects, private stage files, streams, journals, and result metadata reservations | C5 executor `_reserve`, `_write`, `run`; prefix limits |
| Correspondence copy inventory | 64 MiB per tracked file; 256 MiB total tracked bytes; 4,096 tracked entries; complete blob/mode verification | `repro-event-capture.py`, `C5_SOURCE_*`, `copy_inventory` |
| Event artifacts/streams | 16 MiB per artifact/blob; 8 MiB per inner raw stream; 128 MiB capture total; 128 blob members; 4 MiB JSON; 26,563,928-byte process receipt bound | reproduction event capture `MAX_*` |
| Live event wire | 4 MiB header/reply; member-specific limits above; 735,401,352-byte aggregate frame bound; 170 ordinary live files or 217 correspondence live files | event capture live-frame constants; live gate readback |
| Completion journals | 64 MiB journal; 1,024 events; a second journal reserved for the correspondence pair | `work-graph-completion.py`; C5 executor reservations |
| Legacy composed-prefix archive | 272 MiB archive/staging-file bound. **The selected C5 executor instead stages all captured source as a private pathname tree; no source archive is built by that active path.** The archive limit still matters if that separate prefix representation is changed | prefix archive helpers; C5 `CapturedSourceStage` and `_image` |

The 120-second producer watchdog and per-process CPU allocation are component
limits. The selected fixture explicitly keeps the enclosing acquisition,
receiving, currentness, and close interval separate; the table does not invent
a universal 120-second whole-operation qualification.

Several downstream blockers follow without launching any process:

- Candidate tracked source already needs at least **5,539 held source-member
  descriptors**, exceeding the 4,096 ceiling before ancestors, Git storage, and
  runtime support.
- The correspondence copy inventory independently rejects **4,997 tracked
  files and 757,626,964 bytes** against its 4,096-file/256 MiB bounds.
- Two actual tracked checkouts need at least **1,515,253,928 bytes**, before Git
  objects, output artifacts, compression temporary files, filesystem overhead,
  or capture data. Even one tracked checkout exceeds the 512 MiB private work
  allocation. The read-only source stage does not remove the original's two
  real clone/checkouts.

Memory, unique-object retention, evidence duplication, manifest/wire size,
runtime topology, argument count, and the actual elapsed intervals would need
their own measured resource proof under any enlarged domain. This assessment
does not infer that every listed limit has already failed, or choose larger
values. It establishes why a one-constant acquisition change is insufficient.

## Loader-cache mismatch: historical tuple, not observed workflow drift

The selected V32 loader continues to use the published image23 provider fixture
`package-r5-hosted-single-copy-image23-python312.json`. Its expected cache tuple
matches the expected tuple printed in the actual job receipt exactly:

| Field | Selected fixed tuple | Actual receiving observation |
|---|---|---|
| Path | `/etc/ld.so.cache` | `/etc/ld.so.cache` |
| Bytes | 38,836 | 38,396 |
| SHA-256 | `b6068d0301c8b1c9b1cde616fe33aff858dd3fe4bd72ebf0d196a4b7be9312d3` | `e70987876889374de327e050a0fa554e5db6110271af39d19c84c1d4ce5e1f0b` |
| Mode | `0644` | `0644` |
| Link | none | none |

The selected execution fixture describes prospective observations from image
`20261122.23.1`, explicitly without full runtime qualification. The actual
runner reported image `20261129.29.1`. The other eleven explicitly compared
startup/native pins match in this receipt, but that is not complete provider
acquisition or full-runtime admission.

The retained job log supplies this order:

| UTC on 2026-12-04 | Observed event |
|---|---|
| 03:46:58 | Runner image `20261129.29.1` reported |
| 03:47:06.662 | Offline launcher provision completed from the vendored package |
| 03:47:06.741 | Ordinary namespace setup observation reached the intentionally absent target; child exit 1, observer exit 0, no provider/source image |
| 03:47:07.155 | Scoped AppArmor policy provision reported its controlled result |
| 03:47:19.238 | Current-input receipt already reported the cache mismatch and source refusal |
| 03:47:20.811 | `apt-get update`, `apt-get install ripgrep`, and pip dependency step began |

The observed cache's mtime and ctime are respectively
`2026-11-29T21:51:29.242252Z` and `2026-11-29T21:51:29.248252Z`; all selected
input bookends agree during receiving. The earlier launcher provision directly
decodes the one pinned package member and exclusively writes `/usr/bin/bwrap`;
it does not install the package through apt/dpkg or invoke `ldconfig`. The
scoped policy routine compiles/loads its AppArmor policy and records its owned
receipt. Neither source path provides a loader-cache rewrite. These code facts,
the timestamps, and the actual order exclude the later validation dependency
step as the cause of this already-recorded mismatch.

Crucially, the ordinary setup observation does **not** observe or admit full
normal provider startup. There is no earlier entitled full-startup match that
this job is shown to invalidate. The message “pin changed” compares the actual
cache against the historical selected tuple. It does not prove that this
workflow changed the cache after an admitted startup observation.

Therefore the selected fixed host tuple is not satisfied on this observed job.
Global unavailability of that tuple is unproved; only this runner/job was
received. Reordering the dependency step cannot repair its prior observation,
and blind repinning would substitute a new host premise. If full C5 admission
is required, the owner must obtain a supported matching environment or qualify
a complete new tuple with the existing source/host/currentness requirements.
The first cache refusal does not prove that all unvisited provider prerequisites
would pass afterward.

## Receiving, execution, and review boundaries

No product/source/CI edit, qualification run, workflow dispatch, network call,
native inference, protected host-path read, or profile/credential access was
performed. The full source inputs came from the exact owned Git checkout; host
facts came from the already sealed job log and receipt. Currentness was verified
and required at G0007 before this assessment.

`capture-inputs.py` records the exact source blobs, selected numbered log lines,
full existing prerequisite receipt, ordinary setup observation, host premise,
and resource catalog. Its actual bounded command completed with exit 0. Three
early orientation searches named absent paths; those search errors are retained
in `LOOKUP-NOTES.md` and supplied no product verdict. No product tests were run.

The investigator is `/root/harness_capability`, GPT-6 Astra Pro by self-report,
reusing the prior receiving/diagnosis context. This is an author assessment for
non-author receiving, not independent review of its own packet. Prior private
evidence lost with the original workspace remains unavailable. Neither this
assessment nor a later documentation correction changes the existing source17a
whole-gate failure or grants C5/DG18/native acceptance.
