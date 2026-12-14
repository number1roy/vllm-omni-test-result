# Final-head MiniMax H3 T2VA validation

Source head: `ad3db26b3126ab39a12d513bfe148711a87a70ae`. Frozen main: `e4e622cce2afa3e0821f7b794f62ee14575198f1`. The decode-local patch and the existing A3 CI fix are absorbed into two original commits. The recipe uses a fixed evidence navigation entry finalized before this source freeze; report and artifact versions record their tested head.

## Workload and measurement

All 16 arms use T2VA, the fixed balloon prompt, 20 DiT steps, seed 1101, 294 frames, 24 fps and 12.25 seconds. The 480P canvas is 864×480; 768P is 1344×768. Each resolution is a separate complete eight-card medium-priority lease, with native-main controls before and after the candidates. Each resident service completes two full output-validated warmups and three formal requests. Cross-resolution timings are not compared.

Prompt SHA256: `ad2af8da559544d60be38557af4956aea4f446d92ae4b36c261accf77317bd4c`. Model file identities are in [MODEL-MANIFEST.json](MODEL-MANIFEST.json); exact launchers, inputs, capture hooks, offline analysis and all raw logs are in the [metadata ZIP and immutable assets](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10256-final-rebase-vae20-20261214-sn4tmz9d).

The runtime pairs vLLM core `9d86a6a39254f81fc16a0d45b6c1c4c6162f9d27` and Ascend `d74134525104d95262a61d1970d44152cb2c281a`, Torch/NPU 2.13, CANN 9.0.1 and driver 25.5.0. Custom Ascend operators are disabled. Both sources use the exact upstream `pp_transport.AsyncIntermediateTensors` class re-exported at the inherited Omni import location. This compatibility is outside the frozen source and is identical for both sides. Both sides enable Transformer online INT8 and RAINFUSION_ATTN with sparsity 0.8, 12 leading dense steps and zero trailing dense steps. Twenty denoise steps leave eight sparse steps for the target video role; the token refiner without video layout stays dense. Over-wide linear outputs exceeding the NPU INT8 limit retain the documented floating fallback. These DiT settings are a common background. Quality comparisons isolate VAE decoding using the same canonical latent, and do not assess DiT optimization quality. The MindIE plugin was rebuilt in the isolated runtime against Torch213 headers with ABI1; its original incompatible binary and failed preflight remain preserved.

Video VAE latency is the maximum of eight per-rank pipeline stage durations per formal request. HTTP covers serving, generation, audio/video decoding and media encoding. Peak memory is the maximum across ranks. Warmup2 additionally decodes one canonical T2VA latent through the complete native and FP32 chunk entry points; formal requests perform no extra decode. A stable speedup requires separated sample ranges and a mean saving exceeding three times the larger within-arm range. All three samples and failed gates are retained.

## Formal timing and memory

| Arm | Geometry | Stacked | VAE mean ± SD (s) | HTTP mean ± SD (s) | Peak allocated / reserved (MiB) | A/V |
|---|---|---|---:|---:|---:|---|
| p480-main-before | 256/64 | yes | 3.977328 ± 0.017250 | 57.931318 ± 0.087129 | 12509.1 / 12930.0 | [MP4](media/p480-main-before.mp4) |
| p480-native-default | 256/64 | yes | 3.949588 ± 0.005823 | 56.625636 ± 0.108196 | 12509.1 / 12930.0 | [MP4](media/p480-native-default.mp4) |
| p480-default-k4 | 256/64 | yes | 3.628836 ± 0.025047 | 57.802241 ± 0.243038 | 16194.4 / 16694.0 | [MP4](media/p480-default-k4.mp4) |
| p480-overlap-native | 256/16 | yes | 2.324645 ± 0.010428 | 54.849861 ± 0.103293 | 12291.9 / 12510.0 | [MP4](media/p480-overlap-native.mp4) |
| p480-overlap-k1 | 256/16 | yes | 2.381729 ± 0.015618 | 56.386812 ± 0.057569 | 12291.9 / 12510.0 | [MP4](media/p480-overlap-k1.mp4) |
| p480-overlap-k2 | 256/16 | yes | 2.001253 ± 0.052486 | 55.429468 ± 0.014790 | 15102.4 / 15572.0 | [MP4](media/p480-overlap-k2.mp4) |
| p480-overlap-k4 | 256/16 | yes | 2.003575 ± 0.007168 | 55.848917 ± 0.052497 | 15858.4 / 16354.0 | [MP4](media/p480-overlap-k4.mp4) |
| p480-tile192-native | 192/64 | yes | 3.648361 ± 0.010703 | 56.885124 ± 0.128307 | 12627.2 / 12992.0 | [MP4](media/p480-tile192-native.mp4) |
| p480-unstacked-native | 256/16 | no | 2.363650 ± 0.024535 | 54.910071 ± 0.056372 | 12291.9 / 12508.0 | [MP4](media/p480-unstacked-native.mp4) |
| p480-unstacked-k1 | 256/16 | no | 2.376471 ± 0.011111 | 56.058430 ± 0.064806 | 12291.9 / 12508.0 | [MP4](media/p480-unstacked-k1.mp4) |
| p480-unstacked-k4 | 256/16 | no | 2.285100 ± 0.013148 | 56.916575 ± 0.033665 | 13265.1 / 13572.0 | [MP4](media/p480-unstacked-k4.mp4) |
| p480-main-after | 256/64 | yes | 4.006798 ± 0.011939 | 57.660959 ± 0.085258 | 12509.1 / 12930.0 | [MP4](media/p480-main-after.mp4) |
| p768-main-before | 256/64 | yes | 7.555387 ± 0.014064 | 254.630130 ± 1.786263 | 14108.6 / 14552.0 | [MP4](media/p768-main-before.mp4) |
| p768-288-native | 288/16 | yes | 4.568239 ± 0.018189 | 253.302277 ± 2.860494 | 13816.9 / 13992.0 | [MP4](media/p768-288-native.mp4) |
| p768-288-k4 | 288/16 | yes | 4.359372 ± 0.021218 | 251.690000 ± 1.363760 | 17476.3 / 18034.0 | [MP4](media/p768-288-k4.mp4) |
| p768-main-after | 256/64 | yes | 7.572923 ± 0.012495 | 255.241755 ± 1.053370 | 14108.6 / 14552.0 | [MP4](media/p768-main-after.mp4) |

## Stage attribution

| Arm | Prompt encode (s) | Diffusion (s) | Video VAE (s) | Audio VAE (s) | Complete decode stage (s) |
|---|---:|---:|---:|---:|---:|
| p480-main-before | 0.378413 | 48.469702 | 3.977328 | 2.419702 | 7.773675 |
| p480-native-default | 0.326353 | 47.272687 | 3.949588 | 2.415903 | 7.720427 |
| p480-default-k4 | 0.347214 | 48.543174 | 3.628836 | 2.416323 | 7.631021 |
| p480-overlap-native | 0.323544 | 47.164902 | 2.324645 | 2.422359 | 6.067146 |
| p480-overlap-k1 | 0.375153 | 48.618930 | 2.381729 | 2.416183 | 6.107065 |
| p480-overlap-k2 | 0.344168 | 47.875086 | 2.001253 | 2.416079 | 5.923883 |
| p480-overlap-k4 | 0.342668 | 48.236099 | 2.003575 | 2.417364 | 5.983017 |
| p480-tile192-native | 0.347449 | 47.844592 | 3.648361 | 2.416166 | 7.409832 |
| p480-unstacked-native | 0.331513 | 47.210505 | 2.363650 | 2.416331 | 6.088200 |
| p480-unstacked-k1 | 0.335877 | 48.291910 | 2.376471 | 2.416172 | 6.132843 |
| p480-unstacked-k4 | 0.373445 | 49.219526 | 2.285100 | 2.416347 | 6.106579 |
| p480-main-after | 0.362473 | 48.265786 | 4.006798 | 2.416052 | 7.762165 |
| p768-main-before | 0.359231 | 240.522351 | 7.555387 | 2.417139 | 11.481734 |
| p768-288-native | 0.359676 | 242.167355 | 4.568239 | 2.420208 | 8.472238 |
| p768-288-k4 | 0.381579 | 240.477078 | 4.359372 | 2.416724 | 8.529653 |
| p768-main-after | 0.366750 | 241.071271 | 7.572923 | 2.416791 | 11.530875 |

Each stage value is the mean of three formal per-request rank maxima. Decode contains both VAE stages and their surrounding work; these columns are not additive. Reserved-memory statistics describe the resident service after its two warmups, including the extra capture decode in warmup2; allocated peaks are reset and measured on each formal request. They are Torch allocator measurements, not total card HBM usage.

Exact formal values, all eight rank records, server inference timing and configuration are in [RESULTS.json](RESULTS.json).

## Independent comparisons and noise gates

| Reference → candidate | VAE speedup | VAE reduction | VAE gain / threshold (s) | Stable VAE | HTTP reduction | Stable HTTP |
|---|---:|---:|---:|---|---:|---|
| p480-main-before → p480-native-default | 1.0070× | 0.697% | 0.027739 / 0.095733 | no | 2.254% | yes |
| p480-main-before → p480-overlap-k4 | 1.9851× | 49.625% | 1.973752 / 0.095733 | yes | 3.595% | yes |
| p480-native-default → p480-default-k4 | 1.0884× | 8.121% | 0.320752 / 0.131453 | yes | -2.078% | no |
| p480-native-default → p480-overlap-native | 1.6990× | 41.142% | 1.624943 / 0.056397 | yes | 3.136% | yes |
| p480-native-default → p480-tile192-native | 1.0826× | 7.627% | 0.301227 / 0.060124 | yes | -0.458% | no |
| p480-overlap-native → p480-overlap-k1 | 0.9760× | -2.456% | -0.057085 / 0.092017 | no | -2.802% | no |
| p480-overlap-native → p480-overlap-k2 | 1.1616× | 13.911% | 0.323392 / 0.283920 | yes | -1.057% | no |
| p480-overlap-native → p480-overlap-k4 | 1.1602× | 13.812% | 0.321070 / 0.056397 | yes | -1.821% | no |
| p480-unstacked-native → p480-unstacked-k1 | 0.9946× | -0.542% | -0.012821 / 0.134147 | no | -2.091% | no |
| p480-unstacked-native → p480-unstacked-k4 | 1.0344× | 3.323% | 0.078550 / 0.134147 | no | -3.654% | no |
| p480-overlap-native → p480-unstacked-native | 0.9835× | -1.678% | -0.039005 / 0.134147 | no | -0.110% | no |
| p480-main-before → p480-main-after | 0.9926× | -0.741% | -0.029470 / 0.095733 | no | 0.467% | no |
| p768-main-before → p768-288-native | 1.6539× | 39.537% | 2.987148 / 0.109132 | yes | 0.521% | no |
| p768-288-native → p768-288-k4 | 1.0479× | 4.572% | 0.208867 / 0.126645 | yes | 0.637% | no |
| p768-main-before → p768-288-k4 | 1.7331× | 42.301% | 3.196015 / 0.126645 | yes | 1.155% | no |
| p768-main-before → p768-main-after | 0.9977× | -0.232% | -0.017536 / 0.083423 | no | -0.240% | no |

A negative reduction denotes slower execution. Geometry and packing have separate controls; packing claims compare the same geometry and stacking mode. The baseline brackets must be considered when interpreting main-versus-head differences. Observed improvements that fail the gate are not described as stable speedups.

## Complete output parity and quality

| Reference → candidate | Fixed latent | Native bytes | FP32 chunk bytes | Pre-codec PSNR / SSIM | Delivered PSNR / SSIM (3 pairs) | Audio PCM bytes |
|---|---|---|---|---|---|---|
| p480-main-before → p480-native-default | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-main-before → p480-overlap-k4 | yes | no | no | 47.188001 / 0.993749 | 41.678231 / 0.962941; 41.678231 / 0.962941; 41.678231 / 0.962941 | yes |
| p480-native-default → p480-default-k4 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-native-default → p480-overlap-native | yes | no | no | 47.188001 / 0.993749 | 41.678231 / 0.962941; 41.678231 / 0.962941; 41.678231 / 0.962941 | yes |
| p480-native-default → p480-tile192-native | yes | no | no | 38.949643 / 0.971554 | 37.644656 / 0.944200; 37.644656 / 0.944200; 37.644656 / 0.944200 | yes |
| p480-overlap-native → p480-overlap-k1 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-overlap-native → p480-overlap-k2 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-overlap-native → p480-overlap-k4 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-unstacked-native → p480-unstacked-k1 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-unstacked-native → p480-unstacked-k4 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-overlap-native → p480-unstacked-native | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-main-before → p480-main-after | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p768-main-before → p768-288-native | yes | no | no | 41.823097 / 0.980546 | 38.858959 / 0.942212; 38.858959 / 0.942212; 38.858959 / 0.942212 | yes |
| p768-288-native → p768-288-k4 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p768-main-before → p768-288-k4 | yes | no | no | 41.823097 / 0.980546 | 38.858959 / 0.942212; 38.858959 / 0.942212; 38.858959 / 0.942212 | yes |
| p768-main-before → p768-main-after | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |

Parity checks cover all frames of the complete native uint8 output and all FP32 chunk output bytes, with a canonical latent shared within each resolution. Geometry changes are lossy. PSNR/SSIM are measured over all 294 aligned RGB frames, separately before codec and on delivered MP4s. Audio PCM compares the complete decoded AAC stream in float32; this does not claim bitwise identity of an uncaptured Audio VAE floating-point tensor.

[Fixed-latent viewing copies](fixed-latent-previews/) retain the before/after comparisons, with delivered viewing copies under 10 MB in [media](media/). Viewing copies add H.264/YUV420 codec loss and retain the full canvas, all 294 frames and 24 fps. All metrics use full native masters or original returned MP4s, never the extra viewing codec. [Original MP4s, exact raw streams and per-frame logs](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10256-final-rebase-vae20-20261214-sn4tmz9d) are mapped by [PAYLOAD-MANIFEST.json](PAYLOAD-MANIFEST.json).

## Validation and limits

Final CPU-marked regression: 2480 passed, 156 marker deselections and 18 warnings. Existing test assertions and thresholds were not weakened. Every successful formal request is checked for full 294-frame decode, 24 fps, the expected canvas, stereo 32 kHz audio and A/V start/duration differences at most 0.1 seconds; all eight memory and VAE rank records are required.

Original PR-stage pre-commit hooks, Python 3.11/3.12 VCS/archive/installed wheel package-data checks (210 resources each), and official CodeQL 2.27.6 Actions/JavaScript/Python extraction and default queries all completed locally. CodeQL retained 1 Actions and 43 Python alerts outside changed files; this is not a zero-alert claim. The complete CPU-marked run used the paired Torch/Ascend environment without optional MindIE and does not certify a native CPU inference engine. Original local Ref2VA and FL2VA CI workloads passed, as did the real B4 tensor and simulated A3 dispatch regression. These supplementary checks cannot replace the actual A3 H3-Image/PDD workload. Independent CI, raw/media and statistical verification receipts are in the metadata ZIP.

Upstream DCO and ReadTheDocs checks at this head passed. The three upstream Actions require maintainer approval, and no real A3 Image/PDD Buildkite run at this head has been observed. Full upstream CI acceptance remains pending. The old A3 result belongs to db33bae7 and is retained only as history. Later main advancement is recorded without rewriting the tested source. No source, tests or recipe changed after this freeze.

Prior failed runtime/setup and capture synchronization attempts are preserved separately and excluded from the successful comparison groups. Results qualify this model, prompt, seed, shape, dtype, eight-rank topology and paired runtime. They do not establish universal speedups or an acceptance threshold for visual quality. Local media decoding and visual inspection are distinct from GitHub page playback verification.

## Paired delivered frames

p480-main-before versus p480-overlap-k4; frames 24, 147 and 276:

![p480-main-before versus p480-overlap-k4](contact-sheets/p480-main-before-vs-p480-overlap-k4.jpg)

p480-native-default versus p480-tile192-native; frames 24, 147 and 276:

![p480-native-default versus p480-tile192-native](contact-sheets/p480-native-default-vs-p480-tile192-native.jpg)

p768-main-before versus p768-288-k4; frames 24, 147 and 276:

![p768-main-before versus p768-288-k4](contact-sheets/p768-main-before-vs-p768-288-k4.jpg)
