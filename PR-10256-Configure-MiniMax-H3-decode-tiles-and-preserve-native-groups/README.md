# PR #10256 — Configure MiniMax-H3 decode tiles and preserve native groups

> Latest frozen-head validation: [complete T2VA20 report](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/final-rebase-vae20-20261214-sn4tmz9d/REPORT.md), source `ad3db26b3126ab39a12d513bfe148711a87a70ae`. The report isolates VAE geometry and native-group packing with a common DiT background; upstream Actions approval and real A3 Image/PDD CI remain pending. [Previous parameter-claims report](parameter-claims-20261201/report.md) and [replacement index](parameter-claims-20261201/history-replacement-index.json) remain available. All historical material below retains its original revision/window. [Verified reproduction paths and offline Git restoration](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/final-rebase-vae20-20261214-sn4tmz9d/REPRODUCE-CLARIFICATIONS.md). [Cross-machine model signature restoration](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/final-rebase-vae20-20261214-sn4tmz9d/MODEL-MANIFEST-RESTORATION.md). [Complete public delivery verification: 22 assets, ZIP and all raw streams](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/final-rebase-vae20-20261214-sn4tmz9d/delivery-verification-20261215-attempt11/REPORT.md).

[Source PR](https://github.com/vllm-project/vllm-omni/pull/10256) · code head `a9b8738a6f80f33faf135cc25b1e2ea4e757cfe7` · experiments dated 2026-11-28.

This directory publishes the fixed-latent Video VAE decode stability evidence and related decoder configuration validation. Both stability arms keep cross-chunk scheduling off.

| Artifact | Size | Purpose |
| --- | ---: | --- |
| [Evidence ZIP](pr10256-decoder-evidence.zip) | 14,780,439 bytes | Frozen latent, exact experiment scripts, per-rank timing, quality logs, configuration checks, source snapshots/patch and validation records; no video files or raw RGB/YUV video |
| [Baseline preview: 256/64](main-256-64-preview.mp4) | 1,318,913 bytes | H.264/YUV420 preview, below 10 MB |
| [Candidate preview: 256/16](pr-256-16-preview.mp4) | 1,328,052 bytes | H.264/YUV420 preview, below 10 MB |
| [Checksums](SHA256SUMS) | SHA-256 | Verify downloads |
| [Preview metadata](preview-metadata.json) | JSON | Dimensions, frame count, duration and encoding scope |

## Result and scope

Same complete `[1,24,87,30,54]` FP32 latent, native FL2VA video decoder, FP16 autocast, eight Ascend 910B4-1 cards, one excluded warm-up and three hot calls per arm. Mean decode time **3.657325 s → 2.063681 s**, **1.772234x** speedup and **43.574040%** latency reduction under the predeclared repeat/spread/drift gate. All three candidate calls were below all three baseline calls; no A/B/A extension was required. This is fixed-latent resident Video VAE decode, not an end-to-end or cross-chunk stability claim.

The lossless RGB master comparison is **PSNR48.053870 dB / SSIM0.995148**. Minimum-overlap changes are lossy geometry options. Preview videos use additional lossy H.264/YUV420 encoding only for viewing; the reported precision/quality metrics were calculated from the lossless RGB masters, not these previews. Previews retain all **294 frames, 864x480, 24 fps, 12.25 s**, with no resizing or frame dropping.

## Bundle verification

The ZIP contains 233 files, passed CRC and every manifest SHA-256 check, and excludes MP4/MOV/WEBM/AVI/GIF and raw RGB/YUV frames. Its `.pt` file is the frozen latent tuple, not model weights or encoded video. The included patch was applied to main `0480acbacd55ce1659ee3b024608acf9663810e6`, and all 13 resulting files matched the frozen NPU candidate hashes. Model weights and the runtime image are external dependencies.

The internal README records reproduction requirements, metadata path normalization and the archive's explicit scope. Earlier one/two-rank checks are functional configuration/output validation and do not establish cross-chunk speedup. Historical native-group campaign results remain in the source PR.


## Validation version history

- 2026-12-14: [frozen `ad3db26b` T2VA20 report](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/final-rebase-vae20-20261214-sn4tmz9d/REPORT.md) and [immutable assets](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10256-final-rebase-vae20-20261214-sn4tmz9d); 16 arms / 80 complete requests, full CPU and local CI verification. Upstream CI gates are qualified in the report. The existing historical reports and assets remain unchanged.

- 2026-12-14: Added verified reproduction path/Git-identity clarifications and a supplemental Git metadata asset at the same frozen `ad3db26b` source. Original ZIP, reports and experiment data remain unchanged.

- 2026-12-15: [Complete public delivery verification](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/final-rebase-vae20-20261214-sn4tmz9d/delivery-verification-20261215-attempt11/REPORT.md) passed at unchanged `ad3db26b`: all 22 public files, ZIP CRC/member hashes and 10 full raw gzip streams. Earlier pending delivery records and all original assets remain preserved. Upstream CI gates are still tracked separately.
