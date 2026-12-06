# Independent fixture security review — R-0034 successor continuation

## Result and subject

PASS for the bounded three-file fixture correction. No security-predicate or control weakening was found. The review covers candidate tree **`735848bd56da61668e4feba5d5a217a0b1a6bac6`** against parent source commit `5d522f1d80a090a011922b2b2b7e77fcf02d7176`, parent tree `7955e3cf458ba6e708c71b17550755391879fad1`. The reviewed binary diff SHA-256 is `8c504ec6be8c2a88d4fb4d41ac2008761915f4f7d97818b3bc1ff5fd63e5d1d7`. Final staged receiving confirms exactly these three paths, no unstaged diff, and unchanged runtime sources/checker relative to the parent; exact blob identities and fixture hashes are recorded in `INDEPENDENT-FIXTURE-TREE-BINDING.json`.

The patch changes only:

- `tests/shell_companion_source_custody.py`: the exact extraction marker adds the actual `run_claim_python` dispatcher.
- `fixtures/canonical-state-rotation/canonical_reader_test.py`: the extracted checker namespace receives its existing standalone role and empty path prefix.
- `tests/composite-source-cases.py`: the same two missing checker context values are supplied.

No runtime source, package compiler, source-custody guard or `scripts/check-helper-reachability.sh` validator changes are present in this reviewed diff. All original assertions and control inputs remain.

## Reconciliation and authority limits

This independent reviewer first invoked the installed host-supplied claim helper with `--current-controller`. It returned exit 1, `ambiguous controller population: 0`. Initial direct receiving found the source commit and tree above, with clean tracked/untracked status. Work proceeded as plain finite repair-session reconciliation under the owner's renewed exception, without constructing a controller or deriving currentness authority from that absence.

The root executor owns the three fixture edits. This reviewer made no source edits and wrote only these review artifacts. The concurrent census is read-only; the BWP combination task uses an isolated diagnostic subject. No account installation, operational grant, native action, Codex inference, initialization-trial replay, protected merge or publication was performed by this reviewer. The review is not an installed-route, authentic host-event or acceptance record.

## Companion predicate selection

The stale baseline was independently reproduced: all three `CompanionIdentityPredicate` methods failed at the marker-count assertion, before evaluating their semantic controls. The current readable shell invokes its inline Python through:

`run_claim_python "$rotation_py" -B -c`

The corrected fixture selects that exact invocation. Both pre-existing uniqueness assertions remain: exactly one opening marker and exactly one matching companion invocation suffix must exist. No alternative marker, fallback path, skip, catch or relaxed assertion was added.

The actual wrapper forwards the argument vector through the selected physical interpreter or its qualified profile. Its inline body still supplies exactly the two original selected definitions, `identity` and `cross_api_identity`, and exactly one capture predicate with the original refusal message. The selected predicate retains all three parts:

1. `identity(before) != identity(current)` detects path-API mutations.
2. `identity(opened) != identity(after)` detects descriptor-API mutations.
3. The four-element `cross_api_identity` chain binds before/opened/after/current through the common metadata.

The tightly qualified CPython 3.12.10 Windows exception remains unchanged. The required birth-time and file-attribute metadata still require exact integer types; missing values, booleans, floating-point values and strings remain refused. Other runtime contexts retain the strict chain.

The complete original semantic population remains: **7 positive and 81 negative cases**. Those comprise two qualified positive rows; five equal-row positives in unsupported runtime contexts; 36 independent field mutations across the four capture positions; five unsupported-context API-split refusals; and 40 missing/wrong-type Windows metadata refusals.

After replacing only the changed marker constant with its baseline value in an AST copy, the complete fixture file's AST is identical to the baseline. Independent execution of the corrected three-test class passed. Exact source, fixture and log hashes are retained in `INDEPENDENT-COMPANION-PREDICATE-REVIEW.json`; the independent raw unit-test result is `independent-companion-test.log`.

## Checker fixture context

Both dependent fixtures extract actual checker functions from `scripts/check-helper-reachability.sh` and execute them with a deliberately bounded namespace. The current checker reads `selected_projection` and `projection_prefixes` when it validates selected companion bytes and the exact reviewed wrapper. The original fixtures already supplied a `standalone_compatibility` payload population, but omitted those two required context values.

The added values select that existing population and its actual empty archive path prefix. They do not substitute a permissive checker or supply expected answers. Whole-file AST comparison, after removing only the two added context entries in each fixture, is identical to the baseline. All helper-population, unexecuted-buffer, wrong-digest, echo/`-c`, native-mode census, shell logical-statement and physical-selector controls remain unchanged.

Role receiving separately confirms that the actual repository wrapper equals the checker's standalone wrapper. In the already built archives, the standalone wrapper is the same, while the plugin wrapper expressly refuses the private profile. The standalone shell payload differs from repository source only in its selected companion size/digest literals, which packaging correctly rebinds. An initial whole-payload-equality diagnostic failed on those expected literals; complete diff inspection and an explicit two-literal normalization established the precise relationship. No archive equality or plugin qualification is inferred from the fixture role name.

Independent execution passed all six `SharedContractTests` methods and the one composite logical-statement test. Exact fixture hashes, normalized AST comparisons and prior-archive role checks are recorded in `INDEPENDENT-CONSUMER-CONTEXT-REVIEW.json`.

## Practical boundary

This review establishes preservation of the original finite fixture security controls and correct binding to the readable implementation. It does not replace the root executor's affected-consumer census, exact-candidate archive build, new canonical receiving, BWP combination checks or reserved account/operational decisions. Prior archives were used only to confirm role semantics; the replacement candidate must receive fresh source/inventory/artifact bindings.
