# PR #10256: main69dc1756 review-fix validation

Accepted code: `6ef5b73b57d2e7b7fc14d2e1504e5bc6933f7cb7`, rebased onto `69dc1756fe5a43c1d64493659517985b0ae9698f`.

The fix isolates decoder geometry from file-backed encoder construction, preserves `decode_latent(latent=...)` and `decode_with_chunks(z=...)`, shares native denormalized/padded storage, retains native fallback when preparation is unavailable, and compares synchronized wave load.

- 365 affected CPU cases pass. Before/after case IDs, parameterization and order are identical; only five authorized old test bodies changed, with precision and cleanup assertions retained.
- Five NPU configurations produce complete `[1,3,294,480,864]` FP32 outputs from the complete fixed `[1,24,87,30,54]` latent. All 40 rank records succeed. K2/K4 match same-geometry native FP32/RGB/chunk identities and 136 tile input/output identities.
- A separate two-warmup, three-formal follow-up succeeds on 24 rank records. Original first-formal outliers remain in the package; no stable cross-chunk or E2E speedup is claimed.
- Numerical runtime source was `cc3ebc18` plus the frozen patch. The final commit adds the approved test updates and four required docstrings; executable model AST is unchanged. Both executed source and final-source binding are included.

Prompt: `Two red balloons float up past a brick building at dawn.` Seed 1101, historical T2VA with 20 DiT steps reused without relabeling its source. Frozen input SHA256: `ad2c2a9b3d78c4e7acbeb2738c9c348f2ec5d9dc11fc3490021b0fff7289c549`. Hardware: eight Ascend 910B4-1 cards, native P8, FP16 decoder autocast. Runtime: vLLM 0.34.0, Torch 2.10.0, TorchNPU 2.10.0.post7, CANN 9.3; this resident-class validation is not broad package compatibility evidence.

The ZIP includes the latent once, scripts, source/patch/bindings, raw rank and precision records, CPU logs and preserved failures. It excludes videos/images, decoded FP32/RGB payloads and model weights. `tensor-index.json` links complete canonical FP32 payloads already published with matching hashes; viewing/lossless media retain their original release provenance. No human-face or Samoyed media is in this package.

Version 2 adds an included runtime bootstrap and a source/layout reconstruction recipe verified against all 6,914 executed-source signatures. Version 1 is preserved. See `REPORT.md`, `REPRODUCTION.md`, `tensor-index.json` and `SHA256SUMS`.
