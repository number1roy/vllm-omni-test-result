# Review closure and results

Reviewed head: `846d6bc45a4d499bc1ed5659beeb283a7f1e1f93` on `main@9a765c28066fdca3f96f6e7bc2a9a3f756dfbc21`. NPU-executed runtime source: `7368434b400bbbbff326b20c674e449f8097004a`, with identical runtime files.

## Findings

| Finding | Fix | Verification |
| --- | --- | --- |
| LiteVAE could enable the native-decoder scheduler through the environment variable | Install the scheduler only for the native decoder; exclude LiteVAE and replacement decoders | Constructor regression with the real installation path and loader stand-ins |
| Streaming decode kept the pre-padding latent alive until the last callback | Replace the pool input with the native padded tensor and release the argument reference before suspending | Weak-reference test through the real temporal loop, for padded and aligned inputs |
| An unstacked single-tile plan added gather rounds without gain | Keep native execution when neither round count nor maximum rank tile load improves | Native-call and gather-count tests for the fallback and for both improving trades |
| Benchmark selected the device from the global rank | Use `LOCAL_RANK`; keep `RANK` for coordination and file names | Full CLI run with a second-node global rank |
| Rank 0 kept the video RGB tensor on the device during audio measurement | Release it after saving | Weak-reference check at audio construction |
| `--formals 0` still reported `status=complete` | Reject `formals < 1` or `warmups < 0` before device setup | CLI argument tests |
| A plan assertion was true for every input | Delete it and assert the projection groups the scheduler passes | Projection-call test for sample batches 1, 2, 3 and 4 |
| Remote thread: move the opt-in into `video_vae_decode` | Add the `cross_chunk` boolean with environment fallback | JSON/environment matrix, type validation before geometry mutation |
| Remote thread: keep native on an equal synchronized cost | Already computed per wave; add the reported tie and a fewer-round acceptance case | Four-rank, nine-tile, two-chunk tie falls back; fewer rounds is accepted |

## CPU validation

- 393 affected cases pass in seven test files. Before the fixes, the new regressions failed for the reported causes.
- Existing tests changed only with explicit approval: six tautological lines were deleted, and six type-only edits were made in three earlier test files. Assertions, parameterization and case counts are unchanged.
- Ruff check and format pass. mypy 1.11.1, the version pinned by the repository hook, reports no issues in the seven PR test files. SPDX, test marks, forbidden imports, `torch.cuda`, markdownlint and typos checks pass.

## NPU correctness

Hardware: eight Ascend 910B4-1 cards, native P8, FP16 decoder autocast. Input: the complete fixed T2VA20 latent `[1,24,87,30,54]` FP32, seed 1101, 20 DiT steps, file SHA256 `ad2c2a9b3d78c4e7acbeb2738c9c348f2ec5d9dc11fc3490021b0fff7289c549`. Output: `[1,3,294,480,864]` FP32. Each arm records one warm-up, two full decodes and two streaming decodes.

| Arm | Scheduler installed | Plan active | Full-decode FP32 | Streaming FP32 |
| --- | --- | --- | --- | --- |
| native-overlap, environment off | no | no | `4067ea3d1d96…` | `3b34ef26fdb2…` |
| env-k2, environment on, JSON field omitted | yes | yes | `4067ea3d1d96…` | `3b34ef26fdb2…` |
| json-k2, JSON on, environment off | yes | yes | `4067ea3d1d96…` | `3b34ef26fdb2…` |
| json-k4, JSON on, environment off | yes | yes | `4067ea3d1d96…` | `3b34ef26fdb2…` |
| json-false-env-on, JSON off, environment on | no | no | `4067ea3d1d96…` | `3b34ef26fdb2…` |
| unstacked-native, stacking off | no | no | `4067ea3d1d96…` | `3b34ef26fdb2…` |
| unstacked-k1, stacking off, single-tile limit | yes | no, `native-unstacked-no-gain` | `4067ea3d1d96…` | `3b34ef26fdb2…` |

All 56 rank records are complete. The hashes equal the canonical values published with the earlier T2VA20 parameter-claims evidence, so this round changes no decoded bytes in the tested configurations. Full and streaming decode produce different FP32 bytes by design, because they revert pixels through different paths; each path is checked for repeat determinism and then compared across arms.

Six arms ran in one scheduler lease. The `unstacked-k1` arm first failed on a wrong harness expectation, which treated an installed scheduler as an active plan; the production behaviour was correct. The arm was re-run alone after correcting the expectation. Both harness versions are archived, and the first version matches its recorded hashes.

## Limits

- The frozen latent needs no temporal padding, so the NPU run does not exercise the branch that releases a replaced latent. That branch is covered on CPU through the real temporal loop. NPU peak memory was not measured.
- The LiteVAE and replacement-decoder gate is verified on CPU only; LiteVAE was not run on NPU.
- A single-tile plan that raises the round count but lowers the maximum rank load stays scheduled. This trade-off has no HCCL latency measurement.
- The single-tile fallback records its decision in the schedule statistics and logs nothing.
- No timing, speed-up or end-to-end claim is made in this round.

## Review

An independent reviewer who did not contribute to the change found no blocking issues and scored the final head 87/100 before publication: scope 3, correctness 3, validation 3, claim evidence 2, simplicity 2. Claim evidence was held at 2 because this round's results were not yet published. The local InferMatrixCopilot Direct completion check reports `complete` with all nine findings resolved.
