# Final split-head Video VAE decode validation

Omni `337f87560c91ee4ef041255654c3a9c082ab91c2` on `ff276c73d507b318617a0bf43906a31711ed7308`; MindIE core `c6cde94a10d36e5a2668f8c301370b9d8b0f2d8c` on `26e8edb8715224fc57244a0b3c2250e2fe5dde37`, validation `2c12b91bc422bf4d21eb8486ea5bf3a1b93a713d` on core. The combined MindIE tree equals `507aeec` exactly. Both new heads retain identical production inputs to the existing built wheel.

The complete scheduler plan passed two validated warmups and a formal run for the unchanged single-operator benchmark, followed by two full validated decoder warmups and the complete four-arm protocol. Sixteen physical devices were leased, with eight active decoder ranks. All2,680 rank records validated and the job succeeded/drained.

| Comparison | Control (s) | Treatment (s) | Reduction | Positive blocks |
| --- | ---: | ---: | ---: | ---: |
| Native SDPA to FIA-only | 3.653875 | 3.208595 | 12.186520% | 8/8 |
| FIA-only to AscendC QKV | 3.206667 | 2.811683 | 12.317607% | 8/8 |
| Historical r8 to AscendC QKV | 2.808057 | 2.803509 | 0.161960% | 25/32 |

Both QKV timing gates passed. The r8 gain is 4.547916ms; paired99% interval [1.482076,7.613756]ms; A/A floor 3.129232ms.

The final and preceding isolated windows are compatible with the historical small positive increment. The third-round failed r8 gate remains explicitly retained. Do not replace the cross-window history with the best single run.

Both final MindIE heads passed71 focused/related CPU cases plus5 original normalization regressions. Their core15 / validation35 device cases and Omni3 device cases passed; 35 includes the same15 core cases. Applicable changed-file pre-commit checks passed. The original operator benchmark used `[4,1797,32,192]`, with formal host-wall medians0.20475ms Q/K and0.24252ms Q/K/V; this is an observation without a per-operator speedup claim.

Full output readback and raw native/FIA PSNR/SSIM are being completed. The stock T2VA source is unchanged Omni337; its earlier same-head two warmups and capture remain the serving-validity evidence with complete video/audio files. Full CPU/coverage governance runs are in progress at both MindIE heads. Manual Markdownlint was run and returned identical42 inherited MD024 diagnostics on core/dev, with candidate-only0. Test hardware selection correction is pending explicit user approval. The independent preliminary MindIE scores83/85 are preserved; the acceptance gate remains open until re-review.

## Complete precision and CPU results

All12 final FP32/RGB saved values agree bitwise and their storage hashes match all prior canonical values. Native/FIA rawRGB PSNR70.833113 and SSIM0.999960 are unchanged, with paired previews matching prior bytes. Both full CPU suites passed3268 cases and skipped9; their per-file coverage gate identified only new h3_vae_qkv_norm_rope.py at74.70%, below80%. Four meaningful additional CPU cases are under development; all original functions and classes retain identical ASTs. The first new native-stub fixture failed because the CPU-mode native entry is intentionally absent; its complete draft/run is retained and the corrected new fixture is isolated in a separate worktree.
