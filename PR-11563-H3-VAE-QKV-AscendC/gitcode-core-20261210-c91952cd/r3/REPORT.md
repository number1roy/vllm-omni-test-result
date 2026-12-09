# Third-round current-head validation

Source pair: Omni `337f8756` on `ff276c73`; MindIE-SD `507aeec` on `26e8edb8`.

| Comparison | Control (s) | Treatment (s) | Reduction | Positive blocks |
| --- | ---: | ---: | ---: | ---: |
| Native SDPA to FIA-only | 3.649600 | 3.212814 | 11.968046% | 8/8 |
| FIA-only to AscendC QKV | 3.233616 | 2.858540 | 11.599268% | 8/8 |
| Historical r8 to AscendC QKV | 2.882456 | 2.879804 | 0.092021% | 22/32 |

The r8 gate **failed**: mean gain 2.652478 ms; paired 99% interval [-1.427193, 6.732148] ms; A/A floor 3.699917 ms. This window does not confirm the historical 0.233% incremental gain. FIA-only to QKV passed.

All 2,680 formal rank records passed source, path-count and output validation. All 12 saved FIA-enabled full FP32/RGB tensor storages agree bitwise and match the original fixed-latent hashes. Native SDPA to FIA raw RGB is PSNR 70.833113 dB and SSIM 0.999960 across 294 aligned frames.

CPU: Omni 118 focused, 126 adjacent with 5 skips; MindIE-SD 40 with 8 device-dependent skips. Device: 35 MindIE-SD and 3 Omni. Omni applicable pre-commit hooks passed. The stock T2VA check completed two warmups and capture: 20 steps, 294 frames, 24 fps, 480×864 and stereo 32 kHz audio; all three MP4 files have the same hash and played in Chromium.

A CPU-only experiment with the official checkpoint forward shows the runtime contract guard costs 523.55 ns per call; an LRU cache keyed by the code object costs 1362.32 ns. The cache proposal was rejected, with no production edits. See `measure-guard-cpu.py` and `guard-cpu-cost.json`.

The predeclared next experiment is `../h3-vae-qkv-pr-rebase-r4-isolated/`: unchanged source and thresholds, full-pool lease with eight active ranks. All earlier failures and historical claims remain retained.
