# Independent terminal receiving — f06 portal source-contract failure

**NEEDS_REVISION for full corrected-candidate canonical qualification.** The published identity and prior bounded source/focused findings retain their scopes; canonical run **47548464672** on commit **`f06af074163b33ac5364de6e07f87b6e91266240`** / tree **`0aa988c712c2fe59303a69e74221e22e23400dc0`** is **completed/failure**. This report makes no SPR accepting, integration, closure or deletion decision.

The independent terminal metadata and complete job log were received once between **2026-12-05 18:31:53 UTC** and **2026-12-05 18:31:54 UTC**. There was no polling loop, source edit, test execution, rerun or new campaign.

## Actual occurrence and checkout

| Object | Independently received evidence |
|---|---|
| [Run47548464672](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47548464672) | `pull_request`, attempt1, `.github/workflows/validate.yml`, API head `f06af074…`; completed/failure at18:28:05Z |
| [Job145762396625](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47548464672/job/145762396625) | `package`, Ubuntu24.04; 17:32:49Z–18:28:05Z; completed/failure |
| Candidate parent | `2cba21af9ea660143a6ffa2404bef046ad19eb5a` |
| Actual runner checkout | `39bdde53f0dfb53b5d6a787573412deaa0ef0a80`, proved by checkout command, resulting HEAD and `git log -1` output at log lines137,202,204–205 |
| Checkout tree | `0aa988c712c2fe59303a69e74221e22e23400dc0`, independently recorded in the runner's clean complete-object source-preparation receipt at line233 |
| Ordered merge parents | Main `0fd508bff44abfcbf1056b5bb717192c32768ece`, candidate `f06af074163b33ac5364de6e07f87b6e91266240` |

This now proves actual runner checkout and tree; the earlier in-progress readback correctly left that unobserved. The earlier publication metadata and this terminal observation are retained separately.

## Exact failure and completed scope

Workflow steps1–9 completed successfully. Step10, **Verify package contract**, ran from17:33:27Z through18:28:01Z and failed. The retained-policy observation and cleanup steps completed afterward; their success does not change the failed canonical result.

The fatal traceback at18:28:01.619Z follows:

```text
scripts/verify-package.sh:769
  -> bash tests/work-graph-verifier.test.sh
  -> first Python program: tests/work-graph-verifier-cases.py
  -> main:2827 -> portal_capture_cases:1004
AssertionError: ('portal capture', b'',
  b'work-graph-verifier: portal acquisition refusal: unsupported portal source contract: tests/docs-portal.test.sh\n')
```

The canonical process exited1. The first Python program inside the work-graph wrapper aborted; the remaining programs in that wrapper and downstream proof/helper/docs-portal/validation-registry/build gates did not complete. No full work-graph-wrapper, docs-portal-wrapper or canonical PASS is claimed.

The repaired public-claim checker **did pass at17:34:29Z**, log line368. This is a subsequent source-contract dependency failure, not a recurrence of the four historical archive false positives.

## Exact source dependency

`scripts/portal-event-capture.py:429–449` deliberately accepts only reviewed full-file hashes. It selects candidates by the entire docs-portal wrapper digest, then checks the portal checker and every other declared source member. The f06 wrapper has no matching registered contract, so acquisition refuses before dispatch.

| Source | Existing V3 pin, also present in qualified99658 and2cba | Actual reviewed f06 digest |
|---|---|---|
| `tests/docs-portal.test.sh` | `b38b4de3ef03352f75c7c2094637471bf2bd05e45ca3f69a0c709dde6f5b91b3` | `93593ea76f6a9519eeb91c4e6895f89dd4fa72f63b2fcaa7e4ca1f1748eaa2fe` |
| `scripts/check-public-claim-boundaries.sh` | `88dc668e9f645647bead9d85061b9a915a09be49f9f0eb0c758c8b39a191e4f2` | `6c3e4b4f01f7b902d70e1a17a2720aaee6c43933103f5d2b3eac9a3576cf25a5` |

The other four V3 source pins still match. The immutable-object comparison and every source-owner hash are in `SOURCE-CONTRACT-DIAGNOSIS.json`. The guard acted as specified; support for the legitimate reviewed successor was missing.

## Smallest sound correction

**Keep V1–V3 intact and add an explicit V4 contract derived from V3, with only the two reviewed hashes above overridden.** Include V4 in the packed profiles with the same finite49-operation plan and limits. Update the fresh-current positive profile expectation to V4. No dynamic hash acceptance, source normalization or unreviewed successor allowance is justified.

An initial suggestion to overwrite V3 is expressly withdrawn. `portal_receiving_cases` at lines778–819 loads the current receiving helper while keeping the original producer/helper bytes. Its supported historical route invokes `verify()` and then `validate_request()`, which compares retained request digests against `SOURCE_CONTRACTS[request.profile]`. Replacing V3's hashes would therefore reject already valid retained V3 captures. Adding V4 preserves that guarantee while admitting only the exact new source tuple.

Preserve strict request shape, source population, no-follow acquisition, loaded-helper equality, qualifier/source bindings, before/after currentness, actual-child execution, retained artifacts and mutation refusals. The operation plan remains49 events; the f06 change added public-language controls, not portal BUILD/CHECK events. Historical files and capture bytes require no edits.

The existing focused route is `python3 -B tests/work-graph-verifier-cases.py --portal-only --retain-fixtures <fresh outside-source path>`. It runs the actual registered docs wrapper,49 captured operations and existing receiving/currentness controls, including five unreviewed-source refusals covering both changed files. Preserve V1–V3 mapping/limit equality and, where an intact V3 capture is already retained, use the existing `--portal-receiving` route with the new receiver. Do not create a fresh historical/native campaign to replace old evidence. A separate broad docs-portal or work-graph wrapper is unnecessary before the subsequent canonical occurrence.

After independent source/focused receiving, the correction needs a new exact successor commit/tree and one complete canonical terminal receipt. This failed f06 occurrence remains adverse history.

## Prior steps and inner qualification boundaries

The full step inventory and all **77 parsed JSON receipts** are preserved. Outer step-success labels do not promote their inner scope:

- C5 setup reached the intentionally absent target with complete custody and inner exit1: `SETUP_REACHED_ABSENT_TARGET`, authority `NONE`, no provider acquisition, no original19 start and no native admission.
- Policy provisioning was confined to the ephemeral CI bwrap prerequisite and granted no native acceptance.
- Current-input receiving reports `overall_admission: UNQUALIFIED`, authority `NONE`, native admission false, provider acquisition false, original19 false and provider imports0. The source-receiving outcome is **REFUSED**, reason **source input byte/entry bound exceeded**. This same inner limit is already present in the preserved prior2cba occurrence; it is not a new f06 portal-pin symptom. The clean source-preparation identity is still an observed identity receipt.
- Earlier constructed/source/portable/crash controls retain their declared scopes. Their successful results do not establish native lifecycle, JOIN consumption, host activation, native producer equivalence or canonical currentness where those fields remain unqualified/unproved. The machine report inventories every explicit scope/authority row. Expected adverse fixture outcomes remain adverse-control observations, not substitute explanations for the fatal traceback.
- The final18:28:01Z policy receipt is `ACTIVE_POLICY_AND_RECEIPT_RETAINED`, with observation limit `SNAPSHOT_ONLY_NOT_LAUNCH_EXCLUSION`, retained until ephemeral VM disposal. Policy was not unloaded and the receipt was not unlinked. Later VM disposal is not observed.

Prior substantive/filing findings and frozen product99658 qualification remain tied to their original subjects. They do not qualify the complete f06 filing candidate after this failed canonical occurrence, and this failure does not supply accepting or deletion authority.

## Evidence custody

`job-145762396625.log` is the complete independently fetched decoded log, preserving its UTF-8 BOM and final newline: **347,421 bytes**, **2,351 lines**, SHA256 **`e5e26910ffd6ea55dca432720991769928c80f890bde5ceea328e0ab83bacda5`**. The adjacent `TERMINAL-F06-REVIEW.json` binds the terminal run/jobs, actual source identity, failure traceback, complete parsed receipts, source-contract diagnosis and hashes of every raw evidence file. All artifacts are outside the candidate source.
