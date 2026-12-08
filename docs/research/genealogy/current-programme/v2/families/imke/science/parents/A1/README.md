# A1 / L1 — Information Science & Management

This is the complete proposed public scientific edition of the A1 author research subject at its declared evidence limits, with independent scientific receiving pending. Read the [complete research report](A1-Information-Science-Research-Report.md) for the substantive study, not only this entry point.

## Scientific population

| Register field | Count |
|---|---:|
| `canonical_claims` | 42 |
| `candidate_history` | 76 |
| `source_records` | 97 |
| `attributes` | 56 |
| `predicates` | 42 |
| `profiles` | 23 |
| `eligible_unordered_pairs` | 630 |
| `directed_pairs` | 1260 |
| `semantic_blocks` | 387 |


The current direction partition is 1227 conditional material relations, 33 scoped negatives, zero unresolved-after-examination classifications and zero unexamined slots. Scientific unknowns remain within the records. Source records are work/version/access entries, not independent studies or full-text readings.

## Recovery routes

- Commission recovery map: [COMMISSION-COVERAGE.md](research/integration/COMMISSION-COVERAGE.md).
- Full narrative: [A1-Information-Science-Research-Report.md](A1-Information-Science-Research-Report.md).
- Complete identities: [CANONICAL-CLAIMS.json](research/integration/CANONICAL-CLAIMS.json); original candidate histories remain linked from [CANDIDATE-INDEX.json](research/integration/CANDIDATE-INDEX.json).
- Evaluation meaning: [SHARED-SEMANTICS.md](research/integration/SHARED-SEMANTICS.md) and [SEMANTICS-INDEX.json](research/integration/SEMANTICS-INDEX.json).
- All directional relationships: [PAIR-COVERAGE.md](research/integration/PAIR-COVERAGE.md), [PAIR-LEDGER.json](research/integration/PAIR-LEDGER.json), [PAIR-BLOCKS.json](research/integration/PAIR-BLOCKS.json) and [PAIR-INDEX.csv](research/integration/PAIR-INDEX.csv).
- Exact source versions/access: [PRIMARY-SOURCE-ACCESS.md](research/integration/PRIMARY-SOURCE-ACCESS.md) and [SOURCE-INDEX.json](research/integration/SOURCE-INDEX.json).
- Actual investigation/stopping: each constituent's search/coverage/genealogy records and [COVERAGE-AND-INQUIRY.json](research/integration/COVERAGE-AND-INQUIRY.json).
- Compositions and alternatives: [INTERNAL-SYNTHESIS.md](research/integration/INTERNAL-SYNTHESIS.md), [CONFIGURATIONS.json](research/integration/CONFIGURATIONS.json) and [NOVELTY-AND-FAILED-HYPOTHESES.json](research/integration/NOVELTY-AND-FAILED-HYPOTHESES.json).
- Evidence and limitations: [METHOD-AND-FINDINGS.md](research/probes/METHOD-AND-FINDINGS.md), all included probe inputs/code/results and [COLD-OBSERVATIONS.json](research/probes/COLD-OBSERVATIONS.json).
- Corrected findings: [AUTHOR-DISPOSITIONS.json](research/integration/AUTHOR-DISPOSITIONS.json) and the originating before/after correction histories.
- Three-column receiving content: [DOCUMENTATION-DISPOSITIONS.json](research/integration/DOCUMENTATION-DISPOSITIONS.json), [OPERATIVE-INTAKE.json](research/integration/OPERATIVE-INTAKE.json), [S-HANDOFF.json](research/integration/S-HANDOFF.json) and the outer handback.

## Check the received subject

Python3 standard library is sufficient:

```bash
python validate_packet.py --root . --self-test
python research/integration/lookup_pair.py CI-03 DB-15
```

The validator checks identity, references, semantic status distinctions, exact directed coverage, summary consistency and manifest bytes. Corrupted-copy controls are performed in disposable directories. This is not a proof of scholarly accuracy, empirical efficacy, legal clearance or independent qualification.

To replay finite probes, use a disposable working copy because some scripts overwrite their adjacent result records:

```bash
python research/database/probes.py
python research/retrieval/probe_ir.py
python research/probes/run_discriminators.py
```

These scripts use fixed original data and do not call a model or the network. Cold receiving observations are separate recorded historical events; new model runs need fresh contexts and can differ. Older component validation receipts and embedded input hashes identify the original author inputs at their recorded time; the edition's own SCIENCE-MANIFEST is the authority for its current bytes. Authoring generators are working utilities and must not be used to overwrite a frozen edition.

## Status

D's v1 material findings have been received and the author continuation is completed. The two terminal nonauthor judgments on this corrected subject and final public fidelity/source-safety receiving remain pending. A bounded fresh consistency check is supporting evidence, not either terminal function. No publication, production modification, native qualification, accepting act or closure is asserted. A later material correction creates a new exact subject and affected review. No source work is reproduced in full.


## Public edition boundary

This is a full scientific draft for receiving, not a publication event. The complete constituent studies, synthesis, claims, sources/access ceilings, candidate histories, cases, original deterministic instruments, directional judgments and negative findings are included. Private programme instructions, exact private diagnostic snapshots, raw private-context messages and cached third-party source works are outside this edition.

Historical references to `research/probes/COLD-RESULTS.json` retain the identity of the withheld raw record. The separately available [COLD-OBSERVATIONS.json](research/probes/COLD-OBSERVATIONS.json) contains author-derived observations. Their different paths and hashes are preserved; one is not relabeled as the other.

See [PUBLIC-SOURCE-LIMITS.md](PUBLIC-SOURCE-LIMITS.md) and [PUBLIC-CORRESPONDENCE.json](PUBLIC-CORRESPONDENCE.json). The latter binds the author manifest and the file-level projection; its author-side paths are relative to the private author package, while this edition's own manifest is local. No redistribution licence for third-party sources is invented. Bounded diagnostic reports describe historical inputs; where their original snapshot paths are not included here, those are historical private-receiving locators, not missing public scientific premises. Final independent scientific/public receiving remains pending.
