# Independent clean-candidate and artifact receiving

**Scoped disposition: PASS.** The clean local candidate, its complete physical source population, both actual archives and the stated terminal evidence are independently received. No blocking inconsistency was found in this scope. This receiving does not grant canonical, native, installed-route or R-0034 acceptance.

## Exact subject

| Identity | Received value |
| --- | --- |
| Clean candidate | `76c70905828a343107b2d6ebc57ae04ba70886eb` |
| Tree | `f4a8f8ac7e682dd0184147c2920cebba4a11b489` |
| Sole parent | `b73e435dbe4ef0cc1325c44e088ff217dc17ffe7` |
| Parent tree | `e4eb19cf873d9e2204c40fe03112fdddb232e5af` |
| Changed source | `tests/R000B-R001E-review-heldouts.test.sh` |
| Changed source identity | 22,488 bytes; SHA-256 `65ea06d7a52e2c7d15c952d58339bb5afc8badcbb3136c8f3fa3681d55b25519`; mode 100644 |

All **5,497 tracked physical files**, totaling **809,120,280 bytes**, were streamed and checked against their exact Git blob IDs and modes. Per-file physical identity remained stable during receiving. The source path population is unchanged; **5,496 files remain exact to b73**, and the heldout test is the sole change. Both the raw commit and root-tree Git object IDs were independently recomputed. HEAD, tree and clean status matched before and after the complete receiving.

The new test's exact bytes match the frozen full-heldout subject. The repaired test is outside both archive payloads. No production owner, package source, instruction, native input bound, host pin or SPR contribution changes in this one-file candidate.

Full per-file receiving is in `SOURCE-MEMBERS.json`; the subject and aggregate result are in `RECEIVING.json`.

## Actual archive receiving

Revision 6 retains a **655,360-byte cap per role** and **2,000-byte required reserve**, so the maximum actual archive remains **653,360 bytes**.

| Artifact | Bytes | Members | Margin after required reserve |
| --- | ---: | ---: | ---: |
| Plugin | 652,303 | 77 | 1,057 |
| Standalone | 652,721 | 75 | 639 |

| Identity | SHA-256 |
| --- | --- |
| Plugin archive | `5063151e967a487d966377d2cfa012d264eacf4d962e39dca0471ad4ac9483eb` |
| Standalone archive | `693d0fd27618aae45ea3333b2d7f63d1dc39dadfd4659faa6a5904106e61ae5c` |
| Plugin inventory, 14,975 bytes | `f03dc47d8a2ea05fa91b511d85f4484399304fca42c9432ce78314349b46ca2f` |
| Standalone inventory, 13,194 bytes | `a30c2dc462f5662dc816ff6b3185e5fce1070364b8a2100aff51d4217c67571b` |

All **152 archive members** were read. Both archives have their expected exact, unique path population, safe regular-file members and valid ZIP checksums. Inventory population and every declared member length/hash match actual member bytes.

All **150 noninventory members** are byte-for-byte equal to the independently received public b73 archives. Their modes, timestamps, compression type and compressed lengths are also exact. The two inventories differ only by literal substitution of b73's source commit/tree with `76c70905` / `f4a8f8ac`; `worktree_state=clean` remains. The inventory change accounts for the changed archive identities and the plugin's two-byte size difference. No payload delta is hidden by equal archive totals.

The prior archive hashes were independently checked before comparison:

- Plugin b73: `a6572af5f9ae57ba10953f097c94763e7caa8dab2d76994a9bd1a4f405b1409e`.
- Standalone b73: `f97381781542084396779aabc4adfea6e4a93517a471158d841c1f37774e4c8e`.

Per-member receipts are in `ARTIFACT-MEMBERS.json`.

## Received execution evidence; no replay

The receiving checked **10 terminal records at the clean 76c70905 subject**, each with exit 0, identical clean source bookends and matching complete stdout/stderr lengths and hashes:

- Actual artifact build: **19.905 seconds**.
- Eight required preflights: agents budget check/test, skill budget check/test, dogfood contract check/test, validation registry and semantic preservation.
- Full current helper reachability check: **8.192 seconds**.

The separate full focused heldout invocation was received at its actual pre-commit subject: **immutable b73 baseline plus the one frozen test file with SHA-256 65ea06d7…**. It exited 0 in **213.975 seconds**, printed `r11-r30-review-heldouts: ok`, had empty stderr and retained the same test bytes throughout. This is not represented as a test rerun on the subsequently created clean commit.

The exact current source and one-file Git delta receive the focused gate's source equivalence. The clean build independently receives current commit/tree inventory bindings and budget at the new identity. Complete record and stream receiving are in `TERMINAL-RECEIVING.json`.

The engineering report separately retains the intermediate diagnostic driver's 14 actual checker invocations, intended negative causes, finite child cleanup and original missing-manifest failure. This lane did not rerun those constructed subjects or claim new individual observations. Full semantic/oracle review belongs to the separately preserved independent heldout review.

## Limits and next receiving boundary

Canonical **47580247145 remains FAILURE**. The corrected candidate's complete canonical registry has not yet been received. The prior failed run, all original adverse evidence and the correct missing-PID UNVERIFIED result remain preserved.

C5 source-bound, NSS and startup observations retain their exact native-scope limits and **UNQUALIFIED** disposition. Comparison with successful SPR establishes the inherited source-bound/NSS limits; this one-file repair neither loosens those guards nor claims native admission.

Publication through the connected app will assign its own commit metadata while preserving this exact tree. That actual identity and rebuilt archive inventories need separate receiving. No behavior replay is indicated merely by a commit-metadata substitution; payload equality and exact binding must be checked.

Account replacement, ordinary operational trust/effects, actual governed child delivery, correlated live return, a fresh governor decision, atomic one-shot completion, authentic host-event evidence and remaining A1–A12 boundaries are outstanding. The successful isolated initialization was not repeated.

This lane ran **zero product tests or wrappers**, made **zero product/Git/GitHub mutations**, and performed **zero native, account or product operations**. Its writes are limited to these independent evidence files. R-0034 remains incomplete.

