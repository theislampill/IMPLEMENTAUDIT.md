# Final Report Template

Use for a terminal response or tracked handoff; never outrun evidence. Check it
with `scripts/check-document.py report <file>`.

## Verdict

State one verdict: proven, proven with deferrals, blocked, or unverified.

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

Give every capability/parity/surpass claim a PL1-PL7 proof level and evidence
basis (`docs/audits/RETENTION.md` in the source repo, when it is at hand). Command properties are
`structural` / `behavioral` / `provenance`; verdict wording below PL6 states its
limit. Full/N-of-N claims add `coverage: full`, `capture`,
`population_definition`, `population_size`, `examined_count`, and mechanical or
explicit-list `enumeration_source`; partial capture cannot set the denominator.

| Claim | Scope | Proof level | Evidence basis | Freshness | Upgrade condition |
|---|---|---|---|---|---|

## Public Capability Projection (when activated)

When activated, reuse `references/audit-playbook.md` §Public capability
projection:

| Topic | Audience/job | Authority and placements | Abstraction/route | Current-state transition | Evidence |
|---|---|---|---|---|---|

Private source-only changes need no row.

For a verified `api`, `user-visible` or `publication` claim name what was looked at
afterwards, from where, the expected and the observed value, and the digest of the
file. Readback, not the output of the changing command, establishes state
(`scripts/check-release.py`; `references/repo-state-comparison.md`).

For a terminal qualification state:

- the full commit id at `AUDIT_START` and at `AUDIT_VERIFY`. When they differ, each
  finding is judged again on the later one. A finding whose object somebody else
  changed meanwhile is `SUPERSEDED_BY_CONCURRENT_MUTATION` and stays a remainder.
- `equivalent_config_attempts: <N_total>/<N_passing>`: all tries of the same
  configuration, also the failed ones.
- `stochasticity_budget: <N>|none` and where it was written before the first try.
- `terminal_qualification: QUALIFIED|PROVISIONAL`. Several tries without a budget
  written beforehand are `PROVISIONAL`; an ordinary `1/1` is `QUALIFIED`.

## Remaining Caveats

List deferrals, owner decisions, unverified lanes, and invalidation conditions.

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

## Terminal Marker Order

For skill-governed runtime sessions, `AUDIT_COMPLETE` must appear before
`IMPLEMENTAUDIT_RUN_COMPLETE`. Do not print completion markers with
`AUDIT_HANDOFF` or `ANDON_HANDOFF`.
