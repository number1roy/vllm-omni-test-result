# PR #10256 current-head T2VA at 480P

Head `7598c53ff0317f0d2311a8afd5af66bf57b6169d` against main `ea2941630adf462f69211c8e1f440ef07421057f`. Fixed balloon prompt,
20 steps, seed 1101, 24 fps, 12.25 seconds, 864×480. Main uses native default
256/64; PR uses `video_vae_decode` with tile size 256, overlap 16 and batch 1.
Both have two complete warmups followed by three formal requests, eight 910B4
ranks inside one exclusive 16-card lease. The job succeeded and drained.

| Measurement | Main mean (s) | PR mean (s) | Speedup | Stable in this window |
|---|---:|---:|---:|---|
| Video VAE decode | 3.728771 | 2.165602 | 1.722× | True |
| Full HTTP request | 76.067556 | 74.669160 | 1.019× | False |

All three original-video pairs: **PSNR 42.265893 dB /
SSIM 0.961122**, measured over all 294 decoded RGB frames.
Overlap changes are lossy. Peak server memory: 18910 →
18488 MB. A/V start and stream duration match;
decoded PCM is byte-identical in all three pairs. A stable VAE gain does not
establish stable E2E acceleration: the HTTP gain fails the range/noise gate.

[Main original MP4](main.formal1-formal-1.mp4) ·
[PR original MP4](pr.formal1-formal-1.mp4) ·
[All formal metrics](formal-pair-quality/formal-pair-quality.json) ·
[Raw timings and stage attribution](analysis/t2va-analysis.json) ·
[Current-head native/K2/K4 source and full FP32/RGB evidence](https://github.com/number1roy/vllm-omni-test-result/blob/91fcc508d39c37157507ce6914207cd7f854a184/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/raw-source-7598c53f-20261210/README.md).

![Main on the left, PR on the right](analysis/produced-frame-comparison.png)

The 768P 288/16/K4 campaign is running separately; this report makes no claim
about its outcome. Historical measurements are retained and excluded here.
AI assistance: TRAE and InferMatrixCopilot supported validation/reporting.
