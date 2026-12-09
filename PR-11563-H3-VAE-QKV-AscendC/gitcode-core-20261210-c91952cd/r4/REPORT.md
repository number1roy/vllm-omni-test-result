# Isolated eight-rank repeat on unchanged source

Omni `337f8756` on `ff276c73`; MindIE-SD `507aeec` on `26e8edb8`. This one predeclared repeat reserved all 16 cards and exposed eight ranks to the unchanged original workload and statistical gates. The scheduler completed both full validated warmups and the formal phase, then drained the engine and guardian.

| Comparison | Control (s) | Treatment (s) | Reduction | Positive blocks |
| --- | ---: | ---: | ---: | ---: |
| Native SDPA to FIA-only | 3.655894 | 3.211763 | 12.148346% | 8/8 |
| FIA-only to AscendC QKV | 3.210502 | 2.815262 | 12.310837% | 8/8 |
| Historical r8 to AscendC QKV | 2.810499 | 2.804900 | 0.199210% | 26/32 |

Both QKV timing gates passed. The r8 gain is 5.598799 ms, with paired 99% interval [2.199605, 8.997993] ms and A/A floor 2.967231 ms.

This repeat is compatible with the historical small positive increment over r8. It does not erase the third-round failed gate: that complete window is kept in `../h3-vae-qkv-pr-rebase-r3/REPORT.md`. The incremental gain is sensitive to window variability. The full-rank invocation/output validation passed for all 2,680 records. Full tensor readback and native/FIA metrics are being collected.

After this repeat was declared, the user approved the MindIE-SD 961+253 split. The resulting core `c6cde94` and validation `2c12b91` have identical production inputs and their combined tree equals `507aeec` exactly. The final split-head experiment is separately predeclared under `../h3-vae-qkv-pr-rebase-r5-split-heads/`, before examining this formal result.

## Precision completion

The full readback verifies all12 saved FIA-enabled FP32/RGB outputs directly against the same-window reference. Their storage hashes match round3 and the original published values. Native/FIA rawRGB returns PSNR70.833113dB and SSIM0.999960; both encoded previews match round3 hashes. This enables lossless value-package reuse through `canonical-values-reuse.json`; the complete new original PT files remain in this experiment directory.
