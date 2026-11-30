# PR #10252 — MiniMax-H3 Video VAE FIA: T2VA, 20 DiT steps

[PR #10252](https://github.com/vllm-project/vllm-omni/pull/10252) · [Complete current evidence Release](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10252-fia-t2va20-20261130)

This is the fresh T2VA input case requested by the contributor. Every video, image, tensor and measurement linked here comes from this case. Source baseline `dda822f4a7e1839b34abc09a2cbb4dbee07ee7eb`; measured/public candidate `1b57535c8d8ed1af1a3e9619af9778056c292941`. Production code and tests were not changed for this evidence refresh.

## Input case and output contract

- Task **T2VA** with original FL2VA/T2VA weights; **20 actually executed DiT steps** recorded at the decoder boundary for both generation requests.
- Exact provided prompt: **Two red balloons float up past a brick building at dawn.** The original prompt file is `records/inputs/prompt`.
- Seed 42, **480×864 width×height**, **24 fps**, **294 frames / 12.25 seconds**, video/audio flow shifts 12/3. No reference image/video is submitted.
- vLLM 0.34.0, torch 2.10.0, torch_npu 2.10.0.post7, CANN 9.3.0, 8 Ascend 910B4-1 NPUs. This new window used physical cards 8–15 throughout.
- Generation used eager/TORCH_SDPA, USP8, encoder TP8, VAE tile P8 and layerwise offload, with no quantization option. The complete launch and request are in the records.
- The two generation requests returned HTTP 200 and identical 6,861,079-byte native MP4s and video/audio latent bytes. Formal latent SHA-256 `e34ff569fdf5e9f04ccc209b5e3da2f726d8967c1de9543d22dc19f8dfec762e`; video Float32 `[1,24,87,54,30]`, audio Float32 `[2,32,490]`.

The resident VAE comparison receives that same formal T2VA latent in all six launches. It does not rerun DiT inside decoder timing. Generation is recorded separately; the measured scope is resident Video VAE decode, maximum synchronized rank. No full-serving speedup is claimed.

## Current results

| Arm | Mean ± sample standard deviation (s) | Measured samples |
| --- | ---: | ---: |
| main | 3.722443 ± 0.022281 | 10 |
| default off | 3.662189 ± 0.011765 | 10 |
| FIA on | 3.202982 ± 0.002301 | 10 |

On/off speedup **1.1434×**, latency reduction **12.54%**. Six serial launches `main/off/on/on/off/main`, each 3 warmups plus 5 measured samples. Each enabled rank performed 612 FIA calls, zero fallbacks, on every measured iteration. The on/off delta exceeds 3× the 0.0366 s noise floor; default-off/main does not exceed that criterion. Decoder record timestamps: 2026-11-28 17:48–18:03 Asia/Shanghai. All six exits were zero and experiment-owned NPU services were released.

Main/off and each independent repeat are byte-identical over all complete captured outputs. On/off video is **not bit-exact**: Float32 RMSE 5.3008055e-05, maximum absolute difference 0.0030625015; RGB PSNR 70.772211 dB, SSIM 0.999960, maximum code difference 1. Audio is byte-identical.

The complete lossless MP4s decode to exactly all 365,783,040 saved RGB bytes. Aligned frames 0/73/146/220/293 show no obvious structural difference between off and on. Representative frames mainly show one visible balloon in both arms although the prompt asks for two; this is not a semantic-count or general-quality acceptance claim. These are generated model outputs, not ground-truth references.

## Videos, matched images and source records

| Material | Download |
| --- | --- |
| Full lossless baseline/off RGB video, 95.48 MB | [pr-off-rgb.mp4](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr-off-rgb.mp4) |
| Full lossless FIA-on RGB video, 95.49 MB | [pr-on-rgb.mp4](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr-on-rgb.mp4) |
| Off viewing preview, 0.94 MB | [pr-off-preview.mp4](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr-off-preview.mp4) |
| On viewing preview, 0.94 MB | [pr-on-preview.mp4](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr-on-preview.mp4) |
| New T2VA matched frames, off left/on right | [paired-rgb-contact-sheet.png](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/paired-rgb-contact-sheet.png) |
| Original T2VA generation response with its native soundtrack | [t2va-generation.mp4](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/t2va-generation.mp4) |
| Separate original Float32 audio regression control | [audio-regression-control.wav](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/audio-regression-control.wav) |
| Full source/config/input/request/raw per-rank records | [pr10252-t2va20-records.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-records.zip) |
| Complete tensor outputs | All 36 numbered ZIPs below |
| Timing, precision and complete payload digests | [results.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/results.json) |
| Independent full-video and audio byte rechecks | [video-recheck.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/video-recheck.json) · [audio-recheck.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/audio-recheck.json) |
| Source and case binding | [source-binding.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/source-binding.json) · [config.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/config.json) |
| Reconstruction and integrity | [original-file-manifest.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/original-file-manifest.json) · [tensor-parts-manifest.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/tensor-parts-manifest.json) · [archive-integrity.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/archive-integrity.json) |
| Reports | [experiment-report.md](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/experiment-report.md) · [visual-review.md](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/visual-review.md) |
| Asset identities | [release-manifest.json](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/release-manifest.json) · [SHA256SUMS](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/SHA256SUMS) |

[![T2VA brick-building and balloon scene, off left and on right](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/paired-rgb-contact-sheet.png)](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr-on-preview.mp4)

The two RGB originals remain silent and lossless. The viewing previews are re-encoded and never used for numerical metrics. The generation MP4 has its original native soundtrack. The Float32 audio control is independent and is not attached to the silent comparison videos. Both original generation path identities are retained in the records; because warmup/formal response hashes match, their identical native MP4 is uploaded once.

## Restore and reproduce

Download the records ZIP and **all 36 tensor ZIPs**, and extract them into one directory. The records are under `records/`; the exact torch.save files are split into 8 MiB chunks under `blobs/`. All 527 chunks and their full reconstructed file SHA-256 values were verified. Deduplication preserves all **24 original output-file paths**; no tensor was downcast or omitted. Every ZIP is below 100,000,000 bytes.

```bash
python3 records/restore_tensors.py /path/to/extracted-evidence
# Recompute in the restored records tree before placing downloaded MP4s there:
python3 records/postprocess.py
```

`records/original-file-manifest.json` maps each exact file hash to its original path. The restore script validates chunk size/hash and final file size/hash. The comparator checks full Float32 video, streamed RGB, ordinary RGB and audio across all repeats and main/off/on; it regenerates lossless videos and computes complete-frame PSNR/SSIM with FFmpeg. Exported video filenames are deliberately not overwritten.

To reproduce inference, use separate editable installations of the pinned baseline and candidate on the same 0.34/CANN stack, original FL2VA/T2VA weights, and the archived request. Update only local source/runtime/model locations in `sources.txt`, `config.json` and the environment setup. `run_all.py` performs two T2VA generation requests with actual-step verification, then the full six-launch decoder window. `preflight.py` checks editable import paths and checkpoint configuration; `nightly_env.sh` records the original runtime locations. Model weights and dependencies are not redistributed.

## Complete tensor archive list

| Archive | Size (MB) | Download |
| --- | ---: | --- |
| pr10252-t2va20-tensors-01.zip | 91.07 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-01.zip) |
| pr10252-t2va20-tensors-02.zip | 88.43 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-02.zip) |
| pr10252-t2va20-tensors-03.zip | 88.37 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-03.zip) |
| pr10252-t2va20-tensors-04.zip | 88.43 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-04.zip) |
| pr10252-t2va20-tensors-05.zip | 93.06 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-05.zip) |
| pr10252-t2va20-tensors-06.zip | 92.14 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-06.zip) |
| pr10252-t2va20-tensors-07.zip | 92.14 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-07.zip) |
| pr10252-t2va20-tensors-08.zip | 92.28 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-08.zip) |
| pr10252-t2va20-tensors-09.zip | 91.23 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-09.zip) |
| pr10252-t2va20-tensors-10.zip | 90.80 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-10.zip) |
| pr10252-t2va20-tensors-11.zip | 90.78 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-11.zip) |
| pr10252-t2va20-tensors-12.zip | 91.07 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-12.zip) |
| pr10252-t2va20-tensors-13.zip | 88.78 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-13.zip) |
| pr10252-t2va20-tensors-14.zip | 90.93 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-14.zip) |
| pr10252-t2va20-tensors-15.zip | 90.82 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-15.zip) |
| pr10252-t2va20-tensors-16.zip | 88.46 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-16.zip) |
| pr10252-t2va20-tensors-17.zip | 90.87 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-17.zip) |
| pr10252-t2va20-tensors-18.zip | 90.01 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-18.zip) |
| pr10252-t2va20-tensors-19.zip | 88.30 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-19.zip) |
| pr10252-t2va20-tensors-20.zip | 88.30 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-20.zip) |
| pr10252-t2va20-tensors-21.zip | 88.37 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-21.zip) |
| pr10252-t2va20-tensors-22.zip | 88.41 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-22.zip) |
| pr10252-t2va20-tensors-23.zip | 92.86 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-23.zip) |
| pr10252-t2va20-tensors-24.zip | 92.14 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-24.zip) |
| pr10252-t2va20-tensors-25.zip | 92.13 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-25.zip) |
| pr10252-t2va20-tensors-26.zip | 92.37 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-26.zip) |
| pr10252-t2va20-tensors-27.zip | 91.03 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-27.zip) |
| pr10252-t2va20-tensors-28.zip | 90.96 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-28.zip) |
| pr10252-t2va20-tensors-29.zip | 90.97 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-29.zip) |
| pr10252-t2va20-tensors-30.zip | 90.91 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-30.zip) |
| pr10252-t2va20-tensors-31.zip | 87.55 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-31.zip) |
| pr10252-t2va20-tensors-32.zip | 90.90 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-32.zip) |
| pr10252-t2va20-tensors-33.zip | 90.84 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-33.zip) |
| pr10252-t2va20-tensors-34.zip | 88.53 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-34.zip) |
| pr10252-t2va20-tensors-35.zip | 90.76 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-35.zip) |
| pr10252-t2va20-tensors-36.zip | 78.01 | [Download](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10252-fia-t2va20-20261130/pr10252-t2va20-tensors-36.zip) |

AI assistance: TRAE CLI prepared the T2VA case, ran the new NPU window, verified complete output bytes and matched frames, packaged the original artifacts and updated the reports. Source-only CPU validations belong to the unchanged published source and are not presented as new T2VA measurements.
