# Reproduction

Use a fresh directory for each execution and preserve previous runs. Source commit: `6ef5b73b57d2e7b7fc14d2e1504e5bc6933f7cb7`; base main: `69dc1756fe5a43c1d64493659517985b0ae9698f`. Model weights and the pinned vLLM/TorchNPU/CANN runtime are external dependencies recorded in `primary/freeze.json`.

The included `executed-numerical-source/` contains the exact numerical source used in the NPU run; `validation/NPU-final-source-binding.json` proves the final source differs only by required docstrings. The approved test changes do not change numerical execution.

1. Clone the source at the accepted commit into `runtime/source`.
2. Extract the ZIP; reuse `inputs/latents.pt` unchanged. Verify SHA256SUMS.
3. Use the original runtime setup in `primary/env.sh`, adjusting only installation paths. Set `PYTHONPATH` to the experiment root and runtime source. Choose eight idle devices among0–15 and acquire cooperative leases; do not preempt or terminate other tasks.
4. Populate `logs`, `outputs`, `hf`, `ascend-cache` and `ascend-process-logs` directories. The five configurations are in `primary/configurations.json`; each is a separate launcher.
5. Run `primary/decode_bench.py` with torchrun, eight local ranks, `--root <experiment-root> --arm <configuration> --label <unique-label>`. Main/diagnostic calls use `latent=`; streaming capture uses `z=`. Do not crop the input.
6. For the warmup follow-up, use its exact `decode_bench.py`, which marks two warmups then three formal calls. Decode metrics use the maximum rank per call.
7. Run the five affected CPU files with `pytest --noconftest -c /dev/null -p no:cacheprovider` in the pinned runtime; this bypasses unavailable unrelated repository plugins. Original command/environment and logs are included.

Payload downloads use the canonical raw-tensor hashes in `tensor-index.json`; ZIP archive hashes are separate. H.264 viewing copies are not precision/quality metric inputs. Do not reinterpret historical artifacts as a new DiT generation.
