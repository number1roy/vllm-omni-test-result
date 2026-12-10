# PR #11259: resolution-dependent encoder geometry

Candidate `8c8cbaf63ee446a4aea88c3359789b2040136076`; frozen baseline `6159c5029895cd22b531d0516909a7755d042ba5`. This supplement reuses the matching-head original 720P-reference encoder result and adds fresh 480x864 and genuine 768x1376 comparisons, at fixed batch size1 and eight Ascend910B4ranks in the frozen vLLM0.34environment.

[Complete geometry table and precision scope](reports/REPORT.md), [raw numerical summary](reports/summary.json), [all formal means and samples](reports/timings.csv), [exact checkpoint tile grids](reports/expected-tile-grids.json), and [archive manifest](artifact-manifest.json).

480P256/16:15 to8tiles,0.854634 to0.438222s,1.950x. True768P288/16:28 to15tiles,15.441686 to9.944955s,1.553x. Original720P reference has actual704x1280encoder input:28 to15tiles,15.354314 to9.840319s,1.560x. Recommendations are experimental lossy starting points for the measured shapes/ranks; geometry gains depend on input resolution, clip length and rank utilization. Both optional geometries change captured moments, sampled latents and conditioning. Native before/after is bitwise. NoE2E speedup orproductionqualityacceptance is established.

The four-arm group completed2validatedwarmups and3formal calls perarm, with a six-call bracketed native control. DiT,decode,startup andcapture overhead are excluded from formal encoder timings. A disjoint eight-card task overlapped forpartofthewindow; host resources were shared. Source/input/model bindings and all rank samples are retained.

## Numerical packages

- [pr11259-resolution-geometry-20261210-8c8cbaf6-numerical-evidence.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-resolution-geometry-20261210-8c8cbaf6/pr11259-resolution-geometry-20261210-8c8cbaf6-numerical-evidence.zip) — 508857115 bytes; SHA256 `6f2242d81a814d604a927e2db858f574e4d5a7faf6c1d39af0958551cc651bab`.
- [pr11259-resolution-geometry-20261210-8c8cbaf6-frozen-rgb-inputs.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-resolution-geometry-20261210-8c8cbaf6/pr11259-resolution-geometry-20261210-8c8cbaf6-frozen-rgb-inputs.zip) — 566288479 bytes; SHA256 `3be850f645fbe7d8fd9e9ef2b29d3dc156262b196bad593efc2adff012946ced`.
- [pr11259-resolution-geometry-20261210-8c8cbaf6-frozen-source.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-resolution-geometry-20261210-8c8cbaf6/pr11259-resolution-geometry-20261210-8c8cbaf6-frozen-source.zip) — 67665408 bytes; SHA256 `96348c3c8b8c116ec1f12e941381ff31bbccce9b72daa3618ad67be65fe9ffd2`.

The packages contain numerical tensors and frozen uint8RGB arrays; playable videos and model weights are excluded. The source ZIP uses a `source/` prefix. For reproduction, extract it under `sources/pr`, extract RGB inputs, update `config.json` input/model paths to the restored files, then run the copied scheduler plan with the same eight-rank environment. The reference720P case is reused from the preceding same-head campaign and must remain a separate timing window.

## Review and history

[Latest review closure ledger](reports/review-resolution-ledger.json), [90/100 code-only Direct advisory score](reports/code-review-score.json), [fresh three-test collective regression](reports/focused-cpu-summary.json), and [latest-main synthetic merge](reports/merge-check-verification.json). All four review threads were already resolved and remain fixed; no new source changes were necessary. CurrentvLLM0.35runtime andnew-headremoteCI are not yet validated.

[Full remote PR body immediately before publication](history/PR_BODY.before.md) preserves the latest63.7KBbody, including the resolution-guidance append. All previous evidence, negative results, media and bodies remain archived. This new directory is additive.

AI assistance: TRAE assisted with validation automation and report preparation; InferMatrixCopilot Direct supplied the review plan. Source, tests and artifacts were inspected by the host.
