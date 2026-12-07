# Pinned fiber-report checks

This capsule retains one unchanged CategoryScienceClaw report function, `_build_fiber`, at ScienceClaw commit **`fd48c2fbe1f245abd1859a208edf6ec97cfb59a4`**. It includes the original-number control and three declared input changes. Its purpose is to identify what the implemented comparison measures and how the returned gate relates to the returned candidate label.

It does not execute the complete platform, an original agent trajectory, biological/atomistic validation or IMPLEMENTAUDIT. An immutable association with the paper's exact original executed runtime was not recovered. The supplied research version is [arXiv:2606.01444v1](https://arxiv.org/abs/2606.01444v1); later branch experiments are not substituted for that subject.

## Reproduce

Use Python 3.10 or newer and its standard library. From this directory:

```bash
python -I reproduce.py --output replay-results.json
```

The runner resolves all source and inputs relative to its own location. It checks SHA-256 and Git blob identities, checks the inputs against their formulas, invokes only `_build_fiber`, compares the four summaries with the retained reviewed values and verifies that source bytes remain unchanged. A mismatch raises an error. The supplied `results.json` is the completed historical replay output; the public packaging step did not execute a new replay.

## Inputs and observations

All conditions use strain `x=0.01*i`, `i=0,...,10`. Original orientations in degrees are `[12,18,24,31,37,43,51,58,64,72,81,93]`. The formula record retains the ancillary length and branch-degree columns even though they do not enter the tested score.

| Condition | Stress / orientation change | Order S | Stiffness | Linear RSS | AIC difference | Gate | Candidate label |
|---|---|---:|---:|---:|---:|---|---|
| Original control | Stress `2.5+118*x+14*x*x`; original angles | 0.673115 | 119.4 | 0.001682 | 123.873782 | accepted | accepted |
| Isotropic angles | Angles `0,15,...,165`; unchanged original stress | 0 | 119.4 | 0.001682 | 123.873782 | accepted | accepted |
| Constant response | Stress `2.5`; original angles | 0.673115 | 0 | 0 | -2 | review | accepted |
| Symmetric positive residual | Stress `2.5+0.01*((i-5)**2-10)`; original angles | 0.673115 | 0 | 0.0858 | -2 | review | accepted |

The original control reproduces the published order, stiffness and AIC arithmetic at this calculation. The score compares an affine stress–strain fit with a constant mean-stress predictor. Orientation is computed separately. The isotropic input leaves the fit score and the returned anisotropic narrative unchanged, so that score does not isolate orientation's added predictive contribution.

Both adverse response cases produce a `review` gate while the candidate record still says `accepted`. The symmetric case is the principal status witness because both models have a positive residual sum of squares; the constant case retains its zero-variance numerical-floor limitation. These observations identify a mismatch in this function under deliberately changed inputs. They do not show that the paper's original arithmetic failed, that a later platform commitment accepts the report, or that a categorical theorem is false.

## Exact provenance and rights

[provenance.json](provenance.json) records every source/input hash, expected summary and source URL. [capsule-manifest.json](capsule-manifest.json) records the public capsule's complete file identities. Only three required upstream modules are copied, unchanged, with the exact [upstream Apache-2.0 license](upstream/LICENSE). Attribution: **lamm-mit/ScienceClaw; CategoryScienceClaw by Fiona Y. Wang and collaborators**. The source/licensing receipt is [upstream-rights-receipt.json](upstream-rights-receipt.json).

The upstream report file contains an unused public source constant referring to the upstream author's filesystem; the replay does not use it. No internal research-workspace path is required. The original PDFs, other upstream implementations and private review packets are excluded. The public provenance wrapper replaces an internal historical-review locator with a scope statement and retained digest; program, input and result bytes remain unchanged.
