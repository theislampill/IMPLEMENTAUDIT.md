# Phase shape: brownfield mutation

**Shape:** Risky mutation of existing brownfield code (schema or API change).
**Phases:** 4
**P4-1 hardening:** included (Phase 4)
**P4-2 visual polish:** N/A (no UI — documented skip)
**P4-3 brownfield safety-net:** included (Phase 1)
**P4-4 package/release split:** N/A (no release — documented skip)
**P4-5 provenance boundary:** N/A (no release — documented skip)

This example's npm scripts are illustrative project commands. An executable
phase must bind real commands and evidence to its actual project. Rehearsal
uses an isolated representative database and disabled external side effects;
it does not establish production recovery or permission to mutate real data.

---

## Phase 1 — Characterization (brownfield safety-net)

Owner/source: src/db/schema.ts, tests/
Work: Snapshot current behavior and test data; capture coverage and known
failures; establish recovery for the state the migration can actually change.
Acceptance criteria:
- Full test suite passes at HEAD (current baseline documented)
- Record relevant rows, values, constraints, schema and caller behavior before
  migration; identify shared dependencies, concurrent writes and external effects
- The selected backup/restore or other recovery path has compatible state,
  available resources/access, a responsible actor and actual invoke/restart rights
- Existing applicable evidence or an isolated failure/recovery rehearsal verifies
  restored data and caller function against that baseline within the required
  response time; record observed timing and limitations, not only command exit
- Clean Git with a missing record fails this recovery criterion; an unavailable,
  incompatible or late backup also fails even if a restore command exists
- Known-failing tests catalogued in run root (THINKING.md)
Mandatory commands: npm test, npm run db:snapshot:test,
npm run recovery:rehearse:test, npm run db:assert-baseline:test
Rollback: Restore only this phase's isolated database/source fixtures and retain
the adverse evidence. This characterization mutates test state, not production.
Depends on: none

## Phase 2 — Mutation

Owner/source: src/db/schema.ts
Work: Apply schema change; update all callers; add migration script.
Acceptance criteria:
- Migration script exits 0 against test database
- All callers updated (grep confirms zero old schema references)
- Full test suite passes after migration
- Migrated records and constraints satisfy the intended result; a partial failure
  reaches the characterized safe state or the affected operation remains held
Mandatory commands: npm run migrate:test, npm run db:assert-migrated:test,
npm test, grep -r OldColumnName src/
Rollback: Restore the recorded source version and use the Phase 1 qualified
state-recovery path, then compare data and callers to the recorded baseline.
A down-migration name or clean source checkout alone is insufficient. If state
cannot be restored, stop further exposure and obtain the entitled decision on
supported containment, compensation or roll-forward and remaining loss.
Depends on: Phase 1

## Phase 3 — Validate

Owner/source: tests/, src/
Work: Regression check; confirm characterization-phase baseline is intact.
Acceptance criteria:
- No previously-passing test now fails
- Schema/data delta matches the intended migration; induced failure and recovery
  preserve the Phase 1 required state/function and response-time criterion
- Shared-dependency or concurrent-write differences that defeat the rehearsal
  reopen the affected recovery claim; a single isolated instance proves its scope
- A constructed prior effect remains visible after source/data restoration;
  neither restoration nor a stop is represented as undoing irreversible effects
- No dead code introduced (lint passes)
Mandatory commands: npm test, npm run recovery:rehearse:test,
npm run db:assert-baseline:test, npm run lint
Rollback: Use the Phase 1 source-and-state path; verify the recovered state and
retain any residual effects. Do not discard a continuing consumer obligation.
Depends on: Phase 2

## Phase 4 — Hardening

Owner/source: src/db/schema.ts, docs/
Work: Error-handling for migration failures; cleanliness; doc update.
Acceptance criteria:
- check-added-lines-clean exits 0
- Migration failure triggers structured error (not uncaught exception)
- Recovery instructions name actual state/effect checks, resource/access needs,
  response limits, decision rights and unresolved consequences
- docs/schema-changelog.md updated
Mandatory commands: bash scripts/verify-package.sh
Rollback: Restore changed source/docs together; if this phase changed persistent
test state, also apply and verify the Phase 1 recovery path. Retain adverse evidence.
Depends on: Phase 3

---

P4-2 skip rationale: Schema change has no user-facing UI output.
P4-4 skip rationale: No release artifact in scope.
P4-5 skip rationale: No provenance boundary in scope.

Cheap-path control: for a genuinely file-only reversible change, restoring the
recorded files and directly checking the required behavior/state can suffice.
A disposable test subject may be recreated when that restores its complete
required state and leaves no continuing consumer obligation. Neither case needs
a database recovery programme. An adequate current recovery result may be reused
at its unchanged relevant scope; a changed state, dependency, right or time
requirement reopens only the affected claim.
