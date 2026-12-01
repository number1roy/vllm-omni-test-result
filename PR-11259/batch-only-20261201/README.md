# PR #11259: batch-only lossless and geometry-change lossy evidence

Changing only `video_vae_encode.tile_batch_size` from **1 to 4** is **lossless (bitwise)** in the cases below, with **256/64** tile geometry, source, checkpoint, pixels and topology held fixed. Changing `tile_size` and/or `tile_min_overlap` is a separate **lossy, experimental optimization**, because tile coverage, padding and blending can change conditioning. These statements describe the measured configurations and do not guarantee bitwise behavior for other batch sizes, shapes, hardware or software.

## New batch-only experiment

Source: `6160f04039247b1e1ece7631eabf74569024456e`. Ascend 910B4-1; four ranks on cards 0–3 for the long/normal cases and 1/2/3/7 for the short cases; each pair retains identical physical devices. Both runs use the real Omni world coordinator with HCCL device tensors and matching ordered Gloo metadata groups. Python 3.12 / torch 2.10.0+cpu / torch_npu 2.10.0.post7 / CANN 9.3.0 / ATB 9.3. Native encoder weights are loaded from `minimax-h3-whole/Ref2VA/video_vae`; source and checkpoint SHA256 signatures are retained.

Both arms use `--additional-config` values represented by:

```json
{"video_vae_encode":{"tile_batch_size":1,"tile_size":256,"tile_min_overlap":64}}
{"video_vae_encode":{"tile_batch_size":4,"tile_size":256,"tile_min_overlap":64}}
```

The input is frozen RGB pixels, not a frozen latent. Raw FP32 moments, sampled FP32 latent and returned FP32 conditioning are outputs under comparison. Encoder sampling retains the existing internal seed 42. There is no DiT or decoder in this component harness; no decoder parameter is changed. The long input uses all 294 frames of the named 12.25 s / 24 fps reference, resized **once** from 720×1280 to 704×1280 for 32-pixel conditioning patch alignment, then shared by both arms. The normal input uses the first 52 frames, of which the unchanged checkpoint processor selects 39; short inputs use its valid minimum of 22 frames. The initial unaligned 720×1280 probe was rejected by conditioning patchification. The primary run completed all long/normal captures and trials, then exited 1 because the next 18-frame input was below the checkpoint's minimum 22; its planned 9-frame case did not run. Both rejections and process exits are retained. The separate 22-frame retry completed the two valid short cases. No rejected or unrun case is counted as passing.

| Case | Input T×H×W | FP32 moments | Sampled latent | Conditioning | Ranks; formal repeats |
| --- | --- | --- | --- | --- | --- |
| original294 | 294×1280×704 | bitwise | bitwise | bitwise | 4/4; 9/9 |
| normal52 | 52×512×512 | bitwise | bitwise | bitwise | 4/4; 9/9 |
| short22 | 22×864×480 | bitwise | bitwise | bitwise | 4/4; 9/9 |
| small22 | 22×256×256 | bitwise | bitwise | bitwise | 4/4; 9/9 |

All paired tensors have **0 differing values**, **max absolute error 0** and **RMSE 0**. All four ranks agree on the raw-output hashes. Each A1/B/A2 block has two warmups and three formal runs; all 36 formal rank-results per case reproduce the corresponding conditioning bytes. A separate saved-file comparison checks tensor bytes directly and detects a deliberately changed value. Actual encoder forward shapes/sample schedules are in each rank's JSON. The small grid exercises the existing rank-local fallback when spatial tiles are fewer than ranks; it is not evidence that idle ranks enter a distributed gather.

The accepted same-source native-geometry joint reference/repeat/guide/edit replay against main already preserves conditioning and returned RGB/audio/MP4 bytes. Its [paired tensors and media](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr6-main86563342-20261201/pr11259-closure-main86563342-evidence.tar.gz) remain the downstream parity evidence. This new harness adds component and boundary coverage without a new production-schedule quality claim. Timings and peak memory are retained as diagnostics; this supplement makes no new stable-speedup, E2E or cross-topology claim.

## Reused geometry-only experiment

Only **256/64 → 288/16** changes. Both arms use **batch 4**, the same source/model, BF16 text-conditioning SHA, seed 42, TP2/USP4 topology and 52-frame 512×512 reference. The generated output has 107 frames at 480×864 with **two DiT steps**. Both arms repeat deterministically. The metric compares raw RGB tensors before MP4 compression and raw FP32 audio:

| Metric | Result |
| --- | --- |
| RGB PSNR | 26.817539 dB |
| Mean frame SSIM | 0.9268236 |
| Minimum frame SSIM | 0.8847485 |
| FP32 audio SNR | 16.650017 dB |
| FP32 audio RMSE | 0.0153017752 |

This demonstrates **lossiness**, including downstream audio changes, and does **not** establish generally acceptable quality for 288/16. Keep native geometry for the validated initial recipe. Two-step regression outputs do not establish production 20/40-step quality acceptance. Older longer-schedule measurements retain their original source/workload and are not interchangeable with these raw-RGB metrics.

The separate compressed previews are all below 10 MB. PSNR/SSIM were not computed on these compressed previews:

- [Side-by-side preview, left 256/64 and right 288/16](geometry-side-by-side-preview.mp4) — muted for visual comparison.
- [256/64 preview with original audio](geometry-256-64-preview.mp4).
- [288/16 preview with original audio](geometry-288-16-preview.mp4).
- [Raw geometry metric records](geometry-comparison.json).

## Download and reproduce

- [Video-free experiment records ZIP](batch-only-records.zip): configs, executed logs, rank results, raw-array SHA256 signatures, effective-source checks, scripts and the preserved failed-probe record. Input pixels remain frozen locally; recreate them from the named reference using `prepare_inputs.py` and verify the recorded SHA256.
- Raw tensor ZIP links and SHA256/size are listed in [artifacts.json](artifacts.json).
- [Batch comparison summary](summary.json) and [independent saved-file verification](saved-pair-verification.json).

Extract the records into a fresh directory and the raw tensor ZIPs into that same directory; their internal paths match `outputs/` and `valid-short-cases/outputs/`. `verify_saved_outputs.py` can then compare the saved bytes using relative paths. For a new NPU replay, copy `reproduce-valid-config.json` to the primary `config.json`, retaining the original recorded config with rejected cases separately. Obtain the pinned GitHub source as `source/` in both run directories, provide the checkpoint and [exact original reference video](reference-original294.mp4), and update their paths in both configs. Recreate RGB inputs with `prepare_inputs.py` in each directory and verify their recorded SHA256. Run `bash run.sh` in the primary and `valid-short-cases/` directories, then `aggregate_completed.py` and `verify_saved_outputs.py` with the recorded runtime. The original failed process and all completed comparisons remain explicitly represented in the records; a fresh positive-case replay requires successful processes. Keep the same geometry/source/runtime for both arms. The launcher acquires both workspace card lease families, rechecks occupancy and releases only owned processes. A new hardware/runtime or input shape needs its own bitwise validation.

All processes owned by the successful run and failed probe were released, and all four cards were rechecked. This package contains no model weights. Videos are separate from every ZIP.
