# PR #10256 incremental review evidence

- Source head `79c46bcbe11def7b282259e587a4557143b13e91`, rebased main `585c03eeb3f8fbdc983f2a4baa7000ba57015f90`.
- Frozen full T2VA20 case, seed 1101 and prompt “Two red balloons float up past a brick building at dawn.”.
- Input file SHA256 `ad2c2a9b3d78c4e7acbeb2738c9c348f2ec5d9dc11fc3490021b0fff7289c549`. Each decode produces 294 frames at 864×480.
- MiniMax H3 original FL2VA checkpoint, eight Ascend 910B4-1 ranks, FP16 autocast, vLLM 0.34, TorchNPU 2.10 and CANN 9.3.
- 393 targeted CPU tests passed. Before the fix the new expectation observed two gathers on the small-grid test substitute.
- The correctness run retains 56 per-rank records across seven output-equality configurations.
- The timing run retains 144 per-rank records across six stages and 18 formal calls.

## Resident Video VAE decode

The plan reserved all 16 devices for the entire window and selected the first eight leased devices for P8 decode. Stages ran in table order. Each stage had two scheduler-validated warmup processes. Its formal process separately issued two validated resident warmups before collecting three timings. For each iteration, the timer starts after device synchronization immediately before `decode_latent` and stops after device synchronization immediately after the call. We take the slowest rank and report the mean and sample SD of those three observations. Model loading, transfer, DiT, audio, hashing and media generation are outside the timer.

| Configuration | Tile / overlap / K | Mean ± sample SD (s) |
| --- | --- | ---: |
| Native default (before) | 256 / 64 / 4 | 3.646553 ± 0.000482 |
| Native overlap change | 256 / 16 / 4 | 2.076257 ± 0.000280 |
| Native tile-size change | 192 / 64 / 4 | 3.311791 ± 0.001021 |
| Packed K=2 | 256 / 16 / 2 | 1.860287 ± 0.000096 |
| Packed K=4 | 256 / 16 / 4 | 1.859529 ± 0.001083 |
| Native default (after) | 256 / 64 / 4 | 3.642600 ± 0.000803 |

The native-default before and after means were 3.646553 s and 3.642600 s. The geometry reference uses the six bracketed native-default observations. The noise floor is the larger of the combined baseline range and candidate range. A faster result requires all candidate samples below all baseline samples and mean latency reduction exceeding three times that floor.

| Geometry candidate | Latency reduction | Speedup | Noise floor (s) | Passes window gate |
| --- | ---: | ---: | ---: | --- |
| Native overlap change | 43.032% | 1.7554× | 0.005308 | Yes |
| Native tile-size change | 9.131% | 1.1005× | 0.005308 | Yes |

Packed K=2 and K=4 timing observations are descriptive for the tested window. A comparison at changing geometry uses a different decoded output. The K1 guard itself carries no latency claim.

## Correctness and viewing material

The CPU test reaches the planner with the parallel flag retained, which directly exercises its small-grid policy. The production adapter also selects rank-local decode for grids with fewer tiles than ranks. The NPU correctness run uses the full 256/16 balloon case to check parity for eight tiles on eight ranks.

The output SHA256 of every resident repeat agrees within each tested arm. Packed K=2 and K=4 reproduce the native 256/16 bytes. The correctness run independently verifies the complete uint8 output and the streaming FP32 tensor and compares each to the corresponding unstacked native result.

The reused correctness analyzer and historical canonical JSON retain their original field name `full_fp32`. The raw rank records confirm that the full decode output of `4067ea3d1d96…` is uint8. The FP32 comparison uses the streaming tensor `3b34ef26fdb2…`. See `correctness-dtypes.json` for the output records.

| Video | New run RGB SHA256 | Published viewing copy bound by the same raw RGB SHA256 |
| --- | --- | --- |
| native-default | `76b7b9c84be2c284d6170561519a54eef4f10457ee8371f83ec7cf5058fb65ff` | [Preview](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-default-preview.mp4) |
| native-overlap | `05319b14bb709aea8778df6e258de13691f5a5f1c5274c8170ba1ffec640dd24` | [Preview](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-overlap-preview.mp4) |
| native-tile-size | `eb220396fcdd2a1df59f263674a393750853b080644f9f1a2a60e1c1aeb4c0ad` | [Preview](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-tile-size-preview.mp4) |

The SHA256 comparison is on the complete quantized RGB frame bytes before encoding. Preview MP4 hashes and source identities are in the original [media index](https://github.com/number1roy/vllm-omni-test-result/blob/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/media-index.json).
Earlier raw-frame quality results remain at their original source revision.

The evidence ZIP contains source and input identities, the archived timing plan, test and device logs, the exact reproducer and the complete per-rank JSON records. MP4s remain separate public assets.
