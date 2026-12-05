# GitHub publication-subject artifact receiving

Report state: FINAL

Disposition: **PASS within exact source and complete archive receiving scope.**

All 152 archive members were independently received. Every one of the 150
non-inventory members is byte-identical to the 1de build. Each inventory changes
only its exact source commit string. Actual complete archives meet the unchanged
cap and reserve. No discrepancy or actionable finding was established.

This is a separate record for the new commit. It does not relabel the earlier
eb26 or 1de archive identities or claim a new finite behavior test run, CI
success, host/account installation, ordinary/native operation, acceptance,
release, merge or closure.

## Exact source

| Subject | Identity |
| --- | --- |
| Current publication subject | `2ff3c94fe495a7ed2d399973f249eb06541c74be` |
| Current tree | `01ac1ebb3c96f9cf4be177eda5db40c6368eab9d` |
| Single parent in the actual commit object | `b627ef29dceb92b506a9f2c2628d8b1b195e9238` |
| Comparison subject | `1de9ced29e9e61ab150ad0000392a53baa10ef02` |
| Comparison tree | `01ac1ebb3c96f9cf4be177eda5db40c6368eab9d` |
| Working source | `/home/agent/r0034-recovered/api-source` |
| Before/after source state | Clean at the current subject; unchanged during receiving |

The actual Git commit and root tree object payloads were read and their Git
SHA-1 object identities independently recomputed. The tree matches the received
1de tree exactly. The four reviewed builder/test files and seven captured full
source owners match both the surviving independent-review copies and current
committed blobs. The four reviewed builder/test modes also match their receipts.

The captured objects are `PUBLICATION-COMMIT.raw` (1,076 bytes, SHA-256
`7a66ad378ee5af45880dac962920c88166dfa5d4ad32edfb7c2ffd164ab2e6dd`)
and `PUBLICATION-ROOT-TREE.raw` (910 bytes, SHA-256
`4ac538b03723e8f2e01c45795b3026c6a325292f5e4e701ed4420171c3252de9`).
These object captures supplement root's publication evidence; this lane did not
independently perform a GitHub ref change or remote branch readback.

## Actual complete archives

The full archive files were read and hashed from
`recovery-after-outage/api-publication/artifacts/`. Cap remains 655,360 bytes
per role and required reserve 2,000, so the effective threshold is 653,360.
Fit is measured from complete files, not compressed-member arithmetic.

| Artifact | Actual bytes | Members | Headroom to cap | Margin after required reserve | SHA-256 |
| --- | ---: | ---: | ---: | ---: | --- |
| `IMPLEMENTAUDIT.plugin.zip` | 652,491 | 77 | 2,869 | 869 | `009e9622b50d22197d71e1a9a470eab5d610ee51deb5b0a749fe0eee621e4718` |
| `IMPLEMENTAUDIT.skill` | 652,874 | 75 | 2,486 | 486 | `5cec2977910e992ecec64e77fb2848607668a78c08b7b4957b503bc9c89fa357` |

| Inventory | Bytes | SHA-256 |
| --- | ---: | --- |
| Plugin | 14,975 | `6c013ff02ee09279d95b55d4eaeff00ff463d81a0db1bd8390d6e063e040d9a7` |
| Standalone | 13,194 | `08a1be14c4d74fda11215e95e34518092d13d8e4f12fbe36c800b9d022833c21` |

Both decoded inventories bind commit
`2ff3c94fe495a7ed2d399973f249eb06541c74be`, tree
`01ac1ebb3c96f9cf4be177eda5db40c6368eab9d`, with
`worktree_state: clean`, the expected schema and the correct artifact role.

## Complete member comparison

Every member was read from both exact complete archive buffers. Names and order
are identical, names are unique, and each inventory's member population exactly
matches all non-inventory archive entries. Each inventory row matches its actual
member's length and SHA-256.

All 76 plugin and 74 standalone non-inventory members are byte-identical to the
1de archives. This includes every substantive packaged instruction, runtime
helper, child/internal-procedure projection, package declaration and manifest.
No substantive instruction was shortened or changed for this publication step.

Each new inventory's raw bytes exactly equal its 1de predecessor with one
substitution: the old 40-character source commit identifier becomes the new
40-character source commit identifier. No other inventory byte or decoded value
changes. This was verified as an exact raw-byte replacement, in addition to
decoding and checking the current source binding.

Every member retains its mode and stable ZIP metadata: timestamp, compression
method, uncompressed size, platform/version fields, flags, internal/external
attributes, extras and comments. Compression lengths, derived CRC values and
archive offsets were not asserted equal for the changed inventories.

The selected compiler and claim members were separately compared to the
original independently derived, retained review copies:

| Member | Role | SHA-256 |
| --- | --- | --- |
| `compile-work-graph.py` | Both | `d3ea25a879fd28c57cee04fc9a00235fa695271c10db82105e5d8b422a8a0a19` |
| `claim-run-rotation.py` | Plugin | `cb81688343e714ef5307718d7b292488a8e200a60753d6157c9ff7ff8c4d7125` |
| `claim-run-rotation.py` | Standalone | `4ed86cdd17ee1f88fcd55a6dd4aa0be129acc1d66b456695b1c1ad36e660cd70` |
| `claim-run.sh` | Plugin | `0eff54de7b644941f85fa7341672234a9e759a65b604e2563cf8e9f07d8a8b73` |
| `claim-run.sh` | Standalone | `307b83c612c32d0cb7cec46867ad3f1d329c1c4349d2c0d69f9ed18b0a834e5e` |

## Historical boundary and evidence

The 1de archive identities remain historical for their own subject:

- Plugin: `3a7e8bc0552d4b692926573986ecb3a65c9d1c5a1879b8436f0171391f968801`
- Standalone: `06c15ee72cc1a67108bd22961b50a0789b5c6befedfed1e4c0695e179b41d02c`

The eb26 archive identities remain historical as recorded in
`ARTIFACT-RECEIPT.json`. Neither earlier pair identifies the 2ff build above.

`PUBLICATION-BASELINE-1DE.json` preserves the complete comparison baseline:
106,298 bytes, SHA-256
`942b0c8a7fea1d2a518129ce057332f73890d1323286b4fcc40ee1996c2b67a5`.

`PUBLICATION-RECEIPT.json` contains all 152 current member rows, actual archive
identities and reserve measurements, inventory source bindings, exact-difference
results, selected-member identities, eleven source-file comparisons and
before/after source state: 60,950 bytes, SHA-256
`f027958f4e4cd5d86167c3e2090163accd4f40654dad0cd287fd7f6c6d8d9975`.

No finite test/control was rerun. The original 56 focused tests and 30
independent controls remain prior code evidence for the exact preserved bytes;
this report records receiving rather than a new behavioral qualification.
No product source mutation, native constructor, controller/account operation,
installation, publication action, acceptance or closure was performed by this
reviewer. Root retains the remaining publication/CI and operational gates.
