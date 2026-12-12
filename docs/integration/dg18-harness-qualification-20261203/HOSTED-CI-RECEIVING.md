# Existing hosted CI receiving — PR 329

Report state: SEALED READ-ONLY RECEIVING. Qualification disposition: **no completed package qualification**. Authority: **NONE**.

This packet receives existing GitHub Actions results for the published product checkpoint and two record successors. All three runs completed with failure. Each failed the whitespace gate before package-owner JSON validation and the package contract. A separate C5 current-input receive attempt also failed internally, although its step is displayed as successful because the workflow uses continue-on-error: true.

The results do not close a full qualification, Windows, authentic native context, final-F, or acceptance obligation. The root-owned local registry-r5 was running when this inquiry was assigned; this packet gives it no terminal credit.

## Exact run and checkout binding

The job logs, GitHub Git-commit responses, local Git object reads, and saved run/job metadata agree on these identities. All attempts below are attempt 1; each run has one job named package and labels ubuntu-24.04.

| Subject | Submitted head | Run / job | Actual checkout commit | Actual checkout tree | Terminal result |
|---|---|---|---|---|---|
| Product | 4bf69bd5a20fd514fd127a44acd023c9cff251e6 | [47176789586](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47176789586) / [144504735987](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47176789586/job/144504735987) | 5ce2b21a143df7a75e50bf4481ac020037cd53aa | e56a0bad4a79aef5700285083494f158eacbea76 | completed / failure |
| C3 | b7663f84b10003aac228d6fa6de900e2f131edc9 | [47183323174](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47183323174) / [144528288022](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47183323174/job/144528288022) | 3064a30c614b7555d4329d6663962441cf2c0d4c | dde96c9578aa0a5fcfcbb819f993e3fbf9de6ae0 | completed / failure |
| C4 | bfc9b0bac3f35349e536c2bf6bb46d9a9222a8d2 | [47191308633](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47191308633) / [144557255009](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47191308633/job/144557255009) | 9596b37830143951e2c4966a8ecb764e851a3a05 | cec6fe7ba322e077772fa73fb58cbd907ec532d1 | completed / failure |

Each checkout is GitHub's generated pull-request merge commit. Its parents are, in order, baseline 28fd0cdd16accef996e3d44dcbb3b07ffa2b206d and the corresponding submitted head. Its tree equals that head's tree. Equality of trees does not make the checkout commit the head commit.

Workflow run numbers are 749, 751 and 752 respectively. The jobs ran on 3 December 2026 at 18:42:21–18:42:49 UTC, 19:17:23–19:18:09 UTC and 20:00:59–20:01:28 UTC. No rerun or dispatch was requested.

The run resource's head_sha and the checkout log are used for historical binding. The nested pull_requests[].head.sha already reports C4 in older run responses. That mutable relationship is retained in the receiving JSON and is not substituted for the historical run or checkout identity.

## Workflow and setup conditions

The exact workflow is retained at analysis/workflow-at-product.yml. Its Git blob is 70eaada7bb373e6021f3ab1a284b51533edaa769 at baseline, product, C3 and C4. It runs one Ubuntu24.04 job. For this branch its checkout expression selects github.sha; the exact-head exception applies only to a same-repository PR whose head branch is closure/dg16-18, which PR329 is not. Checkout uses fetch-depth 0.

The hosted logs report Ubuntu 24.04.5 LTS, runner image ubuntu-24.04 version 20261129.29.1, runner version 2.338.2, and checkout action resolved to 11d5960a326750d5838078e36cf38b85af677262. Git is 2.56.1, ripgrep is 14.1.0 and the dependency step installed zopfli 0.2.3.post1. Setup commands invoke /usr/bin/python3.12 -I -S -B; no exact patch-version observation is inferred from that path.

The offline task launcher provisioning produced the vendored bwrap executable with SHA-256 52231e1caf55bcbc667b269f49c63599a6f7db4767ae6a039580d0ff853db712, from the recorded 0.9.0-1ubuntu0.1 package. Its diagnostic reached an intentionally absent executable and recorded SETUP_REACHED_ABSENT_TARGET. The target process exit was 1 by that diagnostic's design, while the observation instrument exited 0. The JSON explicitly records authority NONE, native admission false, original19_started false and provider_acquired false. It records complete custody, reaping and owned-group absence for that setup probe only.

The scoped AppArmor policy provision succeeded. Ordinary continuity transport reported SUPPORTED_CONSTRUCTED_TRANSPORT. Final policy observation reported ACTIVE_POLICY_AND_RECEIPT_RETAINED until ephemeral VM disposal, with kernel_policy_unloaded false, receipt_unlinked false and SNAPSHOT_ONLY_NOT_LAUNCH_EXCLUSION. This is an observed retention policy, not a claim that the kernel policy was unloaded or the VM's disposal was independently witnessed.

## Adverse finding HCI01 — whitespace gate blocks qualification

All three jobs executed git diff --check HEAD^ HEAD against their merge checkout. They exited 2 with:

> docs/integration/dg18-harness-qualification-20261203/evidence/cp06-original-red.log:1: trailing whitespace.

The retained first line ends in a space after the unittest progress suffix. The file's Git blob is 4833eb34f5d5af465d384b147130e5f498f5e978 throughout product/C3/C4. Its original failure evidence remains useful; literal publication of its trailing space is incompatible with this gate.

A read-only local git diff --check between baseline and each corresponding head reproduced exit 2 and the same single defect. Those tree comparisons are equivalent to the logged merge first-parent delta because the merge parents and trees have been independently bound. No checkout or source mutation was needed.

Package-owner JSON validation and bash scripts/verify-package.sh were skipped in all three runs. A green result from unrelated setup steps cannot substitute for either.

Owner recommendation: preserve the exact original capture and its digest; make any necessary repository publication repair explicit as a derivative or lossless escaped container, with original and derivative identities. Do not silently trim a sealed original or weaken the whitespace gate. This lane made no repair.

## Adverse finding HCI02 — current C5 input selection refuses the changed compiler

In all three jobs the current-input receive command exited 1 before obtaining current prerequisites:

> ValueError: Unsupported fixed C5 execution member: skills/implementaudit/scripts/compile-work-graph.py

The trace reaches hosted_current_owner and then the fixed-source SHA-256 check in _Engine.__init__. The workflow's continue-on-error setting makes the API step conclusion read success; the raw command outcome remains failure. This packet preserves both facts.

Static source identity explains the refusal without executing the C5 loader:

| Source fact | Exact identity |
|---|---|
| Loader unchanged from baseline | Git blob 7cf344a03b92e5ad54c1d9a9e42bbb02462dee31; 94,468 bytes; SHA-256 eb10c93b0921db32dd2bd5d9156bed566dbbde0fb470fb698042fa11013da595 |
| Selected existing source domain | R5_HOSTED_UBUNTU24_ROUTE_REF_BUILDER_SOURCE_20261203_V31 |
| Compiler pin inherited from F-current | 4870ebd8f3b223af65962cf11c01f7264780f8d751845fa302b9dfd6f64f2265 |
| Baseline compiler | 261,675 bytes; SHA-256 equals the inherited pin |
| Product/C3/C4 compiler | 261,835 bytes; SHA-256 ece3ee8ba6f6c40ced9dd46f100fed9850d28507f55829c5c50c032fe14275a2 |
| Compiler Git mode | 100755 at baseline and product |

The current compiler's changed bytes are not admitted by this unchanged fixed source selection. This is not an executable-mode error. The fixed guard's refusal is functioning; the current-input integration lacks an admitted path for the changed compiler.

Root separately assigned a non-author source diagnosis and discriminating controls. This packet does not pre-judge its proposed repair. Any successor admission must preserve historical domain identity and refusal evidence. Blindly changing old pins or bypassing the guard would erase the established distinction.

## Contribution to outstanding gates

| Gate or question | Evidence contributed | Remaining limit |
|---|---|---|
| Existing hosted full/package qualification | Three terminal failures; package gate skipped | No completed hosted qualification available among the inspected runs |
| Ordinary Linux setup | Launcher, scoped policy and constructed continuity transport observations | Bounded setup only; no current C5 prerequisite admission |
| Current source custody/admission | Exact compiler-pin refusal with source identities | Owner diagnosis and any reviewed successor admission remain |
| Supported Windows and historical cost carryover | None | Ubuntu-only observations do not migrate historical Windows/cost awards |
| Authentic Claude context/rotation | None | No model request, provider acquisition, native context or acceptance observation |
| Local registry-r5 | None | Running root-owned process remains separate; no result inferred |

No existing completed qualification in this inspected population materially eliminates the outstanding full-gate obligation. The useful outcome is a precise blocker diagnosis and narrower, correctly bounded setup evidence.

## Receiving procedure and evidence layout

raw/*-tool-receipt.json retains the connector's run-list result, raw run JSON, job-summary result and exact decoded log string. raw/*-full-jobs.json retains the authoritative one-job population and step timings. raw/*-checkout-commit.json retains GitHub Git-commit tree/parent responses. The raw log hashes identify UTF-8 encoding of the exact connector-decoded string, including the leading BOM; they are not claims about the original server's compressed log archive bytes.

| Decoded log | Bytes | SHA-256 |
|---|---:|---|
| Product | 34,698 | b56548947dd1f03ac38eaf058a27ad2f47abf620882fd75fef015a5d56d2aaf7 |
| C3 | 34,326 | 9b42fb54f898d684df77f9439a7294501f176feab16242478aa26f3c20042a97 |
| C4 | 34,716 | 6f303fe6e4709ac8de970dc2a86d62770d138f56a1efc503cf810e7674d29c3b |

analysis/run-receiving.json is the sanitized receiving projection, with exact status/identity bindings, line references, setup records and adverse facts. analysis/log-excerpts.json retains relevant line-numbered excerpts. analysis/source-bindings.json records baseline/product/C3/C4 file modes, Git blobs, lengths and hashes. No raw profile, executable or protected credential is included. The logs contain masked checkout credential placeholders only; a bounded token/key-pattern scan found no unmasked matches, without claiming a universal secret audit.

The reproducible receiving script reads saved inputs, runs only read-only Git object/diff commands, and refuses an existing output directory:

~~~bash
python scripts/receive_saved_runs.py \
  --packet /path/to/hosted-ci-receiving \
  --repo /path/to/retained/dg18 \
  --output /path/to/new-receiving-output
~~~

The observed execution exited 0 with RECEIVING_CHECKS_PASS, three runs and zero hosted qualification passes. That is a receiving-integrity result, not a product test PASS. Every local Git command in that receiving script and its output digest is recorded in analysis/read-only-commands.json. The script parses AST assignments as data and executes no source module. One report-authoring JavaScript call was rejected with a SyntaxError before any of its operations executed; the corrected call created this packet. It did not affect CI or the receiving analysis.

The connector operations were read-only: commit workflow-run lists, workflow run resources, job lists, decoded job logs, and Git commit resources for these three runs only. No workflow dispatch, rerun, cancellation, repository mutation, protected profile access, inference, or new background process occurred. All local receiver commands terminated. This lane's authority is evidence receiving only.

Current continuity was checked using the root-owned G0011 receipt refs/implementaudit/continuity-receipts/dg18-pro-parallel/G0011@3094ae6786ee0b09220aae3793ea217a171d6d80 after separate STATE and ROADMAP reads. No shared controller was mutated by this lane.
