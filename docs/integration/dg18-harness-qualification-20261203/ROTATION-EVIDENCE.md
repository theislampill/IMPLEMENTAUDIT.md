# PARTIAL — DG18 deterministic rotation and cold receiving lane

## Bound resources and result

This lane used commit `28fd0cdd16accef996e3d44dcbb3b07ffa2b206d`, tree
`247c7c898fd017798373f571a1d1510be21334e8`, from the parent task checkout.
All lane writes were confined to `<isolated-task>/rotation-lab`.
The shared `dg18` checkout was not edited by this lane. There were no source
commits, pushes, real-profile changes, native host launches, inference calls,
credential access, or occurrence/JOIN/currentness assertions about a real campaign.
Disposable test repositories created their normal fixture baseline commits.

The final test-only patch is `amended-cold-receiving.patch`, 18,078 bytes,
SHA-256 `db68a9317fc3afa8a925bbfd5d41e3f848e4c954f855a515dab884923d2a2cf3`.
It changes exactly:

- `fixtures/canonical-state-rotation/claim_transaction_test.py`: a three-line
  optional constructed-body configurator before pair rendering and predecessor
  receipt minting. Existing callers retain their original inputs.
- `fixtures/canonical-state-rotation/occurrence_preservation_test.py`: default
  constructed archive/fresh-process controls, a real public claim publication
  followed by a fresh isolated current reader, and amendment mutations.

`resource-manifest.json` contains exact commands, scopes, outcomes, elapsed
times, log paths and SHA-256 values. `mutation-result.json` records the separate
intentional source-mutant result and exact source restoration. The parent owns
review, integration and any later acceptance decision.

## Finding and owner/source

**Coverage finding, not an observed product defect:** the original default
occurrence suite executed five pure preservation tests and skipped its two
optional historical-document cases. Its optional fresh reader used a finalized
archive pointer directly and did not publish or receive the complete claim-owned
current pointer/receipt/permanent-marker JOIN. Existing pure TC06/TC11 and
first-only witness tests were valuable but did not by themselves establish that
composed receiving boundary.

The relevant deterministic owners were read directly: `claim-run-rotation.py`,
`canonical_rotation_inputs.py`, `rotate-canonical-state.py`,
`canonical_hot_projection.py`, their source-peer copies and bindings, the
canonical rotation reference, and the relevant `IMPLICIT_STATES.md` entries.
The patch belongs to the existing fixture owners; no production owner, source
pin, schema, threshold or native selector is changed.

The lab clone was created with `git clone --no-hardlinks --no-checkout`, checked
out detached at the exact base, and processed by the unchanged
`scripts/package-contract.py --materialize-c02-source` owner. That operation
placed 14 unselected missing source-peer dependencies. The core rotation helper
was already tracked in canonical `skills/implementaudit/scripts`; materialization
did not supply or change it.

## Scope and tested behavior

Every occurrence in the new controls is explicitly constructed. One EVIDENCE
witness is marked accepted for `boundary-1` alone. `boundary-2` remains pending,
reserved and uncovered despite a supported retry and a later successful response.
Both retain identical H0 observation/currentness labels, distinct physical offsets
and ordinals, unresolved currentness and absent measured epochs. This models a
preservation burden; it does not authenticate an occurrence, issue a native
consumption witness, or execute an R0033 JOIN.

The default archive control executes the real archive/finalization/typed-history
reader in a fresh `-I -B` Python process. It compares the exact archived preimage
payload with the new payload and checks fixed expectations independently of the
projection's own equivalence result. It checks first-only coverage, the pending
successor, original/corrected-response separation, required audit execution,
selected prior/retry identity, original cutoff/refusal, continuing TC06 duties,
and TC11 original validity with invalidated current reuse.

The composed control invokes the actual public `claim-run.sh
--rotate-canonical-state` command over the constructed population. A fresh process
then runs the real installed claim owner, resolves the current generation, reads
STATE and ROADMAP separately against the same pointer, and verifies the complete
current JOIN and retained archive. The test checks the original fourteen-field
v3 receipt and actual `canonical-state-rotation` transition. It removes each real
pointer, permanent marker, terminal receipt and archive ref in turn and requires
the cold reader to refuse without root fallback. It restores each exact test ref
before the next fault. A later constructed host-boundary invalidation blocks
current receiving while historical archive verification remains valid.

The revoked new-rotation authorization and continuing duties are protected fixture
facts. This proves their preservation and reader independence from that serialized
grant disposition; it does not independently establish a production retirement
switch or authenticate a live grant revocation.

Seven semantic changes must be rejected against the immutable preimage: consuming
the uncovered successor, deleting it, making the required audit optional,
promoting unresolved result authority, retroactively replacing the original wrong
response, selecting a copied occurrence, and satisfying a continuing TC06 duty.
The pre-existing occurrence tests additionally exercise changed physical file
identity, source binding, offset/hash/ordinal, wrong retry references, absent
witnesses, PENDING/FAILED results, and TC11 typed historical retrieval.

## Execution evidence

The initial host run correctly refused public claim setup because the supplied
physical interpreter ancestry did not satisfy the unchanged custody guard. That
failure is retained, not recast as a product defect. The parent subsequently
provided `posix-lab/run`, a task-owned user namespace with an exact copied host
CPython 3.13, root-owned read-only code ancestry inside the namespace, and unchanged
product guards. Its scope is `CONSTRUCTED_POSIX_NAMESPACE`; this is not native
production custody or host-compaction proof. The host installation was unchanged.

The namespace's CPython SHA-256 is
`889c603f0d17cb54060951bcf4c4f9b8c9ebd9e52b392c70209bbb9755d797d9`.
The parent namespace manifest and launcher are bound in the resource manifest.

| Command selection | Outcome | Scope |
|---|---|---|
| `protected_projection_v2_test.py` | 32 passed | Constructed pure/source controls |
| Original `occurrence_preservation_test.py` | 5 passed, 2 documentary cases skipped | Constructed baseline; original historical inputs not selected |
| `archive_v2_test.py` | 18 passed | Real local Git/filesystem, constructed inputs |
| `input_contract_test.py` | 8 passed | Pure OR/payoff/observation and correction proposals |
| `native_input_adapter_test.py` | 31 passed, 1 retained-native-probe case skipped | Constructed opaque lease/clock/revocation controls |
| `TokenAdmission` | 5 passed | Exact offline tokenizer; constructed pair populations |
| Original real-helper migration/separate-reader test on initial host | Setup refused | Original interpreter custody failure preserved |
| New composed cold test on initial host | Setup refused | Same environment limitation |
| Original real-helper migration/separate-reader test in namespace | 1 passed, 12.403 s | Unchanged public claim/helper path |
| New `AmendedArchiveColdReceiving` | 2 passed, 1.772 s | Real archive plus fresh process and seven semantic mutations |
| New `AmendedPublishedColdReceiving` in namespace | 1 passed, 14.076 s | Real public claim, exact JOIN, four authority-ref faults, later-boundary refusal |
| Real crash after pointer publication in namespace | 1 passed, 11.145 s | Existing actual process-crash and expected-current recovery control |
| All retained transition-gate removals in namespace | 1 passed, 14.760 s | Existing currentness guard mutation matrix |
| Equivalence-oracle source mutant | Expected test failure, all 7 subtests detected the missing refusals | Disposable fault injection; exact original source restored |

The offline tokenizer was installed into the task-owned lab only. Its version is
`tiktoken 0.13.0`; the encoding is 1,681,126 bytes with SHA-256
`223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7`.
The isolated worker used `rotation-lab/venv/bin/python` and exact local encoding
bytes. No count, health observation or native grant was invented. The producer
lane separately ran the 11 native-OR mechanics tests with this exact interpreter
and encoding; its log is referenced as cross-lane evidence, not claimed as this
lane's execution.

Important evidence hashes:

| Evidence | SHA-256 |
|---|---|
| Initial real-helper interpreter refusal | `2751c89f37fbc8721c6db52bf409803ea82a5ff9b69342de87cfd0adfd14031e` |
| Namespace baseline real helper | `5efc53556d3ebe2a9264b0ba3efc8a21dda2cd2c4b89a07be627fd68da4b8eaf` |
| New archive/fresh-process tests | `a1e5e995adeb048012bdcc033dfd1bf885921a35dc1605a6ffc2d28975ff2f6f` |
| New complete cold JOIN test | `98357f90b5c3140f8d0ffb9dcb474ad9b270aab5748bdc56108ac922280ee04c` |
| Real crash after pointer | `39255e0d36b4cee4066e698cd0dfc4fe7729eaee2cdbea1f9a21f10dd0c7c177` |
| Transition-gate omission matrix | `812e75a9c27ab428aec3c0aaa2961970acfb970ec455ed7e6ef9464199959e4a` |
| Exact token admission | `25b97c381b33f7fc00b20bde24e16fc59f5afd889ee917f5c958e272059c352e` |
| Intentional oracle-mutant failure | `986711470621b4960545996f72cefb3a11c3e97bf184dd2eb7d97fbc7644147c` |

The source mutant replaced `verify_projection_equivalence_v2` with a constant
`equivalent=True` return. The new test failed with exactly seven missing expected
`ProjectionV2Error` refusals. The actual original source was restored byte-for-byte
to SHA-256 `6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254`.
`git diff --check` passed and only the two approved fixture files remained changed.
No production mutation is included in the patch.

## Numbered acceptance obligation map

| #215 original item | This lane's deterministic evidence and remaining boundary |
|---|---|
| 1 | Existing archive suite proves two clean constructed roots give identical draft/final bytes. No authentic large-root subject was created or admitted. |
| 2 | 32 protected-projection controls plus the added seven semantic cases exercise complete owners/leaves, relation checks and closed vocabularies. Authentic native facts and grants are separate. |
| 3 | Real archive suite retains history outside current selectors; new complete reader refuses missing authority rather than falling back to the unchanged root pair. |
| 4 | Existing archive corruption, owner, path and alias controls passed; opaque lease/refusal controls passed. Windows, genuine concurrent native writers and universal race freedom were not qualified here. |
| 5 | Both new fresh-process constructed receiving controls passed. They do not provide the independent authentic single-subject canary required for acceptance. |
| 6 | Real typed archive retrieval passed; exact TC11 history remains retrievable with historical authority only. |
| 7 | Existing byte and exact-token non-trigger controls passed with no archive/effect/owner-map requirement; the claim baseline's follow-up is NOT_TRIGGERED. |
| 8 | Actual process crash after pointer and recovery passed. The existing owner allocates a fresh recovery epoch and verifies the prior projection, not file presence. |
| 9 | The after-pointer crash point was executed. Other named crash-point controls exist in source; this lane did not rerun the whole already-established matrix. No full crash-matrix claim. |
| 10 | Exact base, initial failures, sources and source/test changes are recorded. Root integration, complete package/current-consumer census and independent review remain parent work. |
| 11 | This patch changes repo-only tests, so packaged-byte change is NOT_TRIGGERED for this patch. Materialized unselected dependencies are lab preparation, not installation or native receiving. |
| 12 | Real v2-to-v3 constructed migration and the retained-transition omission matrix passed. Existing future-binding and wrong-scope tests passed. No original native session migration was asserted. |
| 13 | New pointer/marker/receipt/archive-ref fault controls passed; existing archive GC and typed retrieval controls passed. Supported-consumer retirement obligations remain preserved. |
| 14 | No lifecycle or dependency order changes. Pure source controls reject future receipt bindings and preserve archive -> transition -> pointer -> receipt -> marker order. |

The five complete-original addenda remain distinct:

1. **Authentic OR:** exact offline byte/token controls and constructed health leases
   can exercise thresholds and both payoffs. They cannot authenticate an actual
   current-host health observation, producer, issuer/grant, custody or actual
   remaining context. The frozen 131,072 bytes OR 32,768 measured tokens OR at most
   2,500 bp predicate and both 32,768-byte/8,192-token payoff minima are unchanged.
2. **Real H0/two compactions/first-only JOIN:** the fixture preserves the requested
   distinction; it does not establish the actual H0, two host-native compactions,
   an entitled original JOIN, or native pending consumption.
3. **Original/current/prior/retry:** deterministic preservation and rejection
   controls pass. Actual physical source authenticity and original attempt
   evidence must come from the existing native owners.
4. **Complete amended cold receiving:** the new constructed cases cover all four
   amendment controls and explicitly separate TC06 continuing duties from TC11
   historical validity/current-use refusal. A fresh process is mechanical
   receiving, not independent non-authoring model canary or same-live-subject proof.
5. **Entitled C02 publication:** no C02 issuer, real erroneous-event decision,
   accepting effect or native host readback was exercised by this lane.

## Ready controls and native kit prerequisites

The new controls are automatically selected by the existing registered
`occurrence_preservation_test.py` invocation. No second validation registry or
public runtime entry was added. In the prepared lab, run the complete amended
case with the parent namespace launcher and exact existing source:

```bash
<isolated-task>/posix-lab/run /usr/bin/env \
  R0039_CLAIM_EVIDENCE_DIR=<isolated-task>/rotation-lab/evidence \
  TMPDIR=<isolated-task>/rotation-lab/tmp \
  /usr/bin/python3 -B \
  <isolated-task>/rotation-lab/source/fixtures/canonical-state-rotation/occurrence_preservation_test.py \
  AmendedPublishedColdReceiving
```

The file's `--cold-current` mode is deliberately a constructed amendment receiver;
it expects the declared fixture's TC11 record and must not be advertised as a
general native campaign adapter.

An authentic executable run still requires, before an accepting effect:

1. An entitled unchanged actual subject with a mechanically current predecessor,
   supported canonical v2 pair, complete owner-map/artifact denominator and actual
   removable history. Neither the small original pair nor an incompatible
   historical oversized root can be padded, silently translated or reassigned.
2. The source-pinned existing producer and independently current issuer/grant,
   actual H0/physical occurrence evidence, original observation cutoff and exact
   first-only accepted witness with the uncovered successor retained.
3. An eligible frozen OR input and both measured payoffs on that same subject.
   Configured capacity, cumulative usage and copied caller JSON cannot replace
   authentic remaining-context evidence or a live opaque lease.
4. The unchanged actual claim owner holding exact predecessor/source/grant guards
   through every publication CAS, with currentness, unknown outcome, newer native
   boundary and compensation rules preserved.
5. Exact preimage, owner map, projected pair, archive anchors, terminal receipt,
   permanent marker and authentic occurrence packet for an independent receiver.
   Separate STATE then ROADMAP reads must share one pointer token. Historical
   retrieval must retain its authority ceiling.

The supported commands remain the existing public claim owner: currentness and
receipt verification; ordinary `--rotate-canonical-state` with exact owner map and
offline tokenizer; `--native-input` only after actual native source admission;
`--resolve-canonical-generation`; and separate `--read-canonical-state` reads.
The lab's test-created currentness never authorizes any of those operations on an
actual programme subject.

The original small/oversized-subject outcomes, historical refusals, real pending
facts and prior acceptance scope remain untouched. This is a partial deterministic
qualification and reusable-control delivery. It grants no issue acceptance,
closure, release, installation, Windows performance, native recovery or campaign
credit.


## Publication derivation

This public copy replaces the ephemeral task root with `<isolated-task>/`. Original author record SHA-256: `4d6d29aefac4c57fb998da88752605a58f7bda5d16d4d6a2c37dac64a0e5999f`. Raw profile captures and native-looking fixture transcripts are retained outside the repository; the record claims only the declared constructed or controlled-provider scope. Later integration and review dispositions are recorded separately.
