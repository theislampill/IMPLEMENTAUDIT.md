# Exact tokenizer prerequisite receiving

Report state: READY_FOR_OWNER_CANDIDATE_CONTROLS

The task-only `tokenizer-venv` contains **tiktoken 0.13.0** with its ordinary dependencies, and `encoding/cl100k_base.tiktoken` contains the exact official encoding required by the existing rotation owners. No accepting/refusal fixture bank, native event, context admission or inference was executed. This preparation supplies data and dependencies; root still owns the separately validated interpreter/custody environment and exact-candidate test execution.

## Source contract

Read-only source receiving binds published recovery checkpoint `671e4ca9dbad938994cceb9bbd55c097b191158b`. The four inspected source files matched that immutable Git commit at capture:

- `fixtures/canonical-state-rotation/token_admission_test.py` skips without `R0039_TOKENIZER_ENCODING` or optional tiktoken, then requires version 0.13.0 and the exact encoding hash.
- `fixtures/canonical-state-rotation/native_or_rotation_test.py` delegates the token fixture setup.
- `fixtures/canonical-state-rotation/native_claim_test.py` skips NativeClaim setup without the encoding environment variable.
- `skills/implementaudit/scripts/rotate-canonical-state.py` requires the exact 1,681,126-byte encoding and counts with a real isolated tiktoken 0.13.0 subprocess. Its older frozen calibration's 0.12.0 declaration is unchanged; this preparation follows the prospective token route rather than repinning the historical contract.

The workflow does not supply the encoding variable, so a successful registered wrapper can retain skipped banks. Dependency preparation is not a substitute for their execution. No threshold or payoff changed: the frozen OR admission and both mandatory byte/token payoffs remain owned by the source.

## Exact official encoding

The installed public tiktoken distribution's `tiktoken_ext/openai_public.py::cl100k_base` names [the OpenAI static encoding URL](https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken) and the same expected SHA-256 as the rotation source. The direct HTTPS response returned status 200 with no URL change. All three identities match:

| Identity | Received value |
|---|---|
| Bytes | 1,681,126 |
| SHA-256 | `223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7` |
| Git blob OID, computed without writing Git objects | `f1f50811175d9446bcd26399db7108ef2969ad94` |

The actual raw downloaded bytes are retained along with the ready encoding file. No synthetic or caller-designed encoding was substituted, and no claimed provider/context authority is derived from this data.

## Toolchain and reproducibility

The separate copied Python executable is **3.12.16**, SHA-256 `23bc148d2b48964b621c5561ff2b81c1d9c7b717967a7491efbf12f4304882b5`. The tiktoken wheel is `tiktoken-0.13.0-cp312-cp312-manylinux_2_28_x86_64.whl`, **1,136,523 bytes**, SHA-256 `a116178fa7e1b4065bff05214360373a65cac22f965be7b3f73d00a0dbfe7649`.

The public PyPI download resolved seven distributions. All seven wheel sizes and hashes were independently compared with their [PyPI release metadata](https://pypi.org/pypi/tiktoken/0.13.0/json). Installation then used only the downloaded wheel directory with `--no-index`; optional extras were not requested. The resolved versions are:

| Distribution | Version |
|---|---|
| tiktoken | 0.13.0 |
| regex | 2026.12.2 |
| requests | 2.34.2 |
| charset-normalizer | 3.5.3 |
| idna | 3.21 |
| urllib3 | 2.8.0 |
| certifi | 2026.11.20 |

`tokenizer-requirements.lock` pins every installed distribution and its downloaded wheel hash. Its SHA-256 is `4e369f19f04eef9a0e19d162116ae049283f8e7def0c2fd44d6eb6a7e2fafc8c`. The installed identity record enumerates 244 distribution files. Importing tiktoken's native extension, regex and requests succeeded. No library encoding constructor, measurement bank or fixture runner was invoked during that import check. Provenance here means received public HTTPS source and artifact hashes, without a separate signature attestation.

## Root handoff

Use the ready file as `R0039_TOKENIZER_ENCODING` in the root-owned deterministic test lane. The prepared interpreter is `package-recovery/tokenizer-venv/bin/python`; the encoding is `package-recovery/encoding/cl100k_base.tiktoken`, both relative to the task root. Bind the exact candidate and actual supported interpreter/namespace before running the missing applicable subsets.

The real counter invokes `sys.executable -I -B` with a minimal environment. Therefore the selected interpreter must actually provide tiktoken and its dependencies; a caller-supplied Python search path is not a substitute. This preparation does not qualify root-owned path ancestry or weaken the physical-file/custody checks. If root installs or mounts these ordinary dependencies inside its validated task namespace, preserve the resulting identity and run the unchanged owner route.

All preparation commands have terminal results. No server or listener was started. Downloaded wheels, encoding, receipts and the separate venv remain available for the commissioned controls. The previously sealed zopfli build environment and the hosted/R2 receiving seals were not modified. Product source, Git, shared controller and protected profiles were not changed by this lane.

Reviewer/engineer: `/root/harness_capability`, GPT-6 Astra Pro by host/developer self-report, inherited project context. This is dependency engineering evidence, not an independent review of its own artifacts or a native qualification decision.
