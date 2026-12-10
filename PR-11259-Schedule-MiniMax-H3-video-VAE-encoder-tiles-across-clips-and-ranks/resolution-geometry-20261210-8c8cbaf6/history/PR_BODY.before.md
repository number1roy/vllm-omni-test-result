<!-- lbw-pr6-main86563342-publication-20261201 -->
Reference-video encoding can batch equal-length clips and spatial tile samples to fill otherwise idle VAE ranks.

## Contributor intent (required human answers)

Reuses the contributor's answers recorded in #9415 for the MiniMax H3 tile work. This PR is the separate encoder-only change; the decoder and residency controls mentioned there are out of scope.

1. **What outcome do you want to achieve?** Accelerate MiniMax H3 VAE inference.
2. **What is the highest-leverage variable for that outcome?** VAE and overall inference latency; tile batching and configurable tile size/minimum overlap for balancing workers, and independent DLO VAE/text-encoder residency switches for reducing weight transfers.
3. **How will this work move that variable?** Reduce MiniMax H3 VAE time and improve overall inference latency through the acceleration and residency controls, separated into four reviewable changes.
4. **Whose customer or user needs does this address?** Users running MiniMax H3 through vLLM-Omni on Ascend NPUs who need efficient inference.

## Purpose

Native tile geometry remains the default. Object/layout metadata uses the matching Gloo coordinator while device tensors retain the native device group. Guide and edit conditioning use native encoding options. Split-stage integration forwards the existing shared-memory stage identity, preserves required zero-audio wire metadata and retains complete prompt conditioning.

Enable this option through the existing serving command:

```bash
--additional-config '{"video_vae_encode":{"tile_batch_size":4}}'
```

Affected documentation: [MiniMax-H3 NPU recipe](https://github.com/number1roy/vllm-omni/blob/6160f04039247b1e1ece7631eabf74569024456e/recipes/MiniMaxAI/MiniMax-H3-NPU.md). Configuration, default behavior and compatibility are documented there.

## Test Plan

**vLLM Version:** 0.34.0; source `62d4bc3c7e33b1b6c906e233e6af2d3506c482ca`, vLLM-Ascend `19c063b5471f90e158e163d27c2e0cc54af1700e`. Python 3.12, torch 2.10.0+cpu, torch_npu 2.10.0.post7, CANN 9.3 and ATB 9.3 CXX11 ABI1 on Ascend910B4-1.

**vLLM-Omni Commit:** published `6160f04039247b1e1ece7631eabf74569024456e`, based on frozen upstream main `8656334235dcd1c034dc61443fbcf6e3c4550ce3`. Its production and test bytes match the accepted local source; the published guide whitespace cleanup is retained where applicable. The actual runs predate this packaging commit and are bound by the recorded file hashes; publication does not introduce a new numerical implementation.

Focused tests use the recorded selector `-m 'core_model and cpu' --run-level core_model`. Exact commands, targets, environment and complete test logs are in [the test/publication records](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr6-main86563342-20261201/pr6-main86563342-test-and-publication-records.tar.gz). Matching-head remote CI is tracked separately; no remote CI pass is asserted here. Full pre-commit/mypy, other hardware and broad model regressions are outside the reported focused coverage.

## Test Result

129 focused encoder, tiling, payload, real shared-memory, complete wire-to-packed-layout and default/inherited deployment regressions passed.

Joint reference/repeat/guide/edit requests returned HTTP 200 with byte-identical native conditioning and RGB/audio. A real TP2/USP4 split loaded 1040/870 checkpoint weights, obtained TP CPU groups through the actual coordinator and served two 107-frame 480×864 requests. With generic AR prefix caching and chunked prefill disabled, the complete `[810,5120]` BF16 conditioning and text/encode/RGB/audio/MP4 repeats were byte-identical.

All experiment-owned services and temporary inference processes were released.

## Evidence and reproduction

- [Raw paired tensors, media, configs and traces](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr6-main86563342-20261201/pr11259-closure-main86563342-evidence.tar.gz); SHA256 `fd20434cf7276fda183d859593b7568646d24bdc2976671ae0271531833acf89`.
- [Reproduction supplement](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr6-main86563342-20261201/pr6-main86563342-reproduction-supplement-v3.tar.gz): all six PRs, 13 replay cases, 30 request configurations and 73 runtime-source checks. No weights are bundled.
- [Published source index](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr6-main86563342-20261201/published-source-index.json) links the pushed commits to the accepted patches, file hashes and archive signatures.
- [Evidence release](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr6-main86563342-20261201).

<!-- lbw-pr11259-batch-lossless-geometry-lossy-20261201 -->
## Accuracy scope: batch-only lossless; geometry changes lossy

**Changing only `tile_batch_size` from 1 to 4 is lossless (bitwise) in the validated cases below**, with native `tile_size=256` / `tile_min_overlap=64`, source, checkpoint, input pixels, software and each pair's NPU topology fixed. This is the validated initial recipe. Other batch sizes, shapes, hardware and software require their own bitwise check.

A new real-weight encode-only comparison at published source `6160f040` measured the following on Ascend 910B4-1. Raw FP32 moments, sampled FP32 latent and returned FP32 conditioning all have **zero differing values, max absolute error 0 and RMSE 0**:

| Frozen pixel input T×H×W | Moments | Sampled latent | Conditioning |
| --- | --- | --- | --- |
| 294×1280×704 | bitwise | bitwise | bitwise |
| 52×512×512 | bitwise | bitwise | bitwise |
| 22×864×480 | bitwise | bitwise | bitwise |
| 22×256×256 | bitwise | bitwise | bitwise |

All four ranks agree, and each case's nine formal A1/B/A2 runs reproduce identical conditioning bytes after two warmups per block. Actual forward sample counts demonstrate batching: long-case rank 0 changes from 126 single-sample forwards to 32 forwards containing three or four samples. The small grid exercises the existing rank-local fallback. Long/normal cases use cards 0–3; short cases use the available 1/2/3/7 group, with the same physical group in both arms of each pair. No cross-run speed comparison is made.

The original 12.25 s / 24 fps reference supplies all 294 long-case frames, resized once from 720×1280 to 704×1280 for conditioning patch alignment. The checkpoint selects 39 frames from the 52-frame input. Input pixels are frozen; latents are outputs under comparison. The existing encoder sampling seed 42 is retained. This harness runs no DiT or decoder and changes no decoder parameters. The initial unaligned 720×1280 probe was rejected by patchification; the primary run completed long/normal comparisons before an 18-frame input was rejected by the checkpoint's minimum 22. Its planned 9-frame case did not run. These process exits are retained, and the two valid 22-frame retries completed successfully. Rejected or unrun cases are not counted as passes. A separate saved-file byte comparator detects a deliberately changed value. Existing native-geometry joint pipeline evidence remains the downstream RGB/audio/MP4 parity evidence; this new run adds component/boundary coverage.

**Changing `tile_size` and/or `tile_min_overlap` is a separate lossy, experimental optimization.** Tile coverage, padding and blending can change reference conditioning. Reusing the same-source/model/text-conditioning/seed/TP2+USP4 two-step Ref2VA control, with **batch 4 fixed in both arms** and only **256/64 → 288/16** changed, gives raw RGB PSNR **26.817539 dB**, mean SSIM **0.9268236**, minimum frame SSIM **0.8847485** and raw FP32 audio SNR **16.650017 dB**. Both arms repeat deterministically. This demonstrates lossiness and does not establish generally acceptable quality for 288/16 or production 20/40-step quality acceptance. Historical longer-schedule measurements retain their own source/workload.

Supplementary downloadable evidence under `PR-11259/batch-only-20261201`:

- [Report, raw tensor ZIP index and reproduction instructions](https://github.com/number1roy/vllm-omni-test-result/blob/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201/README.md).
- [Video-free experiment records ZIP](https://github.com/number1roy/vllm-omni-test-result/raw/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201/batch-only-records.zip), with full logs, configs, per-rank results, source/input/checkpoint signatures, verification scripts and preserved rejection records.
- [Batch comparison summary](https://github.com/number1roy/vllm-omni-test-result/blob/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201/summary.json), [independent saved-file verification](https://github.com/number1roy/vllm-omni-test-result/blob/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201/saved-pair-verification.json) and [artifact SHA256/size manifest](https://github.com/number1roy/vllm-omni-test-result/blob/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201/artifacts.json). All raw tensor ZIPs are uploaded separately in the [same directory](https://github.com/number1roy/vllm-omni-test-result/tree/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201); the long-case pair is [batch 1](https://github.com/number1roy/vllm-omni-test-result/raw/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201/original294-batch1-tensors.zip) / [batch 4](https://github.com/number1roy/vllm-omni-test-result/raw/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201/original294-batch4-tensors.zip).
- [Geometry side-by-side preview: left 256/64, right 288/16](https://github.com/number1roy/vllm-omni-test-result/raw/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201/geometry-side-by-side-preview.mp4) (0.16 MB, muted); [256/64 with original audio](https://github.com/number1roy/vllm-omni-test-result/raw/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201/geometry-256-64-preview.mp4) (1.18 MB) and [288/16 with original audio](https://github.com/number1roy/vllm-omni-test-result/raw/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201/geometry-288-16-preview.mp4) (1.16 MB). Each is below 10 MB. Quality metrics use raw tensors rather than these compressed previews.
- [Exact original reference video](https://github.com/number1roy/vllm-omni-test-result/raw/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201/reference-original294.mp4) (7.60 MB) and [reused geometry metric records](https://github.com/number1roy/vllm-omni-test-result/blob/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201/geometry-comparison.json).

Timings and peak memory are retained as diagnostics; no new stable-speedup or E2E claim is made. The long encode-only case's peak allocated memory is 7.74 GB at batch 1 versus 18.53 GB at batch 4. All processes and NPU resources owned by these experiments were released.
<!-- /lbw-pr11259-batch-lossless-geometry-lossy-20261201 -->

AI assistance: TRAE CLI assisted with implementation, review, focused tests, NPU validation, evidence preparation and this description. All reported measurements come from retained executed runs.

<!-- lbw-preserved-experiment-history-20261201 -->
## Historical experiments, comparisons and scoped declarations

The experiment tables, paired outputs, input/configuration details and declarations below are recovered from this PR's description immediately before the 2026-12-01 main86563342 publication update. Their original numbers and links are preserved. Each result applies to its originally recorded source, model, workload, hardware and measurement window; it is not a rerun or a new performance/quality declaration for the current head. The current-head verification and recommendations remain above. In particular, the current native-geometry recommendation for #11259 is unchanged.

### Historical output comparison

![PR #11259 recorded output comparison](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/ref2va-contact-sheet.jpg)

Original Ref2VA 256/64 versus explicit 288/16 geometry output comparison. The old geometry results apply to their recorded workload; they do not override the current native-geometry recommendation or the separately recorded geometry-quality counterexample.

### Original configuration, data tables and declarations

### Test Plan

**Current implementation:** `639e8f632`, rebased without conflicts onto upstream `main` `f17111729`. All five commits have equivalent patch content under `range-diff`. The encoder, tiling, temporal and reference-input processing modules are byte-identical to the candidate used in the completed NPU measurements.

**Post-rebase checks:** 437 relevant tests passed, 2 skipped. Pinned Ruff 0.14.10, format, SPDX, forbidden imports, device API, test marks and recipe Markdown checks pass. The namespace change test files pass mypy 3.10. The full PR type check reports one existing missing annotation for `calls` in `test_vae_encode_tiling.py:56`; it reproduces on the previous PR head `d6901a6cf`, and this file was kept unchanged. New-head GitHub CI results are pending.

**Measurement versions:** vLLM 0.34.0 (Ascend nightly). Historical batch-4 measurements below used `06b817ebd` plus the review fix on baseline `27db0acbb` and predate the public key rename. Geometry and one-step service measurements use the separately pinned `0480acbac` baseline and `9ecd95a84` candidate with the namespace overlay. These are retained measured results, not a new benchmark of the rebased head.

**Correctness and performance, main vs this PR.** Real Ref2VA checkpoint, `MiniMaxH3VideoVAE.encode_video`, 8× Ascend 910B4-1 (cards 0–7, one HCCL module; driver 25.5.0, CANN 9.3.0, PyTorch 2.10.0+cpu, torch_npu 2.10.0.post7). The historical batching baseline is `27db0acbb`. Both sides use the checkpoint geometry `256/64`; this PR also sets `video_vae_encode.tile_batch_size=4`. Inputs are 52-frame uint8 RGB references generated from `numpy.random.default_rng(20261127).integers(0, 256, shape, dtype=np.uint8)`. Each process runs 2 warmups and 5 measured repeats; the table reports the slowest rank's median. The two main runs bracket the PR run (main → PR → main) and their medians are averaged as the control; main drift is ≤0.1%.

**Regression.**

```bash
python -m pytest -q -m cpu tests/diffusion/models/minimax_h3 \
  tests/model_executor/models/test_minimax_h3_encoder_payload.py
```
### Test Result

#### Downloadable evidence and video previews

[Evidence directory and reproduction notes](https://github.com/number1roy/vllm-omni-test-result/tree/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259) · [Artifact sizes and hashes](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/artifact-manifest.json) · [SHA256SUMS](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/SHA256SUMS)

The public evidence set contains raw per-rank measurements, tile schedules, deduplicated original tensors with a complete path map, frozen source/configuration, reproduction scripts, regression checks, and frame-level quality records. **All ZIPs exclude video files.** Download and extract all three ZIPs into the same folder; the README explains tensor restoration. Every link below is pinned to evidence commit `bb439659dd856595e1f57cab3663996ddfb39bb2`.

| Evidence archive | Size | Download |
| --- | ---: | --- |
| Records, scripts, reports and manifests | 1.45 MB | [PR11259-evidence.zip](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/PR11259-evidence.zip) |
| Tensor payloads, part 1 | 66.52 MB | [PR11259-tensors-01.zip](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/PR11259-tensors-01.zip) |
| Tensor payloads, part 2 | 49.06 MB | [PR11259-tensors-02.zip](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/PR11259-tensors-02.zip) |

**40-step Ref2VA video previews** — seed 1101, 294 frames at 24 fps, 12.25 seconds; encode batch 1, geometry 256/64 versus 288/16, decoder settings unchanged. All previews are below 10 MB. Click a video link or the comparison image to open the compressed preview.

| Preview | Size | Video |
| --- | ---: | --- |
| main 256/64 | 1.70 MB | [Baseline preview](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/ref2va-main-256-64-preview.mp4) |
| PR 288/16 | 1.71 MB | [Candidate preview](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/ref2va-pr-288-16-preview.mp4) |
| Synchronized comparison, main left / PR right | 0.72 MB | [Side-by-side preview](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/ref2va-side-by-side-preview.mp4) |

[![Matched frames: main on top, PR below](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/ref2va-contact-sheet.jpg)](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/ref2va-side-by-side-preview.mp4)

For metric verification, [baseline original](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/originals/ref2va-main-256-64.mp4) and [candidate original](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/originals/ref2va-pr-288-16.mp4) are published separately from the ZIPs. The reported **PSNR 40.439381 dB / SSIM 0.984474** are based on those original full-resolution videos, not the re-encoded/scaled previews. The [exact reference input](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/inputs/reference-input.mp4) and representative [one-step baseline](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/originals/dit1-main.mp4) / [one-step candidate](https://github.com/number1roy/vllm-omni-test-result/blob/bb439659dd856595e1f57cab3663996ddfb39bb2/PR-11259/originals/dit1-pr-288-16.mp4) outputs are also available. One-step videos are execution/timing evidence only.

#### Speedup against main (batch size 4, tile 256 / overlap 64)

| Reference video | Tile grid | main | This PR | Speedup | Peak allocated |
| --- | --- | ---: | ---: | ---: | --- |
| 52 frames, 320×320 | 2×2 (4 tiles) | 2.497 s | 0.994 s | **2.51×** | 4.11 → 14.15 GiB |
| 52 frames, 480×864 | 5×3 (15 tiles) | 1.276 s | 1.205 s | 1.06× | 4.36 → 14.32 GiB |
| 52 frames, 768×1344 | 7×4 (28 tiles) | 2.562 s | 2.297 s | 1.12× | 4.85 → 14.90 GiB |

Reading the numbers:

- **320×320** has fewer spatial tiles (4) than ranks (8). main repeats the full grid on every rank; this PR gives each rank one `(clip, tile)` task, hence 2.5×.
- **480×864 / 768×1344** already have at least one tile per rank, so main does not duplicate work. The remaining gain is batched forwards and fewer launches: 6–12%.
- Batch 4 raises peak allocated memory from about 4–5 GiB to about 14–15 GiB at 256×256 tiles. Keep `video_vae_encode.tile_batch_size` at `1` where device headroom is limited.

#### Bitwise parity (same geometry, batch 4 vs main)

| Reference video | Posterior moments | Sampled FP16 latent | Conditioning rows |
| --- | --- | --- | --- |
| 320×320 | byte-identical | byte-identical | byte-identical |
| 480×864 | byte-identical | byte-identical | byte-identical |
| 768×1344 | byte-identical | byte-identical | byte-identical |

Every tensor was compared as raw contiguous CPU bytes on all eight ranks, in both main runs and the PR run. No tolerance is used.

#### Isolation (image and control conditioning)

| Revision | Video geometry | Image latent | Control latent |
| --- | --- | --- | --- |
| Previous head | 256/64 → 192/32 | `8c64fef4…` → `4ee59657…` (changed) | `a7361c3f…` → `953badb3…` (changed) |
| This PR | 256/64 → 192/32 | unchanged | unchanged |

#### Ref2VA: video-reference encoder tile geometry (lossy opt-in)

This is an **encoder-only configuration change**: both arms keep batch size `1` and leave all decoder settings unchanged. Changing the spatial tile grid and minimum overlap is a **lossy, opt-in optimization**: it can change the reference-video conditioning and the final generation. The paired video metrics below measure difference from the default, not visual acceptability.

Baseline: upstream `main` `0480acbac`. Candidate: the #11259 patch series replayed unchanged on the same `main` (`9ecd95a84`), plus the local namespace-only patch under test. That measurement was completed locally before this publication rebase.

Same local Ref2VA checkpoint and eight Ascend 910B4-1 cards, sequential serving runs, identical uploaded reference MP4, recorded Chinese-language prompt (English rendering: `White doves take flight from the ground as three fighter jets roar into the distance, trailing colored smoke`; the exact original is retained in the experimental `request.json` records), 40 requested DiT steps, seed `1101`, 736×1280 native output, 294 frames at 24 fps (12.25 s).

| Setting | main | #11259 candidate |
| --- | ---: | ---: |
| Encoder tile / minimum overlap (px) | 256 / 64 | 288 / 16 |
| Encoder tile batch size | 1 | 1 |
| Decoder geometry / batching | unchanged | unchanged |

##### Reference Video VAE encode component (same input)

Two warmups and three timed repeats per arm; each repeat uses the slowest synchronized rank. The main control is the average of the two bracketing medians. The PR at 256/64 is an attribution control, not a third generation.

| Arm | Encoder median (s) |
| --- | ---: |
| main 256/64 (before) | 15.285 |
| PR 288/16 | 9.799 |
| PR 256/64 | 15.304 |
| main 256/64 (after) | 15.316 |

Measured encoder ratio: **1.561× vs bracketed main**, **1.562× vs the same PR at 256/64** (main drift 0.20%). The encoder conditioning is bitwise identical between main and PR at 256/64; the two geometries on the PR differ.

##### Minimum validation: repeated encode component and one-step service probe

At `tile_batch_size=1`, the opt-in `288/16` geometry produced reproducible **Video VAE encode component** gains in the measured windows and cases below. This is a geometry configuration gain: on the same PR at `256/64`, conditioning is bitwise identical to main and encoder timing is unchanged within the measured spread. Changing geometry remains **lossy**; it changes conditioning, and the 40-step PSNR/SSIM below remain the quality comparison.

The original frozen reference input was repeated in a second window on Ascend 910B4-1 cards 8–15, with the same pinned base `0480acbac` and candidate `9ecd95a84` plus the namespace overlay. The prior window used cards 0–7. All inputs and source copies were hashed. An identical extra profiler target, `video_vae.encode_video`, was enabled in both service source copies; decoder settings were unchanged.

For each component case: two warmups and three timed repeats per arm, ordered main → PR 288/16 → PR 256/64 → main. Each repeat uses the slowest synchronized rank. The control is the average of the two main medians. The two resized shorter cases are coverage probes derived from the same MP4; they are not independent quality evaluations.

| Fixed RGB input (W×H) | Frames / duration | main 256/64 control (s) | PR 288/16 (s) | Encode speedup | Latency reduction |
| --- | --- | ---: | ---: | ---: | ---: |
| 704×1280 | 294 / 12.25 s | 15.308030 | 9.838038 | **1.556×** | 35.73% |
| 480×864 | 48 / 2 s | 1.275751 | 0.816360 | **1.563×** | 36.01% |
| 768×1376 | 120 / 5 s | 5.965956 | 3.832002 | **1.557×** | 35.77% |

For the original input, the first and second window ratios are **1.561× / 1.556×**. Same-geometry conditioning hashes and the tuned conditioning hash both reproduced across the two windows. Actual tile grids were verified on every rank: `7×4 → 5×3` for the original and 768P cases, and `5×3 → 4×2` for 480P. Every encoder forward had sample batch size 1. The same-geometry controls were compared byte for byte from saved tensors; the changed geometries differed in each case.

All component savings exceeded three times the larger of the observed repeat range and bracketing baseline drift. This is an empirical spread check over three samples, not a confidence bound or evidence for other Ascend generations/workloads.

**One-step Ref2VA service validation.** Same uploaded reference, prompt, seed 1101, 294 output frames at 24 fps and 736×1280; main → PR 288/16 → main, one warmup and three timed requests per arm. All 12 requests returned HTTP 200 with verified bytes, MP4 hashes and 12.25-second streams. The 1-step outputs are execution/timing evidence only. Each arm reproduced its own output hash, and the trailing main reproduced the initial main hash.

| Service arm | Three hot video-only encode times (s) | Median (s) |
| --- | --- | ---: |
| main, before | 15.730153 / 15.672196 / 15.671097 | 15.672196 |
| PR 288/16 | 10.071355 / 10.090339 / 10.082688 | 10.082688 |
| main, after | 15.603649 / 15.574820 / 15.532344 | 15.574820 |

Bracketed service Video VAE encode control: **15.623508 → 10.082688 s**, **1.550×**, **35.46% lower latency**. Saving: 5.540820 s; largest within-arm range: 0.071305 s; baseline drift: 0.097376 s. Timing isolates `video_vae.encode_video`, excluding audio encode, DiT and decoding. Full request wall times have additional warm-state variation; a stable end-to-end speedup is not claimed.


Raw component timings: slowest rank per repeat (seconds)

```json
{
  "original": {
    "main-a1": [
      15.314694637432694,
      15.302914330735803,
      15.317838441580534
    ],
    "pr-288": [
      9.880166137591004,
      9.809340056031942,
      9.838037924841046
    ],
    "pr-256": [
      15.31023520231247,
      15.327777598053217,
      15.306226195767522
    ],
    "main-a2": [
      15.301364881917834,
      15.308898547664285,
      15.282679822295904
    ]
  },
  "480p-2s": {
    "main-a1": [
      1.2727315556257963,
      1.27282870747149,
      1.2727961670607328
    ],
    "pr-288": [
      0.8196266945451498,
      0.8152779508382082,
      0.8163601942360401
    ],
    "pr-256": [
      1.2745842449367046,
      1.2742379270493984,
      1.2759464718401432
    ],
    "main-a2": [
      1.2787066362798214,
      1.2802754882723093,
      1.2727450467646122
    ]
  },
  "768p-5s": {
    "main-a1": [
      5.961866158992052,
      5.970544658601284,
      5.965771432965994
    ],
    "pr-288": [
      3.8320018630474806,
      3.82777913287282,
      3.8485029228031635
    ],
    "pr-256": [
      5.971362255513668,
      5.97930751927197,
      5.969386091455817
    ],
    "main-a2": [
      5.964166283607483,
      5.967555904760957,
      5.966141041368246
    ]
  }
}
```



Only the frozen local candidate and named inputs above were validated. No source was pushed by this experiment; the PR remains Draft. Prior failed setup runs were retained and excluded, and all owned NPU resources were released.

##### End-to-end generation and video comparison

Exploratory serving result: one successful full 40-step request per arm on a newly started service, excluding service startup. These are observed ratios, not repeat-validated end-to-end speedup claims.

| Timing | main (s) | PR (s) | main / PR |
| --- | ---: | ---: | ---: |
| Media-conditioning encode (includes audio) | 45.887 | 40.628 | 1.129× |
| DiT denoise | 2478.482 | 2475.412 | 1.001× |
| Video VAE decode (same settings) | 7.660 | 7.622 | 1.005× |
| Pipeline forward | 2597.670 | 2589.322 | 1.003× |
| HTTP request wall time | 2577.732 | 2568.860 | 1.003× |

Both requests returned HTTP 200 (14,420,519 / 14,508,042 bytes). Against the baseline generation, the tuned output measures **40.439381 dB PSNR** and **0.984474 SSIM** (decoded native YUV, all 294 frame pairs, all planes; audio excluded). A fixed seed does not make different conditioning equivalent. No general quality-preservation claim is made.

Both generated MP4s and compressed previews are now publicly available in the evidence links above. A matched-frame inspection at frames 24, 96, 168 and 264 shows similar composition and progression, with local differences including the foreground birds and smoke. This is a spot check, not a general quality verdict.

#### Ref2VA: three simultaneous image references — decoder tile geometry

This is a supplemental **Video VAE decode** experiment on the PR head, not a speedup attributable to this encoder PR. Each resolution used one Ref2VA request with all three images together, the same prompt and seed, and no first/last-frame constraints. Both decoder arms replayed the same frozen latent with a tile batch cap of 4.

| Output (W×H) | Tile / overlap (px) | Decode time (s)¹ | Decode speedup | RGB PSNR (dB)² | RGB SSIM² |
| --- | --- | ---: | ---: | ---: | ---: |
| 480×864 | 256/64 → 256/32 | 3.641 → 2.068 | 1.76× | 39.25 | 0.97283 |
| 768×1368 | 256/64 → 288/16 | 7.182 → 4.247 | 1.69× | 36.29 | 0.94658 |

¹ Median of three interleaved warm repeats per geometry (`A B B A A B`) on 8× Ascend 910B4-1; each repeat uses the slowest synchronized rank in `decode_latent`. This excludes generation, audio decode, host readback and MP4 encoding. The decoder grids were 5×3 → 4×2 (480×864) and 7×4 → 5×3 (768×1368).

² Pooled PSNR and average SSIM over all 294 aligned RGB frames before H.264 encoding. Each video is 12.25 s at 24 FPS, with identical generated audio within each pair. For 768×1368, both arms decoded a native 768×1376 canvas and removed four rows at the top and bottom without rescaling. The metrics measure difference from the default; they are not a losslessness or visual-acceptance claim.

The four paired MP4s were verified and retained; GitHub attachments are pending.

#### Regression and gates

- CPU: **1,669 passed, 2 existing skips, 70 not selected by the CPU marker**.
- Diff-scoped Ruff lint/format, SPDX, forbidden-import, `torch.cuda` call, test-mark checks and `git diff --check` pass.
- Existing test assertions are unchanged; new tests cover idle/uneven rank buckets, sample order, invalid configuration, zero aligned extent and the split-stage option plumbing.


Additional measurement: scheduler on/off on the same head (tile 192/32; the 480×768 row uses the default 256/64)

| Reference video | Rank-local | Scheduled | Change | Peak allocated |
| --- | ---: | ---: | ---: | --- |
| 4 clips, 160×320 | 1.002 s | 0.323 s | −67.8% | 7.00 → 3.89 GiB |
| 2 clips, 160×320 | 0.605 s | 0.321 s | −47.0% | 7.01 → 3.87 GiB |
| 3 clips, 160×448 | 1.387 s | 0.558 s | −59.7% | 5.47 → 5.47 GiB |
| 2 clips, 480×768 | 1.200 s | 1.099 s | −8.4% | 14.24 → 10.89 GiB |




Raw records: slowest rank per repeat (main → PR → main)

```json
{
  "320x320": {
    "main-a1": [
      {
        "seconds": 2.497037,
        "allocated_peak": 4414970368,
        "reserved_peak": 5958008832
      },
      {
        "seconds": 2.497661,
        "allocated_peak": 4414968320,
        "reserved_peak": 5958008832
      },
      {
        "seconds": 2.497102,
        "allocated_peak": 4414970368,
        "reserved_peak": 5958008832
      },
      {
        "seconds": 2.497633,
        "allocated_peak": 4414968320,
        "reserved_peak": 5958008832
      },
      {
        "seconds": 2.497151,
        "allocated_peak": 4414970368,
        "reserved_peak": 5958008832
      }
    ],
    "pr": [
      {
        "seconds": 0.994644,
        "allocated_peak": 15197663232,
        "reserved_peak": 25916604416
      },
      {
        "seconds": 0.993698,
        "allocated_peak": 15197661184,
        "reserved_peak": 25916604416
      },
      {
        "seconds": 0.994513,
        "allocated_peak": 15197663232,
        "reserved_peak": 25916604416
      },
      {
        "seconds": 0.993799,
        "allocated_peak": 15197661184,
        "reserved_peak": 25916604416
      },
      {
        "seconds": 0.993889,
        "allocated_peak": 15197663232,
        "reserved_peak": 25916604416
      }
    ],
    "main-a2": [
      {
        "seconds": 2.49673,
        "allocated_peak": 4414970368,
        "reserved_peak": 5958008832
      },
      {
        "seconds": 2.496707,
        "allocated_peak": 4414968320,
        "reserved_peak": 5958008832
      },
      {
        "seconds": 2.496977,
        "allocated_peak": 4414970368,
        "reserved_peak": 5958008832
      },
      {
        "seconds": 2.496279,
        "allocated_peak": 4414968320,
        "reserved_peak": 5958008832
      },
      {
        "seconds": 2.496941,
        "allocated_peak": 4414970368,
        "reserved_peak": 5958008832
      }
    ]
  },
  "480x864": {
    "main-a1": [
      {
        "seconds": 1.276795,
        "allocated_peak": 4680365568,
        "reserved_peak": 5962203136
      },
      {
        "seconds": 1.275022,
        "allocated_peak": 4680416768,
        "reserved_peak": 5962203136
      },
      {
        "seconds": 1.276627,
        "allocated_peak": 4680365568,
        "reserved_peak": 5962203136
      },
      {
        "seconds": 1.275474,
        "allocated_peak": 4680416768,
        "reserved_peak": 5962203136
      },
      {
        "seconds": 1.27922,
        "allocated_peak": 4680365568,
        "reserved_peak": 5962203136
      }
    ],
    "pr": [
      {
        "seconds": 1.205612,
        "allocated_peak": 15373986304,
        "reserved_peak": 25924993024
      },
      {
        "seconds": 1.20517,
        "allocated_peak": 15373986304,
        "reserved_peak": 25924993024
      },
      {
        "seconds": 1.204959,
        "allocated_peak": 15373986304,
        "reserved_peak": 25924993024
      },
      {
        "seconds": 1.21062,
        "allocated_peak": 15373986304,
        "reserved_peak": 25924993024
      },
      {
        "seconds": 1.204633,
        "allocated_peak": 15373986304,
        "reserved_peak": 25924993024
      }
    ],
    "main-a2": [
      {
        "seconds": 1.275101,
        "allocated_peak": 4680365568,
        "reserved_peak": 5962203136
      },
      {
        "seconds": 1.275784,
        "allocated_peak": 4680416768,
        "reserved_peak": 5962203136
      },
      {
        "seconds": 1.275811,
        "allocated_peak": 4680365568,
        "reserved_peak": 5962203136
      },
      {
        "seconds": 1.275335,
        "allocated_peak": 4680416768,
        "reserved_peak": 5962203136
      },
      {
        "seconds": 1.28133,
        "allocated_peak": 4680365568,
        "reserved_peak": 5962203136
      }
    ]
  },
  "768x1344": {
    "main-a1": [
      {
        "seconds": 2.573525,
        "allocated_peak": 5203586048,
        "reserved_peak": 5968494592
      },
      {
        "seconds": 2.56229,
        "allocated_peak": 5203823616,
        "reserved_peak": 5968494592
      },
      {
        "seconds": 2.560335,
        "allocated_peak": 5203586048,
        "reserved_peak": 5968494592
      },
      {
        "seconds": 2.562666,
        "allocated_peak": 5203823616,
        "reserved_peak": 5968494592
      },
      {
        "seconds": 2.55867,
        "allocated_peak": 5203586048,
        "reserved_peak": 5968494592
      }
    ],
    "pr": [
      {
        "seconds": 2.296815,
        "allocated_peak": 15993676800,
        "reserved_peak": 25933381632
      },
      {
        "seconds": 2.297039,
        "allocated_peak": 15993910784,
        "reserved_peak": 25933381632
      },
      {
        "seconds": 2.297222,
        "allocated_peak": 15993676800,
        "reserved_peak": 25933381632
      },
      {
        "seconds": 2.29672,
        "allocated_peak": 15993910784,
        "reserved_peak": 25933381632
      },
      {
        "seconds": 2.308632,
        "allocated_peak": 15993676800,
        "reserved_peak": 25933381632
      }
    ],
    "main-a2": [
      {
        "seconds": 2.557523,
        "allocated_peak": 5203586048,
        "reserved_peak": 5968494592
      },
      {
        "seconds": 2.558162,
        "allocated_peak": 5203823616,
        "reserved_peak": 5968494592
      },
      {
        "seconds": 2.566435,
        "allocated_peak": 5203586048,
        "reserved_peak": 5968494592
      },
      {
        "seconds": 2.561424,
        "allocated_peak": 5203823616,
        "reserved_peak": 5968494592
      },
      {
        "seconds": 2.572005,
        "allocated_peak": 5203586048,
        "reserved_peak": 5968494592
      }
    ]
  }
}
```




Reproduction

The harness runs `MiniMaxH3VideoVAE.encode_video` in a standalone torchrun job:

```bash
bash run.sh PATH_TO_MAIN_CHECKOUT 0,1,2,3,4,5,6,7 --label main-a1 --config main --model /path/to/Ref2VA/video_vae
bash run.sh PATH_TO_PR_CHECKOUT   0,1,2,3,4,5,6,7 --label pr      --config pr   --model /path/to/Ref2VA/video_vae
bash run.sh PATH_TO_MAIN_CHECKOUT 0,1,2,3,4,5,6,7 --label main-a2 --config main --model /path/to/Ref2VA/video_vae
python3 compare_main.py
```



- Not validated: other NPU generations, broader quality acceptance, or the full upstream test suite. The completed Ref2VA serving and single-case geometry quality comparisons are documented above. Stable gains are claimed only for the measured Video VAE encode component, not end-to-end latency.

AI assistance: TRAE CLI assisted with the port, review fixes, tests, local validation and this description.


<!-- historical-snapshot: lbw-step20-video-experiments-20steps-20261128.xheb44-11259 -->
### 20-step rerun: current video and precision evidence

This historical round reran 20 DiT steps and used those videos as the then-current evidence in place of earlier few-step or different-step-count videos; the earlier PR descriptions and artifacts were retained.

#### #11259 new 20-step Ref2VA: Video VAE encode ablation and video precision

The new 20-step A/B/A videos from this historical round superseded the earlier 1-step service videos and 40-step quality videos as the evidence at that time. The historical files and PR descriptions were retained.
The reference input remained the original file. English rendering of the recorded Chinese-language prompt: `White doves take flight from the ground as three fighter jets roar into the distance, trailing colored smoke`. The exact original prompt is retained in the A1/B/A2 `request.json` files in the evidence ZIP. The description was corrected to match those records; this English rendering is not a second tested prompt or a replacement experiment input.
Seed 1101; 736×1280; 294 frames; 24 fps; 12.25 s; FLASH_ATTN; USP8; distributed layerwise offload; main 256/64; PR 288/16; batch 1.

Published commit: `639e8f632fbc84f132d02e24ff8d50ed50959374`. The five relevant production modules in the isolated snapshot for this round were byte-identical to that published revision, including the nested configuration interface. The baseline and shared profiler remained frozen at the original experimental versions; see `publication-binding.json`.

Each service arm used 1 warmup and 3 measured requests. The gain is scoped to the synchronized maximum `video_vae.encode_video` time across 8 ranks. DiT, decode, loading and MP4 delivery are excluded from the encode speedup.

| Service arm | 3 measured encode times (s) | Median (s) |
| --- | --- | ---: |
| main-a1 | [15.674395, 15.652359, 15.656019] | 15.656019 |
| pr-288 | [10.039363, 10.036755, 10.059157] | 10.039363 |
| main-a2 | [15.608175, 15.619657, 15.666873] | 15.619657 |

Mean of the bracketed main medians = 15.637838 s; PR = 10.039363 s; speedup = 1.557652×; time saved = 5.598475 s.
The noise floor in this window was max(1% control, main drift, maximum within-arm range) = 0.156378 s; 3× the floor = 0.469135 s. This window passed the stable-positive-gain gate.

| Rerun encoder component | Speedup | Time saved (s) | Original protocol 3× noise gate | Bitwise equality at the same 256/64 configuration |
| --- | ---: | ---: | --- | --- |
| original | 1.562118× | 5.515480 | Pass | True |
| 480p-2s | 1.556856× | 0.456345 | Pass | True |
| 768p-5s | 1.559815× | 2.143578 | Pass | True |

The component cases do not call DiT. They were also rerun with the original reference frames, 480p/2s and 768p/5s inputs, using 2 warmups and 3 measured encodes per arm. The historical second-window readings are retained only for provenance checks, not as a reproduction of this 20-step round.

Changing tile geometry is a lossy setting. The comparisons below use the original main and PR service MP4s from this round, without preview re-encoding.

| Comparison | Precision scope | PSNR over all 294 frames (dB) | SSIM |
| --- | --- | ---: | ---: |
| New 20-step main/PR | Native YUV | 41.192882 | 0.984547 |

The main-A1/A2 generation hashes and the repeated hashes within each arm matched. Component conditioning was bitwise-identical at the same geometry. Quality after changing geometry is recorded only for this case; no universal lossless or general quality-acceptance claim is made.
The evidence ZIP includes per-request/per-rank timings, source/input hashes, original configurations and reproduction scripts. Conditioning tensors are packaged separately with deduplication, and videos are published separately.
In addition to the original videos and their separate previews, a silent side-by-side preview shows main on the left and PR on the right. The combined image is resized to 720×640 for viewing only, retains all 294 frames at 24 fps, and is excluded from precision calculations.
This round changed neither PR production code nor existing tests. The earlier code/CI limitations remain in the original PR description.

##### 20-step deliverable files

This directory contains the new experiment from that round; the previous directory is retained as history. The ZIP excludes videos, raw RGB/YUV and model weights. Experimental latent/conditioning data are in the deduplicated tensor ZIPs.

| File | Bytes |
| --- | ---: |
| [deliverable/main-left-pr-right-step20-preview.mp4](https://github.com/number1roy/vllm-omni-test-result/blob/7e646087be160b81f4245683502dc2971aceab55/PR-11259/steps20/deliverable/main-left-pr-right-step20-preview.mp4) | 4,680,850 |
| [deliverable/main-step20-preview.mp4](https://github.com/number1roy/vllm-omni-test-result/blob/7e646087be160b81f4245683502dc2971aceab55/PR-11259/steps20/deliverable/main-step20-preview.mp4) | 4,900,997 |
| [deliverable/pr-step20-preview.mp4](https://github.com/number1roy/vllm-omni-test-result/blob/7e646087be160b81f4245683502dc2971aceab55/PR-11259/steps20/deliverable/pr-step20-preview.mp4) | 4,899,962 |
| [originals/main-step20-ref2va.mp4](https://github.com/number1roy/vllm-omni-test-result/blob/7e646087be160b81f4245683502dc2971aceab55/PR-11259/steps20/originals/main-step20-ref2va.mp4) | 14,406,595 |
| [originals/pr-288-16-step20-ref2va.mp4](https://github.com/number1roy/vllm-omni-test-result/blob/7e646087be160b81f4245683502dc2971aceab55/PR-11259/steps20/originals/pr-288-16-step20-ref2va.mp4) | 14,503,338 |
| [pr11259-step20-evidence.zip](https://github.com/number1roy/vllm-omni-test-result/blob/7e646087be160b81f4245683502dc2971aceab55/PR-11259/steps20/pr11259-step20-evidence.zip) | 1,142,686 |
| [pr11259-step20-tensors-01.zip](https://github.com/number1roy/vllm-omni-test-result/blob/7e646087be160b81f4245683502dc2971aceab55/PR-11259/steps20/pr11259-step20-tensors-01.zip) | 52,031,828 |
| [pr11259-step20-tensors-02.zip](https://github.com/number1roy/vllm-omni-test-result/blob/7e646087be160b81f4245683502dc2971aceab55/PR-11259/steps20/pr11259-step20-tensors-02.zip) | 26,158,136 |

Previews use additional lossy H.264 encoding and are for viewing only. PSNR/SSIM use the original precision scope stated in the report.

##### Reconstructing the reproduction materials

Download and extract all evidence ZIPs from this directory into one directory. Metadata and scripts are in `experiment/`, and deduplicated experimental tensors are in `tensors/`. For each logical path in `experiment/tensor-index.json`, copy the corresponding `canonical` file back to `experiment/<logical-path>`. Reproduce the run using the frozen source, SDK, model and launch commands in the report. Model weights and the runtime image are external dependencies. Raw RGB/YUV frame caches are not included in the ZIPs; precision calculations use the original-video scope stated in this report.
Original reference input: [reference-input.mp4](https://github.com/number1roy/vllm-omni-test-result/blob/7e646087be160b81f4245683502dc2971aceab55/PR-11259/steps20/../inputs/reference-input.mp4); the DiT input video was unchanged. Exact hashes of the original frame arrays and additional component inputs are in the ZIP.


[Complete 20-step report and download directory](https://github.com/number1roy/vllm-omni-test-result/blob/7e646087be160b81f4245683502dc2971aceab55/PR-11259/steps20/README.md)

[Complete original PR description, preserved verbatim](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr6-main86563342-20261201/pr11259-body-before-20261201.md); SHA256 `45aab4fcd036ae792370a1c110e409fc5547c724512a1cfcd27e2241a5c1f725`. [Historical archive index](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr6-main86563342-20261201/historical-experiment-restoration-index.json).
<!-- /lbw-preserved-experiment-history-20261201 -->

<!-- lbw-pr11259-supplement-20261201 -->
## Supplement: configuration contract, metric scopes and evidence index

This section is appended without changing the text above. It restores configuration details from the pre-overwrite description and adds scope notes for the measurements already reported.

### Restored configuration contract

Native geometry remains the default. `tile_batch_size=4` with the checkpoint 256/64 geometry is the validated initial recipe. The lossy geometry override is a separate experimental control.

**Before:** the checkpoint encoded every rank-local spatial tile separately. When a clip had fewer spatial tiles than ranks, every rank repeated the whole spatial grid. Encoder tile geometry could not be configured, and an earlier revision of this draft applied it to the whole checkpoint, which also changed image and control conditioning.

**After:** reference-video encoding batches independent temporal clips as samples. On Ascend with VAE tile parallelism and `video_vae_encode.tile_batch_size > 1`, eligible windows distribute `(clip, spatial tile)` tasks round-robin across the VAE group, so idle ranks are filled with other clips' tiles and ranks without work join the gather without an encoder forward. Configured tile geometry applies only inside reference-video encoding; image, control conditioning and the decoder keep the checkpoint geometry. The split `MiniMaxH3Encoder` stage reads the same keys from `vllm_config.additional_config`.

The checkpoint still owns preprocessing, the spatial grid and blend order, temporal padding/trim, CLS aggregation and the single posterior sample. Padded tails, isolated keyframe splits, singleton clips and the checkpoint's encoder spatial-parallel mode keep their existing paths.

The experimental lossy geometry override uses:

```bash
vllm serve MODEL --omni --trust-remote-code \
  --additional-config '{"video_vae_encode":{"tile_batch_size":4,"tile_size":288,"tile_min_overlap":16}}'
```

Use this override only for the experimental lossy geometry; the validated initial recipe keeps the checkpoint 256/64 geometry.

| Option | Default | Meaning |
| --- | --- | --- |
| `video_vae_encode.tile_batch_size` | `1` | Upper bound on tile samples per encoder forward. `1` keeps the native path; values above `1` enable batching and cross-clip scheduling. |
| `video_vae_encode.tile_size` | checkpoint | Encoder tile size in input pixels. Must be an integer divisible by the VAE spatial ratio. |
| `video_vae_encode.tile_min_overlap` | checkpoint | Minimum encoder tile overlap in input pixels. Must satisfy `0 < overlap < tile size` and be divisible by the VAE spatial ratio. |

The three options are read only from the `video_vae_encode` object in `--additional-config`; there are no environment or flat-key aliases. Omitting the object keeps batch size 1 and checkpoint geometry. Changing tile size or minimum overlap is a lossy opt-in configuration, as measured in the geometry section above.

Independent from #9415: that PR changes decoder batching and shared geometry controls, and its branch is not modified here.

### Metric scopes for the geometry comparisons

The geometry numbers in this description come from different workloads and metric domains and are not interchangeable:

| Experiment | Steps | Batch | Output | Metric domain | PSNR / SSIM |
| --- | ---: | ---: | --- | --- | --- |
| Two-step geometry control | 2 | 4 | 107 frames, 480×864 | raw uint8 RGB before H.264; FP32 audio for SNR | 26.817539 dB / 0.9268236 mean, 0.8847485 min |
| 20-step encode ablation | 20 | 1 | 294 frames, 736×1280 | native YUV, all 294 frames | 41.192882 dB / 0.984547 |
| 40-step end-to-end comparison | 40 | 1 | 294 frames, 736×1280 | decoded native YUV, all 294 frame pairs, all planes; audio excluded | 40.439381 dB / 0.984474 |

The two-step result is a lossiness counterexample at the smaller workload; it does not establish production 20/40-step quality acceptance. The 20-step and 40-step results are the longer-schedule quality comparisons for their recorded workloads. All three retain their original source, configuration and metric scope.

For the two-step geometry control, the raw FP32 audio RMSE is `0.0153017752` in addition to SNR `16.650017 dB`.

### Geometry raw tensor locations

The two-step geometry raw paired tensors are in the closure evidence archive linked under "Evidence and reproduction" above, [pr11259-closure-main86563342-evidence.tar.gz](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr6-main86563342-20261201/pr11259-closure-main86563342-evidence.tar.gz):

- Native geometry 256/64: `service/pr11259-split-aligned107-valid512-scoped-atb-identity-wire-full-prefill-native-geometry/video_decode-{0,1}.pt` and `audio_decode-{0,1}.pt`.
- Override geometry 288/16: `service/pr11259-split-aligned107-valid512-scoped-atb-identity-wire-full-prefill/video_decode-{0,1}.pt` and `audio_decode-{0,1}.pt`.

Tensor bytes are identical within each arm; the `.pt` file SHA256 differs because `torch.save` serialization metadata differs, while the tensor-byte SHA256 matches. `geometry-comparison.json` records the paired metrics.

### Revision and test-count scoping

- Current head `6160f04039247b1e1ece7631eabf74569024456e`: 129 focused encoder/tiling/payload/SHM/deployment regressions; the batch-only experiment is bound to this source.
- Historical `639e8f632fbc84f132d02e24ff8d50ed50959374`: 437 relevant tests passed, 2 skipped, as recorded in the historical section. Its "new-head CI pending" statement refers to that revision, not the current head.
- Current-head CI is tracked separately; this supplement does not assert a CI pass.

### Evidence index

| Evidence | Location |
| --- | --- |
| Batch-only lossless records, summary, tensor ZIPs and previews | `PR-11259/batch-only-20261201` at `baa14eaea9af3d41e6edb19406cff4f8f7bc46d7` |
| Geometry paired metrics and previews | same directory, `geometry-comparison.json` and `geometry-*-preview.mp4` |
| Geometry raw paired tensors | closure archive `pr11259-closure-main86563342-evidence.tar.gz` |
| 20-step evidence | `PR-11259/steps20` at `7e646087be160b81f4245683502dc2971aceab55` |
| Pre-overwrite original experiments | `PR-11259` at `bb439659dd856595e1f57cab3663996ddfb39bb2` |

The accuracy section above and this supplement state the same measurements; this append does not change it.
<!-- /lbw-pr11259-supplement-20261201 -->


<!-- pr11259-output-count-fix-20261203 -->
## Review-note follow-up: encoder output counts

Fix commit [`172c6fa5`](https://github.com/number1roy/vllm-omni/commit/172c6fa52030d9fb9a7746265b3e78262fd33ca0) addresses the malformed-rank output-count boundary reported in [the preserved review note](https://github.com/number1roy/vllm-omni-test-result/blob/95f08e0a63dfbf4e5dcdd3c128ce7294361c08b8/pr-review-notes/PR-11259.md). P1/P2 were already repaired at the previous head, and P3's reported trigger remains unsupported. The official checkpoint's normal path had no demonstrated regression; deliberate partial producer output did expose a silent-zero-fill boundary.

The existing Gloo validity reduction now checks moments and optional CLS counts against each rank's round-robin task assignment. Missing/extra outputs are rejected consistently before tensor gathering. There is no new collective, tensor computation, default or decoder parameter change; legitimately idle ranks remain valid.

| Validation for this fix | Result |
| --- | --- |
| New real three-rank Gloo regression on the previous implementation | Failed: expected ValueError was not raised |
| Existing tiling/subgroup/boundary tests and the new independent test | 13 passed, unchanged `core_model and cpu` / `--run-level core_model` selector |
| Four-card Ascend 910B4, real Ref2VA VAE weights, HCCL tensors + Gloo metadata, batch 4 and 256/64 | normal52 and small52: FP32 moments, sampled latent and conditioning bitwise equal before/after; all ranks and repeats agree |
| Deliberately missing moments or CLS using the real HCCL/Gloo groups | All four ranks reject consistently |
| Pinned Ruff/format, repository mypy hook, marks/SPDX/import/device-API checks | Passed |

[Source-bound report, exact scope and reproduction](https://github.com/number1roy/vllm-omni-test-result/blob/95f08e0a63dfbf4e5dcdd3c128ce7294361c08b8/PR-11259/output-counts-review-20261203/README.md) · [Video-free logs, numerical raw tensors, scripts and Direct receipts](https://github.com/number1roy/vllm-omni-test-result/raw/95f08e0a63dfbf4e5dcdd3c128ce7294361c08b8/PR-11259/output-counts-review-20261203/evidence.zip) · [SHA256 and sizes](https://github.com/number1roy/vllm-omni-test-result/blob/95f08e0a63dfbf4e5dcdd3c128ce7294361c08b8/PR-11259/output-counts-review-20261203/manifest.json).

The previous 6160f040 generation, performance and quality evidence above retains its original revision and scope. This follow-up runs no DiT or decoder and makes no new E2E, stable-speedup or general-quality claim. Existing tests were retained; only a separate output-count regression module was added. The deferred local recipe edit is outside the fix commit. All experiment-owned NPU processes and leases were released. Matching-head remote CI is tracked separately from these local checks.
<!-- /pr11259-output-count-fix-20261203 -->


## Encode collective review closure — 2026-12-04

[03cbaa25](https://github.com/number1roy/vllm-omni/commit/03cbaa256188ce85afb4ccc05abc18b892b9be40) checks every local moments/CLS tensor's shape and dtype before the existing shared Gloo validity reduction. It also reuses the existing validated ContextVar process-group pair only when both group objects match; standalone calls and explicit overrides retain validation. Existing tests are unchanged.

The accepted snapshot was rebased without conflicts onto frozen main `b9303ed9` (baseline `ebd4c896` plus the fix); the pushed source is identical. Twenty focused CPU cases and required static checks pass. Fresh four-rank real VAE validation used encode geometry 256/64 and batch size 4 after confirming at least eight idle NPUs among 0–15.

| Input | Moments / sampled latent / conditioning | Backend / rank-list queries per encode |
| --- | --- | --- |
| 52 × 512 × 512 RGB | All three byte-identical | 2 / 4 → 1 / 2 |
| 52 × 256 × 256 RGB, including idle-rank path | All three byte-identical | 2 / 4 → 1 / 2 |

Six saved raw tensor comparisons pass independently. A separate fault-injection check changes only the second local moments/CLS result; all four shape/dtype faults are rejected on every rank. Query counts confirm removal of repeated metadata checks; this round makes no elapsed-time or E2E speedup claim. Final Direct validation accepts all three source/CPU/NPU evidence records; host advisory code and final scores are 100/100.

Two failed harness runs are retained: NPU `.double()` returned float32, so the intended dtype mismatch was absent. The new immutable harness asserts and logs a supported float16 mismatch. An optional model-only typing scan reports the same eight diagnostics on the untouched baseline and candidate; both negative logs remain, while the repository's required mypy wrapper passes.

Batch-only lossless claims remain limited to verified configurations with fixed geometry. Changing tile size or overlap, including 288/16, remains **lossy**. The earlier PSNR/SSIM, video comparisons and performance evidence above retain their original source, workload and measurement scope; this encode-only correctness round does not rerun DiT or decode.

[Versioned verification report](https://github.com/number1roy/vllm-omni-test-result/blob/7a679c7fc77366296700986c987cbac1fb099c4f/PR-11259-Schedule-MiniMax-H3-video-VAE-encoder-tiles-across-clips-and-ranks/review-closure-20261204-03cbaa25/README.md) · [Evidence ZIP, 21.4 MB](https://github.com/number1roy/vllm-omni-test-result/raw/7a679c7fc77366296700986c987cbac1fb099c4f/PR-11259-Schedule-MiniMax-H3-video-VAE-encoder-tiles-across-clips-and-ranks/review-closure-20261204-03cbaa25/evidence-pr11259-local-03cbaa25-v1.zip) · [Manifest](https://github.com/number1roy/vllm-omni-test-result/blob/7a679c7fc77366296700986c987cbac1fb099c4f/PR-11259-Schedule-MiniMax-H3-video-VAE-encoder-tiles-across-clips-and-ranks/review-closure-20261204-03cbaa25/manifest.json). The ZIP contains RGB input, raw tensors, source bundle/patch, runtime configuration and all validation records; encoded videos and weights are excluded. SHA256: `80eea9ccbc44ba2d12617739d20f461a7958dee8e50310e2716fe98c1eef663e`.


Publication follow-up: [f0361aee](https://github.com/number1roy/vllm-omni/commit/f0361aeefc0d3e93b2e13dbcf70340118c6f188d) adds the repository-required DCO sign-off to the accepted commit. Its complete Git tree matches `03cbaa25`; source, tests and all validation results above are unchanged.


Measurement scope: the query-count table records backend and rank-list checks made by `_matching_host_group` during one encode.

<!-- pr11259-resolution-dependent-encode-geometry-20261210 -->

## Resolution-dependent encoder tile tuning

The speedup from changing encoder tile size and minimum overlap depends on the actual reference-video input shape. Tune geometry against the model's dominant production reference resolutions and clip lengths, using the aligned RGB shape entering `encode_video`; the generated video's output resolution alone does not determine encoder tile utilization.

### Why 288/16 regressed on the two square cases

The following encoder-only results belong to frozen main `6159c5029895cd22b531d0516909a7755d042ba5` and candidate `8c8cbaf63ee446a4aea88c3359789b2040136076`, with eight Ascend 910B4 ranks. Each arm completed two validated warmups and three formal calls. The geometry comparison fixes `tile_batch_size=1` and changes only `tile_size=256, tile_min_overlap=64` to `tile_size=288, tile_min_overlap=16`. Latencies are means of the synchronized maximum across ranks; DiT and decoding are excluded. These are candidate-source measurements, not a matching-head validation of the current remote PR or the subsequent vLLM 0.35 main.

| Reference RGB case (frames; W x H) | PR 256/64, batch1 (s) | PR 288/16, batch1 (s) | Native/tuned ratio | Tuned latency change |
| --- | ---: | ---: | ---: | ---: |
| `grid320`: 52; 320 x 320 | 2.502360 | 3.170855 | 0.789175x | +26.71% |
| `normal52`: 52; 512 x 512 | 1.266667 | 3.173560 | 0.399131x | +150.54% |

- **320 x 320:** both geometries have four spatial tiles, fewer than eight ranks, so the checkpoint's spatial-only path repeats the grid rank-locally. Increasing the tile size from 256 to 288 increases per-tile work without gaining additional rank utilization. The larger tile footprint explains the measured regression.
- **512 x 512:** the spatial grid changes from nine tiles at 256/64 to four at 288/16. The native grid uses distributed spatial encoding, while the smaller tuned grid falls below the eight-rank threshold and enters the rank-local fallback. Losing this parallelism outweighs the reduction in tile count, making the tuned encode approximately 2.51 times as slow.

This is shape-dependent behavior: the same campaign measured a geometry-only ratio of 1.560347x on the 294-frame 704 x 1280 input and 1.554980x on the 22-frame 480 x 864 input, while the 52-frame 256 x 256 case was effectively unchanged. The square-case regressions must remain visible; 288/16 is not a universally faster setting.

### Recommended experimental starting points

| Dominant aligned reference-input class | Initial encoder tile size / minimum overlap to evaluate | Evidence scope |
| --- | --- | --- |
| 480P, typically 480 x 864 | **256/16** | Recommended tuning candidate for this resolution class; this renewal did not measure 256/16, so no speedup or optimality result is asserted for it. |
| 768P, typically 768 x 1376 | **288/16** | Supported as a starting point by the historical 120-frame, 768 x 1376 encoder case (approximately 1.557x). That 768P case was not rerun on candidate `8c8cbaf6`. |

Benchmark these starting points on the model's representative reference resolutions with the intended VAE rank count, and select the geometry from measured component latency, peak memory and paired output quality. Keep a same-head native-geometry control to separate geometry gains from tile batching. The measured 704 x 1280 reference-input case and 736 x 1280 generated output must not be relabeled as 768P evidence.

These recommendations leave the checkpoint's **256/64 default** unchanged and describe optional, **lossy** geometry tuning. Changing tile size or overlap, including 256/16 and 288/16, may change padding, blending and conditioning; retain PSNR/SSIM and paired video checks at the intended generation schedule. The separate batch-only lossless statement remains limited to bitwise-verified encoder moments, sampled latents and conditioning with geometry fixed. No general stable-speedup, end-to-end acceleration or production-quality acceptance is established by these recommendations. Decoder parameters are unchanged.

[Raw per-case timings, rank records and encoder parity](https://github.com/number1roy/vllm-omni-test-result/blob/f82d137df61f2d59a0a277d1320152a6e815230f/PR-11259-Schedule-MiniMax-H3-video-VAE-encoder-tiles-across-clips-and-ranks/renewal-20261210-8c8cbaf6/reports/encode-summary.json) and [source-bound evidence and reproduction](https://github.com/number1roy/vllm-omni-test-result/tree/f7094585fd21589ac4dad8eb394e5d2363c504a4/PR-11259-Schedule-MiniMax-H3-video-VAE-encoder-tiles-across-clips-and-ranks/renewal-20261210-8c8cbaf6) retain the complete results and limitations. Historical 768P encoder data remains in the original sections above; decoder-only 768P experiments are not evidence for this encoder recommendation.

<!-- /pr11259-resolution-dependent-encode-geometry-20261210 -->
