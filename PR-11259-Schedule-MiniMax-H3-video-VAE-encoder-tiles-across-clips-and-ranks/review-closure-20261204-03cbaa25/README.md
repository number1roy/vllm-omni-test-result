# Encode review closure (2026-12-04)

Published code: https://github.com/number1roy/vllm-omni/commit/03cbaa256188ce85afb4ccc05abc18b892b9be40 . The accepted run uses frozen main b9303ed9 and rebased baseline ebd4c896 plus the exact fix; committed source is unchanged.

The fix checks every local moments/CLS shape and dtype before the existing Gloo MIN preflight and reuses the existing validated scoped process-group pair. No numerical operation or decoder setting changes.

20 CPU cases and required static hooks pass. Four real VAE ranks on NPUs8–11, admitted after at least8 idle cards among0–15, use native geometry256/64 and batch4. Both normal52 (52×512×512) and small52_idle (52×256×256) have byte-identical moments, sampled latent and conditioning tensors; six independent raw comparisons pass. Four nonfirst shape/dtype faults are rejected on every rank. Backend/rank queries are2/4 before and1/2 after, with no elapsed-time speedup claim. Self-owned resources were released.

Two earlier harness failures are preserved: NPU double casting returnedfloat32, so the intended mismatch was absent. The new version uses supportedfloat16 and asserts/logs the actual mismatch. The optional model-only typing scan has the same eight messages on baseline and candidate; the repository's required wrapper passes. Final Direct receipt contains all three accepted source/CPU/NPU records; host advisory code/final scores are100/100.

The ZIP contains69 members, including RGB input, raw tensors, source bundle/patch, native model Python code, configuration, launch/cleanup/fault records and verification. It contains no encoded videos or weights. Existing generated-video and PSNR/SSIM evidence remains historical in the PR; this correctness round does not run DiT or decode. Lossless batch-only claims retain fixed geometry and verified configurations; changing geometry, including288/16, remains lossy.

ZIP SHA256: `80eea9ccbc44ba2d12617739d20f461a7958dee8e50310e2716fe98c1eef663e`. Size:21436105 bytes.
