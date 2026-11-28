# PR #10252 — MiniMax H3 Video VAE FIA evidence

[PR](https://github.com/vllm-project/vllm-omni/pull/10252) · [Complete release](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10252-fia-034-20261128)

Published source: [`1b57535c8d8e`](https://github.com/vllm-project/vllm-omni/commit/1b57535c8d8ed1af1a3e9619af9778056c292941). Measurement source: `229bb2905c224e3b0a1cc11962b54349c7203810`; baseline: `dda822f4a7e1839b34abc09a2cbb4dbee07ee7eb`. The follow-up changes comments, documentation and tests; executable FIA AST is unchanged. Measurements belong to the completed 2026-11-27 window, without a new NPU rerun.

Hardware/software: 8× Ascend 910B4-1, CANN 9.3.0, vLLM 0.34.0, torch 2.10.0, torch_npu 2.10.0.post7. Original Ref2VA weights and fixed video/audio latents.

Measured scope: resident Video VAE decode, maximum synchronized rank. Staging, conditioning, DiT, audio decode, encoding and HTTP are outside the reported timing. Main/off/on means are 3.637879419 / 3.651794672 / 3.196610999 s (ten formal samples per arm). On/off speedup 1.142395704×, latency reduction 12.464656800%. Same-config repeats and main/off are byte-identical; FIA on/off video is non-bit-exact (RGB PSNR 71.4394 dB, SSIM 0.999963), with unchanged audio. These are fixed-workload bounds, not general perceptual quality or end-to-end claims.

## Downloads

| Material | Download |
|---|---|
| Raw measurements, logs, fixed inputs, model/source config and reproduction scripts | [pr10252-records.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-records.zip) |
| All original tensor outputs | Download all 40 numbered ZIP files from the table below |
| Lossless baseline/off video | [pr-off-rgb.mp4](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr-off-rgb.mp4) |
| Lossless FIA-on video | [pr-on-rgb.mp4](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr-on-rgb.mp4) |
| Baseline/off viewing preview | [pr-off-preview.mp4](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr-off-preview.mp4) |
| FIA-on viewing preview | [pr-on-preview.mp4](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr-on-preview.mp4) |
| Separate original Float32 audio control | [audio-regression-control.wav](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/audio-regression-control.wav) |
| Representative matched frames | [paired-rgb-contact-sheet.png](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/paired-rgb-contact-sheet.png) |
| Asset sizes and hashes | [artifact-manifest.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/artifact-manifest.json) · [SHA256SUMS](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/SHA256SUMS) |
| All 240 formal per-rank observations | [formal-per-rank.csv](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/formal-per-rank.csv) |
| Full comparison metrics | [results.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/results.json) · [tensor-recheck.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/tensor-recheck.json) |

Previews are re-encoded for viewing; only original lossless videos and raw tensors are numerical references. Video is 480×864 (width×height), 294 frames at 24 fps, 12.25 seconds. Audio is an independent regression control, not a synchronized soundtrack.

## Restore the complete tensors

Extract the records ZIP and all 40 tensor ZIPs into one directory. Each `blobs/<SHA256>.part*` sequence restores one exact original torch.save file:

```bash
mkdir -p tensors
cat blobs/FILE_SHA256.part* > tensors/FILE_SHA256.pt
sha256sum tensors/FILE_SHA256.pt
```

The expected checksum is the SHA in the filename. `records/original-file-manifest.json` maps these deduplicated files to all 24 original paths in the six arm directories. Restore each arm path, then run `records/analyze-window.py` with those arm folders in its directory to recompute complete byte comparisons, metrics and video outputs. `records/tensor-parts-manifest.json` identifies each part and ZIP. All 527 chunks and reconstructed full-file hashes were verified; no output tensor was dropped or downcast.

Original execution used the archived `run-window.sh`; change its local model/checkout/interpreter paths for your installation. The committed benchmark supports the generic reproduction command in the PR and NPU recipe. The model weights and dependencies are not included.

## Tensor archive files

| Part | Size (MB) | Download |
|---|---:|---|
| pr10252-tensors-01.zip | 85.91 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-01.zip) |
| pr10252-tensors-02.zip | 85.80 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-02.zip) |
| pr10252-tensors-03.zip | 89.37 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-03.zip) |
| pr10252-tensors-04.zip | 85.34 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-04.zip) |
| pr10252-tensors-05.zip | 86.63 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-05.zip) |
| pr10252-tensors-06.zip | 90.49 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-06.zip) |
| pr10252-tensors-07.zip | 84.45 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-07.zip) |
| pr10252-tensors-08.zip | 84.60 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-08.zip) |
| pr10252-tensors-09.zip | 83.99 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-09.zip) |
| pr10252-tensors-10.zip | 84.33 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-10.zip) |
| pr10252-tensors-11.zip | 91.09 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-11.zip) |
| pr10252-tensors-12.zip | 84.04 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-12.zip) |
| pr10252-tensors-13.zip | 90.45 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-13.zip) |
| pr10252-tensors-14.zip | 83.93 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-14.zip) |
| pr10252-tensors-15.zip | 84.03 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-15.zip) |
| pr10252-tensors-16.zip | 89.99 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-16.zip) |
| pr10252-tensors-17.zip | 90.01 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-17.zip) |
| pr10252-tensors-18.zip | 88.98 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-18.zip) |
| pr10252-tensors-19.zip | 89.88 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-19.zip) |
| pr10252-tensors-20.zip | 88.35 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-20.zip) |
| pr10252-tensors-21.zip | 84.32 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-21.zip) |
| pr10252-tensors-22.zip | 87.69 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-22.zip) |
| pr10252-tensors-23.zip | 89.60 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-23.zip) |
| pr10252-tensors-24.zip | 87.99 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-24.zip) |
| pr10252-tensors-25.zip | 83.98 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-25.zip) |
| pr10252-tensors-26.zip | 84.08 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-26.zip) |
| pr10252-tensors-27.zip | 84.55 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-27.zip) |
| pr10252-tensors-28.zip | 84.27 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-28.zip) |
| pr10252-tensors-29.zip | 84.20 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-29.zip) |
| pr10252-tensors-30.zip | 84.17 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-30.zip) |
| pr10252-tensors-31.zip | 84.06 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-31.zip) |
| pr10252-tensors-32.zip | 84.13 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-32.zip) |
| pr10252-tensors-33.zip | 90.24 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-33.zip) |
| pr10252-tensors-34.zip | 84.02 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-34.zip) |
| pr10252-tensors-35.zip | 90.49 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-35.zip) |
| pr10252-tensors-36.zip | 90.24 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-36.zip) |
| pr10252-tensors-37.zip | 89.61 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-37.zip) |
| pr10252-tensors-38.zip | 89.38 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-38.zip) |
| pr10252-tensors-39.zip | 90.10 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-39.zip) |
| pr10252-tensors-40.zip | 23.41 | [ZIP](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/pr10252-tensors-40.zip) |

AI assistance: TRAE CLI prepared the follow-up, rechecked complete outputs, packaged the actual experiment evidence and published these materials. The timing data comes from the original executed NPU window.

For checksums of the flat Release asset filenames, use [release-manifest.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/release-manifest.json) and [release-SHA256SUMS](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-034-20261128/release-SHA256SUMS). The original artifact manifest preserves the archived directory layout.
