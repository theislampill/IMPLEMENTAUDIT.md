# Independent R-0034 affected-consumer census

## Scope and authority

Read-only consumer analysis by `/root/consumer_census` under the owner's renewed,
narrow repair-session exception. At entry the host-supplied installed
`claim-run.sh --current-controller` returned exit 1, `ambiguous controller
population: 0`. Source HEAD was
`5d522f1d80a090a011922b2b2b7e77fcf02d7176`, tree
`7955e3cf458ba6e708c71b17550755391879fad1`, with clean status. This lane made
no source edits, account writes, initialization, native claim or operational
effect. Temporary constructed test execution and evidence files are not
installed-route or authentic-host qualification.

The census traced the readable claim launcher change introduced in `2ff3c94f`
and its maintained consumers. It covered source extraction and literal-marker
users in tests, fixtures and scripts; the helper-reachability checker and both
of its AST-extracting fixture callers; ordinary role/source projections;
canonical reader shared contracts; and historical-source selectors. It did not
repeat unrelated canonical/native qualification or rewrite historical source.

## Findings

1. **Reported stale launcher marker.**
   `tests/shell_companion_source_custody.py:106` expected the old direct
   `"$rotation_py" -B -c` launcher. Actual `claim-run.sh:474` uses
   `run_claim_python "$rotation_py" -B -c`. The opening and closing delimiters
   each occur exactly once in the actual source. A one-line fixture correction
   binds the existing AST extraction to the readable implementation.

2. **Consequential downstream shared-reader fixture.**
   `fixtures/canonical-state-rotation/canonical_reader_test.py:956` constructs
   the globals for extracted helper-checker functions. It retained
   `projection_payloads` but omitted the checker's current
   `selected_projection` and `projection_prefixes`. The six-test
   `SharedContractTests` group reproduced two errors: the actual-caller positive
   and the changed-digest negative both failed with `NameError` before reaching
   their intended predicate. Four other tests passed. Supplying
   `standalone_compatibility` and its empty path prefix restores the existing
   fixture context without altering assertions or checker code.

3. **Consequential downstream composite scanner fixture.**
   `tests/composite-source-cases.py:2659` has the same incomplete globals for
   its extracted `captured_shell_companion` function. The isolated
   `CompositeSourceCases.test_shell_scanner_retains_logical_statement_boundaries`
   reproduced `NameError` at its actual-source positive. It requires the same
   two context entries. Its split-exec logical-boundary negative and both
   unbound-selector negatives remain unchanged.

The repository search found exactly those two fixture namespaces extracting
the current helper scanner. `tests/helper-reachability-custody.py:219` already
matches the wrapped launcher. The maintained checker at
`scripts/check-helper-reachability.sh:444-485` already recognizes the wrapper,
checks its exact role-specific body, receives the selected companion bytes,
and verifies the capture token digest. Historical array-form launchers in
`fixtures/work-graph-continuity/` are deliberately historical controls and
must remain unchanged.

The baseline-bound search receipt is `CONSUMER-SEARCH-POPULATION.json`, with
the complete matched lines in `claim-launcher-consumers.txt` and
`extracted-checker-consumers.txt`. The launcher-name search returned 23 lines
across seven files; the checker-global/function search returned 37 lines
across three files, for eight distinct files in the union. Their disposition
is finite and explicit:

| Consumer | Disposition |
|---|---|
| `tests/shell_companion_source_custody.py` | Correct actual wrapped launcher delimiter; retain complete predicate extraction and all controls. |
| `fixtures/canonical-state-rotation/canonical_reader_test.py` | Restore actual selected-role globals; retain six shared contracts. |
| `tests/composite-source-cases.py` | Restore actual selected-role globals; retain scanner positive and logical-boundary/selector negatives. |
| `tests/helper-reachability-custody.py` | Already selects the actual wrapper and tests wrapper, captured-buffer, companion-byte and role mutation refusals; no correction needed. |
| `scripts/check-helper-reachability.sh` | Current exact role-specific wrapper, payload and captured-token enforcement; no validator change. |
| `scripts/package-contract.py` | Current ordinary role projection selects explicit reviewed shell boundaries and exact wrapper bodies; preserve production projection. |
| `fixtures/work-graph-continuity/claim-run-captured-v1.sh` | Historical captured array launcher used by predecessor-specific continuity controls; changing it would erase the historical discriminator. |
| `fixtures/work-graph-continuity/claim-run-pre-captured-v1.sh` | Historical uncaptured array launcher used as the adverse predecessor; changing it would invalidate that adverse control. |

Additional inspection of `tests/ordinary-artifact-roles.py` confirmed its
source slices use still-present selector/directory boundaries, and its
actual companion pin is derived from each role's current payload.
`tests/ordinary-claim-profile.py`, `tests/ordinary-compiler-observation.py`
and `tests/package-source-projection.py` receive their predecessor/current
projection fixtures from current source, with explicit finite preservation
controls; this repair changes none of those source payloads. The full-source
helper callers were also traced through the canonical test wrapper so the
two later failing fixture contexts were received before another hosted run.

## Security predicate preservation

`INDEPENDENT-PREDICATE-IDENTITY.json` records independent AST comparison of
the actual current launcher against the pre-wrapper readable source at
`b627ef29dceb92b506a9f2c2628d8b1b195e9238`. The complete `identity`,
`cross_api_identity`, and single raising capture-identity predicate are
identical. Only the launcher's consumer binding was stale.

The original three companion predicate test methods remain byte-for-byte
unchanged in the reviewed working diff. Their controls include:

- Qualified CPython 3.12.10 Windows split-API and unsplit positives.
- All 36 one-field mutations: four capture positions times nine metadata
  fields, preserving both same-API mutation checks and cross-API comparison.
- Five unqualified runtime contexts, each with the strict unchanged-chain
  positive and split-chain refusal.
- All 40 absent/wrong-type birthtime and file-attribute cases, including bool,
  float, string, null and absent attributes at every capture position.

Both marker uniqueness assertions, the unique complete raising predicate
assertion, actual AST execution, and expected refusal messages remain intact.
The two restored helper-scanner contexts leave every prior positive and
negative assertion intact. No validator, runtime owner, native boundary,
substantive instruction or package payload is changed by the three-file fix.

## Adverse receiving

Initial direct bounded executions observed the failures described above.
After the root applied its context-only fixes, this lane preserved the prior
failures by replaying the baseline Git blobs without changing the working
files, using the original actual `__file__` path and selected test name.

- `baseline-canonical-reader-context.log`: six tests, four pass, two errors;
  3,198 bytes; SHA256
  `607211739012f47beb41d9e14949a2e309a3ed390e9275393042a845cbeec3e3`.
- `baseline-composite-scanner-context.log`: one test, one error; 994 bytes;
  SHA256 `c46d0994d2d6eee8ff20dd3e629c6ee3aa5db1b8ab100c13e4cc38c25ac5f684`.

`BASELINE-CONTEXT-REPLAY.json` binds the baseline fixture bytes, selected test
names and logs. Python traceback source-line excerpts use the now-corrected
working path; executed code and test line numbers come from the recorded
baseline blobs. This is explicitly a baseline replay, not the final candidate.

The first replay harness used a separate namespace without registering its
classes on `__main__`; unittest reported missing test classes. Those harness
errors are retained under `harness-registration-error-*` and supply no product
or baseline-test verdict. The corrected harness executes into `__main__`
globals and receives the intended stale-context failures.

## Bounded regression recommendation and reviewed correction

Before publication, run the complete shell-companion source-custody file, the
six shared canonical-reader contracts and the one composite scanner test.
These are the direct affected consumers and their complete original controls.
Also receive the current helper-reachability/source-projection checks against
both actual artifact roles when preparing their exact replacement artifacts;
do not substitute a source-only pass for installed operation or native proof.
Earlier already-corrected heldout campaigns and immutable historical profile
tables are outside this fix's changed scope.

The root's reviewed working diff contains only the one launcher-marker change
and the two missing context entries in each of the other fixtures. No further
stale dependent source-extraction marker was found in this finite census.
This is a bounded consumer review, not a claim that all repository behavior or
every platform has been qualified. The root owns final candidate test results,
artifact rebinding, canonical receiving, publication and reserved owner
decisions.

## Closing receiving from the integrating executor

The root reports the corrected shared-reader group passed 6/6, the composite
scanner passed 1/1, the helper-reachability census passed 34/34 helpers and
27/27 modes across both projections, and the adversarial custody/projection
controls passed 63/63. Those are the root's separately retained executions.
Its local full shell-custody run also retained 21 failures, eight errors and
three skips among 40 tests because the existing physical-interpreter
prerequisite is not met on this host; the seven metadata-predicate tests
passed. These adverse host results must remain visible. The affected-consumer
check does not claim they passed or replace actual-host shell receiving in
canonical CI. No further whole-repository or unaffected qualification is
recommended by this lane.
