# R-0034 successor: independent public-source artifact receiving

**Disposition: PASS_SCOPED_ARTIFACT_RECEIVING.** Both final local artifacts bind
exactly to public source commit `5d522f1d80a090a011922b2b2b7e77fcf02d7176`, tree
`7955e3cf458ba6e708c71b17550755391879fad1`. All **150 non-inventory members** are
unchanged from the retained heldout artifacts. The only member change in each
archive is its source-bound inventory. No additional source or archive payload
change was found.

This disposition covers the received source, local artifact structure,
source/projection correspondence, inventory binding, compression correspondence,
and budget measurements. It does not award complete canonical qualification,
package publication, release/provenance, installed-child execution, native
operation, account operation, A1-A12 acceptance, or whole R-0034 completion.
Canonical run `47610705874` supplies no qualification to this report.

## Reviewer and exposure

Reviewer: `/root/reference_census`. The reviewer did not build these artifacts,
author or publish the source commit, modify source, or execute a host/account
route. The reviewer previously proposed the documentary identity wording and
reviewed that one-file source delta; that exposure remains disclosed. Parent
receipts `PUBLIC-ARTIFACT-EQUIVALENCE.json` and
`LOCAL-ARTIFACT-EQUIVALENCE.json` were read as leads. The determinations below
were independently derived from complete ZIP bytes, Git objects, and the
unchanged package owner rather than accepted from those receipts.

## Exact source and comparison subjects

- Public source: `5d522f1d80a090a011922b2b2b7e77fcf02d7176`, tree
  `7955e3cf458ba6e708c71b17550755391879fad1`, sole parent
  `5d2f746c20191252733f625289929053386979ed`.
- Previously reviewed local commit:
  `581fb32514c28576336e0b06dad503a9adabcf77`; its complete tree equals the public
  tree. The local/public source diff is empty.
- Heldout evidence checkpoint:
  `e21048c312d6beb1694cc5841c85bbc6899f213a`. Both retained archives were read
  directly from its `docs/integration/r0034-heldout-repair-20261205/` Git blobs.
  Their inventories bind to source `5d2f746c20191252733f625289929053386979ed`,
  tree `f4a8f8ac7e682dd0184147c2920cebba4a11b489`; the evidence checkpoint is not
  misrepresented as their build source.
- Intermediate local artifacts were independently read from
  `receiving/local-artifacts/`; their inventories bind to local commit
  `581fb32514c28576336e0b06dad503a9adabcf77` and the same final tree.

The complete baseline-to-public source comparison changes exactly
`docs/integration/r0034-readable-continuation-20261205/README.md`. All package
source, source peers, projections, manifests, package contract, builder,
requirements, and tests are unchanged. The fixed-base whitespace check passes.
The detached public checkout was clean both before and after receiving.

## Final artifact measurements

| Artifact | Final bytes | Members | Unchanged non-inventory members | Margin after required reserve |
| --- | ---: | ---: | ---: | ---: |
| `IMPLEMENTAUDIT.plugin.zip` | 652,303 | 77 | 76 | 1,057 |
| `IMPLEMENTAUDIT.skill` | 652,708 | 75 | 74 | 652 |

The unchanged budget is **655,360 bytes per role**, with a required **2,000-byte
reserve**, so the maximum actual archive size remains **653,360 bytes**.

| Artifact | Final SHA-256 |
| --- | --- |
| Plugin | `cd30fadafe1882cd633a7b92d7a38b561123af8324c242fde3eddbeb46eb6d49` |
| Standalone | `2b4034e6d7450e6cb3f02301c315f8b525d6eda19db14aef2c681977cb030c4e` |

The retained heldout plugin is 652,305 bytes, SHA-256
`ca9bf8d6a4069b284689c19d16711cf4fb1a6dbb658c4fec13a5f49d9163b4d4`; the retained
standalone is 652,709 bytes, SHA-256
`2d82a6e4c56a59e20b416805303f90ce9fe988e2d98156ff99931b4380882471`. Those identities
were computed from the retained archive bytes and agree with the earlier
artifact record. Different whole-archive sizes and digests follow from the
changed inventory binding and its compression; they do not indicate a payload
change.

## Complete member and source receiving

Both complete member sequences remain sorted, unique, and exactly equal across
heldout, local, and public-source-bound archives. Every member was read through
ZIP CRC validation. There are no added or removed members, directories,
symlinks, traversal paths, encrypted entries, unexpected entry comments, or
extra metadata fields.

For all 150 non-inventory members, the reviewer compared full uncompressed
bytes, modes, ZIP metadata, and raw compressed DEFLATE streams. All are exactly
equal across the three subjects. All member modes, including inventory modes,
are also unchanged: plugin **44 at 0644 / 33 at 0755**; standalone **41 at 0644 /
34 at 0755**. Every member remains a regular file with the canonical Unix ZIP
metadata and timestamp `1980-01-01 00:00:00`.

The unchanged package owner `scripts/package-contract.py`, Git blob
`d68d84de6dccee1bf7f5a5d60c5b64984ec61c40` at both baseline and public source,
was loaded without executing its CLI or writing bytecode. Its read-only
`artifact_payload_entries` derivation produced exactly 76 plugin and 74
standalone entries. Every derived name, full byte sequence, and mode matched
the final archive. Its ordinary-source projection correspondence also held.
The compact embedded package contract parses to the exact current contract.
Role-specific contents and the existing child/standalone projections remain
intact; no new archive source was introduced.

The exact inventory serializer, supplied the independently received public
commit/tree/clean source identity and those derived entries, reproduced each
inventory byte-for-byte. Inventory member lists independently match the actual
complete non-inventory population, byte lengths, and SHA-256 values.

## Inventory-only changes and canonical compression

| Comparison | Exact changed member | Exact changed JSON fields |
| --- | --- | --- |
| Heldout to public, each role | `IMPLEMENTAUDIT_INVENTORY.json` | `/source/commit`, `/source/tree` |
| Local reviewed commit to public, each role | `IMPLEMENTAUDIT_INVENTORY.json` | `/source/commit` |

`worktree_state` remains `clean`; all other inventory values are unchanged.

| Inventory | Bytes | SHA-256 | Compressed bytes |
| --- | ---: | --- | ---: |
| Plugin | 14,975 | `c307623a4293e51f6eb70fa825d7148d8eb5eff5a3d5175c3b752254a783fc70` | 4,437 |
| Standalone | 13,194 | `976889b339e68119e54bb39abbfad4ab72cc2bd5b8292fff078e7f3cb0a20b3b` | 4,315 |

Only the two changed inventory payloads were recompressed in memory, using the
unchanged canonical compressor and the isolated `build-deps` installation of
the required `zopfli 0.2.3.post1`. Both exact compressed streams matched the
received ZIP streams, including the compressor's zlib/raw-DEFLATE round trips.
Their raw compressed SHA-256 values are
`949f1b98871e2cf508ebe17faaec8da98bda25283cba1b607eaf9eb2aa5e9619` and
`da903bb579ede6731221b0ac85ea2b6cf329562b0d1842bdf8418200672b4027`, respectively.
No new archive build or behavioral test bank was run.

`dist/CHECKSUMS.txt` contains exactly the two independently computed final
archive digests, with the correct artifact names and no extra entries.

## Retained initial refusal and build boundary

The original local build refusal remains preserved in
`receiving/initial-build-cache-refusal.stderr` (158 bytes, SHA-256
`bf5d3165ff2f070d864869962ece3daae7c2a9a29af1fb4d3ea69be0a945ebfb`). It refuses
the untracked generated cache path
`skills/implementaudit/scripts/__pycache__/resolve-durable-identity.cpython-312.pyc`.
The containment receipt records removal of that generated cache only. The
reviewer did not perform the removal; the path is absent now, the source
checkout remains clean, and complete package-source enumeration finds no
untracked addition. No checker exemption, package selection, or source change
was introduced to bypass the refusal.

The received final build stdout is 415 bytes, SHA-256
`af19d1411814111961b95184765a8a7c6d8f1574baa2049430930744b2851740`; final build
stderr is empty. Those are parent build receipts, distinguished from the
independent artifact/source receiving above. The original refusal is not
relabeled as a successful build.

## Scope closure

No unresolved material finding was identified in this bounded source/artifact
comparison. Original runtime, native, account, and acceptance limits remain
unchanged. No complete CI outcome is inferred from these artifacts or the
in-progress-run information supplied with the task.

All archive and projection work was performed in memory. This report is the
only file written by the reviewer for this task. No extracted files, new
archives, temporary checkouts, or caches were created; no cleanup remains. No
native or account operation, test-bank rerun, source mutation, external message,
or publication was performed. No raw private account source was read or
reproduced.
