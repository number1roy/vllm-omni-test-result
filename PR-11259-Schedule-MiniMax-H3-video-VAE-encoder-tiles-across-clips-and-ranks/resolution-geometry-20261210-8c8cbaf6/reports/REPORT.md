<!-- pr11259-resolution-geometry-supplement-20261210-8c8cbaf6 -->
## Resolution-dependent encoder geometry

Encoder geometry speedup depends on the actual aligned reference-input resolution, tile footprint and spatial utilization across VAE ranks. Tune tile size and minimum overlap against the model's dominant reference inputs and intended rank count; the generated output resolution does not determine the encoder grid.

This supplement uses unchanged candidate `8c8cbaf63ee446a4aea88c3359789b2040136076` and the frozen vLLM 0.34 environment above. Batch size is fixed at 1. The native control is 256/64. New 480P and 768P measurements share one eight-rank lease with native-before, 256/16, 288/16 and native-after arms; every arm completed two output-validated warmups and three formal calls. Latency is synchronized `encode_video`, using the maximum across ranks; DiT, decoding and startup are excluded. New native controls pool six bracketed samples. The original 720P-reference row reuses the preceding same-head three-call PR batch1/geometry comparison without mixing measurement windows.

The managed lease used physical devices 1-8. Another eight-card job overlapped on disjoint devices during part of the window; host CPU and memory bandwidth were shared. Resource snapshots, per-rank samples and the bracketed native controls are retained in the evidence.

| Reference class; frames; aligned W x H | Geometry | Native grid (tiles) | Tuned grid (tiles) | Tile reduction | Native encode (s) | Tuned encode (s) | Component speedup | Latency reduction | Tuned peak allocated (GiB) | Evidence |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 480P; 22; 480 x 864 | 256/16 | 5 x 3 (15) | 4 x 2 (8) | 46.67% | 0.854634 | 0.438222 | 1.950x | 48.72% | 4.202 | new |
| 480P; 22; 480 x 864 | 288/16 | 5 x 3 (15) | 4 x 2 (8) | 46.67% | 0.854634 | 0.548190 | 1.559x | 35.86% | 5.085 | new |
| 720P reference (aligned); 294; 704 x 1280 | 288/16 | 7 x 4 (28) | 5 x 3 (15) | 46.43% | 15.354314 | 9.840319 | 1.560x | 35.91% | 8.088 | reused |
| 768P; 294; 768 x 1376 | 256/16 | 7 x 4 (28) | 6 x 4 (24) | 14.29% | 15.441686 | 11.784281 | 1.310x | 23.69% | 7.756 | new |
| 768P; 294; 768 x 1376 | 288/16 | 7 x 4 (28) | 5 x 3 (15) | 46.43% | 15.441686 | 9.944955 | 1.553x | 35.60% | 8.639 | new |

Grids count spatial tiles per temporal clip, not all encoder calls for the full video. The exact checkpoint `split_tiles` method and warmup2 captures agree for the new cases. Configured overlap is a minimum; physical overlaps can be larger. The 720x1280 source video is represented by an actual 704x1280 aligned encoder input. The separate true 768P case contains all 294 source frames resized with bilinear scaling to 768x1376; its pixels are frozen across the four arms.

Native within-window ranges are 0.53% for 480P and 0.34% for 768P. These ranges describe six samples in one window and are not confidence intervals or cross-run stability evidence.

For the tested 480P input, **256/16 is the recommended experimental starting point**: it is faster than both the native control and the other tested geometry in this measurement window.

The selected 256/16 latency is 20.06% lower than the other tested geometry on this 480P input.

For the tested 768P input, **288/16 is the recommended experimental starting point**: it is faster than both the native control and the other tested geometry in this measurement window.

The selected 288/16 latency is 15.61% lower than the other tested geometry on this 768P input.

For 480x864, 256/16 and 288/16 both reduce the native 15-tile grid to eight tiles, so eight ranks each have one spatial tile. The smaller 256 tile has 21.0% less pixel area than a 288 tile; equal tile counts alone do not imply equal latency. For aligned 704x1280, 288/16 reduces 28 tiles to 15 and the maximum spatial tiles per rank from four to two. For 768x1376, 256/16 has 24 tiles and 288/16 has 15, so their rank workloads differ even though both remain distributed across eight ranks.

The earlier negative cases remain relevant: 320x320 has four spatial tiles under both geometries, enters the rank-local path, and pays more per-tile work at 288/16; 512x512 changes from nine tiles to four and falls below the eight-rank spatial threshold, losing distributed spatial encoding. These cases explain why resolution and rank utilization must guide geometry tuning and why a single global override is not supported.

These are optional **lossy geometry** starting points for the measured shapes and clip lengths; the checkpoint default remains 256/64. Changed moments, sampled latents and conditioning are retained in the numerical evidence. This supplement does not establish generated-video quality acceptance, generated-output losslessness, stable acceleration across workloads or end-to-end speedup. The separate batch-only bitwise statement remains confined to the previously measured native-geometry encoder outputs. Existing original-reference PSNR/SSIM and paired videos remain input-specific; representative production schedules still need paired quality validation. Decoder settings remain unchanged.

For both new inputs, native-before and native-after are bitwise equal in moments, sampled latents and conditioning. Both 256/16 and 288/16 differ from native in all three captured outputs. Maximum absolute errors and RMSE are archived; they are encoder tensor comparisons, with no generated-RGB PSNR/SSIM or quality-acceptance threshold inferred from them.

The supplemental numerical archive includes exact grids, all rank timings, raw output comparisons, frozen inputs, source binding and reproduction commands. The numerical packages are published in the versioned release linked from this directory.
<!-- /pr11259-resolution-geometry-supplement-20261210-8c8cbaf6 -->

