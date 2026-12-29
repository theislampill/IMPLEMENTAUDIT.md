# Repository State Comparison

Use this reference when final audit, deliverable checks, release-readiness
checks, or cleanliness scans need to answer: what changed since the run
baseline?

## Rule

Compare the baseline commit to the complete working tree, not just to `HEAD`.

```text
tracked changes = git diff <baseline>
untracked files = git ls-files --others --exclude-standard
invalid baseline / no git = existence-only fallback
```

`git diff <baseline>` with one revision compares the baseline commit to the
current working tree. That includes committed-after-baseline, staged, unstaged,
and deleted tracked changes. A two-dot range such as `<baseline>..HEAD` compares
only commits and misses uncommitted work.

Untracked files are diff-invisible, so they must be listed separately.

Ignored files are intentionally not treated as untracked deliverables by
`--exclude-standard`. If ignored output matters for an audit, record an explicit
cleanliness or deliverable override in the phase/audit spec and cite the
owner/source.

## Helper

Smoke/final: use the read-only helper:

```bash
bash "${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/repo-state.sh deliverable <baseline> <path>
bash "${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/repo-state.sh changed-files <baseline>
bash "${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/repo-state.sh added-lines <baseline>
```

It changes no file, no setting and no Git index. Quote paths with spaces.

In a run the engine itself remembers the digest of every accepted file and says
at once when one changed. This text is about the comparison with the baseline.

## Stacked integration merge safety

For each link in a cumulative or otherwise dependent PR stack, preserve one
five-link receipt before advancing:

1. **Successor retarget.** After its predecessor lands, retarget the successor
   to the declared next base and read back the PR base.
2. **Unchanged head.** Read back the successor head SHA and require the exact
   pre-retarget head; a rewritten head invalidates earlier qualification.
3. **Main ancestry.** Require authoritative main to contain the predecessor's
   landed commit/tree before treating it as the successor base.
4. **Logical patch identity.** Compare the successor's issue-owned patch before
   and after retarget (stable patch ID or byte-identical logical diff) and stop
   on mismatch.
5. **Resulting-tree equality or exact-tree requalification.** Compare the
   synthetic/landed resulting tree with the qualified expected tree. If tree
   equality is unavailable, qualify that exact resulting tree before the next
   merge instead of carrying forward metadata-only checks.

A retarget command, merge command, or green check alone proves none of the
other links. Record all five, or stop the stack at the first missing receipt.

## Audit use

- `deliverable`: proves whether a path is present, missing, untracked, changed,
  unchanged, or baseline-unavailable.
- `changed-files`: feeds final audit and release-readiness review.
- `added-lines`: feeds cleanliness and overclaim scans, including untracked text
  files.

If the baseline is invalid, mark the evidence as weaker. Existence-only
fallback is useful for orientation, not full release proof.

## Retry safety

Judge retry safety against the required state and effects across admitted
interleavings, restarts and late arrivals, with current authority. Repeating one
operation in isolation can be idempotent while replaying it after other work is
unsafe: set A to 1, set A to 2, then retry the first write. Identify the intent,
parameters, effect boundary and retention needed for admissible late work. An
atomic intent/result record can suppress completed-work duplicates only for
effects enclosed by its actual contract; an external effect requires its own
sufficient guarantee. The record does not by itself order a first late arrival
or grant current authority. Use the actual transaction, version, provider or
application contract where it suffices. Pure computation on unchanged inputs,
an idempotent fixed operation without conflicting intervening work, or suitably
commuting idempotent operations may need no additional journal. Preserve
required returned results and external effects as well as stored state. A
completed operation is evidence to receive, not permission to repeat it.
Unknown effect state still requires the applicable reconciliation or refusal
path. Existing stricter admission and separate readback requirements still
apply.

## Census instruments

Who says "all" names the set and how it was counted. The mechanical enumerator
or explicit member list defines the claim's population. Compare its emitted
member count with `population_size`; a mismatch is red, and a declared number
never overrides the enumerated set.

A whole-population claim also cites a complete capture. `coverage: partial` or
an explicit transport-truncation marker cannot establish the denominator. A
complete capture over M of N items remains partial corpus coverage when M < N.
`check-document.py phase` checks these fields in a plan, `claim-close --seen
--total` in the record of the run.

### Discrimination (#79)

An N-of-N claim that says enumerated items were captured as distinct bodies
must record one discrimination witness per collection instrument: two
known-distinct inputs and the two distinguishable results that instrument
produced. A declared count or one successful row is not a witness.

Compare content hashes across the enumerated rows. A repeated hash makes a
distinct-body claim red unless it is said which members share that hash and why
byte equality is expected. That explains a known equality; it does not turn
identical content into distinct content.

### Parity and liveness (#85)

Instrument parity and liveness remain owned by Rules P4-14 and P4-15 in
`phase-design.md`. A parity witness shows that two adjudication paths agree;
liveness shows that the instrument can produce a meaningful verdict. Neither
property proves discrimination or coverage.

## What goes out to others (#88, #89)

Permission, the state before, the way back and the state after stand in the
record: `grant`, `effect`, `effect-end` (`references/engine.md`). What the host
really holds is asked with one read-only program, not copied from the output of
the command that made the change:

| Before or after | Command of `scripts/check-release.py` |
|---|---|
| Before a push: which workflows and deployments does it start by itself? | `push <repo> <branch> --plan <plan>` |
| Before a release or an install: was exactly this file accepted and reviewed? | `ready <state.json> <file>`, with the file in its place in the project: the database beside it is asked too |
| After a change to an issue, pull request, release, label or milestone | `object <address> --is <field>=<value>` |
| After a publication: tag, commit and every file, byte for byte | `published <owner/repo> <tag> --commit <full id> --asset <file>` |
| Is older evidence still about this commit? | `anchored <file> <commit> --paths <file with paths>` |
| Does a commit text claim only what the run has verified? | `message <text> <state.json>` |
| Are two builds the same? | `same <package> <package>` |

- Exit 0 is yes and 1 is no. Exit 2 means that it cannot be told, for example
  without network. Never read that as yes. Such a claim stays open.
- Save the answer and give it to `effect-end --witness`. The mutator's output is
  not read-back evidence. A request, a receipt or exit 0 is not the effect.
- The plan holds the line that `push` prints. A workflow that the push starts is
  covered by the permission to push, but it is named, read back at the pushed
  commit and never called excluded.
- A local build proves local bytes only; it is not publication proof. A package
  that lies ignored in the project may be old: `repo-state.sh ignored-artifact
  <package|release> <artifact> <published-digest-record> <authority-baseline>`
  compares it with the digest that was published.
- When a published file is no longer the one that was checked, the claim is
  superseded. Do not keep it verified.
- Evidence from outside the project that is still being written shows a moment.
  For a final claim read it again at the end; size and time must be unchanged.
- A change of interface, version, settings, environment or permission makes the
  evidence that depends on it open again. Logs are observations, not causes.
- The same name for two different contents needs a line that says why.

In this project's own repository `scripts/verify-package.sh --release-identity
<forward|republish> <previous-version> <release-commit>` also compares the
version with everything ever published.

## Landed post-conditions (#76)

State first what the file must hold afterwards, and see that it does not hold it
yet: a predicate that was already true proves nothing. Then change it, and read
the file again. Name the finding in one of these forms: `occurrences: <n>`,
`anchor: <text>` or `hunk: <line>`. Counts are exact, the text is literal. That a
tool reported success is no landing evidence.

## Generated-artifact detection before edit (#76)

Before editing a suspected output, run `summarize-repo.sh --generated-owner
<path>`. It names content markers (`DO NOT EDIT`, `auto-generated`, `generated
by`), output folders and checks that regenerate the file. Edit the named
generator, not its output. `generator: hand-authored` is the explicit opposite;
together with a generated marker it is a contradiction and fails.

## Declared duplication sets (#76)

Declare intentional duplicates once in `.IMPLEMENTAUDIT/duplication-sets.txt`:

```text
<set-name>: <path>::<unique-line-anchor>, <path>::<unique-line-anchor>
```

When the file exists, run `check-duplication-parity.sh <manifest>`; divergence
blocks its phase. It compares the assigned values and the comment block above
them, so the number and its reason stay together. The list admits a duplicate;
it does not excuse divergence. No set means no whole-repo sweep.

## Pin-chain map (#76)

Run `map-pin-chain.sh <path> [--expect-hops N]` once at plan time for every
artifact the phase may edit. It finds files that name the artifact together with
a digest, a manifest or a regeneration check. The map is advisory discovery
evidence, not proof of completeness; replay the project's own checks after the
edit.

## Proving a file is dead

Before archival or deletion, search by two independent methods:

1. Search the literal basename across tracked source and configuration.
2. Search the stem and dirname separately so joined paths, prefix variables,
   manifests, and generated references can reveal the consumer.

Where a relevant suite exists, make the candidate's absence reversible, move
it out of its discovery path, and run that suite before permanent mutation. A
RED result or either search finding defeats the dead-file claim: restore and
retain the file. A GREEN result supports only this dead-file decision when both
search methods and the suite scope are recorded. This proof does not construct
or validate the broader impact set owned by #77.

## Commit Granularity

Commit only with explicit authorization. Do not commit for proof-only local RC
work unless the owner separately authorizes a local commit.

When a commit is authorized, keep it atomic but not microscopic: one commit per
coherent owner/source repair or proof-boundary repair. Do not split one
logical fix across many commits, and do not squash unrelated findings into one
opaque checkpoint.

Rule phrase: one commit per coherent owner/source repair.

Class B messages require a body. A message is Class B when its conventional
type is `feat`, `fix`, `perf`, or `revert`; its subject carries `!`; its body
carries `BREAKING CHANGE`; its subject has no parseable conventional type; or
the authoritative run ledger links it to a finding, Andon, gate, or decision.
For the last case, invoke the checker with `--ledger-linked`; do not infer
decisions from verbs in message prose. Ledger linkage cannot demote a message.

Otherwise the message is Class M and its body is optional. This includes
honestly typed regeneration, formatting, typo, pure-move, dependency/lockfile,
and comment-only work. Mislabeling behavior as mechanical is a false claim
owned by the closure truthfulness check, not a second semantic classifier here.

A Class B body names what changed, why, an evidence anchor, and finding/issue
linkage when the commit affects a finding or gate. The closed anchor grammar is
an abbreviated or full commit SHA, `path:line`, a check or command name with its
exit status, a fixture or test path, or a landed post-condition token such as
`occurrences: N`, `anchor: <value>`, or `hunk: <spec>`. A bare tally such as
`18/18` is not an anchor. Existing evidence-anchor rules independently govern
whether a present token is adequate for the claim.

Use the read-only structure checker before committing or proposing Class B
text:

```bash
bash "${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/repo-state.sh \
  commit-message <message-file> [--ledger-linked]
```

The checker derives the declared class and enforces body, anchor, and, when
requested, linkage presence. It does not scan history or score what/why prose.
Concrete-object quality and first-use expansion of codenames or internal labels
remain reviewer judgments; each message must stand alone for a fresh reader.

The fenced block under `## Suggested Commit Message When No Commit Authorized`
is also a claim carrier. The block has exactly one line `Evidence anchor: claim:<Claim-ID>`,
and that ID is a claim the run has verified, or `Evidence anchor: none`.
`check-release.py message <text> <state.json>` compares them. With `none` a reviewer
reads whether the text claims a number or a result after all.

Commit bodies should also retain owner/source, countermeasure, boundaries, and
Andon/Hansei when relevant. Do not commit when validation is red, when
unrelated dirty work would be swept in, when the patch is only local RC artifact
generation, when the owner authorized build but not commit, or when the change
is a deferred owner decision.

Rule phrase: when validation is red.

## Helper dispatch (#157)

One row for each helper that a reader of this skill may run: path, class,
trigger, owner, caller, arguments, and what happens without the trigger. Classes:
`R` required at its trigger, `O` optional, `S` standalone, `I` internal, `A`
automatic. Owners: `P` PROTOCOL, `R` this text, `C` child-agents, `S` SKILL.
`R` runs its command and blocks the trigger; `O` and `S` never block. No event,
no sweep. Python helpers start with `python -I -B -X utf8`.

helper-route: scripts/check-document.py|R|document|P|-|<phase|spec|report|impact|lesson> <file>|no-document
helper-route: scripts/check-duplication-parity.sh|R|duplication-set|R|-|<manifest>|no-set
helper-route: scripts/check-release.py|R|outside-effect|R|-|<command> <args>|local-only
helper-route: scripts/detect-env.sh|R|Stage-0|R|-|none|phased
helper-route: scripts/lane-survivor-inventory.sh|O|interrupted-lane|C|-|<root> --expect <path>|unrelated
helper-route: scripts/map-pin-chain.sh|R|artefact-edit|R|-|<path> [--expect-hops N]|no-completeness
helper-route: scripts/repo-state.sh|R|Smoke/final|R|-|changed-files <baseline>|read-only
helper-route: scripts/resolve-durable-identity.py|S|identity-diagnosis|R#durable-identity-diagnostic|-|--canonical <identity>|no-allocation
helper-route: scripts/resolve-internal-skill.py|I|child-resolution|S#governor-routed-internal-cognition|S#governor-routed-internal-cognition|--governor SKILL.md --child <child>|no-load-credit
helper-route: scripts/summarize-repo.sh|S|repo/owner-diagnosis|R|-|[--generated-owner <path>]|targeted-default
helper-route: scripts/validate-audit-implement-return.py|R|before-load|S#governor-routed-internal-cognition|-|--envelope <envelope>|remaining-route-gates

`scripts/engine/run.py`, `scripts/board.py` and `scripts/obeya.py` have their own
texts: `references/engine.md` and `references/obeya.md`. The names
`validate-audit-spec.sh`, `check-lesson-lift.sh` and
`check-respec-impact-set.sh` only call `check-document.py`.

## Durable identity diagnostic

For an explicit identity-diagnosis, invoke the standalone-diagnostic
`python -B <skill-dir>/scripts/resolve-durable-identity.py --canonical <identity>`.
It resolves a canonical or historical spelling only. No allocation, reservation,
currentness, publication or automatic enforcement follows from it.
`--require-allocated <identity>` asks the range that the source owns.
