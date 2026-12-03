# PR #10256 approved test updates

This version applies the three explicitly approved test changes on latest upstream main `5e0062b4940959a968c3be67bb6b141579263224`, rebased pre-repair head `aab0cbda8fafcbe691a7157ca3b17c4da5cdc912`. The original remote PR is unchanged.

| Approved case | Final behavior |
|---|---|
| test_active_packing_denormalizes_once | One total normalization for complete and streaming public decode; exact output comparison retained |
| test_padding_precedes_denormalization_bitwise | Public decode borrows native prepared storage; prefix and padded tail remain byte-exact and output is trimmed to 18 frames |
| test_temporal_padding_plan_keeps_all_input_bits_and_restores_methods | Public native preparation, all source bits, repeated tail, four chunks and method restoration checked |

The fixtures now use proper model methods and pytest monkeypatch, with explicit tensor-list types. Other existing test ASTs are unchanged. Full related regression: **330 passed**, including empty-tail Gloo, geometry and public-entry cases. Production VAE and pipeline SHA256 values are unchanged from the completed paired NPU run, so full FP32/RGB/chunk identity and once-only preparation evidence remains valid at the frozen SDK. Newly updated Docker MindIE-SD 3.3.3 has not been benchmarked; no new Docker or speed claim is made.

Ruff, formatting, SPDX, forbidden-import, torch.cuda and CI-mark checks pass. Full frozen pre-repair mypy has five errors; the current version has two, both in the unchanged `test_native_fallback_does_not_denormalize` counter fixture. A separate permission request proposes only replacing its append-or-latent lambda through monkeypatch, preserving all parameters and assertions. That case remains unchanged until approval. Final code-change-protocol acceptance and score are pending this required check.

The previous evidence and failed/intermediate runs are retained. The new archive contains current patch/source tests, complete regression log, scoped AST/source verification and baseline/current type-check records. Full raw tensors and preview remain in the prior evidence version, linked below; runtime reuse is justified by exact source hashes.
