# Tokenizer namespace correction: independent environment review

Report state: FINAL

**PASS — bounded diagnosis and proposed task-environment correction.** The proposed separate `usr-bin-tokenizer` mapping addresses an actual interpreter-selection prerequisite without changing the product guard. The plan is technically ready for the already-authorized five-case rerun; this verdict supplies no new authority and does not claim that the corrected namespace or those cases have passed. Actual corrected selection and case outcomes remain **INCOMPLETE** at this report's seal.

## Subject, independence and currentness

The source boundary is commit `17a384de51992b887d98ee5edbdc7e53dd7204db`, tree `e86b593fb26265caee36bae4b9407b7f0bc4306d`. Independent local readback found this exact HEAD/tree in both `dg18` and the clean `qualification-17a` checkout. Five relevant source/test files match the committed objects byte-for-byte in both checkouts. Their full hashes are in [receiving.json](receiving.json).

The current installed-governor receipt was verified, then required, after separate completed STATE and ROADMAP reads:

`refs/implementaudit/continuity-receipts/dg18-pro-recovery/G0004@ddc405c8ee951ebbcd2aaa62ba38fbe8f2a62aab`.

Before sealing, root supplied its newly reconciled G0005 receipt after an actual root boundary. This reviewer completed fresh separate STATE/ROADMAP reads and independently verified and required `refs/implementaudit/continuity-receipts/dg18-pro-recovery/G0005@53dc8a75dab83052b3d0994215f2d70ad45caae5`. HEAD and source tree were unchanged.

An actual reviewer context boundary was reported to root. Root alone owns controller reconciliation and mutation. This reviewer did not modify the controller, run root, source, tests, qualification checkout, existing environment, or sealed prior reports.

Reviewer: `/root/independent_source_review`, ordinary independent non-author reviewer. Requested and actual model: GPT-6-Astra-Pro, self-report only. `authoring_context_reuse:no`; prior source-review and diagnosis context was retained. Other-reviewer/author output visibility: yes, root's proposed mapping and existing execution records were received. This is not a blind review, formal routed child verdict, native receiver observation, or authority to close DG18.

## Actual original result

The received R2 summary has a terminal `failed` state and `chain.done` records `failed`. Each log's bytes and SHA256 independently match the summary. No rerun was performed by this reviewer. The original detached R1 run is outside this evidence population; no execution or verdict is inferred for it.

| R2 bank | Actual cases | Passed | Setup errors | Exit | Unittest time |
|---|---:|---:|---:|---:|---:|
| `token_admission_test.py` | 6 | 5 | 1 | 1 | 4.595 s |
| `native_or_rotation_test.py` | 11 | 11 | 0 | 0 | 17.379 s |
| `native_claim_test.py` | 5 | 1 | 4 | 1 | 0.450 s |

These are 17 completed passing cases and five setup errors, not a passing three-bank campaign. The bank named `native_claim` explicitly describes a declared fixture native owner; its in-process adapter is not host admission. The eleven `native_or` cases likewise retain their constructed-input scope.

All five error traces reach `Fixture.__init__` in `claim_transaction_test.py` at the nonzero initial `claim` return, and report:

> claim-run.sh: a supported physical Python 3 interpreter is required; set IMPLEMENTAUDIT_PYTHON to its absolute path

They also retain the resulting unverified controller-ref-readback message. None reaches its intended test body. The four native-claim errors do not demonstrate failure of the later native policy/CAS assertions, and the one token-claim error does not demonstrate a failed token-payoff assertion. Those semantics are unexecuted for these five occurrences.

Evidence: [token log](received/token_admission_test.py.log), [native OR log](received/native_or_rotation_test.py.log), [native claim log](received/native_claim_test.py.log), [original summary](received/results.json).

## Cause at the actual owner

The relevant owner is `skills/implementaudit/scripts/claim-run.sh`, SHA256 `19e789f945adfabe84eb4799b27dac25610dfaaa931103d4e8479bf8922dc0e0`, with `claim_posix_python_reference` at line 9 and `select_claim_python` at line 21. The visible refusal originates at `rotation_io` after selection fails. This report does not identify a warranted source defect in that guard.

`claim_transaction_test.py`'s `run` function removes every inherited `GIT_*` and `IMPLEMENTAUDIT_*` variable before subprocess dispatch. Therefore the R2 launcher's `IMPLEMENTAUDIT_PYTHON` value does not select the interpreter for fixture claim calls. The inherited PATH remains, with the prepared tokenizer venv's `bin` directory first. The product selects the first PATH entry for each name `python` and `python3`; it does not enumerate a later PATH candidate for the same name.

The unchanged POSIX guard checks the resolved file before invoking it:

1. An absolute, regular, nonempty, executable candidate, with ELF magic on this route.
2. A resolved leaf matching `python3`, optionally a numeric version and permitted suffix.
3. Physical same-file identity (`-ef`) with an existing `/usr/bin`, `/usr/local/bin`, or `/bin` installation reference. Equal bytes alone are insufficient.
4. UID 0 and no group/world write bits for the resolved executable and every ancestor to `/`.

The prepared venv was made with `--copies`, as recorded by its actual [pyvenv.cfg](received/pyvenv.cfg). Independent readback found three regular executable files: `python`, `python3`, and `python3.12`. Each is byte-identical to the installed runtime's `python3.12`, SHA256 `23bc148d2b48964b621c5561ff2b81c1d9c7b717967a7491efbf12f4304882b5`. Their physical inodes differ from that original runtime and from the host installation references. The existing installed-identity record reports Python 3.12.16; this reviewer verified bytes and metadata, and did not rerun that version probe.

Consequently, the first `python` candidate is correctly rejected because its resolved leaf is `python`. The `python3` candidate has the right leaf and bytes but lacks the required same-file reference in R2. R2's task `/usr/bin/python3` is a symlink to `/native-bin/python3`, whose mapped host source is Python 3.13; that physical file is different. The source host reference is also owned by UID 65534 in this execution environment, but the selected venv candidate already fails the earlier same-file gate. This report does not misattribute the observed occurrence to a later ownership check.

The exact R2 launcher is retained at [run-tokenizer-banks-r2.py](received/run-tokenizer-banks-r2.py). The metadata/equality comparison is independently reproducible with [inspect_environment.py](inspect_environment.py), whose execution was limited to reads, local read-only Git commands and writes inside this review directory. No product claim call, test case, namespace, native executable, inference, download or credential access was executed by the reviewer.

## Why the proposed correction is appropriate

The reviewed proposal preserves the original R2 directory and records, creates a separate task-owned copy `posix-lab/usr-bin-tokenizer`, changes that copy's `python3` reference to the exact prepared `tokenizer-venv/bin/python3`, and maps the new directory at namespace `/usr/bin`. It binds the venv root read-only after the general task-tree bind. The product source and fixture environment filtering stay unchanged.

This supplies the missing physical reference in the constructed namespace: the selected regular venv `python3` file and `/usr/bin/python3` resolve to the same inode, rather than merely sharing bytes. The inadmissible copied `python` leaf remains inadmissible; selection proceeds to the next existing `python3` candidate. Python's venv configuration and installed tokenizer dependencies remain attached to the selected executable's directory.

The supplied task-owned executable and its task ancestors through the task root are UID 1000 and mode 0755 before namespace mapping. The existing `--unshare-user --uid 0 --gid 0` configuration maps that task owner to namespace root. Namespace-generated ancestors must also be UID 0 and non-group/world-writable. Outside the namespace, `/workspace` is mode 0777, so its outside metadata must not be presented as a passing inside-namespace ancestry observation. The runner constructs that path rather than bind-mounting the outside `/workspace` directory; root should retain the actual inside readback.

The correction establishes a deliberately installed reference for these deterministic tests in an isolated task namespace. It does not establish that the original host already had such an installation or that an authentic native controller/host accepts this environment. The same-file and ownership checks must continue to execute unchanged.

Before the five case bodies, the receiving record should retain the selected path, resolved path, ELF/byte identity, actual `-ef` result against the namespace reference, and UID/mode ancestry through `/`. It should bind the exact new runner and mapping inventory and retain the unchanged R2 input identities. If that direct observation fails, the correction remains unexecuted or refused; a predicted PASS cannot replace it. This is a narrow factual precondition, not an additional product approval gate.

## Minimal rerun and result handling

Only the following five original setup-blocked cases need execution under the corrected environment:

| Test file/class | Case |
|---|---|
| `token_admission_test.py` / `TokenClaimAdmission` | `test_claim_cli_publishes_token_only_rotation_and_keeps_fourteen_field_receipt` |
| `native_claim_test.py` / `NativeClaim` | `test_below_all_thresholds_is_no_effect` |
| `native_claim_test.py` / `NativeClaim` | `test_health_only_input_reaches_real_claim_cas_and_original_receipt` |
| `native_claim_test.py` / `NativeClaim` | `test_public_native_mode_refuses_unadmitted_source_before_archive` |
| `native_claim_test.py` / `NativeClaim` | `test_source_withdrawal_during_actual_cas_is_unknown_without_automatic_recovery` |

The existing class selectors `TokenClaimAdmission` and `NativeClaim` comprise exactly those cases. Retain the original 11 + 5 + 1 passing cases at their original R2 scope; there is no reason to repeat them merely because the blocked fixture setup is corrected. A later combined case-coverage statement must show separate original and rerun occurrences, preserving the original terminal failed campaign. Any new failure after successful setup is a new observed condition and must retain its own result.

False-positive paths to avoid are treating setUp errors as tested semantic refusals, treating equal executable bytes as `-ef` identity, supplying an override that the fixture removes, changing PATH to a Python without the pinned tokenizer dependencies, replacing the guard with a stub, counting skipped cases as passed, and relabeling namespace UID 0 as authentic host custody. No such substitution is required by the reviewed plan.

The namespace shares network: the R2 runner has no network-namespace option. The proposal does not add one, and this review makes no OS network-isolation claim. The task HOME and already-received offline encoding remain as in R2. No new dependency acquisition, credential/profile access or inference is needed for this correction.

## Evidence seal and limits

| Received artifact | SHA256 |
|---|---|
| R2 `results.json` | `7668ca6603d6c10869fb75cc1c08d8d6d129f0bfcdc0f2ef561130771f5b0f42` |
| Token admission log | `24cf0982f8c1260f048f364b74e09d6158b48cb545fb7b251159019a2dae289e` |
| Native OR log | `27d402c4782bcd6069b08c5bcf60e06a35250b8abbfddfaa31b9a27e521c4917` |
| Native claim log | `3f84392b4150f03b4b751daa26ed0bd2dff5d8a8ac1cb192b85225ffa29aacef` |
| R2 runner | `516e584f94d0ef517bff5aa204a973498ec05df4d82927278d098f7717b0fbf0` |

[receiving.json](receiving.json) binds all received inputs, exact source identities, raw case counts, physical file comparisons, and the proposed mapping. The adjacent evidence index seals this report, that record, the reviewer script and the copied inputs. Dependency-manifest receipt is used only for the relevant interpreter/venv facts; this is not a renewed full wheel, package or install audit.

No new product repair is recommended by this diagnosis. Actual corrected selection and five rerun results are pending. Full-registry, native authority/admission, authentic compaction/receiving, package/install and DG18 closure are outside this bounded verdict. The previously sealed nineteen-member source attestation remains unchanged.
