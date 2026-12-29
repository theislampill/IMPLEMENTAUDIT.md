# Child-Agent Report

Role:
Task / parent chain:

Reviewer attestation:
- reviewer_identity: <host-visible reviewer or task identity>
- requested_model: <requested model>
- actual_model: <model that actually ran>
- authoring_context_reuse: yes | no
- other_reviewer_output_seen: yes | no
- base_sha: <full lowercase 40-hex SHA>
- head_sha: <full lowercase 40-hex SHA>

Required when a cold-review disposition cites this report.

Read-only confirmation:

Scope:

Report state: PARTIAL | FINAL | interrupted-partial

Verdict:

Owned resources:

- Pre-declare browser tabs, containers, listeners, temp roots, worktrees, and
  similar external resources here before acquisition.
- On interruption, preserve an enumerable present / absent / partial / cleaned
  / unknown residue classification.

Successor review (when a predecessor ended without a verdict):

- predecessor and why it ended (for example interruption, rate limit, refusal of
  the provider), and whether the same packet would end the same way again:
- what this packet has changed: narrower scope / other technique / evidence by
  reference / nothing. The same packet is not sent twice after a refusal that
  comes from its content.
- provisional findings carried over, each marked `provisional` until it was
  reproduced here. The predecessor's missing verdict is never read as one.

First line of the answer to the governor, one word alone: PASS, FAIL or NONVERDICT (cannot judge),
then one line for each criterion.

Files inspected:

Commands run:

Andon registration check:

- Required gate failures, hangs, timeouts, shell errors, substitute reruns, and
  replaced evidence were checked for Andons in the record before closure.
- If this verifier previously missed that invariant, the prior report is marked
  superseded for release proof and this report is the rerun evidence.

## Findings table

Append findings as they are produced. Replace `Report state: PARTIAL` only when
the authorized terminal report exists. `interrupted-partial` rows remain
provisional until independently reproduced and do not consume a substantive
verdict.

| Status | Finding title | Category | Evidence | Impact | Effort | Risk | Confidence | Fix sketch / implementation route | Owner/source | Verification | Rejected/deferred rationale | Remaining risk | Route | Countermeasure | Owner decision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

## Required patches

- TBD

## Required fixtures / canaries

- TBD

## What closes

- TBD

## What remains

- TBD

## Next smallest safe action

- TBD

## Evidence boundary

- This report is review evidence only.
- It does not authorize edits, commits, pushes, installs, indexing, exports,
  releases, publication, provenance, or AGENTS.md changes.
- The main `/implementaudit` agent must inspect live files and record actionable
  gaps as an `item` or a `task` before patching.

## AGENTS_UPDATE_DECISION input

Durable repo-local rule suggested:

Nearest AGENTS scope:

Reason:

Evidence location:
