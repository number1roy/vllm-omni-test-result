# Reproduce the final H3 Video VAE AscendC validation

`source-pin.json` records the two tested trees, wheel, r8 dispatcher and original fixed T2VA latent. `harness.sha256` pins the experimental scripts and protocol. The MindIE-SD wheel was compiled from the production-equivalent tree with CANN 9.0.1. Its package contains no test files. The approved MindIE-SD changes since the wheel build are two test docstrings.

Keep the release latent and raw inputs at their recorded identities. The T2VA request uses the exact English prompt in `prompt`, seed 42, 20 denoising steps, 480×864, 24 fps, and 12.25 seconds. The capture script uses the stock Ascend runtime and tests two complete output-validated warmup requests before capture. Resident comparisons use the original fixed latent and the freshly compiled candidate AscendC object.

1. Check both candidate repository paths and the torch 2.10.0, torch-npu 2.10.0.post7, vLLM 0.34, CANN 9.0.1 and model paths referenced by `runtime-env.sh`.
2. Run `run-operator-tests.sh` as a one-device scheduler correctness job. It checks the compiled object hash before the MindIE-SD and Omni device tests.
3. Run `run-generation.sh` as an eight-device scheduler correctness job. Validate the service and three MP4 outputs against the same request.
4. Run `timing-plan.json` in one eight-device lease. The scheduler performs two output-validated warmups. The formal harness pairs native SDPA with FIA-only, FIA-only with candidate, and historical r8 with candidate. FIA stays active in the r8 and QKV comparisons. Each sample uses the maximum elapsed time across eight synchronized ranks.
5. Use `validate_window.py` to recompute counts, A/A floor and ABBA results from all rank logs. Use `verify_and_preview.py` to compare all complete FP32 and RGB values across the three FIA-enabled arms and render their paired output. Use `compare-fia-media.py` on the native and FIA-only RGB tensors for the separate aligned PSNR and SSIM comparison.
6. Verify actual playback with `verify-local-playback.py`, retain the task drain receipts and hash all published output files. Full saved tensors retain their run and arm mapping even when a release deduplicates bitwise-identical values.

These timing windows cover resident Video VAE decoding. Model loading, the separate T2VA capture, DiT, audio decoding and MP4 encoding are tracked outside the latency table.
