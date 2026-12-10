# PR #10256 validation at 7598c53f

Source head `7598c53ff0317f0d2311a8afd5af66bf57b6169d`; compared main `ea2941630adf462f69211c8e1f440ef07421057f`. The code remains two commits; no production or existing-test changes were made for this evidence round.

Both T2VA campaigns use the fixed balloon prompt, 20 DiT steps, seed 1101, 24 fps and 12.25 seconds (294 frames). 480P uses 864×480; 768P uses the repository-supported 1344×768 shape. Each formal phase has two complete warmups followed by three formal requests. Eight Ascend 910B4 ranks run inside an exclusive 16-card lease; model load and teardown stay outside the measured HTTP requests.

```text
Two red balloons float up past a brick building at dawn.
```

## Validation and reproduction

CPU: **678 passed, 17 platform skips** at this head; completed results were reused. NPU correctness: 80 rank records (72 head / 8 compared main); P1/P2: 15 records with default/equivalent-JSON/batch-JSON parity against same-topology main. DCO and Read the Docs are green on this head. The exact configs, source diff, software fingerprint, requests, rank-level measurements, original logs and receipts are in `records/`.

Software: torch 2.10.0+cpu, torch-npu 2.10.0.post7, vllm 0.34.0+empty, transformers 5.19.0, diffusers 0.38.0, safetensors 0.8.0, numpy 2.3.5.

The resident decode stages all completed before a subsequent missing-prompt T2VA failure. The original failed receipt and its 24 successful validated decode phases are preserved; separate successful T2VA jobs supply the formal video evidence. Earlier runs remain archived and are excluded from these current-head measurements.

## Resident Video VAE ablations

The input is the frozen complete latent from the earlier 20-step balloon case; every decoder output and timing was regenerated at the pinned base/head. FP16 decoder autocast, eight ranks, two output-validated warmups and three synchronized formal measurements per arm. Native default geometry brackets the window. Component timing excludes loading, DiT, Audio VAE, encoding and HTTP.

| Change | Reference (s) | Candidate (s) | Speedup | Reduction | Window noise gate |
|---|---:|---:|---:|---:|---|
| Lossless K4, fixed 256/64 | 3.657517 | 3.448031 | 1.061× | 5.73% | Pass |
| Lossless K2, fixed 256/16 | 2.074393 | 1.861229 | 1.115× | 10.28% | Pass |
| Lossless K4, fixed 256/16 | 2.074393 | 1.864697 | 1.112× | 10.11% | Pass |
| Lossy overlap 64 → 16, native / tile 256 | 3.657517 | 2.074393 | 1.763× | 43.28% | Pass |
| Lossy tile size 256 → 192, native / overlap 64 | 3.657517 | 3.316893 | 1.103× | 9.31% | Pass |

Changing tile size or overlap is **lossy**. Metrics compare all 294 raw RGB frames with native 256/64; MP4 viewing copies are excluded.

| Geometry | PSNR (dB) | SSIM |
|---|---:|---:|
| native-overlap | 48.053801 | 0.995137 |
| native-tile-size | 39.897588 | 0.976664 |

Fixed-geometry native/K2/K4 comparisons retain full and FP32 streaming byte parity. Actual raw outputs are published as versioned lossless archives; hashes are integrity checks.

## Paired T2VA at 480P

Main uses default 256/64 native decode; PR uses `{"video_vae_decode":{"tile_size":256,"tile_min_overlap":16,"tile_batch_size":1}}`.

| Measurement | Main (s) | PR (s) | Speedup | Window noise gate |
|---|---:|---:|---:|---|
| vae_s | 3.728771 | 2.165602 | 1.722× | Pass |
| wall_s | 76.067556 | 74.669160 | 1.019× | Not passed |
| server_inference_s | 76.060667 | 74.662667 | 1.019× | Not passed |

| Formal video pair | PSNR (dB) | SSIM |
|---|---:|---:|
| 1 | 42.265893 | 0.961122 |
| 2 | 42.265893 | 0.961122 |
| 3 | 42.265893 | 0.961122 |

480P peak server memory (MB): main 18910, pr 18488.

[Main original MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-simplicity-7598c53f-20261210/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/simplicity-7598c53f-20261210/media/t2va-480p-main.formal1-formal-1.mp4) · [PR original MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-simplicity-7598c53f-20261210/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/simplicity-7598c53f-20261210/media/t2va-480p-pr.formal1-formal-1.mp4)

![480P paired frames: main on the left, PR on the right](media/t2va-480p-produced-frame-comparison.png)

## Recipe configuration at 768P: 288/16/K4

The exact recipe example is measured at this head. Main has default geometry/native scheduling; native uses 288/16 with batch omitted; K4 uses 288/16 with explicit batch 4. All other serving/request settings match. The native/K4 comparison isolates packing from the lossy geometry change.

```bash
--additional-config '{"video_vae_decode":{"tile_batch_size":4,"tile_size":288,"tile_min_overlap":16}}'
```

| Configuration | Video VAE mean (s) | HTTP mean (s) | Server inference mean (s) | Peak memory (MB) |
|---|---:|---:|---:|---:|
| Main default | 7.318784 | 355.935179 | 355.922667 | 20872 |
| PR 288/16 native | 4.388502 | 353.400874 | 353.388000 | 20050 |
| PR 288/16/K4 | 4.282439 | 353.328613 | 353.315333 | 21250 |

| Comparison | Video VAE speedup | VAE noise gate | HTTP speedup | HTTP noise gate |
|---|---:|---|---:|---|
| main-vs-native | 1.668× | Pass | 1.007× | Not passed |
| main-vs-pr | 1.709× | Pass | 1.007× | Not passed |
| native-vs-pr | 1.025× | Not passed | 1.000× | Not passed |

At fixed 288/16 geometry, isolated K4 packing is 1.025× (2.42% VAE reduction) and fails the existing noise gate. The stable main→K4 VAE gain is driven principally by the lossy geometry change; it does not establish stable isolated packing at 768P.

| 768P stage mean (s) | Main | 288/16 native | 288/16/K4 |
|---|---:|---:|---:|
| MiniMaxH3Pipeline._encode_local_media | 0.002639 | 0.002663 | 0.002498 |
| MiniMaxH3Pipeline.audio_vae.decode_latent | 2.416421 | 2.416831 | 2.420675 |
| MiniMaxH3Pipeline.decode | 11.623816 | 8.638934 | 8.611329 |
| MiniMaxH3Pipeline.diffuse | 341.586854 | 342.143702 | 342.079082 |
| MiniMaxH3Pipeline.encode_prompt | 0.383644 | 0.385124 | 0.358133 |
| MiniMaxH3Pipeline.forward | 353.729262 | 351.292193 | 351.177981 |
| MiniMaxH3Pipeline.video_vae.decode_latent | 7.318784 | 4.388502 | 4.282439 |

| Comparison / formal pair | PSNR (dB) | SSIM | Delivered RGB identical | Decoded PCM identical |
|---|---:|---:|---|---|
| main-vs-native / 1 | 39.036143 | 0.945749 | False | True |
| main-vs-native / 2 | 39.036143 | 0.945749 | False | True |
| main-vs-native / 3 | 39.036143 | 0.945749 | False | True |
| main-vs-pr / 1 | 39.036143 | 0.945749 | False | True |
| main-vs-pr / 2 | 39.036143 | 0.945749 | False | True |
| main-vs-pr / 3 | 39.036143 | 0.945749 | False | True |
| native-vs-pr / 1 | inf | 1.000000 | True | True |
| native-vs-pr / 2 | inf | 1.000000 | True | True |
| native-vs-pr / 3 | inf | 1.000000 | True | True |

PSNR/SSIM use all 294 frames decoded from original HTTP MP4s. Native/K4 RGB parity here covers delivered video; it is separate from the fixed-latent FP32 component proof.

[Main original MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-simplicity-7598c53f-20261210/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/simplicity-7598c53f-20261210/media/t2va-768p-main.formal1-formal-1.mp4) · [288/16 native original MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-simplicity-7598c53f-20261210/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/simplicity-7598c53f-20261210/media/t2va-768p-native.formal1-formal-1.mp4) · [288/16/K4 original MP4](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-simplicity-7598c53f-20261210/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/simplicity-7598c53f-20261210/media/t2va-768p-pr.formal1-formal-1.mp4)

[Main viewing copy](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-simplicity-7598c53f-20261210/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/simplicity-7598c53f-20261210/media/t2va-768p-main-preview.mp4) · [288/16 native viewing copy](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-simplicity-7598c53f-20261210/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/simplicity-7598c53f-20261210/media/t2va-768p-native-preview.mp4) · [288/16/K4 viewing copy](https://raw.githubusercontent.com/number1roy/vllm-omni-test-result/pr10256-simplicity-7598c53f-20261210/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/simplicity-7598c53f-20261210/media/t2va-768p-pr-preview.mp4)

![768P paired frames: main on the left, 288/16/K4 on the right](media/t2va-768p-produced-frame-comparison.png)

## Interpretation and limits

Each stability label requires separated formal sample ranges and a mean gain exceeding three times the larger within-arm range. Resident component results establish the tested lossless packing and lossy geometry improvements. Full-request claims use their own measured gate; a faster mean alone does not establish stable E2E acceleration. These are same-window measurements for the pinned workload and hardware, with no cross-model or cross-device extrapolation.

Main advanced after this frozen rebase; these results compare the PR with its reviewed base, not the subsequently updated vLLM 0.35.0 main.

[Complete raw output archives](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10256-7598c53f-raw-20261210) · [Records ZIP](pr10256-7598c53f-records.zip) · [Structured results](RESULTS.json).

AI assistance: TRAE prepared and checked the experiment harness, evidence report and review replies using InferMatrixCopilot Direct knowledge. The contribution remains the author’s responsibility.
