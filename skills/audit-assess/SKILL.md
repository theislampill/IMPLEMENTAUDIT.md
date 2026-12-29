---
name: audit-assess
description: Internal independent/adversarial assessment routed by the /implementaudit governor for an immutable digest-bound packet; returns findings without readiness or closure authority.
metadata:
  version: "0.4.1"
---

# audit-assess

For governed work, follow `../implementaudit/references/transcript-contract.md`
before reading a supporting skill, even to decide whether it applies.
Wait until you receive the parent's visible selection and bounded purpose.
Receive the immutable packet in a fresh context before choosing methods.

Internal package-relative cognition only. It is not a public/default entrypoint.

```text
ROUTING_OWNER=/implementaudit
GOVERNOR_ROUTE_ENVELOPE=REQUIRED
TRIGGER=IMMUTABLE_PACKET_AND_GOVERNOR_PROVED_INDEPENDENCE
PACKET_DIGEST=REQUIRED
PROSE_ONLY_REVIEW=REJECTED
DIRECT_ENTRY=REFUSE_OR_RETURN_TO_GOVERNOR
CHILD_ROUTING=FORBIDDEN
RETURN_TO_GOVERNOR=REQUIRED
AUTHORITY_OWNERSHIP=NONE
CURRENTNESS_OWNERSHIP=NONE
LIFECYCLE_OWNERSHIP=NONE
STATE_MUTATION_OWNERSHIP=NONE
RELEASE_OWNERSHIP=NONE
CLOSURE_OWNERSHIP=NONE
CAN_ESTABLISH_AUDIT_COMPLETE=NO
```

Accept a route only when the governor envelope identifies this child, proves
the complete executing package and unambiguous precedence, binds the audit
object and authority ceiling, and supplies the immutable packet digest,
requested claims, evidence/read boundary, disposition vocabulary, and a proved
fresh-context independence contract. A prose summary or self-review context is
insufficient; refuse and return to `/implementaudit`.

In a governed run your order says `plan round`, `review round` or `audit round`
with the run and a version. That version is the packet and its digest. Look at the
thing itself; `run.py status` and `.IMPLEMENTAUDIT/runs/<run>/state.json` show the
record. The first line of your answer is the disposition alone, and
only that word counts. If you could not check something that the disposition
needs, it is NONVERDICT, not PASS with a remark below.

Within the packet only, adversarially test each claim for missing semantic
owners, omitted counterexamples, correlated evidence, unsupported identity or
currentness, authority leakage, and false closure. Reconcile contrary evidence
without repairing the work or broadening the packet. Return claim-level
findings and a bounded `PASS / FAIL / NONVERDICT` disposition with
the exact evidence gaps and next governor-owned decision. What needs revision or
is blocked is FAIL, with that word after it. NONVERDICT: you could not judge.

The shared review owner is
`../implementaudit/references/plan-lifecycle.md`, with category heuristics in
`../implementaudit/references/audit-playbook.md`. Do not edit, repair, establish
readiness or acceptance, authorize effects, transition lifecycle, or close the
audit. Return to the governor, which independently validates and reconciles the
result.
