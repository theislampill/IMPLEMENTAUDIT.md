# R-0034 — concrete account replacement decision

**Status: decision prepared for the exact final standalone; complete successful canonical receiving and explicit installation approval remain required. No account change is authorized or performed by this report.**

This decision covers the replacement of the existing **implementaudit** skill and the preserving disable of **audit-state**, **audit-assess**, **audit-implement**, and **audit-andon**. The two other personal skills, **rlgwo** and **encore**, are excluded. The supported workflow saves and receives one complete skill operation at a time. Ordinary governed use remains paused throughout the transition and until its separate operational decision is available.

Canonical run **47610705874** was reported by the parent as in progress during preparation. Its complete successful result has **not** been received by this account reviewer. Before presenting this decision for execution, the parent must attach complete successful canonical receiving bound to the exact public source below. Publication, an archive that fits, and this read-only receiving do not substitute for that result.

## 1. Exact installation subject

| Binding | Received value |
| --- | --- |
| Public source | `5d522f1d80a090a011922b2b2b7e77fcf02d7176` |
| Source tree | `7955e3cf458ba6e708c71b17550755391879fad1` |
| Artifact | `IMPLEMENTAUDIT.skill`, standalone compatibility projection |
| Archive size | **652,708 bytes** |
| Archive SHA-256 | `2b4034e6d7450e6cb3f02301c315f8b525d6eda19db14aef2c681977cb030c4e` |
| Complete population | **75 regular files**, totaling **2,396,280 uncompressed bytes** |
| Inventory SHA-256 | `976889b339e68119e54bb39abbfad4ab72cc2bd5b8292fff078e7f3cb0a20b3b` |
| Inventory coverage | 74 payload entries; the inventory file itself is the separately hashed 75th member |
| Intended file modes | **41 files at 0644; 34 script files at 0755** |
| Required parent directories | `internal-procedures`, `references`, `scripts`, and `templates` |
| Archive limit | 655,360 bytes, including the required 2,000-byte reserve; **652 bytes remain beyond that reserve** |
| Complete path/byte/hash/mode expectation digest | `4477af5ba09a5b86d5c7e35d8c01b6004e569dfeab413db2a54984ed4e47f8d5` |

The independent receiving read every archive member, checked ZIP integrity, checked every inventory path/length/hash, and separately bound the inventory's own bytes. Names are unique and normalized, including under case-fold comparison. All entries are unencrypted regular files with the stated modes; no directory records, symlinks, traversal paths, or unexpected members were received. The source binding names the public source and tree above and records a clean build source.

The complete expectation digest is SHA-256 over the UTF-8, compact, sorted-key JSON array, ordered by path, containing each of the 75 records with `path`, `bytes`, `sha256`, `mode`, and `stored_mode`. The private receiver retains that complete independent expectation. This digest supplements the archive and inventory identities; it does not replace member-by-member receiving.

## 2. Fresh actual account and rollback receiving

The account and its live remote were rechecked for this exact artifact binding at **2026-12-06T05:00:06.183142Z**. They remain clean at head `a368f7866a57b306221a39397c207b184cb78db8`, tree `db50a2d126470300b9afb76268c4dd18f987ded8`. All target and excluded paths, bytes, and modes remain equal to the initial full receiving. Each skill name resolves uniquely, all seven registrations are active, and corresponding disabled paths are absent.

| Skill | Decision scope | Current files | Current uncompressed bytes |
| --- | --- | ---: | ---: |
| implementaudit | Complete governor replacement | 54 | 797,683 |
| audit-state | Preserve and disable | 3 | 4,270 |
| audit-assess | Preserve and disable | 3 | 2,860 |
| audit-implement | Preserve and disable | 3 | 3,450 |
| audit-andon | Preserve and disable | 3 | 4,061 |
| rlgwo | Excluded; preserve current state | 10 | 178,971 |
| encore | Excluded; preserve current state | 8 | 61,306 |

The five targets contain **66 files**; the two excluded skills contain **18**. All 84 current files are regular, materialized mode 0644 and stored mode 100644, and match their stored objects. No symlinks or duplicate selected physical file identities were found; each file has link count one.

The fresh private rollback contains exactly the five targets: **66 files plus 18 directory entries**, **247,176 compressed bytes**, SHA-256 `702dc21794d4d1b4f445f6e9bb4a8bc8f965c2e8395b756da3f088c115bc8b64`. Its complete paths, bytes, and modes were read back and matched, and its integrity was rechecked with the final artifact binding. It is a new capture; no lost historical archive identity is reused. Raw account source, physical account paths, and private recovery material are omitted from this report.

Immediately before the first approved change, repeat the target comparison and rollback integrity check. A later account head alone is not permission to overwrite anything: preserve unrelated concurrent changes, and stop if a selected target has drifted from its received state. Do not restore the entire account to the historical head.

## 3. Complete governor delta: 54 to 75 members

| Delta | Count | Exact interpretation |
| --- | ---: | --- |
| Added members | 23 | Two package metadata files, four internal procedures, four references, and thirteen scripts |
| Removed members | 2 | `agents/openai.yaml` and `assets/icon.svg` |
| Paths present before and after | 52 | Every shared path is included in the independently received final population |
| Shared paths with changed bytes | 28 | Replace their complete contents with the approved artifact bytes |
| Shared paths with identical bytes | 24 | Preserve the approved artifact bytes; identity does not excuse a mode difference |
| Shared paths with changed intended mode | 21 | All existing scripts change from current 0644 to intended 0755; this overlaps the content categories |

The equation is **54 − 2 + 23 = 75**. The final governor has exactly four package subdirectories. Remove the obsolete `agents` and `assets` directories after their obsolete members are removed. Preserve the existing governor registration identity. No new-skill initializer or UI generator is part of this replacement.

The 23 added public package members are:

- Metadata: `IMPLEMENTAUDIT_INVENTORY.json` and `IMPLEMENTAUDIT_PACKAGE.json`.
- Internal procedures: `internal-procedures/audit-state.md`, `internal-procedures/audit-assess.md`, `internal-procedures/audit-implement.md`, and `internal-procedures/audit-andon.md`.
- References: `references/canonical-state-ref-namespaces.json`, `references/canonical-state-rotation.md`, `references/host-session-binding.md`, and `references/work-graph-contract.md`.
- Scripts: `scripts/canonical_custody.py`, `scripts/canonical_hot_projection.py`, `scripts/canonical_rotation_inputs.py`, `scripts/claim-run-rotation.py`, `scripts/compile-work-graph.py`, `scripts/host-runtime-view.py`, `scripts/host-session-binding.py`, `scripts/host-stop-interlock.py`, `scripts/read-canonical-pair.py`, `scripts/rotate-canonical-state.py`, `scripts/route-ordinary.py`, `scripts/route_request_policy.py`, and `scripts/validate-audit-implement-return.py`.

### Continuity with the preceding public standalone

An independent comparison received the preceding 75-member standalone from evidence ref `e21048c312d6beb1694cc5841c85bbc6899f213a`, path `docs/integration/r0034-heldout-repair-20261205/IMPLEMENTAUDIT.skill`. That archive is 652,709 bytes, SHA-256 `2d82a6e4c56a59e20b416805303f90ce9fe988e2d98156ff99931b4380882471`, bound to source `5d2f746c20191252733f625289929053386979ed`.

All **74 non-inventory members are byte-identical**, and all **75 paths and modes are identical**, between that preceding standalone and the final subject. Only `IMPLEMENTAUDIT_INVENTORY.json` changed; its parsed content is identical except for its source binding. The complete public source diff is confined to `docs/integration/r0034-readable-continuation-20261205/README.md`. This establishes payload and control continuity. The current canonical result remains required for the new exact subject.

## 4. Five separate supported saves and their receiving predicates

| Step | Account operation | Required result before proceeding | Conditional reverse action |
| --- | --- | --- | --- |
| 1 | Preserve-disable audit-state | Its complete three-file before-state is in the supported disabled location; active location absent | Re-enable this same preserved skill if changed |
| 2 | Preserve-disable audit-assess | Same complete three-file preservation and exclusive disabled location | Re-enable after any later changed targets have been restored |
| 3 | Preserve-disable audit-implement | Same complete three-file preservation and exclusive disabled location | Re-enable after any later changed targets have been restored |
| 4 | Preserve-disable audit-andon | Same complete three-file preservation and exclusive disabled location | Re-enable after any changed governor has been restored |
| 5 | Replace existing implementaudit contents | Exact approved 75-member population, bytes, hashes, intended modes, source identity, and active registration | Restore the exact old 54-file governor if changed |

For each step, save only that logical skill, receive the actual source head, and inspect both the remote tree and the materialized directory after the documented 12-second reconciliation interval. For a child disable, include both its old and new registration locations in that one operation. Do not combine all five registrations into an assumed atomic transaction.

Before proceeding after each save, verify the selected result in full and rereceive the remaining selected targets and excluded entries. Preserve any separately identified unrelated concurrent changes. A rejected or lost response requires actual remote/materialized receiving before a retry; it does not establish that no change occurred. Use the documented bounded reconciliation, at most three attempts to submit that same single-skill change following non-fast-forward reconciliation; stop on conflicts or target concurrency. Never force replacement of the whole account. If a disabled child's active path reappears, receive the current state and permit only the documented single retry from the latest unchanged target state before treating it as a failure.

For the governor, run the unchanged supported structural validator on the **actual existing personal-skill directory** after replacement and before saving. Its source SHA-256 is `59f2571277f200adbd482329bfa35179f30f073b76d68699dfae22596ee80ca0`. Use the independent 75-member expectation for complete receiving. A validated copy elsewhere supplies no installed-state evidence. Do not alter the artifact to make validation pass.

No product constructor, product helper, ordinary route, or initialization trial is an account-update check. The supported validator is a bounded installation check; it does not authorize product operation.

## 5. Modes, UI behavior, and final installation conditions

Write and receive the intended **34 script modes at 0755 and 41 other modes at 0644**. The present all-0644 account state does not prove the provider's behavior on this save. The provider guide makes UI metadata recommended and icons optional, and the validator does not check executable modes or full package population. Accordingly, this decision supplies no exception for regenerated UI files or changed modes.

If the provider adds either removed UI member, changes intended modes, drops a member, or produces an unexpected alias or directory, record the actual adverse result and stop normal use. Apply the conditional target-only rollback below. Do not silently accept, remove, whitelist, or chmod provider changes as though they were part of the approved subject. A mode-specific alternative would require separately qualified concrete receiving and a revised decision.

After all five saves, receive the new main instruction bytes, complete installed governor selection, and active family exposure. Assuming no unrelated concurrent changes, the expected account has **three active personal registrations**—implementaudit, rlgwo, and encore—with **93 files**, plus **four disabled child registrations** with **12 preserved files**, for **105 files total**. Cached skill catalogs or UI labels do not authorize repeating or reversing a source-verified save.

An exact installed account result completes this installation scope. It does not permit ordinary operational use.

## 6. Failure and target-only rollback

Rollback covers only entries actually changed by this operation. Receive an uncertain or partially completed step first, then record its actual post-state. Restore in reverse order: implementaudit if changed, then audit-andon, audit-implement, audit-assess, and audit-state if disabled.

Before each restoration, require the current target to equal this operation's recorded actual post-step state, including any recorded provider rewrite. Stop on concurrent target changes instead of overwriting them. Restore the exact before-state population, bytes, and modes through one complete supported skill save, then receive both the remote and materialized result before the next restoration. The four children retain their complete original files; rollback is restoration and re-enablement, not permanent deletion.

Excluded skills, unrelated settings, and unrelated concurrent changes remain outside rollback scope. Preserve adverse receiving and the observed restored state. Restoring the historical five-skill selection does not qualify it as a repaired installation or operationally trusted source.

## 7. Separate operational decision remains staged preparation

The actual installed old governor does not contain the proposed new constructor or paired host owner files. Their final installed physical identities therefore cannot be bound before this account replacement. Source and archive reads do not fill that gap.

After a successful installation, prepare the separate ordinary trust/effect decision from actual installed selection, paired physical owners, host/runtime receiving, target/common/store/evidence/scratch boundaries, initial state, and exact first request and effects. Returned tokens, generations, governed child delivery, correlated live return, fresh governor decision, and atomic completion remain future observations. None is invented or granted here.

The completed `r0034-pro-init-20261205a` grant remains spent, nontransferable, and unreplayed. H0 remains `host_activation_proven=false` and `enforcement_available=false`. No authenticated host event, A1–A12 acceptance, or R-0034 closure is supplied by this account report.

## 8. Minimal owner approval wording, after canonical success is received

> Approve replacing the existing implementaudit skill with the exact 652,708-byte standalone identified in this report, SHA-256 `2b4034e6d7450e6cb3f02301c315f8b525d6eda19db14aef2c681977cb030c4e`, and preserving but disabling the separately registered audit-state, audit-assess, audit-implement, and audit-andon skills. Use one complete supported skill save at a time, preserve the exact final 75-member population and intended modes, and remove the two obsolete governor UI resources. Include bounded installation validation, complete receiving after each save, and conditional target-only rollback from the fresh private capture after checking for concurrent target changes. This approval is for installation only; ordinary operational trust/effects, protected operations, acceptance, and integration remain separate decisions.

This wording is prepared for the parent's final review after complete successful canonical receiving. It is not a combined installation-and-operation request, and this report is not evidence that approval was given.

## Evidence fingerprints and work performed

The initial complete private account manifest has SHA-256 `93a02462f4e8ea7394dac629c0a151a17cce1f959ffd00fbaf61cf48da41c90f`. The final artifact/account delta receipt has SHA-256 `10325d329abc52bd19221290876dda726f95d9239eaf31654c28d8c26141dbfa`. The original retained plan archive has SHA-256 `c5b34796ee26761b243e888bbb3fd2bc8b331c2b3628b21f0f7cc491000cee62`. Only fingerprints and nonprivate scope facts are disclosed here; the detailed physical receiving and recovery bytes remain private.

This reviewer performed read-only account/source/archive receiving and wrote decision evidence. **Account mutations: 0. Skill saves: 0. Disabled skills: 0. Product/helper/initializer executions: 0. Installed-route success claims: 0.**
