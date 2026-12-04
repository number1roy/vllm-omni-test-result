# Reproduction

## CPU tests

Clone `number1roy/vllm-omni` at `846d6bc45a4d499bc1ed5659beeb283a7f1e1f93`. With the pinned nightly environment on `PYTHONPATH`, run:

```bash
python -m pytest --noconftest -c /dev/null -p no:cacheprovider -q \
  tests/diffusion/models/minimax_h3/test_minimax_h3_vae_cross_chunk_tiling.py \
  tests/diffusion/models/minimax_h3/test_minimax_h3_vae_native_groups.py \
  tests/diffusion/models/minimax_h3/test_minimax_h3_vae_decode_tile_config.py \
  tests/diffusion/models/minimax_h3/test_minimax_h3_vae_review_regressions.py \
  tests/diffusion/models/minimax_h3/test_minimax_h3_offload.py \
  tests/diffusion/models/minimax_h3/test_minimax_h3_vae_review_v2.py \
  tests/diffusion/models/minimax_h3/test_minimax_h3_vae_decode_benchmark.py
```

Expected: 393 passed. Bypassing `conftest` avoids unrelated missing plugins. The recorded run is in `validation/full-regression-final.log`.

## NPU correctness run

The run used the runtime source at `7368434b400bbbbff326b20c674e449f8097004a`. The accepted commit has identical runtime files; `final-source-binding.json` lists their SHA256 values.

1. Extract the evidence ZIP. Place `latents.pt` from the earlier `review-closure-main69dc1756-20261204-v2` package into `inputs/`; its SHA256 must be `ad2c2a9b3d78c4e7acbeb2738c9c348f2ec5d9dc11fc3490021b0fff7289c549`.
2. Set `PR10256_CHECKOUT` to the clone and regenerate the freeze record with `make_freeze.py`. It records the commit, the runtime and harness hashes, the model files and the latent identity.
3. Obtain eight idle cards through the host scheduler. The launcher reads `ASCEND_RT_VISIBLE_DEVICES` and `MASTER_PORT` from the lease and must not override them.
4. Run `run_window.py` with the scheduler-provided Python interpreter. It runs the seven arms in `configurations.json` in order, one eight-rank process group per arm, and writes `outputs/<arm>/rank-<r>.json` and `logs/<arm>.log`.
5. Run `analyze.py`. It requires eight complete records per arm, checks installation and activity against the configuration, and compares the full and streaming FP32 hashes across arms and with `published-canonical-256-16.json`.

Each arm constructs the decoder with its `video_vae_decode` JSON and `stack_decode_tiles` setting, sets `H3_VIDEO_DECODER_CROSS_CHUNK` from the configuration, and performs one warm-up, two full decodes through `decode_latent(latent=...)` and two streaming decodes through `decode_with_chunks(z=..., on_chunk=...)`. Rank 0 hashes the complete FP32 outputs. The harness verifies the imported module path and every recorded file hash before loading the model.

The model is `/opt/tiger/models/minimax-h3-whole/FL2VA`; its 18 recorded file hashes are in `freeze.json`. The runtime is the pinned vLLM 0.34, TorchNPU 2.10 and CANN 9.3 nightly stack described by `env.sh`.
