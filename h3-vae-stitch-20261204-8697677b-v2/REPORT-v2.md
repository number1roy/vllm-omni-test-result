# MiniMax-H3 Video VAE stitched spatial merge: final NPU evidence

## Result and scope

Both the uint8 output of every timed call and the pre-quantization FP32 OFF/ON/ON captures have matching byte-level SHA256 values within each tile configuration. Six playable MP4 files retain the OFF/ON decoded output. SHA256 is calculated over contiguous tensor bytes; comparisons are within a configuration, not across different tile grids.

The paired resident-decode measurements are below. The measured saving ranges from 0.417% to 0.574% of resident Video VAE decode on this fixed latent. No end-to-end speedup is claimed. These component measurements do not justify enabling the option by default; it stays opt-in.

## Revision, workload and environment

Comparison merge base `10554d6285e270ada19e17712db25cb0d8ac6fd8`; reviewed PR target/main `b78f2a1ae915c373ac44c0417bb32cf6e32f300f`; candidate `8697677bc0b1d40767d563c98a90784754a6e58a`. Eight Ascend 910B4-1 NPUs inside one exclusive 16-card lease, FP16 autocast, native FL2VA Video VAE, one fixed T2VA latent `[1, 24, 87, 30, 54]`, output `[1, 3, 294, 480, 864]` (294 frames, 864x480, 24 FPS, 12.25 seconds). Python 3.12.13, torch 2.10.0, torch_npu 2.10.0.post7, vLLM 0.34.0, CANN 9.3.0.

The checkpoint `klvae.py` SHA256 is `d05a22b4918ad303f147d6b0d0ae9038bd1af1f810a5553b04f3542ab9bcff96`. Input file `latents.pt` SHA256 is `ad2c2a9b3d78c4e7acbeb2738c9c348f2ec5d9dc11fc3490021b0fff7289c549`. The record's `provenance.latent_sha256` hashes tensor bytes, so it differs from the serialized file digest. Raw environment capture is `environment-formal.txt`.

The branch was rebased from main `5dd51173` to then-current main `10554d62` before submitting this run. Main advanced to `b78f2a1a` while the job waited; its Wan/ROCm, speech-interface and DAC-test changes do not touch H3 or this diff. Main's two new commits touched image APIs and Helios; all seven task files initially matched the pre-rebase head byte for byte. The final benchmark fixes the first-output hash reference and the single-rank torchrun example; production code and tests are unchanged since the first review fixes.

## Measurement

For each tile configuration, the same loaded VAE runs two untimed warmups per arm and ten timed OFF/ON pairs. Adjacent pairs alternate their order (OFF/ON, ON/OFF). The scheduler first completes two validated full warmup launches before the formal launch. Timing covers `decode_latent` and device synchronization, using the maximum wall time across eight ranks; hashing and MP4 encoding run outside the timer. The decoder is already resident. This excludes model loading, DiT, audio, HTTP and media encoding.

| Tile / overlap | Off (s) | On (s) | Saved (ms) | Saved ± 3 SE (ms) | Share of off | Pairs faster | Peak allocated off / on (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 256 / 64 | 3.639822 | 3.618913 | 20.909 | ±0.953 | 0.574% | 10 of 10 | 14.799 / 14.799 |
| 256 / 16 | 2.067486 | 2.058867 | 8.620 | ±0.637 | 0.417% | 10 of 10 | 14.587 / 14.430 |
| 192 / 64 | 3.310544 | 3.296376 | 14.168 | ±1.239 | 0.428% | 10 of 10 | 14.915 / 14.915 |

The ± column is three standard errors of the ten paired differences; it describes sampling dispersion, not an end-to-end or workload-wide accuracy guarantee. Every raw arm duration and pair order is retained in `results.json`.

After decoder offload and latent release, rank 0 still held 8,704 allocated bytes; the bounded cached blend weights are part of this remainder.

## Decoded outputs

| Tile / overlap | Off | On |
| --- | --- | --- |
| 256 / 64 | [Off video](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-stitch-20261204-8697677b-v2/tile256-overlap64-off.mp4) | [On video](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-stitch-20261204-8697677b-v2/tile256-overlap64-on.mp4) |
| 256 / 16 | [Off video](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-stitch-20261204-8697677b-v2/tile256-overlap16-off.mp4) | [On video](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-stitch-20261204-8697677b-v2/tile256-overlap16-on.mp4) |
| 192 / 64 | [Off video](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-stitch-20261204-8697677b-v2/tile192-overlap64-off.mp4) | [On video](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-vae-stitch-20261204-8697677b-v2/tile192-overlap64-on.mp4) |

Each video has 294 frames at 24 FPS, duration 12.25 seconds and resolution 864x480. Media hashes, frame metadata and tensor hashes are in `results.json`; `media-verification.json` records complete decoding checks, and browser playback evidence is retained separately. Videos are encoded artifacts; the tensor hashes establish merge equivalence before media encoding.

## CPU and static checks

101 new CPU cases pass. Candidate and comparison-base test results:

- main-pristine: `3 failed, 635 passed, 19 skipped, 88 warnings, 43 errors in 20.55s`
- source: `3 failed, 736 passed, 19 skipped, 91 warnings, 43 errors in 18.43s`

The same three pre-existing control/transformer failures and 43 missing `mocker`-fixture errors occur on both revisions. No existing test is changed. Per-case comparison adds exactly 101 passes and removes or changes no old result. Nine local checks pass on the final candidate: Ruff lint and format, SPDX, forbidden imports, new torch.cuda sites, test marks, mypy for the new test, Markdown lint and diff whitespace. `benchmark-reference-smoke.json` and independent `benchmark-metadata-control-flow.json` cover the first record and detect injected differing digests without a device.

A 60-case CPU contract check compares the real checkpoint split/blend/tiled_decode methods to the test double and fork. Independent review of the same implementation also checked 432 single-rank, 24 direct-merge and 16 two-rank CPU cases; these prior implementation checks are attributed to their original heads in the retained review records.

## Reproduce

```bash
torchrun --nproc-per-node 8 benchmarks/diffusion/bench_minimax_h3_vae_decode_stitch.py --device npu \
  --video-vae /path/to/MiniMax-H3/FL2VA/video_vae --latents latents.pt \
  --decoder-tile 256:64 --decoder-tile 256:16 --decoder-tile 192:64 \
  --warmup 2 --pairs 10 --fps 24 --save-video-dir videos --output results.json
```

The evidence ZIP contains the fixed latent, candidate source archive and patch, launch/environment/validator commands, raw formal and warmup records, scheduler receipts, CPU/static logs, review reports, videos and file digests. Model weights are not republished; use the matching native FL2VA Video VAE checkpoint. The retained nightly environment script references the local dependency bundle and should be adapted to an equivalent installation.

## Retained history and known limits

First attempts failed in benchmark bookkeeping or validation: unsupported float64 HCCL reduction, unsupported device allocator API, a phase-unaware validator, repeated removal of an instance method, and the first uint8 digest reference. Failed logs are retained. A successful older run at `c125be2f` is under `history-c125be2f/` and is not the final-head measurement.

End-to-end generation latency, CUDA, multi-node execution, XPU persistent gather, replacement decoders (LiteVAE/NVFP4/MXFP8), legacy temporal mode, and the combination with #10256 are unverified. The separate decoder pipeline wiring is tested; the regular pipeline wiring was inspected without constructing its VAE factory in a unit test. `typos` was not run locally.
