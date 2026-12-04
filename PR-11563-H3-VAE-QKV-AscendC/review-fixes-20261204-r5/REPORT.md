# H3 VAE QKV AscendC review fixes — round 5

The current consumer removes the unreachable QKV-to-QK-only retry and reuses the existing projection when the fusion input guard declines. Shared attention is wrapped once. Benchmark acceptance requires effective formal deep-fusion calls on every rank. The native AscendC operator bulk-loads contiguous rotary rows once per tile and initializes the FP32 ones vector once, retaining the independent V queue and exact FP16 rounding points.

## Source and environment

- Omni final head: `c3000e8d0642b8e3b1552c5daf30b0f8fe904288`; frozen base: `7e33b86057c3de494c76fabc38f249844efe939b`.
- MindIE final head: `c8b475d99faf9011aa9235755c3a0aefccbcd69f`; frozen base: `b4544d3896647aaa1e95c9e1661fdf3419030f74`.
- Final formatted device object is identical to the measured object: 10,224 bytes, SHA256 `0cc112d5d466b7947691ac80e92aec0c6b461de7179f9102ff9ed36411759db2`.
- Ascend910B4-1, eight ranks on physical0–7, CANN9.3 runtime /9.0.1 compile, torch2.10.0, torch_npu2.10.0.post7. Native MiniMax-H3-Whole Ref2VA checkpoint, fixed captured video latents `[1,24,87,54,30]`. Checkpoint code/config and the exact captured input are retained in the control archive; checkpoint weights are not redistributed.
- Resident video decoder compute only. Staging, DiT, media encoding and HTTP delivery are outside timing.

## Preregistered component timing

The independent window used32 AA calibration blocks and32 ABBA paired blocks. These counts,99% interval and24/32 positive-block requirement were locked before launch in [PREREG](PREREG.md) and [preregistered.json](preregistered.json).

| Arm | Mean decode seconds |
| --- | ---: |
| FIA-only OFF | 3.198285866 |
| Previously accepted r8 | 2.784021389 |
| Current AscendC candidate | 2.776663482 |

Incremental reduction versus r8: **7.357907 ms /0.264291%**. Paired99% t interval: **[4.252456,10.463357] ms**. AA floor: **2.113021 ms**. Positive blocks: **29/32**, exceeding the locked24/32 requirement. The three negative blocks are retained. The required sign probability is0.00350018, below the older8/8 threshold0.00390625. Raw [timing summary](time-results.json),2,248 per-rank records and281 acknowledgments are retained. Independent reconstruction checked every maximum-rank aggregate. QKV/FIA counters per rank per decode are612/612, all deep fusion, zero fallbacks; OFF has zero QKV calls.

Same-window OFF-relative reduction is13.182761%. No absolute cross-window or end-to-end acceleration is inferred.

## Complete precision and media

All six full FP32 outputs and all six RGB outputs (two repeats each of OFF/r8/candidate) are bitwise identical. Shapes are `[1,3,294,864,480]` and `[1,294,864,480,3]`. FP32 payload MD5: `a5a4fbd2b415dd9eb07f59c2e3ce6b38`; RGB payload MD5: `27567a4d12c800b38be767c8e8a75e97`. [Accuracy records](accuracy-results.json) include every output and repeat. The tensor archives below contain the original `.pt` files, with per-member file SHA256 in [ASSET-MANIFEST](ASSET-MANIFEST.json).

Both silent MP4s contain294 frames at480×864,24 FPS and12.25 seconds. Their bytes are identical, SHA256 `82b9382b8fc3ebc1a1e7d3241f9f0b37fa9e4ed30ace3563591a942b8a26ecc4`, and ffmpeg decoded both completely. [OFF video](off-rgb.mp4) · [candidate video](candidate-rgb.mp4) · [media records](media-results.json). No new audio claim.

![Identical OFF and candidate frames at0,4 and8 seconds](off-candidate-contact-sheet.png)

## Regression, review and historical outcomes

Final changed-file pre-commit passes in both repositories, including mypy, pylint, Ruff and clang-format. This round reran116 Omni CPU cases (3 NPU cases deselected),24 MindIE CPU contracts and6 CPU reference configurations. The prior broader141 CPU cases and35 NPU operator /3 NPU fallback cases remain retained. Explicitly approved legacy-test repairs preserve inputs, assertions, tolerances and computation; new hardware metadata declares tested A2/cards1. Final source-format changes preserve executable tokens and the fresh device object remains identical.

InferMatrixCopilot Direct-assisted, host-owned advisory scores are100/100 for code and100/100 with evidence in both repositories. [Omni score](vllm-omni/score-final-r1.json) · [MindIE score](mindie-sd/score-final-r1.json). Source patches, frozen file hashes, validation responses and local commit series are retained.

R1 had no accepted incremental gain (mean−0.141 ms,99% interval crossing0). R2 merged K/V transport regressed12.132 ms and was reverted. The initial R3 eight-block mean5.258 ms remained inconclusive at99%. Original verdicts and raw records remain; this preregistered higher-power window does not relabel them.

Full MindIE all-files checking finds inherited unrelated formatting defects; none of those autofixes were propagated. Only the declared decoder/hardware envelope is accepted. Other devices, CUDA runtime and a full repository suite are not claimed. The old public20261202-r3 archive omitted FP32 files; that historical gap remains disclosed. This new release supplies every complete output for the current accepted window.

## Resource and reproduction scope

The historical run began after eight cards were observed idle/unreserved and acquired the then-used local leases.555 process-mask census records observed no foreign reservations, subject to visibility/unmasked-process limitations. They do not prove every possible task was absent. All own launcher/rank identities exited and leases were released. No other task or Arnold process was terminated.

The control archive preserves the exact original measurement scripts, source/operator package, input, configuration, row/ack records, checks and earlier negative records. Those scripts predate the current host npuq admission policy and are retained unchanged as execution evidence. A shared-host reproduction must use its resource manager, comply with the allocated device/port mapping and complete two validated full warmups before formal measurement. Do not launch the historical lease controller directly on a newly managed host. The original absolute paths and environment are recorded for an isolated reproduction of the frozen setup.

## Downloadable original evidence

Every tensor archive contains one complete FP32/RGB pair. The control archive contains6,308 original members, including raw timing records and frozen inputs/source. Files are versioned; earlier releases remain unchanged.

| Asset | Bytes | SHA256 |
| --- | ---: | --- |
| [h3-qkv-review-r5-control.tar.gz](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-qkv-review-20261204-r5/h3-qkv-review-r5-control.tar.gz) | 37657276 | `9fe27d85ff39dde690eb4ff6d850bcdcb29e01a46b6457b86fc711a442e80aa0` |
| [h3-qkv-review-r5-off-276-tensors.tar.gz](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-qkv-review-20261204-r5/h3-qkv-review-r5-off-276-tensors.tar.gz) | 1460263821 | `ce346e2898ba042c8ebe79264a69cdf682dae12ef907c51614bc25170ea19fe3` |
| [h3-qkv-review-r5-previous-277-tensors.tar.gz](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-qkv-review-20261204-r5/h3-qkv-review-r5-previous-277-tensors.tar.gz) | 1460263770 | `22a60010342f81b7c4d6f1aeeddd362edcc7971fc3e2c4aac022e8190499ba8d` |
| [h3-qkv-review-r5-candidate-278-tensors.tar.gz](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-qkv-review-20261204-r5/h3-qkv-review-r5-candidate-278-tensors.tar.gz) | 1460263845 | `293498ae5f16b5c124891fcc6f5b89f1f306fc3d51aa816416d7647c68102d8a` |
| [h3-qkv-review-r5-off-279-tensors.tar.gz](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-qkv-review-20261204-r5/h3-qkv-review-r5-off-279-tensors.tar.gz) | 1460264038 | `b044e7ea0a010e874a787718e815aa2af5de39909f179b79f5b7be5e87e07f5c` |
| [h3-qkv-review-r5-previous-280-tensors.tar.gz](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-qkv-review-20261204-r5/h3-qkv-review-r5-previous-280-tensors.tar.gz) | 1460263860 | `ac340c4b01bec64129d233ea612f7e9852107aaa13bf6ab53e71e7d80c99a8ff` |
| [h3-qkv-review-r5-candidate-281-tensors.tar.gz](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-qkv-review-20261204-r5/h3-qkv-review-r5-candidate-281-tensors.tar.gz) | 1460263819 | `7dfe1c2e2bf0c70e7d93f5c7f6cd1912048fdb36912b16feaa1c849251d2d40a` |
