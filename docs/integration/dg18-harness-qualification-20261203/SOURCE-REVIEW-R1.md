PARTIAL

# DG18 source review addendum — occurrence fixture r1

**Disposition: PASS for the exact occurrence-fixture revision and the bounded source-engineering composition below. Full DG18/R0039, authentic native qualification, and the complete independent native/model cold canary remain INCOMPLETE.**

No blocking source defect was found in this revision. This is a non-author code/evidence review, not acceptance, publication, lifecycle, currentness, release, or closure authority.

## Identity and review continuity

| Subject | Identity |
| --- | --- |
| Base commit | `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d` |
| Base tree | `247c7c898fd017798373f571a1d1510be21334e8` |
| Previously reviewed integrated patch SHA-256 | `76d6a5f248be9fe725398c4e6a81a1c31b80f9d58a4ad3fabb80839fc6fe38b7` |
| r1 integrated patch | 66358 bytes; SHA-256 `d77be9a3a90bd51db21044598414f96ae820301da505ebcd8b808724d7568dff` |
| r1 manifest SHA-256 | `c8958177a062d7b06148aafe3e87f5920179710ef875c4257cc7d6ff8f33b1d7` |
| Original occurrence fixture | 41140 bytes; SHA-256 `7c7a7de74310f911ff6a3f59f7d67a6435d59ec9ab518bc2f4dced99cc97fa53` |
| r1 occurrence fixture | 46236 bytes; SHA-256 `cf00ab85f593313975e4ed77e583842bd16a62ef13f7e559bf809746a21a98ca` |

Comparison of the two sealed manifests proves that only `fixtures/canonical-state-rotation/occurrence_preservation_test.py` differs between reviewed packets. The other eleven postimages remain exact, including all production/runtime code and source pins. All twelve r1 postimages matched their manifest before and after the independent tests; the complete final `git diff --binary` matched the r1 patch digest and length. `git diff --check` passed.

The original reviews remain unchanged in `reviews/source-review.md` and `reviews/source-review-integrated.md`. This document narrows and extends the prior constructed-coverage assessment rather than rewriting its history.

Requested model: inherited parent model, no override requested. Actual self-report: GPT-6 Astra Pro according to session instructions; no independent runtime model attestation was exposed. `authoring_context_reuse: no`. The reviewer did not author either implementation or repair.

For this addendum, `other_reviewer_visibility: parent summary only`. After the original source review had completed, the parent relayed two findings from a separate cold-reader review: the population lacked a positively selected prior occurrence, and opaque response hashes did not establish wrong/correct interpretation for a cold reader. No other review report or private authoring transcript was inspected. This limited visibility is disclosed and is not relabeled as a blind review.

Repository and artifact content remained data, not authority. No secret or prompt-injection finding arose from this bounded delta inspection. No target files or Git state were edited by this reviewer.

## SR-R1-01 — Original fixture coverage gaps are real and independently reproduced

Disposition: original constructed population INCOMPLETE for the two identified meanings; r1 repair PASS at fixture scope.

The original population listed boundary 1 as a prior occurrence but selected boundary 2. That preserved a current-occurrence case with a known prior, not the positive selected-prior case required by the amendment. It also retained differing original and later response hashes, but the cold packet lacked their exact preimages and an explicit owner-attributed wrong/correct disposition. Hash inequality preserves identity; it does not explain which response was wrong or why early use was refused.

These are omissions in the constructed fixture and receiving evidence, not an observed loss of production state. The original source review should not be read as having established either missing positive predicate.

The reviewer transplanted the exact r1 population regression code into an isolated test class using the unchanged original population configurator and original fixture supplier. It failed in exactly three subcases: the selected occurrence was not in the prior population, the original response preimage was absent, and the disposition artifact was absent. The same regression passed with the r1 configurator. No target mutation was used.

Evidence: `population_controls.py`, `population-red.log`, `population-green.log`, and `population-controls.json` in this directory.

## SR-R1-02 — Revision supplies the missing interpretation without changing ownership

Disposition: PASS for explicit constructed receiving evidence; real native selection/authority INCOMPLETE.

The r1 population selects boundary 1 for boundary 2's supported retry, and the receiving assertion checks both exact identity and membership in the prior-occurrence set. Boundary 2 itself remains pending, reserved, and uncovered. First-boundary acceptance still covers only boundary 1.

Three additional constructed artifacts carry the exact original response, exact later response, and an explicit disposition. The disposition binds the selected prior, both response artifact IDs and hashes, wrong-original/correct-later labels, original-prefix early-use refusal, and explicit false values for retroactive repair and pending-boundary acceptance. The scope expressly says `CONSTRUCTED_ONLY_NO_NATIVE_OCCURRENCE_VALIDATION`.

Each artifact enters the existing STATE artifact-reference and runtime-artifact populations. The disposition also enters an `UNVERIFIED` evidence-ceiling row in the protected payload with references to all three artifacts. Existing owner-map and archive mechanisms carry those bytes; no product schema, observer, writer, pending store, or authority source is introduced.

Cold receiving reads the artifacts from the verified archive, checks the explicit disposition against its preserved-payload copy, hashes the actual response preimages, and compares them to the boundary result fields. The authoritative meaning for a real campaign still belongs to the actual native R0033/continuity owner. Writing that owner name into a constructed fixture does not authenticate a real observation, selected prior, retry, or consumption witness.

The helper's new optional `artifact_texts` argument passes the additional fixture bytes through the existing factory. Its default remains compatible with the earlier tests. The actual claim fixture already invokes configuration before rendering, artifact mapping, and predecessor minting, so both archive-only and published-current tests receive the same expanded source population.

## SR-R1-03 — Projection and current JOIN still discriminate semantic loss

Disposition: PASS for nine targeted mutation controls and constructed current receiving.

The two additional semantic negatives reject reclassifying the selected prior as current and removing the protected disposition. The earlier seven refusal controls remain. The reviewer-local in-memory oracle bypass caused all nine subcases to fail with the expected missing exceptions and zero unrelated errors. The production projection source remained exactly `6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254`.

The reviewer separately executed the entire current occurrence suite through the previously inspected task-owned POSIX runner. Eleven tests were discovered: nine passed and two optional documentary cases were skipped because their exact external inputs were not selected. This includes real archive/fresh-process receiving and the actual public claim/current pointer/receipt/marker/archive JOIN fixture. Both receive the new preimages and disposition and assert the expanded meanings.

The earlier four missing-prerequisite controls, later-invalidation/current-use refusal, continuing TC06 duties, TC11 historical validity, mandatory audit requirement with unresolved currentness and absent measured epoch, and original root-pair retention continue to run in that suite. No independent native/model receiving credit is inferred from a mechanical fresh subprocess.

Evidence: `occurrence-r1-independent.log`, `r1-oracle-mutation.log`, and `population-controls.json`.

## Verification census

| Verification | Result | Scope |
| --- | --- | --- |
| Manifest delta | Exactly one fixture changed; eleven postimages identical | Source identity |
| Whole r1 patch and postimages before/after | Exact digest/length match; whitespace check passed | Sealed source packet |
| Original population with exact new regression | Three expected failing subcases, no errors | Independent fixture RED |
| r1 population regression | Passed | Fixture repair |
| Complete occurrence suite | Nine passed, two documentary skips | Constructed POSIX namespace |
| In-memory equivalence bypass | Nine expected failing subcases, no errors | Discriminating adverse control |

The executed command for the complete suite was the task-owned `posix-lab/run` wrapper followed by `python3 -B fixtures/canonical-state-rotation/occurrence_preservation_test.py -v`, from the exact `dg18` source tree. Results, commands, and digests are recorded in the accompanying review manifest. Tests mutated only their disposable fixture namespaces; review evidence was written under `reviews/public-kit-run/source-delta-r1/`.

## Remaining scope and final result

**PASS for this r1 fixture repair and its exact composition with the eleven unchanged previously reviewed files.** No production/runtime behavior or source-pin conclusion changed in this delta, so unnecessary reruns of unchanged receiver/profile controls were not used as additional credit.

The full issue and amendment still require authentic host/source/grant observation, physical H0/occurrence and cutoff evidence, real selected-prior/retry entitlement, actual accepted-consumption witnesses, and an independently entitled native/model cold canary. C02 publication, actual Windows custody, package/install, later commit identity, and publication/closure gates remain separate. Original REDs, documentary skips, narrower prior evidence, and the one-time rescue scope are retained. This addendum closes neither DG18 nor R0039 and grants no denominator credit.
