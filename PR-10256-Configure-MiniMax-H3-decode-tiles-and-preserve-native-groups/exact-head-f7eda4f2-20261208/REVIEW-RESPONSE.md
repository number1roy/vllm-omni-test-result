Rebased onto `a129b75a` and revalidated the final PR head `f7eda4f2`. At 256/16, native, K2 and K4 have identical complete uint8 and streaming FP32 output bytes. The unstacked K1 fallback also matches its native reference. The fixed-latent checks retain 56 correctness and 168 timing rank records, complete output files and SHA-256 values. All 687 runnable CPU regressions passed, with 17 platform-gated skips.

The paired T2VA20 run at the same head measured Video VAE decode at 3.744 s on main and 2.119 s on the candidate, with complete audiovisual outputs from both arms. The recipe now points to this round's evidence. The benchmark's lint directive was retained and its trailing explanatory text was removed.

[Final-head report, logs and output manifest](https://github.com/number1roy/vllm-omni-test-result/tree/pr10256-final-f7eda4f2-20261208/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/exact-head-f7eda4f2-20261208)
