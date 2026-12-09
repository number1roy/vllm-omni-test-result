# H3 Video VAE AscendC QKV: GitCode core publication

Current core `c91952cdb5fbe58d7c244a0f808a3ae00cd8596d` is one commit with 991 changed lines on dev `145b3f6a1453028ecdeacec09e84017813c2c559`. It implements FP32 Q/K RMSNorm and split-half RoPE on packed FP16 QKV, emits BNSD Q/K/V, and is consumed by [GitCode #1033](https://gitcode.com/Ascend/MindIE-SD/pull/1033) and the local candidate for [Omni #11563](https://github.com/vllm-project/vllm-omni/pull/11563). GitCode author, committer and DCO are `number1lbw <liangbowen5@huawei.com>`.

The latest dev change only alters license comments in 117 C++ files. All 19 feature files match the previously accepted `2b65f72f` byte-for-byte, and an independent comparison preserves all upstream non-comment tokens, including literals. Current-head CPU validation: **3311 passed / 9 skipped**, all 151 source files meet 80% coverage. Independent local source/evidence advisory score: **93/100**. This score is separate from platform CI and Direct structural completeness.

NPU tests actually ran on `9da4214b` / `3b77e4f2`: 15 core / 35 extended operator cases and 3 Omni regressions passed. Metadata-only revisions `2b65f72f` / `4b0bad9f` preserve the tested trees. The latest license-only rebase inherits those results through the feature-byte and upstream-token equivalence; **NPU was not rerun on c91952cd**, and no fresh CANN compilation is claimed.

## Paired decoder results and preserved history

R5 measured Omni `337f8756` with MindIE `c6cde94` using the original T2VA latent, eight Ascend 910B4-1 ranks, CANN 9.0.1 and maximum synchronized host time across ranks.

| R5 comparison | Control (s) | Treatment (s) | Reduction | Positive blocks |
| --- | ---: | ---: | ---: | ---: |
| Native SDPA to FIA-only | 3.653875 | 3.208595 | 12.187% | 8/8 |
| FIA-only to AscendC QKV | 3.206667 | 2.811683 | 12.318% | 8/8 |
| Previous r8 to AscendC QKV | 2.808057 | 2.803509 | 0.162% | 25/32 |

R5 r8 gain: 4.547916 ms, paired 99% interval [1.482076, 7.613756] ms, A/A floor 3.129232 ms. All 2680 rank records pass validation. Each QKV-enabled candidate decode executes 612 deep fusions per rank with zero fallbacks. All 12 complete FP32/RGB storages match bitwise. The separate native-SDPA/FIA comparison has raw RGB PSNR 70.833113 dB and SSIM 0.999960.

The R3 r8 gate failed (2.652 ms vs 3.700 ms A/A floor, 22/32 positive and interval crossing zero); R4 passed (5.599 ms, 99% interval [2.200, 8.998] ms, floor 2.967 ms, 26/32). These windows remain separate, rather than replacing history with the best run. Original C8/D0 December 5 reductions of 12.274% and 0.233% remain in the [historical release](https://github.com/number1roy/vllm-omni-test-result/releases/tag/h3-vae-qkv-t2va-20261205).

## Current-main parity and memory

R10 independently imports main `ea294163` and candidate `a4079938`, with both FIA/QKV disabled in the latter, in separate eight-rank processes under a 16-card exclusive managed lease. All six phases, including two full validated warmups per stage, succeeded and drained. All 672 rank records and eight complete FP32/RGB storages (7.32 GB raw bytes) validate. Main/off outputs match the native canonical values bitwise.

One ABBA group yields 3.592618 s for main and 3.595743 s for candidate-disabled: +3.125 ms / +0.087% is an observation, not statistical regression evidence. Current native/FIA/QKV allocated peaks all equal 14.799431 GiB; reserved peaks equal 15.478516 GiB. Reserved is a sequential warmed-allocator footprint, not an isolated per-arm delta. No memory reduction is claimed.

Complete H3 CPU tests on current Omni have 1887 passed / 31 failed / 48 skipped; frozen main has 1769 passed / the same 31 failed / 48 skipped. There are no candidate-only failing case IDs. Full suites/global lint are not reported fully passing: manual docs retain 42 inherited MD024 errors and the all-files check retains inherited/protected-file diagnostics. Latest changed-file hooks passed, with the initial dependency-download failure preserved.

## Evidence

[Versioned release with source archives, raw tensors, rank logs and reproduction bundles](https://github.com/number1roy/vllm-omni-test-result/releases/tag/h3-vae-qkv-gitcode-c91952cd-20261210) · [Verified SHA256 asset manifest](asset-manifest-verified.json) · [Current CPU and source equivalence](current/source-pin.json) · [R10 report](r10/REPORT.md) · [R5 report](r5/REPORT.md) · [R4 report](r4/REPORT.md) · [R3 negative window](r3/REPORT.md).

The 251-line validation commit remains local and will be rebased/opened after core #1033 merges into dev. This evidence publication does not update the GitHub Omni PR, merge either PR, or claim remote CI success.

## Serving validity and publication status

Stock serving was actually measured on Omni `337f8756`: two warmups and capture returned HTTP 200 and 294 frames at 24 fps/480×864 with stereo 32 kHz audio. All three 6,963,518-byte captures are identical. The source-pinned [serving capture](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-qkv-gitcode-c91952cd-20261210/stock-t2va-337f8756-r3.mp4) is published separately from decoder-only previews. This validates serving, not end-to-end acceleration.

GitCode #1033 now has core `c91952cd` and feature [Issue #575](https://gitcode.com/Ascend/MindIE-SD/issues/575), preserving the associations with #44 and #549. Its English body was read back exactly. All 20 versioned assets match the server SHA256; public-reader and browser rendering checks are recorded separately. The GitHub Omni PR code and body are unchanged. The 251-line validation PR waits for core merge before rebase and publication.

## Runtime download route

The runtime bundle's GitHub web download returned HTTP 403 in this environment. The official public Release-assets API supports an anonymous download with `Accept: application/octet-stream`; all 55,617,274 bytes and SHA256 were independently verified. Use [the portable download helper](download-runtime.py). The original web URL and all failed access attempts remain recorded in the manifest and local publication receipts. The other 19 assets passed their normal public URLs.
