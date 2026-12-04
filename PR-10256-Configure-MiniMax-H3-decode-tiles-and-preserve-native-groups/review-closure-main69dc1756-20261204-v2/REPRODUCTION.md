# Reproduction (version 2)

This ZIP preserves the exact executed source snapshots, one complete input latent, original scripts and pinned signatures. Model weights and the vLLM 0.34/TorchNPU 2.10/CANN 9.3 runtime payload are external dependencies. The bootstrap script is included; its `ROOTFS` default records the original installation and may be pointed to an equivalent local payload.

## Accepted CPU tests

Clone `number1roy/vllm-omni` at `6ef5b73b57d2e7b7fc14d2e1504e5bc6933f7cb7`. Source `runtime-bootstrap/nightly_env.sh <accepted-checkout>` from the extracted package, then run the five named test files with the pinned `$PYTHON -m pytest --noconftest -c /dev/null -p no:cacheprovider`. The files are cross_chunk_tiling, native_groups, decode_tile_config, review_regressions and offload under `tests/diffusion/models/minimax_h3/`. Bypassing conftest avoids unrelated missing plugins; all 365 IDs are preserved.

## Exact primary NPU snapshot

The NPU run preceded the final test/docstring update. To reproduce its exact source inventory:

```bash
# PACKAGE_DIR is the extracted ZIP; SOURCE_REPO is a clone containing the accepted commit.
# Use a fresh EXPERIMENT_DIR, retaining all previous runs.
mkdir -p "$EXPERIMENT_DIR/runtime/source" "$EXPERIMENT_DIR/inputs"
git -C "$SOURCE_REPO" archive cc3ebc18ac7949096bb55a5c544a8ad76d0bd336 | tar -x -C "$EXPERIMENT_DIR/runtime/source"
cp -a "$PACKAGE_DIR/executed-source/." "$EXPERIMENT_DIR/runtime/source/"
cp "$PACKAGE_DIR/inputs/latents.pt" "$EXPERIMENT_DIR/inputs/"
cp "$PACKAGE_DIR/primary/"*.py "$EXPERIMENT_DIR/"
cp "$PACKAGE_DIR/primary/freeze.json" "$PACKAGE_DIR/primary/configurations.json" "$EXPERIMENT_DIR/"
mkdir -p "$EXPERIMENT_DIR/logs" "$EXPERIMENT_DIR/outputs" "$EXPERIMENT_DIR/hf" "$EXPERIMENT_DIR/ascend-cache" "$EXPERIMENT_DIR/ascend-process-logs"
```

Verify every `freeze.json.source_files` SHA256 against `runtime/source` before launch. This reconstruction was checked against all 6,914 signatures. The accepted commit has the same executable model AST; only four required docstrings and the approved old tests differ from this executed snapshot.

Copy the original `primary/env.sh` to the experiment root and replace only its bootstrap location with the included `runtime-bootstrap/nightly_env.sh`; adjust `ROOTFS`/model installation paths only to equivalent external artifacts. Keep input/model checksums, shape, dtype and all decode settings. Use eight idle cards among 0–15 with nonblocking cooperative leases; record their physical mapping and set `ASCEND_RT_VISIBLE_DEVICES`. Never preempt or terminate other tasks. Retry failed submissions on ten-minute idle checks, preserving a fresh directory for each attempt.

Run torchrun with eight local ranks and `decode_bench.py --root <EXPERIMENT_DIR> --arm <configuration> --label <unique-label>`. The five primary configurations are in configurations.json. Each does one warmup/three formal calls plus independent diagnostics and two precision captures. Main calls use `latent=` and streaming uses `z=`. Do not crop the complete latent.

For the follow-up, copy `warmup-followup/decode_bench.py` instead; it marks two warmups then three formal calls. Use native-overlap, batch-2 and batch-4 in one reserved window. Every precision stream must match same-geometry native output. Timings use max rank and exclude loading, DiT, audio, hashing, copies and encoding.

Canonical complete FP32 payloads are linked in tensor-index.json with distinct tensor/archive hashes. Viewing copies are separate lossy H.264 artifacts, not metric inputs. Historical source/output identities remain unchanged; this is not a new DiT generation.
