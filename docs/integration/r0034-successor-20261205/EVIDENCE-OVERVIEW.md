# R0034 successor raw evidence archive

This archive preserves 1864 selected input files (16,673,613 uncompressed bytes), before archive metadata. It is an evidence snapshot, not a new execution, custody transfer, qualification, acceptance, installation, or publication.

## Coverage

- All 39 consequential receipt entries were rehashed: 38 are present directly; the attached delivery ZIP has a verified container identity and its substantive records are extracted.
- All 436 raw files for 109 recovered observations were verified against their original indices: initializer 48/192, preallocation successor 8/32, recovery/effect controls 53/212.
- All four original retained effect object copies are included without replay, including OPEN, UNSATISFIED and PENDING states.
- The original failed CI log is retained verbatim (677,205 bytes, SHA-256 c6e32c82ed96d3f5f0c825bd58171cf2bebfd7dffb3f762ff2d0ad3d439c53ce).
- Recovered v1-v4 ledgers, caller and pin reviews/controls, installer command records, child returns/failures, stale interim accounts, and predecessor closure records are preserved with their original scope.
- Current independent runtime31/preallocation records, all 48 uncertain-effect manifest entries and the manifest, test driver/configuration/report, architecture measurements/scripts/mount observation, eight preflight commands, and available independent whole reviews are retained.
- The fresh actual alias handoff, raw command records, review packet, actual return, governor decision, STATE/ROADMAP, and terminal Git blob 0a34c7a1bbdc5b5e9a25e1262b92b0c7308b0f8e are retained. Bounded diagnostic SATISFIED is not installed-host qualification.
- The attached delivery's 145 manifest entries were verified. Substantive direct members and all 94 original attempts members are retained. Narrative/transcript content is labeled separately from observed command records.

## Files and integrity

`CONTENT-MANIFEST.json` lists every member except itself, with original absolute path, archive member, bytes, SHA-256, and category. ZIP entries identify their original container plus source member; the canonical Git blob identifies its repository and OID. Original bytes are not normalized. The manifest cannot contain its own hash; `ARCHIVE-INTEGRITY.json`, supplied alongside the archive, hashes it and the complete archive.

`SOURCE-COVERAGE.json` gives checked populations and category totals. `OMISSIONS.json` gives explicit exclusions and retained identities. Repeated content may appear at distinct original paths; chronology is preserved, not deduplicated by inference. Supporting artifacts whose current bytes disagree with historical manifest entries are reported explicitly; strict raw evidence checks must pass before assembly.

## Deliberate omissions

Copied product repositories, Git databases, physical executables, synthetic host capability stores, duplicated package archives, and the 90 MB copied-documentation retention archive are not bundled. Their selected manifests/identities remain where relevant. Product source history is separately preserved in `docs/integration/r0034-successor-20261205/recovered-source.bundle`. This is not a complete filesystem backup and does not import unrelated external campaigns.

## Reproducible assembly

Run `python /home/agent/r0034-session/archive-staging/assemble_evidence.py` after final reports are written. The script reads only explicit evidence roots and writes only its own directory. It executes no evidence/test/instrument script and performs one read-only `git cat-file blob` to preserve the already-terminal object. Tar members are sorted, modes/ownership/timestamps fixed, gzip timestamp zero, and gzip filename empty. The script builds twice from the same captured bytes and requires byte-for-byte equality, then reopens the archive and checks every manifest entry. Rerunning against unchanged inputs yields the same archive; adding or editing reports intentionally changes its identity. Final session reports, whole-review records, and alias top-level/handoff reports are recollected on every run.
