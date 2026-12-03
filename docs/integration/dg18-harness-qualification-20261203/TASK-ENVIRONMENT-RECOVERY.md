# Task capacity recovery and retained evidence

The C4 record preserves registry-r4's terminal exit 128 when the task filesystem
filled during the two-checkout reproducibility fixture. No product defect or
full qualification verdict was inferred. The source, tests and physical-file
guards remain unchanged.

An independent read-only inventory identified three clean, reproducible harness
checkout copies. Their exact commits, trees, 22 refs apiece and reflog tips were
recoverable from retained Git objects. The dirty producer and rotation working
copies were explicitly excluded. Root rechecked clean status, including ignored
and untracked files, then removed only the three released copies. Available
space rose from 1,192,566,784 to 3,791,368,192 bytes: 2,598,801,408 bytes reclaimed.
This is task environment maintenance; it changes no product archive, pointer,
receipt, native profile, source owner or accepted result.

A separate post-cleanup check found all 214 members of the original three
98/28/88 evidence populations and their index hashes unchanged. Binaries,
profiles, captures, generated packages, source patches, logs and review seals
remain retained. Process-use confirmation combines task-owner statements with
the limited exec-local process view; it is not a whole-host process census.

The exact previously failing official test,
`bash tests/reproducible-release-asset.test.sh`, then completed exit 0 in
32.071 seconds on local product commit
`288d84d3970f7196dad21ff971ba2be8db98b5f9`, tree
`e56a0bad4a79aef5700285083494f158eacbea76`. Its log digest and terminal timing
are in [the repair receipt](evidence/task-capacity-repair.json). This closes the
specific task-capacity counterexample, not a DG18/native obligation or the full
registry.

For the required complete gate, the clean verification checkout was separately
bound to the actual published product
`4bf69bd5a20fd514fd127a44acd023c9cff251e6`, after proving the same tree before
and after. No file changed. The different commit metadata matters to package
inventory identity, so the new gate will retain its own result. See
[the rebind receipt](evidence/published-product-qualification-rebind.json).
The task launcher now refuses capacity-sensitive work below 3 GiB free and
refuses any non-clean source before starting. Those are task-driver preflights;
no product budget or validation condition was relaxed.

The full registered gate must supply its own terminal result. This recovery
record supplies no full-registry PASS, current Windows qualification,
authenticated native observation, production custody or acceptance.
