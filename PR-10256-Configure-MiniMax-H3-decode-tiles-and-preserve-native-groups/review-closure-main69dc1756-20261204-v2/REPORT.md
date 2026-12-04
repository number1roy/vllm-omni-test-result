# Review closure and results

## Findings

| Finding | Fix | Evidence |
| --- | --- | --- |
| Decoder configuration reached file-backed encoder-only construction | Explicit `decode_tiling=None` for the encoder factory; decoder retains its settings | Real Python factory/context regression and exact-call assertion |
| Streaming `z=` binding failed | Separate keyword-preserving entry wrappers with shared internal execution | CPU keyword tests and real NPU keyword calls |
| Fallback retained scheduler temporal padding | Plan length without allocation; reuse native padded storage or keep native execution | Nonaligned allocation, storage-identity and fallback tests |
| Active packing repeated full-latent denormalization | Enter scheduling at native conversion and borrow its prepared tensor | One total call for each entry; complete FP32/RGB/tile identities |
| Equal-wave plans underestimated synchronization cost | Sum each wave's maximum rank load | Four-rank, ten-tile, three-chunk K4 counterexample now falls back |

## Timings

Only resident Video VAE decode is timed, with synchronization and the slowest rank. Model loading, DiT, audio, CPU copies, hashing, diagnostics and video encoding are excluded. Input/model/source/topology are fixed within each window.

| Configuration | Primary window mean ± sample SD (s), one warmup/three formal |
| --- | ---: |
| native-default | 3.661968 ± 0.001032 |
| native-overlap | 2.080697 ± 0.000747 |
| native-tile-size | 3.309032 ± 0.000469 |
| batch-2 | 1.972967 ± 0.189852 |
| batch-4 | 2.009364 ± 0.242322 |

K2 first formal: 2.192189 s, then 1.863333/1.863378 s. K4 first formal: 2.289174 s, then 1.869199/1.869720 s. These samples are preserved, not removed or overwritten.

| Configuration | Follow-up mean ± sample SD (s), two warmups/three formal |
| --- | ---: |
| native-overlap | 2.077178 ± 0.000443 |
| batch-2 | 1.863806 ± 0.000436 |
| batch-4 | 1.868751 ± 0.001004 |

The follow-up did not show the same first-formal transient. It does not uniquely identify a device-level cause or establish long-term, cross-shape, cross-chunk or E2E stable acceleration. All primary/follow-up precision repeats match; current geometry RGB hashes equal the original T2VA20 geometry outputs, whose quality metrics/media remain separately published.

## Test-boundary preservation

365 cases pass. Test IDs, order, parameterization and original precision/padding/cleanup assertions are retained. Active and native-fallback call-count expectations now exclude the duplicated conversion. The native fixture performs its necessary conversion; encoder factory exact-call expectation adds only `decode_tiling=None`. Existing sample count is unchanged.

Adjacent suites: 117 passed, five environment-dependent skips. Local advisory code score 95, code/evidence 97 uses the repository rubric and local InferMatrixCopilot plan; it is not a new maintainer score. Required docstrings are exempt from the explanatory-comment rule.

## Limits

Native NPU P8 fixed workload and K2/K4 only. CUDA file-backed construction is verified with actual Python context and loader stand-ins, not a CUDA service. Original source/output provenance is retained. Final docstring/test changes leave executable model AST unchanged. No new joint-audio quality or end-to-end performance claim.
