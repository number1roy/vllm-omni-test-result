<!-- pr10256-rebase-t2va-20261211-DYSmpuVI -->
## Final-head T2VA validation after rebase

Frozen main: `da604a88d672aaa3694ebf9d9c0a221c5e32bc1a`; final head: `d2499d56cdfa9c3b72f62215a97ba2c97c9919c8`. The decode-local patch is absorbed into the existing final commit; the source retains two commits.

The fixed balloon prompt, 20 DiT steps, seed 1101, 294 frames and 24 fps were tested on eight Ascend 910B4 ranks. Each of 16 arms completes two full output-validated warmups and three formal requests. 480P is 864×480; 768P is 1344×768.

| Independent packing change | Native VAE (s) | K4 VAE (s) | Speedup | Noise gate |
|---|---:|---:|---:|---|
| 480P packing at 256/64 | 3.967751 | 3.625365 | 1.094× | pass |
| 480P packing at 256/16 | 2.334947 | 1.988559 | 1.174× | pass |
| 768P packing at 288/16 | 4.579592 | 4.340556 | 1.055× | pass |

All fixed-geometry packing comparisons preserve complete native uint8 and FP32 chunk bytes; decoded audio PCM is identical. Geometry plus K4 improves Video VAE by 2.019× at 480P and 1.758× at 768P versus frozen main. Geometry is lossy: delivered-video PSNR/SSIM is 42.265893 dB / 0.961122 at 480P and 39.036143 dB / 0.945749 at 768P.

No HTTP comparison passes the frozen noise gate. Observed reductions versus main-before are 2.58% and 2.17%; the 768P main bracket drifts from 349.648 s to 344.581 s. Default-geometry K4 and tile192 regress HTTP, and unstacked K4's VAE saving fails the gate. These outcomes are retained. At fixed 768P 288/16 geometry, K4 allocated memory rises from 14,971.69 to 18,631.10 MiB.

Final regression: 608 passed, 39 marker deselections. The paired runtime uses verified core `9d86a6a3`, Ascend `d7413452` and Torch/NPU 2.13, with the exact upstream moved-class compatibility export applied identically to both sources. Local Direct advisory review: code 100/100 and code plus evidence 100/100 within this tested envelope.

Full raw records, outputs, source bundle, reproducibility and limitations: [versioned report](https://github.com/number1roy/vllm-omni-test-result/blob/pr10256-rebase-t2va-20261211-DYSmpuVI/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/rebase-t2va-20261211-DYSmpuVI/REPORT.md).
<!-- /pr10256-rebase-t2va-20261211-DYSmpuVI -->
