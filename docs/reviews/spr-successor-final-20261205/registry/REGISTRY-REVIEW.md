# Independent SPR filing, numbering and qualification review

Reviewer: `/root/registry_qualification` · 5 December 2026.

## Disposition and authority

**PASS — bounded source corrections and focused qualification at the exact reviewed working delta.** Initial filing f0 was NEEDS_REVISION. Both actual native-gate defects have now been repaired and passed their applicable focused checks; maintained repository navigation has been repaired. The corrected PR333 body also matches its supplied publication/readback evidence. The correction still requires its own canonical source/package occurrence on the final committed tree. This PASS is not a claim that that remaining canonical gate has run or passed.

This is a non-author engineering review, not an entitled SPR acceptance, integration authorization, issue closure, declaration that #308 is safe to delete, or observation that deletion occurred. The commissioning owner reserves all three final SPR accepting decisions, integration authorization and closures under issue #339, comment 7441470625. Another reviewer owns complete lossless relocation; another owns the complete scientific/implementation acceptance assessment.

## Exact subjects and evidence

The preserved product is commit `99658af477e2e17206f9fa044edaa20f4aa21a3b`, tree `89b757ad045f5bd5c52c9b388f786b5fd4460ce2`. The initial filing correction is `f0ea4d3bd11fa3cf8fe676d9a0373327ebfeb458`, tree `6dbb9629c48f57e417b1588493a91706d7a30c28`. It has 128 changed paths: mostly new historical/receiving custody, plus the tracker register, two packaged identity sources, the repo-only identity checker and its existing test.

The first five-file successor working diff has SHA-256 `8c5fc399c7afda11e1f09d54215ac0ed4efe98ac5988f1cb2d710e70a91515e9`; it was unchanged across the recorded focused tests. `successor/subject-before.json`, `subject-after.json`, `reviewed-working-diff.patch` and the individual literal-output logs bind that occurrence. The final six-file repaired working diff has SHA-256 `97c4462c90004b61dfc72df68c89057982aa7c6578f09840c1848a1a048fd7ad`, based on the same f0 commit. `helper-repaired-subject-before.json`, `helper-repaired-subject-after.json`, `helper-repaired-working-diff.patch` and `helper-repaired-results.json` bind the helper repair and its results. All operative input hashes and the tracked diff remained unchanged across its check and test. Final commit/tree publication receiving remains the root executor’s next boundary.

`initial-assessment.json` records the immutable input hashes, recovered GitHub snapshot hashes, initial findings and initial command results. Repository instructions were read in AGENTS.md and CONTRIBUTING.md; the identity owner, resolver, maintained-source checker, work-order admission owner/consumer and helper reachability route were inspected. GitHub observations here are the complete supplied recovery snapshots plus the root’s later `EXTERNAL-REFERENCE-CORRECTION-READBACK.json` and intended-body packet. I compared their complete relevant bodies; I did not independently issue another network fetch. Independent fresh external-state receiving remains with the filing reviewer. No tracked-source edits, commits, pushes, GitHub posts, workflow launches or full canonical run were performed by this reviewer.

## Numbering and allocation result

The actual tracker register has 70 records, 70 unique identifiers, 70 unique ordinals and 70 unique maintained issue carriers. Its high-water ordinal is 72, with exactly the preserved gaps 62 and 66, corresponding to R003E and R0042. R0049 is the correct next unreserved candidate. The complete pre-filing census records 67 unique allocated identities and separately acknowledges both the clean SSD replacement and pending historical physical issue308; the three SPR filings extend that population consecutively.

| Identity | Current maintained issue | Meaning |
|---|---:|---|
| R002D |336|Existing SSD-L1 identity; replacement carrier, no new allocation|
| R0046 |337|New SPR-L1 System Identification constituent|
| R0047 |338|New SPR-L2 Programming Language Theory constituent|
| R0048 |339|New SPR-L3 Requirements Engineering constituent and shared documentary custody|
| R003E / R0042 |None|Explicitly unallocated gaps|
| R0049 |None|Next unreserved candidate, not a current allocation|

A direct discriminator compared resolver results for every ordinal1–73 with the exact 70-record set; all agreed. The resolver rejects both gaps and the future candidate, accepts the published allocations and retains the no-allocation/run-local continuity boundary. The unchanged work-order admission test passes using the live successor. Its ordinary fixture logic derives the successor dynamically.

Only two of the 70 shipping skill sources differ between frozen 99658 and filing f0: `references/identity-namespaces.json` and `scripts/resolve-durable-identity.py`. The four SPR semantic owner references and all other skill sources remain byte-identical. The helper remains a documented standalone diagnostic at `repo-state-comparison.md`'s Durable identity diagnostic section; formatting or validating an identity supplies no publication, allocation, currentness or acceptance authority.

## Findings and repairs

**REG-01 — Required identity gate fails on correctly documented gaps.** At initial f0, `tests/durable-identity-contract.test.sh` completed 46/46 documentary controls but exited 1 because the scanner rejected CURRENT.json lines 22, 26 and 668. The two `unallocated_gaps` entries used the neutral field name `identity`, and the summary lacked same-line unallocated qualification. The root renamed those two new repo-only fields to `unallocated_identity`, clarified the summary, and extended the existing allocated-positive test list through R0048. No code consumes the former field name; the runtime consumes the separate canonical `unallocated_ordinals` field. This preserves the scanner's existing rules and the negative controls. The successor test passes, including46/46 controls and the real repository scan. Original failure log SHA-256: `8ef7909d179d060537740fd883622334241cdc322f00b6a0926d3ee93f47614b`. Repaired result: `55cccf3df0d2eeb6982827876e22f20df622d12a0ef1053083d38f0103d37d8e`.

**REG-02 — Required helper reachability gate still expects R003B to be unallocated.** The real projected helper returns R003B successfully, as the reconciled registry requires. `scripts/check-helper-reachability.sh` lines 757–760 still use the old boundary and fail its executable route probe. The root’s repair reads `next_unreserved_candidate` from the actual extracted projection registry, adds the three newly allocated positives, and retains R003E/R0042/next-candidate/G0001 refusal controls. It does not alter subprocess timeout/output limits, evaluator authority or package provenance. The failure was source-bound, not a native host limitation. The repaired checker exits 0 for 31/31 helpers, 27/27 modes and both projections; its existing regression test exits 0 with the 43 successor controls and 7/7 custody/projection controls retained. Checker log SHA-256: `fb01b4ab96e5ce0dc2ef51bbc78963eadc27bfd504ca465936a894defdf12a60`; test log: `b0a830661cba16913fd63554796bb881d63a5cae28df87be65e2a9bc464e1c4c`. Log SHA-256: `23ee5f1f9ba0216100e81f9a9b092d6353cc2588ff059271b66cbcdfd36f3287`. No other stale current R003B boundary expectation was found in the inspected active scripts/tests.

**REF-01 — Maintained source discovery depends on the polluted issue.** Initial portal line 26 and current SOURCES.md line 13 directly linked governing comment 7421841887 on #308; the SPR execution README lines 3, 20, 22 and 28 used #308 as the current SPR owner/index. The root's successor replaces the public links with the exact archived governing body at immutable 9c7 and routes the README through #337–339, the qualified 99658 occurrence, the actual terminal review, the relocation manifest and owner reservation. The archived target exists at that exact commit: 60,420 bytes, SHA-256 `7cf527239c3c2915d9e9ed2c1516348cccaf6ffb8cfdb58a2b230cf778782861`, with the relevant section preserved. The generated portal gate passes 67 pages/67 HTML files. Dated source observations and the 148 synthesis source locators remain unchanged, with the relocation manifest supplying current discovery.

**REF-02 — PR333's received current body is stale.** The supplied body still calls R0046–48 proposed/unallocated, says the proper URLs will be added later, and retains an earlier executor accepting delegation. Actual filings and owner reservation 7441470625 supersede these statements. The root’s supplied corrected-body readback at 2026-12-05T17:07:09Z resolves these exact statements, adds the three actual proper URLs and current owner reservation, and retains the frozen 99658 head/0fd base/open-draft state. Its entire 14,894-byte body equals the intended correction, SHA-256 `48e49085606ac3763794e659c6b34ef0c1b0dc0b72351db007bb77c196a311b3`. Prior body custody is preserved in the correction packet. This is independent comparison of the supplied publication evidence, not a new independent network GET or an external mutation by this reviewer.

The register's initial filing body hashes and `state_at_receiving` fields remain historical receiving values: they are not the later reservation-amended body hashes or current #336 closure state. Final delivery must bind fresh issue bodies/states in its final receiving record rather than relabel those older hashes as current postimages.

## Focused qualification and the shortest remaining route

Whitespace; AGENTS and skill bootstrap check/test pairs; dogfood bootstrap check/test; validation registry; repaired durable identity test; and generated portal validation passed in the recorded successor. The work-order admission PASS is reused because its canonical registry, test and owner inputs are unchanged. It reports 26/26 base fixtures, 46/46 convergence controls and the admission/model-cell contract results; these are fixture populations, not scientific trials.

The first helper attempt correctly rejected an untracked `.pyc` created by this reviewer's direct module-import probe. Only that exact reviewer-generated byproduct was removed, and the refusal/cleanup receipt is preserved. The clean retry then exposed REG-02. The helper test was held until that source defect was repaired; the repaired checker and existing test then both passed. Subsequent test runners set `PYTHONDONTWRITEBYTECODE=1`. No expected refusal was converted into successful native qualification.

The repository genuinely requires a new canonical occurrence for this correction. AGENTS.md's Validation Map says package/runtime changes require focused gates followed by `bash scripts/verify-package.sh`. CONTRIBUTING.md's shipped-helper rule requires helper reachability check/test; its runtime/package rule explicitly requires the canonical full source/package gate. The packaged registry and resolver changed, so the existing 99658 run cannot qualify their new bytes.

The shortest route is:

1. The actual focused defects are now repaired and verified; preserve the successful focused evidence where inputs remain unchanged.
2. Freeze the final correction source/commit, receive its diff and exact package/source identity, and publish the separately authorized correction branch/draft PR without moving PR333's frozen head.
3. Let that ordinary pull request trigger the existing validate workflow once. The workflow triggers pull_request and main pushes; ordinary correction-branch push alone does not start it. No manual duplicate canonical campaign is necessary.
4. Receive the actual synthetic checkout, tree/parents, complete job/log, terminal status, final policy observation and inner limits. Obtain independent successor receiving before declaring the correction canonically qualified.
5. Present exact current product and correction subjects, publication/reference receiving and remaining owner decisions. Integration authorization, SPR accepting decisions, closures and owner deletion remain separate.

The existing 99658 canonical 47519602657 and prior 47513282963 retain their original subjects, success and inner limitations. The prior independent terminal report explicitly excludes later registry changes. Repeating unchanged nine-dossier responses, scientific campaigns, original qualification or unsupported native controller prerequisites would resolve no new uncertainty. The new canonical route already owns its package/copy/portal obligations; separate duplicate broad runs are unwarranted.

## Limits

This report does not independently replay every historical canonical test, certify full relocation losslessness, accept any SPR constituent, make an installed/host-discovery or operational-benefit claim, or authorize integration. The preserved original failures, expected refusals, platform/provider/private-input limits, L1 missing original final proof set and 19 unresolved synthesis hypotheses retain their actual scopes.

## Final focused evidence register

| Command | Result | Evidence |
|---|---|---|
| `git diff --check` | Exit 0 | `01-whitespace.log` / SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `bash scripts/check-agents-bootstrap-budget.sh` | Exit 0 | `02-agents-check.log` / SHA-256 `c47e8d989e268a15722e91902f9a1b4c85d1f391f6fa5b8ee3af306dc0c46a72` |
| `bash tests/agents-bootstrap-budget.test.sh` | Exit 0 | `03-agents-test.log` / SHA-256 `52559a72e7023b8c77aa3077690befb2d4b799ec3cbf5bc9bfc1293e77231b2a` |
| `bash scripts/check-skill-bootstrap-budget.sh` | Exit 0 | `04-skill-check.log` / SHA-256 `ac486e78737aac90a7c083939a7d5966bd292bc509e03a31ab756aa8ddf3f758` |
| `bash tests/skill-bootstrap-budget.test.sh` | Exit 0 | `05-skill-test.log` / SHA-256 `c0e4d78d98aacc041a87122dc247452c6bd7eb5a2ea6d788b756cd66fd363715` |
| `bash scripts/check-dogfood-bootstrap-contract.sh` | Exit 0 | `06-dogfood-check.log` / SHA-256 `0a43a526728949dfcfca575ad03ddcde324d16bc923e7d8feb21303de46553db` |
| `bash tests/dogfood-bootstrap-contract.test.sh` | Exit 0 | `07-dogfood-test.log` / SHA-256 `5f5f1be79c6112bd1d5cd391e8865a69eeed8ad897454bc35a907b6b26626d2a` |
| `bash scripts/check-validation-registry.sh` | Exit 0 | `08-validation-registry.log` / SHA-256 `24b5f738dfcc8594600e8154b70fb855e15729848f497dc311413a02af59c88e` |
| `bash tests/durable-identity-contract.test.sh` | Exit 0 | `09-durable-identity.log` / SHA-256 `55cccf3df0d2eeb6982827876e22f20df622d12a0ef1053083d38f0103d37d8e` |
| `bash scripts/verify-docs-portal.sh` | Exit 0 | `12-docs-portal.log` / SHA-256 `dcae9a4081b328d6f2b7193e48a8512a610eb59512036db92520c641b2549d03` |
| `bash scripts/check-helper-reachability.sh` | Exit 0 | `15-helper-check-repaired.log` / SHA-256 `fb01b4ab96e5ce0dc2ef51bbc78963eadc27bfd504ca465936a894defdf12a60` |
| `bash tests/helper-reachability.test.sh` | Exit 0 | `16-helper-test.log` / SHA-256 `b0a830661cba16913fd63554796bb881d63a5cae28df87be65e2a9bc464e1c4c` |
| `bash tests/issue-ready-work-orders.test.sh` | Prior PASS explicitly reused; inputs unchanged | `02-issue-ready-work-orders.test.sh.log` / SHA-256 `ce751ac140f5bf32919ecec0b79ad19e97aafa614b01714a2a867021f6c7e91e` |

The complete literal logs and individual command metadata live beside this report under `successor/`; initial failures remain at their separate filenames. The final ledger includes 12 successful new focused command occurrences plus the unchanged work-order test PASS reused from the initial assessment. No full canonical verifier, scientific/model campaign, real-home installation, merge, deletion or closure was run by this reviewer.
