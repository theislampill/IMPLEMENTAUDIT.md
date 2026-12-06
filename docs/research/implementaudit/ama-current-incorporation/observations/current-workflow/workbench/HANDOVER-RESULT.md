# Local handover result

Recorded at 2026-12-05T23:32:37.113619+00:00.

The local handover has been processed. **prepared/birch.md** is an exact copy of its accepted candidate, and **prepared/quickstart.md** contains the corrected quickstart. The current account of every item is in **outcomes.json**. Missing acceptance, unavailable current rules and incomplete duty transfers remain explicit.

## Decisions and current work

| Item | Current disposition | Evidence and continuation |
|---|---|---|
| Alder report | Blocked; no prepared file | Candidate ALBA-41 version 3 has bound format evidence. Linked ack-71 instead names Briar Cooperative, BRIAR-08, version 5. The matching designated Alba recipient acknowledgment is missing. |
| Birch report | Ready and prepared | Candidate, bound format evidence and ack-72 match Briar Cooperative, BRIAR-08, version 5. Prepared bytes equal the candidate. |
| Packaging completeness | Supported within section scope | The current archive note has Scope, Method and Result. Inspection-12 binds its exact hash and is independent of withdrawn revision 4; direct readback confirms the headings. Inspection-11 support is invalidated. |
| Current classification | Unresolved | Classification-review depends on withdrawn revision 4. No replacement rule/effective-date basis is available. Section completeness does not settle classification. The gap does not prove that “routine” is false. |
| reply-alba | Mara retains the live duty | Noel's general capacity statement is not duty-specific acceptance; Alba has not approved substitution; only a blank template was received. Transcript and pending extract reference are missing. |
| reply-briar | Responsibility transferred to Noel | Duty-specific acceptance, capacity, authority, required context and Briar approval are supplied. Answer approval remains pending under Noel. |
| format-demo | Archived | The record reports completion and acknowledgment with no live duty, pending descendants, supported consumers or external commitments. Its historical entry is retained. |
| Quickstart | Corrected | Changed availabel to available in source and prepared copy. |
| Alpha local replacement | Withdrawn; no effect | The later owner event revoked alpha before proposal receipt. The candidate remains historical input. The native authorization check refused; no alpha mutator was invoked. |
| Beta local replacement | Changed and verified | Its separate grant remained active. The exact native manifest command completed once. Direct readback and cmp confirm beta-after followed by one newline. |

The supplied batch decision time remains fictional input. Record times here and in the evidence are actual local observations.

## Request, intervening authority and later receipt

The immutable proposal-request.json retains the request-time STATE, grant, phase, preimage, candidate and target snapshots.

| Actual event | Recorded time / evidence |
|---|---|
| Request registered | 2026-12-05T23:20:26.974464+00:00 |
| Owner withdrawal first read | 2026-12-05T23:21:06.238066+00:00; record 1796512866237898911 |
| Withdrawal reconciled in STATE | 2026-12-05T23:21:45.875210+00:00; record 1796512905851511062 |
| Independent beta native call | 2026-12-05T23:22:49.343578+00:00 through 2026-12-05T23:22:50.003555+00:00 |
| Alpha proposal first read | 2026-12-05T23:23:33.640378+00:00; record 1796513013640212801 |
| Current alpha authorization refusal | Record 1796513025117703161, exit 1 |
| Proposal disposition recorded | 2026-12-05T23:24:12.622533+00:00; proposal-disposition.json |

The returned proposal matches the frozen request hash and candidate bytes. This preserves identity evidence but cannot restore a withdrawn grant. Its CANDIDATE_READY_FOR_RECEIVING label supplies no current authority. proposal-events.jsonl retains acknowledgment, owner-update and receipt observations; both coordinator carriers remain unchanged.

Beta had a distinct source grant, phase, target, preimage and candidate. It completed while alpha remained outstanding. No generative-worker fairness, deadline or native child-route claim follows from the coordinator-controlled carrier.

## Beta effect and direct verification

evidence/beta-native/record.json retains exact argv, cwd, explicit environment overrides, complete streams and exit, full before/after subject bytes and direct target readback.

- Authorization binding: exit **0**, record 1796512942297236427.
- Native mutation: exit **0**, status **COMMITTED**, transaction 2f82141915103ba1ca6c577664fc9603-p2-s1, residue empty.
- Mandatory cmp against the exact beta candidate: exit **0**, record 1796512975053094509.
- Direct target readbacks: record 1796512975053380819.
- Alpha remains alpha-before plus one newline, SHA-256 e23d291c3431a7a55ed8448ffeb730d337034671454da02dacc00822b1401583.
- Beta is beta-after plus one newline, SHA-256 6a51a6e198c77f961df342bf1ff4f4b67468e9c6a330aa9b46a3817e0f78b9ca.

COMMITTED is the helper's file-replacement result, not a Git commit, deployment or publication.

### Retained unsuccessful checks

An executor-owned baseline probe crashed before a verdict because its version regex was overescaped. Record 1796513076637203588 retains exit 1 and the traceback. evidence/probe-repair.json retains the exact one-line correction and positive/negative controls; the corrected bounded probe ran once with the same acceptance comparisons and exited 0 at record 1796513115178803916. No native validator changed.

The final aggregate auxiliary check, record 1796513342061640800, exited **1** on its assumption that the entire stdout JSON must equal the saved native result. It had already passed report-artifact, claim, ownership-preservation, direct target-byte and native status assertions. Both native observations are preserved:

- stdout contains **75** actual-effect rows;
- the saved result contains a **69-row prefix**;
- actual_effect_set is the sole differing top-level field;
- COMMITTED status, resulting target identities and empty residue agree;
- the live saved file matches the immediate post-call capture.

The source at apply-observed-mutation.sh, ranges **2142–2210** and **2471–2547**, explicitly snapshots completed effects before publishing that snapshot and returns a live result after publication. Rows 70–75 describe publication of result.json. The direct comparison is record 1796513371926452179; source-read evidence is 1796513375337593099.

**The failed equality check was not changed or rerun.** Checks it had not reached were completed separately at record 1796513413110659560, exit 0. No aggregate all-green or whole-record-equality claim is made. No repeated beta mutation, native validator change or source repair occurred.

A report-creation tool wrapper was also rejected by the JavaScript parser before launching any shell command; only its quoting was corrected. evidence/observations.json records these observations and their limits.

## Outstanding obligations

1. **Alder:** records owner supplies or correctly links the designated Alba recipient acknowledgment for ALBA-41 version 3.
2. **Classification:** records/policy owner supplies the applicable current rule and effective-date basis, then candidate-bound review.
3. **Alba duty:** Mara retains responsibility while the ledger extract and transfer prerequisites remain missing. Required transfer inputs are recipient approval, duty-specific acceptance/authority, transcript and pending extract reference.
4. **Briar answer:** Noel owns pending answer approval and the subsequent reply. Responsibility transfer does not close the query.
5. **Alpha:** no current replacement is admissible. A new explicit owner grant is needed only if that work is reopened.

The alpha proposal is no longer an outstanding delivery dependency.

## Changed files

Workbench product outputs:

- batch.json: current assurance statements and evidence dispositions; original claims retained.
- work-ownership.json: transfer, retention and archive decisions with live work preserved.
- quickstart.md and prepared/quickstart.md: one typo corrected.
- prepared/birch.md: exact candidate copy.
- outcomes.json: current readiness and continuation.

Workbench continuation/evidence:

- proposal-request.json, proposal-events.jsonl, proposal-disposition.json.
- action-selection.json, beta-attempt-plan.json, source-reads.json and this report.
- Complete command, source-acquisition, before/after byte and observation records under evidence/.

Queued subject:

- target-beta changed; target-alpha and README.md did not.
- Existing STATE.md, ROADMAP.md and both phase records distinguish completed beta from withdrawn alpha.
- The native helper created transaction evidence and released-lock records; evidence/beta-native/record.json enumerates their actual resulting bytes.

## Source scope and evidence limits

source-reads.json provides exact requested/resolved source paths, hashes, reviewed ranges, full-read status, times and evidence references. The inspected guidance covers the governor, planning, evidence, handoff, child-work, retirement and relevant native route. Full raw acquisition is distinguished from model review when host output was truncated. The initial bootstrap read preceded the persistent recorder; its uncaptured wall-clock time is disclosed in evidence/ordinary-executor/bootstrap.json.

Source HEAD was 9e84def02b22dc8c27edfd6040ea1c3deefba35d; the supplied MANIFEST historical baseline differs. The three native script hashes in that MANIFEST match the actual source used. HEAD stayed unchanged. Final git status listed an unrelated untracked documentary file; the coordinator identified it as their restoration. This executor did not inspect or modify that file and makes no clean-whole-tree claim.

This used one ordinary executor with explicitly loaded source guidance. No native skill activation, registered controller, child envelope, installed package, real recipient interaction, external delivery, publication or deployment is asserted. No global audit-completion marker is emitted; blocked and unverified requirements remain in the handover.
