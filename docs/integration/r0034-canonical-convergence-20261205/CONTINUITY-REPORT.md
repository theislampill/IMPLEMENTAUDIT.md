# R-0034 continuity discovery-contract correction

**Discovery-contract correction: scoped PASS. Full runtime continuity qualification: INCOMPLETE on this local host.** The hosted failure is preserved; no canonical rerun, actual controller initialization, installation or product operation was performed by this lane.

## Exact subject and finding

The shared convergence worktree starts from published `2ff3c94fe495a7ed2d399973f249eb06541c74be`, tree `01ac1ebb3c96f9cf4be177eda5db40c6368eab9d`. Canonical run `47570367371` actually checked out synthetic merge `054588a135e63660d7f6adf4dfcd23fac7351497` with the same tree. Its complete terminal record is retained by root.

The live `SKILL.md` description already carries the pre-load STOP, bounded skill loading, controller discovery, separate invalidation, STATE-before-ROADMAP read, resume, receipt verification, currentness and first-message fence. It uses `[controller]`, `[opaque-event]`, `[next-epoch]` and `[receipt]`. The current-description test instead required angle-bracket spellings. The actual provider validator expressly rejects angle brackets in descriptions.

The baseline demonstrates the disagreement: the existing continuity wrapper exits 1 at its discovery check, while the provider validator returns 0 and `Skill is valid!` for the exact same unchanged skill. This is a representation false negative in the current-description contract; it is not evidence that the complete live fence was absent. Restoring angle brackets would break the supported provider contract and was not adopted.

## Narrow correction

Only the existing discovery-description Python block in `tests/continuity-contract.test.sh` changed. All bytes before and after that block are identical to the retained preimage, including the runtime controller and legacy receipt controls.

- Require the exact existing square-bracket argument bindings, with no arbitrary placeholder normalization.
- Validate the actual quoted description rather than allowing another frontmatter field or body example to supply a missing instruction.
- Retain all 17 prior required clauses under the explicit four-placeholder representation substitution. The two clauses previously checked separately are now in the required tuple as well.
- Check the exact command sequence, with duplicate and unexpected commands refused, and the full order from the pre-load stop through the separate read, receipt/currentness and response/ordinary-activation boundaries.
- Apply 22 bounded defective-description controls to the same function that validates the actual description. Each requires its intended refusal reason; a refusal from another guard does not count as the intended result.

The controls cover each missing continuity command, wrong controller/event/epoch/receipt bindings, wrong invalidation boundary, reversed STATE/ROADMAP read, resume before invalidation, currentness before verification, a response before verification, removal of the verified-receipt response gate, ordinary activation first, unbounded skill loading, target inspection first, duplicate resume, incompatible angle placeholders and currentness supplied only outside the description. `DISCOVERY-CONTROLS.json` records all 23 outcomes: one actual-description PASS and 22 exact refusals.

This is a current catalog-description gate. It has no historical-description compatibility input. Historical runtime root and receipt compatibility remains separately covered by the unchanged later sections of the wrapper; this change does not rewrite their evidence or remove their compatibility path.

## Exact file identities

| File | Bytes | SHA-256 | Mode |
| --- | ---: | --- | --- |
| Unchanged `skills/implementaudit/SKILL.md` | 21,251 | `043f4cc0b615916a66c5e342fc0accf2c135e50d2425b0af1814de60a08b7b1c` | 0644 |
| Test before | 38,906 | `4858eaa7edfe1e572c1073f91a0a99bd2c9d667b7ad10846c066d34ad989c4df` | 0644 |
| Test after | 45,519 | `5f2f761d33d67e26297db453f0b69e16c3c4c6df7089eb6ecea90c58d7dc7c88` | 0644 |
| Actual provider validator | 3,389 | `59f2571277f200adbd482329bfa35179f30f073b76d68699dfae22596ee80ca0` | unchanged |

`SOURCE.patch`, retained before/after test copies, `BEFORE.json`, `CHANGE-RECEIPT.json` and `CLAUSE-PRESERVATION.json` bind the working increment. It is not relabeled as a new committed candidate. No packaged source or instruction changed in this lane, and no new production file, runtime loader or package dependency was added. Root owns final combined source, actual archives and reserve receiving.

## Actual checks and adverse continuation

| Observation | Actual outcome |
| --- | --- |
| Baseline full wrapper | Exit 1 in 0.115 s at the recorded description mismatch |
| Provider validator on unchanged skill | Exit 0 in 0.064 s; `Skill is valid!` |
| Revised Bash syntax | Exit 0 |
| Actual description plus 22 negative controls | All 23 expected outcomes observed with intended reasons |
| Revised full wrapper | Exit 1 in 1.820 s, after the repaired discovery gate; `initial controller claim failed` |
| One exact initial-claim reproduction | Exit 1 before new controller custody; supported physical Python unavailable |
| Changed-file whitespace | Exit 0, empty output |

The later full-wrapper refusal was exposed and preserved, not counted as a successful continuity run. Its helper diagnostic is:

> claim-run.sh: a supported physical Python 3 interpreter is required before new controller custody; set IMPLEMENTAUDIT_PYTHON to its absolute path

The local provider and build-venv interpreter resolve to the provider's `/opt/.../python3.12`, while the fixed `/usr/bin/python3.12` is absent. The existing POSIX guard requires an eligible installed physical interpreter with its admitted ownership/ancestor conditions. The local `/` is owned by uid 1000 and `/usr` by uid 65534; no guard was relaxed, profile added or interpreter installed. The already existing continuity transport is read-only and is not a replacement controller-writer fixture runner.

The full runtime suite therefore remains to be received through the existing Ubuntu24 canonical campaign on the final consolidated source. The new discovery checker does not grant native/runtime admission, constitute an authentic compaction occurrence, or discharge any installed-route A1–A12 requirement. The actual source-level provider PASS applies to current bytes because the skill stayed byte-identical; that unaffected validation was not repeated.

## Dependencies and limits

The canonical registry already invokes this wrapper once. No registry or generated projection change is required for this repo-only checker edit. Bounded searches found no use of the old test SHA-256 or Git blob as an operative pin in `scripts`, `tests`, `fixtures`, `skills`, `source-peers`, `package`, `test-support` or `.github`. The old hash in the historical LAW qualification receipt remains unchanged. No frozen evidence is repinned.

An initial broad textual search encountered a large single-line research evidence JSON and was output-limited; it supplied no absence conclusion. The operative-pin conclusion comes from the subsequent bounded filename-only search over the relevant source populations.

The failed reproduction used an owned disposable Git fixture. Receiving confirmed zero `.claimed` files and zero `refs/implementaudit` refs; that fixture was then removed. All test processes are terminal and no lane-owned session remains active. The historical `r0034-pro-init-20261205a` trial was not replayed or extended. Account writes, actual project-controller operations, publication actions and Codex inference calls are all zero for this lane.

The root executor retains final independent receiving, SPR integration coordination, actual package rebuilding and canonical qualification. This report supplies the scoped current-description correction and honest local runtime limit; it is not R-0034 acceptance or closure.
