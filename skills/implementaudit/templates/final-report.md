# Final Report Template

Use for a terminal response or tracked handoff; never outrun evidence. Check it
with `scripts/check-document.py report <file>`. Keep just one stamp. Use 1 for
proven (including deferrals), 0 for unverified or -1 for blocked. Exit 3 means
a valid nonpositive report. Only exit 0 passes the form check. Put other text in Goal.
Use plain reasons without records, markup or markers. Omit unused optional sections.

## Verdict

Verdict-stamp: 0 | {{REASON}}

## Goal

State the goal and bounded audit object.

## Input Basis

List inputs, repo files, baseline, and owner instructions.

## Findings Ledger

| # | Finding | Priority | Owner/source | Action | Status | Evidence | Follow-up |
|---|---|---:|---|---|---|---|---|

## Changed Files

Classify changed files: tracked, untracked, generated, or local-only.

## Smoke A / Smoke B

| Check | Smoke A result | Smoke B result | Evidence type | Delta | Remaining risk |
|---|---|---|---|---|---|

## Andon / Hansei

Record Andon class, cause, Hansei, countermeasure, and rerun; use "None" only
when no abnormality occurred.

## Commands Run

List commands, exits, and target/unrelated/substituted/blocked failures.

## Evidence Boundary

Bound proof across source, package, install, host, release, marketplace,
publication, licence, issue creation, and provenance.

## Claim Rows (proof-level discipline)

| Claim | Scope | Proof level | Evidence basis | Freshness | Upgrade condition |
|---|---|---|---|---|---|

## Public Capability Projection (when activated)

| Topic | Audience/job | Authority and placements | Abstraction/route | Current-state transition | Evidence |
|---|---|---|---|---|---|

## Qualification

AUDIT_START_ANCHOR: {{FULL_START_COMMIT}}
AUDIT_VERIFY_ANCHOR: {{FULL_VERIFY_COMMIT}}
equivalent_config_attempts: 1/1
stochasticity_budget: none
terminal_qualification: QUALIFIED

## Remaining Caveats

List deferrals, owner decisions, unverified lanes, and invalidation conditions.
Use PL1 through PL7 for claims and explain their limits. For complete claims include capture and census fields.
Follow the public capability projection in references/audit-playbook.md when active.
For external claims give vantage, expected and observed state, and digest from a separate readback.
Recheck findings when anchors differ and retain SUPERSEDED_BY_CONCURRENT_MUTATION as a remainder.
Count total/passing attempts. Several tries without a prior budget are PROVISIONAL.
Omit Qualification when unused. Only include Terminal Marker Order after engine closure.
Keep handoffs separate. A handoff section holds only AUDIT_HANDOFF or ANDON_HANDOFF.

## Authorization Boundary

State whether commit, push, tag, release, publication, issue creation, licence,
real-home install, marketplace, or provenance was authorised or performed.

## Suggested Commit Message When No Commit Authorized

```text
<subject>
Class: B | M
Finding: <finding>
Countermeasure: <change>
Evidence: <checks>
Evidence anchor: claim:<id of a verified claim of the run>
Linkage: #<issue> | ledger-row:<id> | Andon:<id> | not-applicable
Boundaries: No commit, push, tag, release, publication, issue creation, license
choice, real-home install, marketplace claim, or provenance unless authorised.
```

Check it with `scripts/check-release.py message <file> <state.json>`.

After closure and a positive stamp, append this section outside the fence.

```text
## Terminal Marker Order
AUDIT_COMPLETE
IMPLEMENTAUDIT_RUN_COMPLETE
```
