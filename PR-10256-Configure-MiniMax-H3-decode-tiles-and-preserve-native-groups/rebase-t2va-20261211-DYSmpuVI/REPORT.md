# Final-head MiniMax H3 T2VA validation

Source head: `d2499d56cdfa9c3b72f62215a97ba2c97c9919c8`. Frozen main: `da604a88d672aaa3694ebf9d9c0a221c5e32bc1a`. The decode-local patch and this report's predetermined versioned URL are absorbed into the existing final commit; the source retains two commits.

## Workload and measurement

All 16 arms use T2VA, the fixed balloon prompt, 20 DiT steps, seed 1101, 294 frames, 24 fps and 12.25 seconds. The 480P canvas is 864×480; 768P is 1344×768. Each resolution is a separate complete eight-card medium-priority lease, with native-main controls before and after the candidates. Each resident service completes two full output-validated warmups and three formal requests. Cross-resolution timings are not compared.

Prompt SHA256: `ad2af8da559544d60be38557af4956aea4f446d92ae4b36c261accf77317bd4c`. Model file identities are in [MODEL-MANIFEST.json](MODEL-MANIFEST.json); launcher and capture hooks are in [reproduce](reproduce/). Offline comparison, report and figure scripts are at this report's root.

The runtime pairs vLLM core `9d86a6a39254f81fc16a0d45b6c1c4c6162f9d27` and Ascend `d74134525104d95262a61d1970d44152cb2c281a`, Torch/NPU 2.13, CANN 9.0.1 and driver 25.5.0. Custom Ascend operators are disabled. Both sources use the exact upstream `pp_transport.AsyncIntermediateTensors` class re-exported at the inherited Omni import location. This compatibility is outside the frozen source and is identical for both sides.

Video VAE latency is the maximum of eight per-rank pipeline stage durations per formal request. HTTP covers serving, generation, audio/video decoding and media encoding. Peak memory is the maximum across ranks. Warmup2 additionally decodes one canonical T2VA latent through the complete native and FP32 chunk entry points; formal requests perform no extra decode. A stable speedup requires separated sample ranges and a mean saving exceeding three times the larger within-arm range. All three samples and failed gates are retained.

## Formal timing and memory

| Arm | Geometry | Stacked | VAE mean ± SD (s) | HTTP mean ± SD (s) | Peak allocated / reserved (MiB) | A/V |
|---|---|---|---:|---:|---:|---|
| p480-main-before | 256/64 | yes | 4.015422 ± 0.004939 | 77.561546 ± 0.566160 | 13663.9 / 14086.0 | [MP4](media/p480-main-before.mp4) |
| p480-native-default | 256/64 | yes | 3.967751 ± 0.031562 | 76.375740 ± 0.148453 | 13663.9 / 14086.0 | [MP4](media/p480-native-default.mp4) |
| p480-default-k4 | 256/64 | yes | 3.625365 ± 0.021104 | 77.129467 ± 0.106986 | 17349.2 / 17830.0 | [MP4](media/p480-default-k4.mp4) |
| p480-overlap-native | 256/16 | yes | 2.334947 ± 0.026926 | 75.654883 ± 0.290574 | 13446.7 / 13646.0 | [MP4](media/p480-overlap-native.mp4) |
| p480-overlap-k1 | 256/16 | yes | 2.374754 ± 0.017069 | 76.094391 ± 0.684917 | 13446.7 / 13646.0 | [MP4](media/p480-overlap-k1.mp4) |
| p480-overlap-k2 | 256/16 | yes | 2.018166 ± 0.003542 | 75.434470 ± 0.899120 | 16257.2 / 16710.0 | [MP4](media/p480-overlap-k2.mp4) |
| p480-overlap-k4 | 256/16 | yes | 1.988559 ± 0.011995 | 75.562800 ± 0.394503 | 17013.2 / 17510.0 | [MP4](media/p480-overlap-k4.mp4) |
| p480-tile192-native | 192/64 | yes | 3.613870 ± 0.023843 | 76.915971 ± 0.471111 | 13782.0 / 14128.0 | [MP4](media/p480-tile192-native.mp4) |
| p480-unstacked-native | 256/16 | no | 2.416130 ± 0.043366 | 74.995757 ± 0.110994 | 13446.7 / 13646.0 | [MP4](media/p480-unstacked-native.mp4) |
| p480-unstacked-k1 | 256/16 | no | 2.419067 ± 0.030402 | 75.217642 ± 0.637794 | 13446.7 / 13646.0 | [MP4](media/p480-unstacked-k1.mp4) |
| p480-unstacked-k4 | 256/16 | no | 2.275006 ± 0.004606 | 76.227765 ± 0.466460 | 14419.9 / 14728.0 | [MP4](media/p480-unstacked-k4.mp4) |
| p480-main-after | 256/64 | yes | 4.024090 ± 0.024930 | 77.511184 ± 0.135881 | 13663.9 / 14086.0 | [MP4](media/p480-main-after.mp4) |
| p768-main-before | 256/64 | yes | 7.630958 ± 0.024571 | 349.648192 ± 2.014601 | 15263.4 / 15710.0 | [MP4](media/p768-main-before.mp4) |
| p768-288-native | 288/16 | yes | 4.579592 ± 0.005045 | 342.145583 ± 2.045365 | 14971.7 / 15150.0 | [MP4](media/p768-288-native.mp4) |
| p768-288-k4 | 288/16 | yes | 4.340556 ± 0.016457 | 342.067854 ± 1.878061 | 18631.1 / 19190.0 | [MP4](media/p768-288-k4.mp4) |
| p768-main-after | 256/64 | yes | 7.574532 ± 0.015749 | 344.580665 ± 1.633180 | 15263.4 / 15710.0 | [MP4](media/p768-main-after.mp4) |

## Stage attribution

| Arm | Prompt encode (s) | Diffusion (s) | Video VAE (s) | Audio VAE (s) | Complete decode stage (s) |
|---|---:|---:|---:|---:|---:|
| p480-main-before | 0.373505 | 68.095274 | 4.015422 | 2.417162 | 7.811990 |
| p480-native-default | 0.330058 | 67.078280 | 3.967751 | 2.417473 | 7.735609 |
| p480-default-k4 | 0.363241 | 67.848372 | 3.625365 | 2.419616 | 7.641107 |
| p480-overlap-native | 0.333482 | 67.965152 | 2.334947 | 2.417162 | 6.075486 |
| p480-overlap-k1 | 0.344516 | 68.348053 | 2.374754 | 2.417319 | 6.129627 |
| p480-overlap-k2 | 0.372017 | 67.802961 | 2.018166 | 2.416163 | 5.987263 |
| p480-overlap-k4 | 0.349741 | 67.947893 | 1.988559 | 2.420598 | 6.001649 |
| p480-tile192-native | 0.321949 | 67.893148 | 3.613870 | 2.416245 | 7.407034 |
| p480-unstacked-native | 0.345102 | 67.207298 | 2.416130 | 2.417363 | 6.177344 |
| p480-unstacked-k1 | 0.348445 | 67.456711 | 2.419067 | 2.417910 | 6.180539 |
| p480-unstacked-k4 | 0.331716 | 68.478918 | 2.275006 | 2.416645 | 6.099896 |
| p480-main-after | 0.328775 | 68.094878 | 4.024090 | 2.416570 | 7.794649 |
| p768-main-before | 0.382181 | 335.364543 | 7.630958 | 2.416544 | 11.584799 |
| p768-288-native | 0.375524 | 330.962226 | 4.579592 | 2.417484 | 8.515443 |
| p768-288-k4 | 0.385342 | 330.911663 | 4.340556 | 2.417076 | 8.503377 |
| p768-main-after | 0.340941 | 330.496963 | 7.574532 | 2.417861 | 11.502780 |

Each stage value is the mean of three formal per-request rank maxima. Decode contains both VAE stages and their surrounding work; these columns are not additive. Reserved-memory statistics describe the resident service after its two warmups, including the extra capture decode in warmup2; allocated peaks are reset and measured on each formal request. They are Torch allocator measurements, not total card HBM usage.

Exact formal values, all eight rank records, server inference timing and configuration are in [RESULTS.json](RESULTS.json).

## Independent comparisons and noise gates

| Reference → candidate | VAE speedup | VAE reduction | VAE gain / threshold (s) | Stable VAE | HTTP reduction | Stable HTTP |
|---|---:|---:|---:|---|---:|---|
| p480-main-before → p480-native-default | 1.0120× | 1.187% | 0.047671 / 0.177646 | no | 1.529% | no |
| p480-main-before → p480-overlap-k4 | 2.0193× | 50.477% | 2.026864 / 0.071865 | yes | 2.577% | no |
| p480-native-default → p480-default-k4 | 1.0944× | 8.629% | 0.342386 / 0.177646 | yes | -0.987% | no |
| p480-native-default → p480-overlap-native | 1.6993× | 41.152% | 1.632804 / 0.177646 | yes | 0.944% | no |
| p480-native-default → p480-tile192-native | 1.0979× | 8.919% | 0.353882 / 0.177646 | yes | -0.707% | no |
| p480-overlap-native → p480-overlap-k1 | 0.9832× | -1.705% | -0.039806 / 0.156849 | no | -0.581% | no |
| p480-overlap-native → p480-overlap-k2 | 1.1570× | 13.567% | 0.316781 / 0.156849 | yes | 0.291% | no |
| p480-overlap-native → p480-overlap-k4 | 1.1742× | 14.835% | 0.346389 / 0.156849 | yes | 0.122% | no |
| p480-unstacked-native → p480-unstacked-k1 | 0.9988× | -0.122% | -0.002937 / 0.254203 | no | -0.296% | no |
| p480-unstacked-native → p480-unstacked-k4 | 1.0620× | 5.841% | 0.141124 / 0.254203 | no | -1.643% | no |
| p480-overlap-native → p480-unstacked-native | 0.9664× | -3.477% | -0.081183 / 0.254203 | no | 0.871% | no |
| p480-main-before → p480-main-after | 0.9978× | -0.216% | -0.008668 / 0.136292 | no | 0.065% | no |
| p768-main-before → p768-288-native | 1.6663× | 39.987% | 3.051367 / 0.146653 | yes | 2.146% | no |
| p768-288-native → p768-288-k4 | 1.0551× | 5.220% | 0.239036 / 0.096493 | yes | 0.023% | no |
| p768-main-before → p768-288-k4 | 1.7581× | 43.119% | 3.290402 / 0.146653 | yes | 2.168% | no |
| p768-main-before → p768-main-after | 1.0074× | 0.739% | 0.056426 / 0.146653 | no | 1.449% | no |

A negative reduction denotes slower execution. Geometry and packing have separate controls; packing claims compare the same geometry and stacking mode. The baseline brackets must be considered when interpreting main-versus-head differences. Observed improvements that fail the gate are not described as stable speedups.

## Complete output parity and quality

| Reference → candidate | Fixed latent | Native bytes | FP32 chunk bytes | Pre-codec PSNR / SSIM | Delivered PSNR / SSIM (3 pairs) | Audio PCM bytes |
|---|---|---|---|---|---|---|
| p480-main-before → p480-native-default | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-main-before → p480-overlap-k4 | yes | no | no | 48.20292 / 0.995062 | 42.265893 / 0.961122; 42.265893 / 0.961122; 42.265893 / 0.961122 | yes |
| p480-native-default → p480-default-k4 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-native-default → p480-overlap-native | yes | no | no | 48.20292 / 0.995062 | 42.265893 / 0.961122; 42.265893 / 0.961122; 42.265893 / 0.961122 | yes |
| p480-native-default → p480-tile192-native | yes | no | no | 40.695827 / 0.978408 | 38.926675 / 0.946059; 38.926675 / 0.946059; 38.926675 / 0.946059 | yes |
| p480-overlap-native → p480-overlap-k1 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-overlap-native → p480-overlap-k2 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-overlap-native → p480-overlap-k4 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-unstacked-native → p480-unstacked-k1 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-unstacked-native → p480-unstacked-k4 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-overlap-native → p480-unstacked-native | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p480-main-before → p480-main-after | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p768-main-before → p768-288-native | yes | no | no | 42.288082 / 0.983092 | 39.036143 / 0.945749; 39.036143 / 0.945749; 39.036143 / 0.945749 | yes |
| p768-288-native → p768-288-k4 | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |
| p768-main-before → p768-288-k4 | yes | no | no | 42.288082 / 0.983092 | 39.036143 / 0.945749; 39.036143 / 0.945749; 39.036143 / 0.945749 | yes |
| p768-main-before → p768-main-after | yes | yes | yes | inf / 1.000000 | inf / 1.000000; inf / 1.000000; inf / 1.000000 | yes |

Parity checks cover all frames of the complete native uint8 output and all FP32 chunk output bytes, with a canonical latent shared within each resolution. Geometry changes are lossy. PSNR/SSIM are measured over all 294 aligned RGB frames, separately before codec and on delivered MP4s. Audio PCM compares the complete decoded AAC stream in float32; this does not claim bitwise identity of an uncaptured Audio VAE floating-point tensor.

[Fixed-latent viewing copies](fixed-latent-previews/) and [per-frame quality logs](metrics/) retain the before/after comparisons. Original full delivered A/V outputs are in [runs](runs/), with viewing copies under 10 MB in [media](media/). The retained full raw outputs, requests, probes and logs are enumerated by the artifact manifest.

## Validation and limits

Final paired-runtime regression: 608 passed, 39 marker deselections and 15 warnings. Existing test assertions and thresholds were not weakened. Every successful formal request is checked for full 294-frame decode, 24 fps, the expected canvas, stereo 32 kHz audio and A/V start/duration differences at most 0.1 seconds; all eight memory and VAE rank records are required.

Prior failed runtime/setup and capture synchronization attempts are preserved separately and excluded from the successful comparison groups. Results qualify this model, prompt, seed, shape, dtype, eight-rank topology and paired runtime. They do not establish universal speedups or an acceptance threshold for visual quality. Local media decoding and visual inspection are distinct from GitHub page playback verification.

## Measured conclusions

- 480P: main to geometry plus K4 improves Video VAE by 2.019× (50.48% reduction), passing the VAE noise gate. The observed HTTP reduction is 2.58% and fails the HTTP noise gate. Delivered video PSNR is 42.265893 dB and SSIM 0.961122; geometry is lossy.
- 768P: main to geometry plus K4 improves Video VAE by 1.758× (43.12% reduction), passing the VAE noise gate. The observed HTTP reduction is 2.17% and fails the HTTP noise gate. Delivered video PSNR is 39.036143 dB and SSIM 0.945749; geometry is lossy.

Every fixed-geometry packing comparison preserves complete native uint8 and FP32 chunk bytes. All delivered audio PCM comparisons are bit-exact. No comparison establishes a stable HTTP speedup under the frozen gate.

p480 HTTP baseline brackets are 77.561546 s before and 77.511184 s after, a -0.050362 s drift. This drift and within-arm variability limit attribution of main-versus-head E2E changes.

p768 HTTP baseline brackets are 349.648192 s before and 344.580665 s after, a -5.067527 s drift. This drift and within-arm variability limit attribution of main-versus-head E2E changes.

Negative outcomes are retained: default-geometry 480P K4 slows HTTP by 0.99%; tile192 slows HTTP by 0.71%; unstacked K4 slows HTTP by 1.64%, and its observed VAE saving fails the noise gate. K1 controls retain native fallback where no scheduling gain exists.

At 768P and fixed 288/16 geometry, K4 allocated memory is 18,631.10 MiB versus native 14,971.69 MiB. This 3,659.41 MiB increase accompanies a stable 5.22% VAE latency reduction and an unconfirmed 0.023% HTTP reduction.

## Full raw artifacts

The complete FP32, native, delivered-native and latent tensor files, plus uncompressed pre-codec RGB frames, are available as [versioned raw ZIP downloads](DOWNLOADS.md). ZIPs preserve the original evidence-relative paths and exclude videos. Original complete A/V responses remain in `runs/`; viewing copies and frame comparisons remain separate.
