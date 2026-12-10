## Contributor intent

The contributor requested controllable MiniMax-H3 video decoding with current speed/quality evidence. The measured variable is Video VAE decode latency, alongside full-request latency. Geometry reduces redundant spatial work; native-group scheduling changes the execution waves while retaining native group order and merge. This addresses the contributor’s Ascend T2VA benchmark workflow and need for reproducible performance/PSNR/SSIM/video comparisons.

## Purpose

Expose three decoder-only tile options through one `--additional-config` object, preserve native grouping/storage/cleanup, and retire superseded benchmark/mocks/report and environment/JSON controls. Omitted batch retains native scheduling; an explicit positive limit enables NPU scheduling. Native fallback preserves original groups, even when larger than the requested limit. Encoder behavior remains separate.

```bash
--additional-config '{"video_vae_decode":{"tile_min_overlap":16,"tile_batch_size":1,"tile_size":256}}'
```

## Validation on the final head

Base `33e717a65fca182645ba992587ee393cb7fea4ec`; head `48acaa5413c7d721dded3fb2c74daca04be8c20e`. Full versioned report: [48acaa54](https://github.com/number1roy/vllm-omni-test-result/blob/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/REPORT.md).

### Resident Video VAE ablations

All component outputs and timings were regenerated at the pinned base/head on eight Ascend 910B4 ranks with FP16 decoder autocast. The fixed input is the complete latent captured from the earlier 20-step balloon T2VA case; it produces 294 frames at 864×480. Each arm has two output-validated warmups and three synchronized formal measurements. Component timing excludes model loading, DiT, Audio VAE, media encoding and HTTP. Default-geometry native execution brackets the campaign before and after the other arms.

| Independent change | Reference mean (s) | Candidate mean (s) | Speedup | Latency reduction |
|---|---:|---:|---:|---:|
| Lossless packing: native → K4 at fixed 256/64 | 3.660068 | 3.450700 | **1.061×** | **5.72%** |
| Lossless packing: native → K2 at fixed 256/16 | 2.072673 | 1.862610 | **1.113×** | **10.13%** |
| Lossless packing: native → K4 at fixed 256/16 | 2.072673 | 1.867720 | **1.110×** | **9.89%** |
| Lossy overlap: 64 → 16, tile size fixed at 256, native scheduling | 3.660068 | 2.072673 | **1.766×** | **43.37%** |
| Lossy tile size: 256 → 192, overlap fixed at 64, native scheduling | 3.660068 | 3.322514 | **1.102×** | **9.22%** |

**All five component comparisons pass the measured noise gate:** formal sample ranges are separated, and the mean gain exceeds three times the larger within-arm range. Bracketed native baseline drift is 0.000014 s. These results support stable Video VAE decode improvement for both packing and geometry changes within the tested workload and measurement window. They qualify the measured parameter choices rather than arbitrary batch/geometry combinations.

At fixed geometry, complete pre-codec uint8 outputs and FP32 stream bytes match the native reference in the tested model/shape/dtype/topology envelope. Geometry changes are lossy; complete pre-codec RGB quality is measured separately:

| Independent geometry change | PSNR (dB) | SSIM | Viewing copy |
|---|---:|---:|---|
| Overlap 64 → 16 at tile size 256 | 48.053801 | 0.995137 | [MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/media/geometry-media-native-overlap.mp4) |
| Tile size 256 → 192 at overlap 64 | 39.897588 | 0.976664 | [MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/media/geometry-media-native-tile-size.mp4) |

Both geometry viewing copies use the same frozen latent as the [native 256/64 viewing reference](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/media/geometry-media-native-default-before.mp4). Their quality values are computed from complete pre-codec frames; the produced T2VA MP4 comparison below is a separate measurement.

### Complete T2VA requests

Prompt: `Two red balloons float up past a brick building at dawn.` Requests are regenerated in this round: 20 DiT steps, seed 1101, 864×480, 24 fps, 294 frames, 12.25 s. Main uses default Video VAE parameters; candidate uses `{ "video_vae_decode": { "tile_min_overlap":16, "tile_batch_size":1, "tile_size":256 } }`. Other service/model settings are identical. The campaign used eight Ascend 910B4 ranks in an exclusive 16-card lease; all arms used two output-validated warmups and three formal measurements.

| Arm | Video VAE mean ± SD (s) | Server inference mean ± SD (s) | HTTP mean ± SD (s) | Generated A/V |
|---|---:|---:|---:|---|
| main | 3.709125 ± 0.025222 | 76.014333 ± 0.427440 | 76.020693 ± 0.427381 | [MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/media/t2va-main-formal-1.mp4) |
| pr | 2.163282 ± 0.022611 | 74.573333 ± 0.398530 | 74.579666 ± 0.398413 | [MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/media/t2va-pr-formal-1.mp4) |

Observed ratios: server inference **1.019×**; Video VAE **1.715×**; HTTP **1.019×**. Paired produced-video PSNR **42.265893 dB**, SSIM **0.961122** across all 294 frames. HTTP includes serving/postprocessing/MP4 overhead. These measurements apply to the tested model, input, topology and run window.

The T2VA Video VAE mean saving is 1.545843 s, above the same conservative three-range threshold of 0.138519 s. HTTP E2E has an observed 1.90% mean improvement, with all three candidate formal samples below the baseline sample range. Applying that component criterion conservatively to E2E gives a 2.549853 s threshold versus the observed 1.441027 s saving. E2E is therefore reported as an observed benefit in this window; stable E2E improvement across workloads or longer periods remains unproven.

All three formal video pairs have the same measured PSNR and SSIM; full per-frame logs are linked in the report.

### E2E memory, A/V alignment and stage attribution

E2E peak memory at the same 294 frames, 864×480 and 20 steps is 18,910 MB for main and 18,488 MB for the candidate. All three pairs have video/audio start 0.0 s and duration 12.25 s; decoded PCM is byte-identical (3,137,536 bytes, SHA256 `0a3f33c6e17219c8d6af471bb25083e7e818a95d1c8e62132ba8d6e3598e89db`).

| Stage | Main mean (s) | Candidate mean (s) |
|---|---:|---:|
| Prompt encode | 0.344540 | 0.365039 |
| Diffusion | 66.590654 | 66.718244 |
| Video VAE | 3.709125 | 2.163282 |
| Audio VAE | 2.416639 | 2.417123 |
| Pipeline forward | 74.792419 | 73.347752 |
| Server inference | 76.014333 | 74.573333 |
| HTTP | 76.020693 | 74.579666 |

HTTP P50/P100 is 76.072980/76.419525 s for main and 74.585161/74.975303 s for the candidate; Video VAE P50/P100 is 3.720853/3.726348 s and 2.152236/2.189293 s. Diffusion and Audio VAE remain effectively unchanged, isolating the measured gain to Video VAE.

![Main and candidate at three aligned frames](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/media/t2va-media-produced-frame-comparison.png)

Viewing comparison uses complete unresized zero-based frame indices 24, 147 and 276. Quality metrics above use all 294 aligned frames.

Resident/native/K2/K4 precision, independent geometry, P1/P2 quality, raw rank records and all six formal A/V outputs: [evidence](https://github.com/number1roy/vllm-omni-test-result/tree/pr10256-functional-cleanup-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208).

K2 is slightly faster than K4 at 256/16 in this window. K4 peak allocated 15.5377 GiB; same-geometry native 14.5873 GiB. Default K4 peak 15.8658 GiB; bracketed native 14.7994 GiB.

Changing tile geometry is lossy. Packing results qualify only the measured model/shape/dtype/topology envelope. Final-head CPU/platform tests: **677 passed, 17 platform skips**. All selected Ruff/format, repository mypy, source/test policy and Markdown checks passed. NPU validation covers **80 complete precision rank records**, **15 P1/P2 records**, **192 resident timing rank records**, and six formal A/V responses.

Related design: [VAE patch parallelism](https://github.com/vllm-project/vllm-omni/blob/48acaa5413c7d721dded3fb2c74daca04be8c20e/docs/design/feature/vae_parallel.md) and [runtime RFC #5948](https://github.com/vllm-project/vllm-omni/issues/5948).

AI assistance: TRAE implemented and validated the patch; InferMatrixCopilot Direct and an independent reviewer reviewed the pinned code/evidence.

## Review and evidence

InferMatrixCopilot Direct: **code95/100, code-plus-evidence97/100**; independent pre-review: **code100/100, code-plus-evidence100/100**. These are advisory local review scores under the pinned repository rubric; Direct validates host-owned scoring and is not an automated Strict grader. Reviewed candidate `48acaa5413c7d721dded3fb2c74daca04be8c20e`, experimental baseline/merge-base `33e717a65fca182645ba992587ee393cb7fea4ec`; publication target `618418b2343a05a1484dc13382868f3d4ace36a1` adds TTS/Hy-SimulMT and Ming-Image deployment/documentation changes after the experiment freeze. The independent reviewer checked the first target advance to `5167974e`; the root reviewer checked the subsequent two-file Ming-Image patch. No H3 interaction was identified. The experimental baseline remains `33e717a6`.

[Complete raw FP32/RGB assets](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10256-functional-cleanup-20261208) preserve all outputs losslessly. Public source head, complete A/V downloads, SHA256 and actual report-image/browser-playback checks passed. Current remote DCO passed. The Read the Docs check reports failure, but its build page states that the user manually cancelled build [36495303](https://app.readthedocs.org/projects/vllm-omni/builds/36495303/); it does not establish a source/documentation error. Required reviews and branch protection still determine merge readiness.

[Final review and publication verification](https://github.com/number1roy/vllm-omni-test-result/blob/pr10256-functional-cleanup-20261208-verified/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/functional-cleanup-20261208/final-verification/REPORT-FINAL-48acaa54.md). Historical measurements and prior PR bodies remain archived; current claims use only this final-head campaign.

## Doc-only follow-up

Commit `1482788e7399c02c890fd141de9b8808d60ffa6f` removes redundant private/test docstrings and trims the two documentation sections. It does not change executable logic: after stripping docstrings, every modified Python file has the same AST as `48acaa54`; `pytest --collect-only` returns the same 383 test IDs; the CPU suite reports 677 passed and 17 platform skips. NPU measurements above remain bound to `48acaa54`; the follow-up changes no runtime code. GitHub base advanced to `ff276c73d507b318617a0bf43906a31711ed7308` after the freeze; this follow-up does not rebase. The PR's video VAE files (`vae.py`, `vae_reshape.py`, `pipeline_minimax_h3.py`, `pipeline_minimax_h3_decoder.py`) are not in the base diff; NPU measurements remain bound to `48acaa54`. Claim-evidence artifacts are unchanged and remain accessible. Targeted NPU reinforcement at `1482788e`: 8 Ascend 910B4 ranks ran native 256/16 vs K2 256/16 on the complete frozen latent. Both arms produce identical full uint8, stream FP32 and RGB hashes (`4067ea3d…`, `c75a212a…`, `05319b14…`). Job `npuq-4d311de76a7b4ee0b0f9ed985c755fc9` succeeded/drained in 172.5 s; see [targeted parity](https://github.com/number1roy/vllm-omni-test-result/blob/2950d016db1626e0b6fc0bc6558eabdc7f43f4f5/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/doc-cleanup-targeted-20261209/README.md). This is a targeted check, not a full campaign rerun. The two decoder docs now state that `1` prevents cross-chunk batched forwards, not native stacked forwards, and is not a hard cap on native fallback. The added docstring at `test_minimax_h3_offload.py:48` was removed; the test body and assertions, including `decode_tiling=None`, are unchanged. Read the Docs build `36509342` for the previous doc-only head completed successfully in 432 s; the new head's build is tracked separately.

