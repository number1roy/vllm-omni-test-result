# PR #10256 final-head evidence

<!-- pr10256-final-f7eda4f24d5a3e58b61dcb507810813b01d84829 -->
## Validation on the final rebased head

Base `a129b75a1d9c9f84b7b8dfae538ed01d07f1859f`. Candidate `f7eda4f24d5a3e58b61dcb507810813b01d84829`. The rebased PR retains the decoder-local JSON options.
CPU regression: 687 passed, 17 skipped. AI assistance: TRAE prepared the patch and validations. InferMatrixCopilot reviewed the pinned diff and evidence. Local advisory scores are 95/100 for code and 97/100 with evidence.

### Resident Video VAE

MiniMax-H3 Video VAE with the full fixed latent from the T2VA20 balloon prompt, seed 1101.
Eight Ascend 910B4-1 ranks in one exclusive 16-card lease, with FP16 decoder autocast.
The timer measures the slowest synchronized rank per decode, with two validated warmups and three resident measurements per arm.
Geometry uses the two bracketed native-default arms as the reference. Packing uses native 256/16 as the reference.

| Arm | Tile / overlap / K | Mean ± sample SD (s) | Peak allocated / reserved (GiB) |
| --- | --- | ---: | ---: |
| main-default | 256 / 64 / 4 | 3.655219 ± 0.000005 | 14.80 / 15.48 |
| native-default-before | 256 / 64 / 4 | 3.654109 ± 0.001099 | 14.80 / 15.48 |
| native-overlap | 256 / 16 / 4 | 2.070259 ± 0.001073 | 14.59 / 15.01 |
| native-tile-size | 192 / 64 / 4 | 3.318120 ± 0.000042 | 14.91 / 15.77 |
| packed-k2 | 256 / 16 / 2 | 1.859145 ± 0.000367 | 14.80 / 15.30 |
| packed-k4 | 256 / 16 / 4 | 1.865329 ± 0.000225 | 15.54 / 16.05 |
| native-default-after | 256 / 64 / 4 | 3.650673 ± 0.000857 | 14.80 / 15.48 |

| Geometry change | Measured time ratio | PSNR (dB) | SSIM | Video |
| --- | ---: | ---: | ---: | --- |
| Overlap 64 → 16 at tile 256 | 1.764× | 48.053801 | 0.995137 | [MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-final-f7eda4f2-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/exact-head-f7eda4f2-20261208/media/decoder-native-overlap.mp4) |
| Tile 256 → 192 at overlap 64 | 1.101× | 39.897588 | 0.976664 | [MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-final-f7eda4f2-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/exact-head-f7eda4f2-20261208/media/decoder-native-tile-size.mp4) |

[Native 256/64 reference MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-final-f7eda4f2-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/exact-head-f7eda4f2-20261208/media/decoder-native-default-before.mp4). Geometry changes are lossy for this case.
At 256/16, active K2/K4 and native match the complete full-decode uint8 and streaming FP32 bytes.
Full SHA-256 `4067ea3d1d9689cc16c6832c200e0736a3d5f9799e6a63a62180f7794b1b033a`. Streaming SHA-256 `3b34ef26fdb2cfb94ca98c99e3ead5e5860178f8bda10f013b0399470285557e`.
The unstacked K1 fallback matches its unstacked native reference. All seven correctness arms retain per-rank records.

### Complete T2VA request

20 DiT steps, seed 1101, 864×480, 24 fps, 294 frames and 12.25 s.
The candidate uses `{"video_vae_decode":{"tile_min_overlap":16,"tile_batch_size":1,"tile_size":256}}`.
Both arms use the same checkpoint and serving settings. Per arm, the table uses two validated warmups followed by three formal requests.

| Arm | Video VAE mean ± sample SD (s) | HTTP mean ± sample SD (s) | HTTP P50 / max (s) | Server peak (MiB) | Generated A/V |
| --- | ---: | ---: | ---: | ---: | --- |
| main | 3.744 ± 0.028 | 76.035 ± 0.386 | 76.026 / 76.425 | 18910 | [MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-final-f7eda4f2-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/exact-head-f7eda4f2-20261208/media/t2va-main-formal-1.mp4) |
| pr | 2.119 ± 0.026 | 74.473 ± 0.352 | 74.463 / 74.830 | 18488 | [MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-final-f7eda4f2-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/exact-head-f7eda4f2-20261208/media/t2va-pr-formal-1.mp4) |

Observed ratios in this window are **1.767×** for Video VAE and **1.021×** for HTTP.
The first formal video pair yields PSNR **42.265893 dB** and SSIM **0.961122** across all 294 frames.
Mean slowest-rank DiT times are 66.582 s for main and 66.750 s for the candidate.
Mean slowest-rank audio decode times are 2.417 s and 2.418 s.
The paired videos retain their original audio tracks. End-to-end timing includes serving and MP4 encoding.

[Versioned evidence and complete outputs](https://github.com/number1roy/vllm-omni-test-result/tree/pr10256-final-f7eda4f2-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/exact-head-f7eda4f2-20261208) · [Raw logs, tests, inputs and reproducer](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-final-f7eda4f2-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/exact-head-f7eda4f2-20261208/pr10256-f7eda4f2-records.zip) · [Output index](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-final-f7eda4f2-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/exact-head-f7eda4f2-20261208/records/output-index.json) · [SHA-256](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-final-f7eda4f2-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/exact-head-f7eda4f2-20261208/SHA256SUMS).
