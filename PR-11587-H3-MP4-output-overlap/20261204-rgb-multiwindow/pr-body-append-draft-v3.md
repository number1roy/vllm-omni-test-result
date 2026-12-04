## Contributor intent (confirmed human answers)

1. **Outcome:** Reduce MiniMax-H3 chunked MP4 output latency.
2. **Variable:** Output queue waits, redundant copies and final drain waits.
3. **Mechanism:** Expose queue settings, avoid the single-pending `cat` copy, and allow MP4 finishing to continue while VAE weights are offloaded.
4. **Users:** Ascend users generating MiniMax-H3 video through vLLM-Omni.

## Purpose

The H3 worker uses fixed MP4 queue/ring settings, concatenates even one pending tensor, and joins the mux worker inside the decoder residency scope. Add independent controls through `additional_config.video_mp4_output`, reuse the shared consumer, and split input close from final join. Both optimization booleans default to false; existing queue defaults and ordinary finish callers retain their behavior.

```bash
--additional-config '{"video_mp4_output":{"max_pending":4,"transfer_slots":4,"max_pending_bytes":268435456,"single_chunk":true,"finish_overlap":true}}'
```

Update the active runtime contract and video postprocess guide. Add a recorded-frame consumer benchmark. Decoder math, quantization, tile geometry and FFmpeg backends are outside this change.

## Test Plan

**vLLM:** 0.34.0; **target:** `c82879c8`; **candidate:** `9beb201c`. Python 3.12.13, torch 2.10.0, TorchNPU 2.10.0.post7, CANN 9.3.0, PyAV 19.0.2.

One Ascend 910B4-1: real native Video/Audio VAEs, staged weights, fixed cropped captured latents, 56 frames at 480x736/24fps, codec threads=1/mbtree=0/preset=ultrafast. Two precision captures and two warmups precede each arm. The seven-arm ablation uses three formal calls; the focused A/B/A uses ten. Timing covers native VAE staging/decode through completed MP4, excluding DiT, initialization and HTTP transfer.

The separate CPU benchmark uses recorded FP32 frames, video only, one Torch/codec thread, two warmups and ten formal calls per arm; VAE, audio and offload are excluded.

## Test Result

- **411 passed, 2 inherited skips, 2 deselected** with CI level/marker selectors; **26 new cases passed**. Existing tests are unchanged. Applicable pre-commit gates pass, including mypy, Ruff, SPDX/import rules, test marks and Markdown lint.
- The real PyAV regression requires mux completion while decoder offload waits; cancellation after input close releases leases and joins the worker.

| Measured scope / arm | n | Mean +/- SD (s) |
| --- | ---: | ---: |
| CPU consumer: control A | 10 | 1.292357 +/- 0.017946 |
| CPU consumer: single chunk | 10 | 1.252454 +/- 0.006175 |
| CPU consumer: control A2 | 10 | 1.289460 +/- 0.030620 |
| Native VAE-to-MP4: main A | 10 | 5.785781 +/- 0.031717 |
| Native VAE-to-MP4: all controls | 10 | 5.766699 +/- 0.020902 |
| Native VAE-to-MP4: main A2 | 10 | 5.782590 +/- 0.029708 |

The CPU consumer is **2.98% lower** against its A/B/A reference (1.290909s); delta +/- 3 standard errors is 20.6–56.3ms. All 30 retained CPU MP4s are byte-identical.

**No stable NPU or full-generation speedup is claimed:** the native A/B/A difference is 17.5ms (0.30%) with a -11.1–46.1ms descriptive interval crossing zero. Native peak allocation is unchanged at 15.04GiB. Slot waits fall from about 44ms to 0.034ms and `cat` calls from 4 to 0; NPU storage probes confirm 226.4MiB of logical concatenation outputs avoided cumulatively, not a peak-memory reduction. The post-offload CPU join is not fully hidden on this backend; a permanently resident VAE has no weight-offload work to overlap.

All **91 native MP4s** are byte-identical. Every precision capture matches full pre-quantization FP32, uint8 and audio hashes. An independent NumPy reference matches all 59,351,040 saved uint8 elements.

[Full report](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/REPORT-v2.md) · [Versioned raw evidence, commands, source and full tensors](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/h3-mp4-output-20261202-9beb201-evidence-v2.zip)

| Media | Baseline | Candidate |
| --- | --- | --- |
| Native VAE + audio | [MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/native-baseline-v1.mp4) | [MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/native-candidate-v1.mp4) |
| Recorded-frame CPU consumer | [MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/cpu-consumer-baseline-v1.mp4) | [MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/cpu-consumer-single-v1.mp4) |

AI assistance: TRAE assisted with implementation, tests and validation. Independent pre-review of the exact source, evidence and proposed body: **93/100** (code-only: 90/100), base `c82879c8d712ff97d26faee80fc2b1001ae18eb9`, head `9beb201c44714fbc2175d4307e00b1c346c85cf2`. Material gaps: remote CI and CUDA/multi-card/full-generation runtime combinations remain unverified. This is an advisory review, not merge approval.


## Local RGB buffer follow-up (unpublished)

The shared chunked MP4 encoder now borrows packed RGB storage when the row stride is positive and the pixel/channel strides are (3, 1); other layouts keep the existing copying constructor. Existing consumption callbacks, RGB-to-YUV conversion and codec parameters retain their contracts. Two new regression modules cover the borrow condition, pointer identity, callback lifetime and fallback; existing tests are unchanged.

Three independent NPU windows used the same one-card component scope: frame quantization, D2H, video encode/mux, final cleanup and sync. Each window used a preregistered A-only pilot to lock repetitions before any B request, matched-r null blocks, and eight counterbalanced ABBA/BAAB formal blocks.

| Window | Positive blocks | A (s) | B (s) | Saved (ms) | Reduction | Paired 99% lower (ms) | r |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8/8 | 0.184667 | 0.173962 | 10.71 | 5.80% | 6.48 | 6 |
| 2 | 8/8 | 0.181731 | 0.172859 | 8.87 | 4.88% | 7.74 | 6 |
| 3 | 8/8 | 0.180220 | 0.171541 | 8.68 | 4.82% | 6.83 | 3 |

Table note: A is the pre-RGB baseline `38f185ad2ae749c5f3d2ffc372fc7e17b0eadbed`; B is the candidate `f8341553f0bb4c5207be815fe69aca4b9adfd139`. The historical Test Plan above describes the earlier head; the appended table uses these revisions. Inputs are fixed FP32 frames, 56 frames at 480x736 and 24 fps, codec threads=1, mbtree=0, preset=ultrafast. `r` is the number of repeats per token inside each formal block, locked from the A-only pilot before any B request. Timing covers frame quantization, D2H, video encode/mux, final cleanup and sync; it excludes H2D, VAE compute and audio. Versioned local evidence: `benchmark/pr11587-rgb-multiwindow-20261204-133056-accept-v6/VERIFICATION-v1.json` (unpublished).

All three windows pass the preregistered gate: every formal block favors the borrowed-buffer arm, the paired 99% one-sided lower bound is positive, the effect exceeds the matched-r null floor, and the null 99% band contains zero. This is a component-level result for the MP4 consumer, not an end-to-end or full-generation claim.

Accuracy and cleanup checks pass: 1,332 NPU consumer MP4s match the CPU uint8 oracle byte-for-byte; 360 native MP4s are byte-identical; full pre-quantization tensors, uint8 tensors and audio hashes match; resident/offload witnesses are present; final cleanup is inside the timed scope; all workers exit and all window leases are released.

The whole-VAE resident/offload scopes were fixed at one repetition as descriptive supplements and show no stable speedup (0.03-0.18%, intervals crossing zero); no speedup is claimed for those scopes or for end-to-end generation. A separate CPU three-window run did not pass its all-window stability gate and is not used as a speedup claim.

All source, commits, evidence and this draft remain local. The original body above is preserved without deletion or replacement.
