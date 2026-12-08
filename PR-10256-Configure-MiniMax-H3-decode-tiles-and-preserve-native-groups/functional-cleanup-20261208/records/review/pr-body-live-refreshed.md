Configure MiniMax-H3 Video VAE tile packing independently of spatial geometry. At matching geometry, changing `video_vae_decode.tile_batch_size` preserves complete pre-quantization FP32 bytes in the verified configurations below. Changing `tile_size` or `tile_min_overlap` is a lossy geometry optimization with measured latency and quality tradeoffs.

## Contributor intent and scope

The previously recorded contributor-approved intent remains:

1. Outcome: preserve strict native decoder bit equality while reducing H3 decode latency.
2. Variable: the FFN w1 call batch shape introduced by cross-chunk tile packing.
3. Mechanism: keep each w1 call at its native sample/group batch while retaining packed work; protect attention/output projection shapes in the same verification.
4. Users: Ascend H3 inference deployments requiring baseline computation precision and lower latency.

Preserve native tile group membership, order, shape-sensitive projection calls and temporal merging while allowing decoder-local tuning. The controls apply to the native video decoder in full-pipeline and decoder-stage construction. Encoder tiling, audio VAE and DiT are outside these controls.

```bash
--additional-config '{"video_vae_decode":{"tile_batch_size":2,"tile_size":256,"tile_min_overlap":16}}'
```

The example changes geometry relative to native 256/64, so it includes a lossy setting. Batch precision is compared against the same 256/16 geometry. `tile_batch_size` limits tile packing; it is independent of latent sample batch and request batch. Packing requires `H3_VIDEO_DECODER_CROSS_CHUNK=1` and remains subject to the native stack cap. Omitted settings retain checkpoint geometry and existing environment behavior. Geometry uses output pixels and must satisfy native ratio/alignment and positive-overlap validation. Unsupported native groups or plans with no packing gain retain native execution. Increasing a parameter does not guarantee better performance.

## Test Plan

**Historical measurement and review-fix revisions:** `b5cc9852776b8019988f0bf9ef672698ff18c1b7`, based on main `8656334235dcd1c034dc61443fbcf6e3c4550ce3`. The documentation update at `56e4440ee4e16b67e2031b4e48936a28e50e6ea4` changes the benchmark report and NPU recipe Markdown only. The historical review-fix head `bcfb578da8e447818569ebce4ec0b63d9bb34e32` adds the review fix described below; it changes only the packing activation gate, the MXFP8 native fallback, and lazy latent materialization. The five-arm revalidation at that head reproduces the same FP32/RGB bytes. This is not a validation against every subsequent main revision. For validation of the current PR head `6ef5b73b`, see the Review closure and revalidation section below and the [versioned report](https://github.com/number1roy/vllm-omni-test-result/blob/688be78ade330c7f782e280e70eeade276c7d522/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/review-closure-main69dc1756-20261204-v2/REPORT.md).

All current precision comparisons and viewing material use the complete frozen latent from an already executed **T2VA with 20 DiT steps** run and this required prompt:

> Two red balloons float up past a brick building at dawn.

Prompt source: `/opt/tiger/liangbowen/benchmark/PR#10265-t2va/prompt`; seed 1101; original FL2VA weights. The matching historical generation is reused with its original source identity, rather than relabeled as a new DiT run. The complete video latent is `[1,24,87,30,54]` FP32, without a prefix or spatial crop. Every decoder call produces 294 frames at 864×480 and 24 fps. Frozen input-file SHA256: `ad2c2a9b3d78c4e7acbeb2738c9c348f2ec5d9dc11fc3490021b0fff7289c549`.

The primary window uses eight Ascend 910B4-1 cards, FP16 decoder autocast and native P8 stacking, with the same source, input, dtype, weights and hardware across five configurations. Runtime: vLLM 0.34.0, torch 2.10.0+cpu, torch_npu 2.10.0.post7, CANN 9.3, driver 25.5. The installed Omni distribution metadata is older; the executed class and source tree are independently bound to the pinned Git revision and file hashes. This resident-model check does not establish broad package compatibility.

## Test Result

The table below is the original `b5cc9852` measurement window. The `bcfb578d` review-fix revalidation on the same frozen input and eight-card window is summarized in the Review fix section; its per-arm means stay within ±0.6% of this table.

| Configuration | tile / overlap / K | Packing | Mean ± sample SD (s) | Peak allocated / reserved (GiB) |
| --- | --- | --- | --- | --- |
| native-default | 256 / 64 / 4 | OFF | 3.656545 ± 0.000216 | 14.799431 / 15.478516 |
| native-overlap | 256 / 16 / 4 | OFF | 2.072179 ± 0.002448 | 14.587301 / 15.009766 |
| native-tile-size | 192 / 64 / 4 | OFF | 3.315529 ± 0.003474 | 14.914787 / 15.773438 |
| batch-2 | 256 / 16 / 2 | ON | 1.857106 ± 0.000651 | 14.812027 / 15.324219 |
| batch-4 | 256 / 16 / 4 | ON | 1.869997 ± 0.000692 | 15.550309 / 16.066406 |

Only resident **Video VAE decode** is timed, with synchronization before/after the actual method and the slowest rank per call. One full-shape warmup is excluded and three clean hot calls are retained per configuration. Loading, DiT, audio, CPU input/output copies, hashing, raw captures, diagnostics and video encoding are excluded. Whole-inference or HTTP timing does not support these claims.

**Batch precision:** K=2 and K=4 execute active packing with effective limits 2/4 and different actual batches/waves. Each matches the same-geometry native 256/16 reference in the complete canonical FP32 tensor, all 18 chunk identities, RGB and all 136 raw tile input/output identities. Two independent precision repeats per configuration match raw bytes, including signed zero; complete original tensors are downloadable. The claim is limited to the tested native model, shape, dtype, topology and K values. It does not cover arbitrary K, other backends or latent sample batch changes. **No cross-chunk stable speedup is claimed.** K=4 is slightly slower than K=2 in this window.

**Lossy geometry:** each comparison below changes one geometry parameter with packing OFF. Metrics use all 294 aligned raw lossless RGB frames, with explicit RGB/gbrp channels and no crop, resize or preview encoding.

| Change | Video VAE latency reduction | Speedup | PSNR (dB) | SSIM | Worst-frame SSIM / zero-based frame |
| --- | ---: | ---: | ---: | ---: | --- |
| overlap 64→16, tile 256 | 43.329597% | 1.764590× | 48.053801 | 0.995137 | 0.993438 / 78 |
| tile 256→192, overlap 64 | 9.326176% | 1.102854× | 39.897588 | 0.976664 | 0.959889 / 0 |

Both geometry cases pass the predeclared three-repeat separation and 3×range gate. Reference GEMM and monotonic-drift checks do not trigger the conditional A/B/A rerun. This supports a fixed-workload result within the measured window; it does not establish long-term or cross-shape stability. Smaller tiles show local brightness/texture differences in balloon shading. The metrics describe the observed loss; no general quality-acceptance threshold is asserted. Viewing previews are separate lossy H.264 copies below 10 MB and are not metric inputs.

## Precision mechanism

Whole native groups remain indivisible, while sensitive projections retain their original GEMM shapes and effective autocast operands. The real-arithmetic linear relation is:

$$L\left(\mathrm{cat}_b(X_1,\ldots,X_K)\right) = \mathrm{cat}_b\left(L(X_1),\ldots,L(X_K)\right).$$

This equation alone does not prove floating-point bit equality. Preserved source shapes and actual raw-byte comparisons provide the measured evidence. Bindings restore in `finally`, the decoder-instance single-flight contract remains explicit, and fallbacks preserve native execution.

## Historical precision and media replacement

The matching historical full T2VA20 generation and inputs are reused with their original source/window identities. The old one/two-card checks with a 39-frame cropped input are replaced by full 294-frame reruns of default, equivalent JSON, batch JSON and geometry JSON under the measured commit.

| Topology | Default / equivalent JSON / batch JSON | Geometry 288/16 vs 256/64 | Frames |
| --- | --- | --- | ---: |
| P1 | Complete FP32/RGB byte equality within topology; two independent repeats | PSNR 45.087607 dB / SSIM 0.990669; outputs differ | 294 |
| P2 | Complete FP32/RGB byte equality within topology; two independent repeats | PSNR 45.087579 dB / SSIM 0.990669; outputs differ | 294 |

P1/P2 equivalent/batch cases retain native fallback execution and do not prove active packing or bit equality across topologies. The primary P8 K2/K4 cases establish the actual packing comparison.

Legacy partial 107-frame, two-step and cropped viewing references are superseded as current precision/media evidence. The old 30-case campaign with periodic extension/cropping and sample offsets remains a separate engineering audit; its exact modified-input matrix was not rerun or relabeled as T2VA20. Current produced-media claims use the 13 complete-input configurations above. Only PR #10256 materials are updated.

## Evidence and reproduction

- [Current report](https://github.com/number1roy/vllm-omni-test-result/blob/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/report.md).
- [Evidence ZIP, without video files](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/pr10256-parameter-claims-evidence.zip); [reproduction instructions](https://github.com/number1roy/vllm-omni-test-result/blob/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/REPRODUCTION.md).
- [Complete FP32 tensors and lossless masters](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10256-t2va20-parameter-claims-20261201); [tensor mapping](https://github.com/number1roy/vllm-omni-test-result/blob/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/tensor-index.json); [media mapping](https://github.com/number1roy/vllm-omni-test-result/blob/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/media-index.json).
- [Historical replacement index](https://github.com/number1roy/vllm-omni-test-result/blob/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/history-replacement-index.json); [download checksums](https://github.com/number1roy/vllm-omni-test-result/blob/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/SHA256SUMS).

| Viewing copy | Full preview (<10 MB) | Lossless master |
| --- | --- | --- |
| P8 native 256/64 | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-default-preview.mp4) (979,962 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/native-default-lossless.mp4) |
| P8 native 256/16 / K2 / K4 | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-overlap-preview.mp4) (993,456 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/native-overlap-lossless.mp4) |
| P8 native 192/64 | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-tile-size-preview.mp4) (1,381,254 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/native-tile-size-lossless.mp4) |
| P1 default / equivalent / batch | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/historical-p1-default-preview.mp4) (983,550 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/historical-p1-default-lossless.mp4) |
| P1 geometry 288/16 | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/historical-p1-geometry-json-preview.mp4) (1,040,107 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/historical-p1-geometry-json-lossless.mp4) |
| P2 default / equivalent / batch | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/historical-p2-default-preview.mp4) (984,871 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/historical-p2-default-lossless.mp4) |
| P2 geometry 288/16 | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/historical-p2-geometry-json-preview.mp4) (1,041,213 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/historical-p2-geometry-json-lossless.mp4) |

[Overlap paired frames](https://github.com/number1roy/vllm-omni-test-result/blob/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-overlap-paired-frames.png) · [Tile-size paired frames](https://github.com/number1roy/vllm-omni-test-result/blob/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-tile-size-paired-frames.png).

The metadata ZIP contains the complete frozen latent once, exact experimental scripts, source/input/model signatures, every rank's timing/diagnostic records, per-frame quality logs and checksum mappings. It excludes videos, raw RGB and decoded FP32 payloads. Seven unique complete FP32 archives and seven lossless video masters are separate downloadable artifacts, with 13 logical outputs mapped in the tensor index. Model weights and the recorded runtime are external dependencies.

Ten CPU measurement/audit/capture tests pass, including signed-zero and missing-tail negative controls; the copied existing test files remain byte-identical. InferMatrixCopilot Direct review scores for the experimental code are 90 initially and 95 finally; the final code-and-evidence score is 97. These are scoped experiment/evidence scores, not a new whole-PR code score. All 13 owned NPU launchers exited successfully and the experiment's device leases were released.

The existing publication also records 336 focused planning, projection, padding, native-group and distributed regressions. Their original commands and logs remain in the [test/publication archive](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr6-main86563342-20261201/pr6-main86563342-test-and-publication-records.tar.gz); they were not rerun for this Markdown update. Matching-head remote CI is tracked separately and no remote CI pass is asserted. The [MiniMax-H3 NPU recipe](https://github.com/number1roy/vllm-omni/blob/56e4440ee4e16b67e2031b4e48936a28e50e6ea4/recipes/MiniMaxAI/MiniMax-H3-NPU.md) remains the source for configuration, defaults and compatibility.

The formula uses a GitHub `math` fence verified through the Markdown API. Other hardware, arbitrary shapes and general service-failure behavior remain outside the measured precision envelope.

## Review fix

`bcfb578d` closes the three review findings on the tested native path:

- Packing is installed on `npu` only; other devices keep the checkpoint's persistent tile gather, so the request-owned gather cannot bypass #7047 on XPU.
- If any reference projection is no longer a plain `nn.Linear` (for example an MXFP8 `_NPUMxfp8VideoVAELinear`), the decoder keeps the native grouping path.
- `_TilePool` denormalizes lazily; native fallbacks no longer hold a second full latent copy, and active packing materializes it once.

Fix commit: [`bcfb578d`](https://github.com/number1roy/vllm-omni/commit/bcfb578da8e447818569ebce4ec0b63d9bb34e32). Thread replies: [XPU gate](https://github.com/vllm-project/vllm-omni/pull/10256#discussion_r4754458128), [MXFP8 fallback](https://github.com/vllm-project/vllm-omni/pull/10256#discussion_r4754458723), [lazy latent](https://github.com/vllm-project/vllm-omni/pull/10256#discussion_r4754459274).

Validation at `bcfb578d`: 321 CPU tests pass (305 existing + 16 new); the five-arm eight-card re-run reproduces the same complete FP32/RGB bytes as the `b5cc9852` baseline. The revalidation means are:

| Configuration | `bcfb578d` mean (s) | Delta vs original |
| --- | ---: | ---: |
| native-default | 3.647614 | -0.244% |
| native-overlap | 2.073509 | +0.064% |
| native-tile-size | 3.310753 | -0.144% |
| batch-2 | 1.857837 | +0.039% |
| batch-4 | 1.859634 | -0.554% |

The same revalidation gives 43.154376% / 1.759150× for overlap 64->16 and 9.235109% / 1.101748× for tile 256->192. The commit changes only the packing activation gate, the MXFP8 native fallback, and lazy latent materialization; measured decoder numerics are unchanged. The original evidence package remains at the linked `171ce522` commit and release. The review-fix revalidation reuses the same frozen input and eight-card window; its metadata-only package contains no videos, images, raw RGB or decoded FP32 payloads: [README](https://github.com/number1roy/vllm-omni-test-result/blob/d11a01604088fa3164138023d49bdb44985a6f1d/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/review-fix-20261201/README.md), [ZIP](https://github.com/number1roy/vllm-omni-test-result/raw/d11a01604088fa3164138023d49bdb44985a6f1d/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/review-fix-20261201/pr10256-review-fix-evidence.zip), [timing-result.json](https://github.com/number1roy/vllm-omni-test-result/blob/d11a01604088fa3164138023d49bdb44985a6f1d/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/review-fix-20261201/timing-result.json), [SHA256SUMS](https://github.com/number1roy/vllm-omni-test-result/blob/d11a01604088fa3164138023d49bdb44985a6f1d/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/review-fix-20261201/SHA256SUMS). CI for the new head is tracked separately.

AI assistance: TRAE CLI prepared the scoped experiments, checked raw results, repaired formula display, assembled evidence and updated this report under the contributor's instructions.





## Review closure and revalidation — 2026-12-04

Current head: [`6ef5b73b`](https://github.com/number1roy/vllm-omni/commit/6ef5b73b57d2e7b7fc14d2e1504e5bc6933f7cb7), rebased onto `main@69dc1756`. The seven original patches are unchanged in the rebase range-diff. This update preserves `decode_latent(latent=...)` and `decode_with_chunks(z=..., on_chunk=...)`, makes active scheduling reuse the native denormalized/padded tensor, avoids scheduler-only padding on fallback, accounts for each synchronized wave's maximum rank load, and prevents file-backed encoder construction from inheriting decoder settings. The earlier lazy-property fix removed the fallback duplicate; the current fix also removes the active-path duplicate.

**Validation:** 365 affected CPU cases pass with identical case IDs, order and parameterization; the five authorized test-body adjustments retain precision, padding and cleanup assertions. Adjacent suites report 117 passed and five environment-dependent skips. Five eight-card NPU configurations yield 40 successful rank records; a separate two-warmup follow-up yields 24. Both use the complete fixed T2VA20 latent (seed 1101, `[1,24,87,30,54]`, SHA256 `ad2c2a9b3d78c4e7acbeb2738c9c348f2ec5d9dc11fc3490021b0fff7289c549`) and produce complete `[1,3,294,480,864]` FP32 outputs. K2/K4 match same-geometry native FP32/RGB bytes and 136 tile input/output identities. The NPU-executed source and final head have identical executable model AST; the subsequent changes are approved tests and four required docstrings.

The following is a **separate follow-up window**, using native P8 on eight Ascend 910B4-1 cards with FP16 decoder autocast, two warmups and three formal calls per configuration. Only synchronized resident Video VAE decode is timed, using the slowest rank; loading, DiT, audio, copies, hashing and video encoding are excluded.

| Configuration | Geometry (tile/overlap) | Decode mean ± sample SD (s) |
| --- | --- | ---: |
| Native | 256/16 | 2.077178 ± 0.000443 |
| K2 | 256/16 | 1.863806 ± 0.000436 |
| K4 | 256/16 | 1.868751 ± 0.001004 |

The primary one-warmup window's first-formal K2/K4 samples, **2.192189/2.289174 s**, remain in the evidence and are not discarded. The follow-up did not reproduce those transients; it does not establish their device-level cause. **No stable cross-chunk, cross-shape or E2E speedup is claimed.** Bit equality is limited to the tested native NPU P8 workload and K2/K4 at matching geometry. `tile_size` and `tile_min_overlap` remain lossy geometry controls. CUDA file-backed construction is covered by actual Python context/factory tests with loader stand-ins, without a CUDA service run.

[Versioned report](https://github.com/number1roy/vllm-omni-test-result/blob/688be78ade330c7f782e280e70eeade276c7d522/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/review-closure-main69dc1756-20261204-v2/REPORT.md) · [Reproduction and exact source reconstruction](https://github.com/number1roy/vllm-omni-test-result/blob/688be78ade330c7f782e280e70eeade276c7d522/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/review-closure-main69dc1756-20261204-v2/REPRODUCTION.md) · [Evidence ZIP without video files](https://github.com/number1roy/vllm-omni-test-result/raw/688be78ade330c7f782e280e70eeade276c7d522/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/review-closure-main69dc1756-20261204-v2/pr10256-main69dc1756-review-closure-evidence-v2.zip) · [Checksums](https://github.com/number1roy/vllm-omni-test-result/blob/688be78ade330c7f782e280e70eeade276c7d522/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/review-closure-main69dc1756-20261204-v2/SHA256SUMS) · [Complete canonical FP32 payload mapping](https://github.com/number1roy/vllm-omni-test-result/blob/688be78ade330c7f782e280e70eeade276c7d522/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/review-closure-main69dc1756-20261204-v2/tensor-index.json). Version 2 includes the runtime bootstrap and a source reconstruction checked against all 6,914 frozen file signatures; version 1 and all historical evidence remain available. The ZIP includes the complete latent once and excludes model weights, videos/images and decoded FP32/RGB payloads, whose matching canonical downloads retain their original provenance.

The existing T2VA20 balloon preview downloads remain valid viewing copies for the byte-matching outputs: [native 256/64](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-default-preview.mp4), [native 256/16 / K2 / K4](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-overlap-preview.mp4), [native 192/64](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-tile-size-preview.mp4), each below 10 MB. They are compressed viewing copies; accuracy is computed from the complete raw tensors. Local InferMatrixCopilot Direct host advisory scores are **code 95/100** and **code plus evidence 97/100**, not a new maintainer score. CI for this head is tracked separately.


## v2 review closure — 2026-12-04

Current head: [`846d6bc4`](https://github.com/number1roy/vllm-omni/commit/846d6bc45a4d499bc1ed5659beeb283a7f1e1f93), rebased onto `main@9a765c28`; the eight earlier commits are unchanged in the rebase range-diff. This update closes the seven items in the v2 review note and the two open review threads:

- Cross-chunk scheduling is installed only for the native video decoder. LiteVAE and replacement decoders no longer acquire it through `H3_VIDEO_DECODER_CROSS_CHUNK`.
- `video_vae_decode.cross_chunk` is a new boolean. An explicit value overrides the environment switch; an omitted field keeps the environment fallback, which defaults to off. A non-boolean value is rejected before any geometry changes.

```bash
--additional-config '{"video_vae_decode":{"cross_chunk":true,"tile_batch_size":2,"tile_size":256,"tile_min_overlap":16}}'
```

- Streaming decode now releases the pre-padding latent as soon as the native padded tensor is available, instead of holding it until the last callback.
- With native stacking disabled, a single-tile plan keeps native execution when it reduces neither the round count nor the maximum rank tile load.
- The in-repo benchmark selects its device from `LOCAL_RANK`, releases saved video pixels before the audio stage, and rejects an empty formal sample count before device setup.
- A tautological plan assertion was replaced by a test of the projection groups the scheduler passes.

**Validation:** 393 affected CPU cases pass, and mypy 1.11.1 plus the other repository gates pass on the changed files. On eight Ascend 910B4-1 cards, seven configurations produced 56 complete rank records using the same complete fixed T2VA20 latent. Every arm reproduces the published canonical FP32 hashes for the 256/16 geometry:

| Configuration | Scheduler installed | Plan active | Full-decode FP32 | Streaming FP32 |
| --- | --- | --- | --- | --- |
| Native, environment off | no | no | `4067ea3d1d96…` | `3b34ef26fdb2…` |
| K2, environment on, JSON field omitted | yes | yes | `4067ea3d1d96…` | `3b34ef26fdb2…` |
| K2 and K4, JSON on, environment off | yes | yes | `4067ea3d1d96…` | `3b34ef26fdb2…` |
| JSON off, environment on | no | no | `4067ea3d1d96…` | `3b34ef26fdb2…` |
| Native, stacking off | no | no | `4067ea3d1d96…` | `3b34ef26fdb2…` |
| Single-tile limit, stacking off | yes | no, native fallback | `4067ea3d1d96…` | `3b34ef26fdb2…` |

The NPU run executed runtime source `7368434b`; the current head has identical runtime files and differs only in tests. **Limits:** the frozen latent needs no temporal padding, so the padding-release branch is covered on CPU through the real temporal loop and NPU peak memory was not measured. LiteVAE was not run on NPU. A single-tile plan that adds rounds but lowers the maximum rank load stays scheduled; this trade-off has no HCCL latency measurement. No timing or speed claim is made in this update.

An independent review of the current head found no blocking issues and scored it 87/100 before this publication. [Report](https://github.com/number1roy/vllm-omni-test-result/blob/fa4ac603a58645883b3dda005f89fbb1cfe64bbd/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/v2-review-closure-main9a765c28-20261204/REPORT.md) · [Evidence ZIP](https://github.com/number1roy/vllm-omni-test-result/raw/fa4ac603a58645883b3dda005f89fbb1cfe64bbd/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/v2-review-closure-main9a765c28-20261204/pr10256-v2-review-closure-evidence-846d6bc4.zip) · [Reproduction](https://github.com/number1roy/vllm-omni-test-result/blob/fa4ac603a58645883b3dda005f89fbb1cfe64bbd/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/v2-review-closure-main9a765c28-20261204/REPRODUCTION.md).


## K1 fallback and Video VAE decode remeasurement — 2026-12-05

Head [`79c46bcb`](https://github.com/number1roy/vllm-omni/commit/79c46bcbe11def7b282259e587a4557143b13e91) is based on `main@585c03ee` and addresses both items in [the incremental review](https://github.com/vllm-project/vllm-omni/pull/10256#pullrequestreview-6190815402).

With native stacking disabled, K=1 retains native execution when there are fewer tiles than ranks or when scheduling cannot lower the maximum rank tile load. The CPU regression checks zero scheduler gathers for one tile on two ranks and preserves the six scheduled waves for three tiles on two ranks. All 393 targeted CPU tests passed. The eight-rank 256/16 correctness run covered seven configurations, including the balanced eight-tile K=1 fallback. Its canonical hashes identify the complete `uint8` output (`4067ea3d1d96…`) and the streaming FP32 tensor (`3b34ef26fdb2…`), respectively. Unstacked K=1 matches the corresponding native outputs byte for byte.

The measurements reuse the complete latent from the 20-step T2VA run (seed 1101) with the prompt “Two red balloons float up past a brick building at dawn.” Each call decodes 294 frames at 864×480. All six arms ran serially in one exclusive 16-device Ascend 910B4-1 lease, using the same eight ranks and FP16 decoder autocast. Each resident arm used two validated warmups and three measured calls. Times are the slowest rank of each synchronized **Video VAE decode** call and exclude DiT, audio, loading, staging, hashing and video encoding.

| Configuration | Tile / overlap / K | Mean ± sample SD (s) |
| --- | --- | ---: |
| Native default (before) | 256 / 64 / 4 | 3.646553 ± 0.000482 |
| Native overlap change | 256 / 16 / 4 | 2.076257 ± 0.000280 |
| Native tile-size change | 192 / 64 / 4 | 3.311791 ± 0.001021 |
| Packed K=2 | 256 / 16 / 2 | 1.860287 ± 0.000096 |
| Packed K=4 | 256 / 16 / 4 | 1.859529 ± 0.001083 |
| Native default (after) | 256 / 64 / 4 | 3.642600 ± 0.000803 |

The mean of the bracketed native-default calls was 3.644577 s. The latency comparison requires sample separation and a gain above three times the measured variation.

- Overlap 64 → 16 at tile 256 yielded 43.03% lower latency (1.755×).
- Tile 256 → 192 at overlap 64 yielded 9.13% lower latency (1.100×).

K=2 and K=4 matched the native 256/16 output bytes. The packed timings describe this window. Stable cross-chunk or end-to-end speedup is outside this evidence.

The complete RGB bytes match the previously published viewing material. The previews retain their original encoding and provenance. [Native 256/64 preview](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-default-preview.mp4) · [Native 256/16 preview](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-overlap-preview.mp4) · [Native 192/64 preview](https://github.com/number1roy/vllm-omni-test-result/raw/171ce52288d083189e45561fc817c7f07df08449/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-tile-size-preview.mp4)

[Versioned report](https://github.com/number1roy/vllm-omni-test-result/blob/1c5555ad62af5d62dd4015743a240fcfd1aa6246/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/amy-followup-main585c03ee-20261205/REPORT.md) · [Evidence ZIP](https://github.com/number1roy/vllm-omni-test-result/blob/1c5555ad62af5d62dd4015743a240fcfd1aa6246/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/amy-followup-main585c03ee-20261205/pr10256-balloon-decode-evidence-79c46bcb.zip) · [Reproduction](https://github.com/number1roy/vllm-omni-test-result/blob/1c5555ad62af5d62dd4015743a240fcfd1aa6246/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/amy-followup-main585c03ee-20261205/REPRODUCTION.md).

The independent precheck scored **97/100** at base `585c03ee` and head `79c46bcb`. GitHub CI is tracked separately.
