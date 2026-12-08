# PR #10256 final validation
Base `33e717a65fca182645ba992587ee393cb7fea4ec`. Candidate `48acaa5413c7d721dded3fb2c74daca04be8c20e`. Source tree `7eb677ccbd07b205409fd6f8e33d2c85c2826f04`.

Only `video_vae_decode.tile_size`, `tile_min_overlap` and `tile_batch_size` are supported through `--additional-config`. Explicit positive batch enables NPU scheduling; omission retains native scheduling. K1 disables scheduled batched forwards, with the native-fallback exception. Geometry changes are lossy.

## Resident Video VAE

The resident campaign reuses the frozen latent captured from the earlier 20-step balloon T2VA case as input; all outputs and timings below are regenerated on the pinned base/head. FP16 decoder autocast, eight ranks in one exclusive 16-card lease. Each arm has two validated warmups and three synchronized formal measurements. Loading, DiT and media encoding are excluded.

| Arm | Tile/overlap | Requested batch | Mean ± SD (s) | Peak allocated/reserved (GiB) |
|---|---|---|---:|---:|
| main-default | 256/64 | native | 3.663491 ± 0.000259 | 14.80/15.48 |
| native-default-before | 256/64 | native | 3.660061 ± 0.000472 | 14.80/15.48 |
| native-overlap | 256/16 | native | 2.072673 ± 0.000720 | 14.59/15.01 |
| native-tile-size | 192/64 | native | 3.322514 ± 0.000558 | 14.91/15.77 |
| packed-k2 | 256/16 | 2 | 1.862610 ± 0.000268 | 14.80/15.30 |
| packed-k4 | 256/16 | 4 | 1.867720 ± 0.000176 | 15.54/16.05 |
| default-packed-k4 | 256/64 | 4 | 3.450700 ± 0.000594 | 15.87/16.42 |
| native-default-after | 256/64 | native | 3.660075 ± 0.000349 | 14.80/15.48 |

| Geometry change | Time ratio | Gain clears measured noise gate | PSNR (dB) | SSIM | Viewing copy |
|---|---:|---|---:|---:|---|
| Overlap64→16 at tile256 | 1.766× | True | 48.053801 | 0.995137 | [MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/media/geometry-media-native-overlap.mp4) |
| Tile256→192 at overlap64 | 1.102× | True | 39.897588 | 0.976664 | [MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/media/geometry-media-native-tile-size.mp4) |

Bracketed native baseline drift: 0.000014 s. The component gate requires separated sample ranges and a mean gain above three times the larger within-arm range.

### Packing at fixed geometry

| Arm | Native 256/16 time ratio | Latency change (%) | Clears measured noise gate |
|---|---:|---:|---|
| packed-k2 | 1.113× | -10.135 | True |
| packed-k4 | 1.110× | -9.888 | True |

Packing memory tradeoff: K4 at 256/16 uses 15.5377 GiB peak allocated versus 14.5873 GiB for native execution at the same geometry. Default-geometry K4 uses 15.8658 GiB versus 14.7994 GiB for bracketed native execution. Compare time and memory together when selecting a limit.

## Complete output precision

80 rank records cover native, default, K1, K2, K4 and unstacked cases. Complete uint8 outputs and FP32 stream bytes match their same-geometry/topology references, with unchanged chunk boundaries and fixed inputs. This qualifies the tested model/shape/dtype/topology envelope.

## Single and dual card checks

| Topology | Geometry288/16 vs256/64 PSNR(dB) | SSIM | Default/JSON |
|---|---:|---:|---|
| p1 | 45.087607 | 0.990669 | Complete repeated byte parity with same-topology main |
| p2 | 45.087579 | 0.990669 | Complete repeated byte parity with same-topology main |

## Paired T2VA inference

Prompt: `Two red balloons float up past a brick building at dawn.` Requests are regenerated in this round: 20 DiT steps, seed 1101, 864×480, 24 fps, 294 frames, 12.25 s. Main uses default Video VAE parameters; candidate uses `{ "video_vae_decode": { "tile_min_overlap":16, "tile_batch_size":1, "tile_size":256 } }`. Other service/model settings are identical.

| Arm | Video VAE mean ± SD (s) | Server inference mean ± SD (s) | HTTP mean ± SD (s) | Generated A/V |
|---|---:|---:|---:|---|
| main | 3.709125 ± 0.025222 | 76.014333 ± 0.427440 | 76.020693 ± 0.427381 | [MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/media/t2va-main-formal-1.mp4) |
| pr | 2.163282 ± 0.022611 | 74.573333 ± 0.398530 | 74.579666 ± 0.398413 | [MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/media/t2va-pr-formal-1.mp4) |

Observed ratios: server inference **1.019×**; Video VAE **1.715×**; HTTP **1.019×**. Paired produced-video PSNR **42.265893 dB**, SSIM **0.961122** across all 294 frames. HTTP includes serving/postprocessing/MP4 overhead. These measurements apply to the tested model, input, topology and run window.

### All formal video pairs

| Pair | PSNR (dB) | SSIM |
|---|---:|---:|
| 1 | 42.265893 | 0.961122 |
| 2 | 42.265893 | 0.961122 |
| 3 | 42.265893 | 0.961122 |

![Main and candidate at three aligned frames](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/media/t2va-media-produced-frame-comparison.png)

Viewing comparison uses complete unresized zero-based frame indices 24, 147 and 276. Quality metrics above use all 294 aligned frames.

## Reproducibility and review

Final-head CPU/platform tests: **677 passed, 17 platform skips**. Ruff/format on 13 Python files, repository-selected mypy on eight test files, SPDX/import/device/test-mark gates and both Markdown files passed. Runtime versions and model file hashes are included in the reproduction records. Historical successful/failed/cancelled rounds retain original source identities. The first full performance attempt in this round failed during main T2VA warmup because its CANN cache directory was missing; the failed HTTP response, raw resident data and drained receipt are archived. Final timings use the successful complete rerun after directory provisioning. Current evidence is separate from those archives.

[Complete evidence](https://github.com/number1roy/vllm-omni-test-result/tree/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208) · [Records ZIP](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/pr10256-48acaa54-records.zip) · [Checksums](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/SHA256SUMS)

Related runtime discussion: [RFC #5948](https://github.com/vllm-project/vllm-omni/issues/5948). This is a model-local implementation; it does not implement the broader shared-runner/compile/disaggregation proposals.

AI assistance: TRAE implemented and validated the change. InferMatrixCopilot Direct and an independent reviewer assess the pinned code/evidence.

## Local pre-publication review

InferMatrixCopilot Direct code-only **95/100** and code-plus-evidence **97/100**, reviewed base `33e717a65fca182645ba992587ee393cb7fea4ec` and head `48acaa5413c7d721dded3fb2c74daca04be8c20e`. These are host-owned advisory scores under the repository rubric, validated through Direct knowledge/routing, not an automated Strict grader. Independent current-head code review: **100/100**. The complete independent evidence review and public access/render/playback checks are separate pending publication gates. All applicable source/CPU/NPU experiments and local generated-video playback passed.

## Review and evidence

InferMatrixCopilot Direct: **code95/100, code-plus-evidence97/100**; independent pre-review: **code100/100, code-plus-evidence100/100**. These are advisory local review scores under the pinned repository rubric; Direct validates host-owned scoring and is not an automated Strict grader. Reviewed candidate `48acaa5413c7d721dded3fb2c74daca04be8c20e`, experimental baseline/merge-base `33e717a65fca182645ba992587ee393cb7fea4ec`; publication target `5167974e7f9ed945420a11324c6fa8f731958f65` adds only TTS/Hy-SimulMT changes, independently checked for H3 compatibility.

[Complete raw FP32/RGB assets](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10256-functional-cleanup-20261208) preserve all outputs losslessly. Public source head, complete A/V downloads, SHA256 and actual report-image/browser-playback checks passed. Current remote DCO passed; required reviews/branch protection still determine merge readiness.

Final local independent review: **100/100**. Public packet and current source checks passed; original immutable evidence tag retains the first publication snapshot. These verification files form a separate append-only publication record. PR body overwrite and review-thread replies/resolution remain pending explicit body approval.

## Completed publication checks

All fourteen raw-output/checksum assets have anonymous GitHub redirects and final CDN HTTP200 responses with matching sizes. The checksum file was downloaded and hashed. Large-archive SHA256 values match GitHub server upload metadata; the large archives were not downloaded anew. All six formal A/V files were downloaded anonymously with matching SHA256 and complete software decode. Both unique formal videos played in Chrome, and the actual GitHub report image rendered. Source head48acaa54 is published and DCO passed.

The live target advanced to618418b2. The root compatibility check found only the additional two Ming-Image deployment/documentation paths, without H3 interaction; the actual experimental baseline remains33e717a6. See [target compatibility](MAIN-COMPATIBILITY-618418b2.md).

The current Read the Docs status is failure, but the actual build page states that the user manually cancelled build36495303. It does not establish a diagnosed source/documentation error. See [current checks](CURRENT-DOCS-CHECK-48acaa54.md). Required reviews and branch protection remain outside the local numerical score.

The [pre-replacement live PR body](pr-body-live-refreshed.md) is archived unchanged. Exact-body approval, PR body replacement and review-thread closure remain pending.
