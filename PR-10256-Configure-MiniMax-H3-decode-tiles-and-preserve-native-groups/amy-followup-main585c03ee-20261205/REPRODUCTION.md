# Reproduce the PR #10256 incremental validation

## Source and input

Use commit `79c46bcbe11def7b282259e587a4557143b13e91` and the model partition specified in `timing-freeze.json`. The model is the original MiniMax-H3 FL2VA checkpoint. The executed stack is vLLM 0.34, TorchNPU 2.10, CANN 9.3 and FP16 decoder autocast on Ascend 910B4-1.

Reuse the original complete T2VA20 latent with seed 1101 and the prompt “Two red balloons float up past a brick building at dawn.” Obtain `latents.pt` from the [matching historical evidence package](https://github.com/number1roy/vllm-omni-test-result/tree/688be78ade330c7f782e280e70eeade276c7d522/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/review-closure-main69dc1756-20261204-v2) and place it under `inputs/`. The SHA256 is `ad2c2a9b3d78c4e7acbeb2738c9c348f2ec5d9dc11fc3490021b0fff7289c549`. The latent tensor has shape `[1,24,87,30,54]` and produces 294 frames at 864×480. DiT is already complete when these runs start.

## CPU

Run the seven targeted tests with the pinned source and the notebook-independent nightly Python environment described in `env.sh`. See `validation/pytest-final.log` for the pass record and `validation/pytest-red-noconftest.log` for the pre-fix reproduction.

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 TORCH_DEVICE_BACKEND_AUTOLOAD=0 \
python3 -m pytest --noconftest -c /dev/null -p no:cacheprovider -q \
  tests/diffusion/models/minimax_h3/test_minimax_h3_offload.py \
  tests/diffusion/models/minimax_h3/test_minimax_h3_vae_cross_chunk_tiling.py \
  tests/diffusion/models/minimax_h3/test_minimax_h3_vae_decode_benchmark.py \
  tests/diffusion/models/minimax_h3/test_minimax_h3_vae_decode_tile_config.py \
  tests/diffusion/models/minimax_h3/test_minimax_h3_vae_native_groups.py \
  tests/diffusion/models/minimax_h3/test_minimax_h3_vae_review_regressions.py \
  tests/diffusion/models/minimax_h3/test_minimax_h3_vae_review_v2.py
```

## NPU

1. Extract the evidence package. Set the local checkout location in both freeze JSON files and relocate the environment and scheduler paths in `env.sh` and in the timing plan. Verify model and input hashes before launching. Update the harness hashes in the freeze JSON after any path changes.
2. Make `outputs/` and `logs/`. Obtain an eight-card correctness lease with your local scheduler and run `python3 run_window.py`. Read the per-rank records with `python3 analyze.py`. Full and streaming output types are documented in `correctness-dtypes.json`.
3. Submit `timing-plan.json` with npuq `--kind performance --cards 16 --exclusive` or an equivalent serial, exclusive window. The plan uses the scheduler-supplied physical device mapping and one eight-rank subset. Use the two complete validated warmups in the plan, then collect the three formal measurements inside each resident formal process.
4. Save the scheduler's completed JSON receipt and run `python3 analyze_timing.py timing-receipt.json timing-analysis.json`. The repository benchmark is a separate probe. These timing scripts drive the same Video VAE adapter directly so the tile geometry, packing enablement and K are explicit for each stage.

The scheduler receipts, rank JSON and archive manifest are included. Complete pre-encoding RGB hashes bind the historical MP4 previews to this run. The evidence package keeps media downloads separate.
