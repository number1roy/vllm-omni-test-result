# PR #11259 renewal evidence — 2026-12-10

This directory covers candidate `8c8cbaf63ee446a4aea88c3359789b2040136076` against frozen main `6159c5029895cd22b531d0516909a7755d042ba5`.

## Scope

Encoder-only performance, native-geometry batch1/4 bitwise comparisons, and a separate lossy288/16 configuration. One-step Ref2VA output is a flow/downstream check and supplies this case’s PSNR/SSIM; it does not establish production-quality acceptance or E2E speedup. Decoder options stay default.

## Results

| Input (frames × H × W) | Main pooled s | PR batch1 s | PR batch4 s | PR 288/16 s | Batch-only ratio | Geometry-only ratio | Main noise range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 294 × 1280 × 704 | 15.3718 | 15.3543 | 12.8467 | 9.8403 | 1.195× | 1.560× | 0.62% |
| 52 × 320 × 320 | 2.5003 | 2.5024 | 0.9970 | 3.1709 | 2.510× | 0.789× | 0.08% |
| 52 × 512 × 512 | 1.2699 | 1.2667 | 1.0941 | 3.1736 | 1.158× | 0.399× | 0.55% |
| 22 × 864 × 480 | 0.8497 | 0.8499 | 0.8165 | 0.5465 | 1.041× | 1.555× | 0.56% |
| 52 × 256 × 256 | 0.6271 | 0.6281 | 0.4199 | 0.6276 | 1.496× | 1.001× | 0.07% |

On the original reference input, main→PR batch4 is1.196558× and main→PR288/16 is1.562125×. Same-head ratios isolate batching and geometry. Geometry regresses on320×320 and512×512 and is within noise on256×256; the512×512 geometry reduces the tile grid below eight ranks and triggers the checkpoint rank-local path. No general stable acceleration is claimed.

| Original RGB/audio comparison | PSNR dB | Mean frame SSIM | RGB bitwise | Audio RMS difference |
| --- | ---: | ---: | --- | ---: |
| main-repeat | 43.303901 | 0.994328775 | False | 0.002424845 |
| batch4-repeat | 43.502540 | 0.994506648 | False | 0.002242498 |
| batch-only | 43.655762 | 0.994445375 | False | 0.002209062 |
| geometry | 33.462972 | 0.960919026 | False | 0.003070487 |

Encoder moments, sampled latents and conditioning are bitwise identical on all five inputs at native256/64 geometry. Generated RGB/audio repeats are not bitwise in the recorded environment; the batch-only downstream difference is comparable to repeat variation. Geometry has a larger RGB change. One-step outputs do not establish production quality or prompt-following acceptance.

The fresh canonical107frame TP2/USP4 split returned two identical MP4s, full819×5120 BF16 conditioning, and video ref_audio_t0 through actual SharedMemory transport. All experiment-owned compute processes and leases were drained.

## Artifacts

| Package | Bytes | SHA256 |
| --- | ---: | --- |
| [pr11259-code-results-and-history.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-renewal-20261210-8c8cbaf6/pr11259-code-results-and-history.zip) | 800274 | `ff0da15f635f778f8bd35ec7cf13ad4ce92ba732840d4a439f76f59f90ca0b9b` |
| [pr11259-encode-tensors.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-renewal-20261210-8c8cbaf6/pr11259-encode-tensors.zip) | 579006913 | `505267da99c3a4408472f09974f7be9bee3165724b4b64afdbe83d2929284bb5` |
| [pr11259-frozen-inputs.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-renewal-20261210-8c8cbaf6/pr11259-frozen-inputs.zip) | 301411460 | `dfdcb79e4315f4f62f7d9f3f6c8a6f6a9bfffcfeff5c5679f52922399fb3c1bc` |
| [pr11259-main-native-00-original-arrays.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-renewal-20261210-8c8cbaf6/pr11259-main-native-00-original-arrays.zip) | 456110043 | `756aa05ec874c591da3af24bea05a179058bd02661cf906cd8ed49b8231fd20b` |
| [pr11259-main-native-01-original-arrays.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-renewal-20261210-8c8cbaf6/pr11259-main-native-01-original-arrays.zip) | 456030180 | `29781bedc52a3be0e90a708e747ef8a08a33df66af99612abf592f2bd4b1b358` |
| [pr11259-pr-batch4-00-original-arrays.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-renewal-20261210-8c8cbaf6/pr11259-pr-batch4-00-original-arrays.zip) | 455962454 | `231fbd6616494aaa3d13f2cc995e34e9701ffdfc928a1135467be619a0cc74e1` |
| [pr11259-pr-batch4-01-original-arrays.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-renewal-20261210-8c8cbaf6/pr11259-pr-batch4-01-original-arrays.zip) | 455647511 | `74aef02cca19e3f1d1d7365e653c282fc7a2085976992b3f28ef05d616a64dab` |
| [pr11259-pr-geometry-00-original-arrays.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-renewal-20261210-8c8cbaf6/pr11259-pr-geometry-00-original-arrays.zip) | 455933590 | `3a0d4747db6e2629717dc6c21f4197e989c364c4597b192a154616212e8a1c63` |
| [pr11259-runtime-dependencies-v2.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-renewal-20261210-8c8cbaf6/pr11259-runtime-dependencies-v2.zip) | 45988456 | `5d24388d6fa3ed1f69f9f52045ac5c852db12957879a4a8906f91bf96d512671` |
| [pr11259-split-stage-zeroaudio.zip](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-renewal-20261210-8c8cbaf6/pr11259-split-stage-zeroaudio.zip) | 77920362 | `975c3ba923a375e3be08d331b45d0b4ec2b09ad786476fb8320fa912ed40d71f` |

Playable MP4 files are published separately; ZIP packages contain no MP4/video containers or checkpoint weights. Numerical RGB arrays are captured before MP4 encoding and retained with audio arrays for metric recomputation. Duplicate exact arrays can refer to the retained identical source by SHA256.

![Original RGB comparison at6s](media/comparison-frame-6s.png)

[Main preview](media/preview-main-native.mp4) · [Batch4 preview](media/preview-pr-batch4.mp4) · [Geometry preview](media/preview-pr-geometry.mp4) · [Side-by-side preview](media/preview-main-vs-geometry.mp4). Previews are418653–605703bytes. Side-by-side uses main audio; original audio tracks remain in each MP4.

[Split-stage107frame video](media/split-native-batch4-107frames.mp4) · [Original reference input](media/input-reference.mp4).

[Model hashes](model-manifest.json) · [Source hashes](source-manifest.json) · [Artifact manifest](artifact-manifest.json).

## Reproduction

1. Clone upstream vLLM-Omni and checkout the frozen main. Fetch the included thin `final-source.bundle`, then checkout the candidate SHA. `git bundle verify` must pass with main present. The included patch and file hashes provide an independent check.
2. Use the recorded Python/PyTorch/torch_npu/vLLM/CANN/ATB environment and checkpoint. No shared runtime edits are needed. Model and input hashes are in the manifest.
3. Extract frozen inputs, source bundle, and the run directories. Adapt only absolute paths to the extracted directory/runtime/model; preserve geometry, pixels, seed, precision, topology, ordering and validation criteria. Use a new run directory.
4. Submit the entire encoder `plan.json` with one eight-card managed lease. Each arm uses two validated warmups and three formal calls. Analyze the completed scheduler job with `analyze.py`; a cancelled/partial group is invalid.
5. Submit Ref2VA `launch.sh` as an eight-card correctness job. The request includes the original Chinese prompt and reference video. Run its CPU `analyze.py` after success to recompute pooled RGB PSNR, mean frame SSIM and original audio parity. Preview re-encoding is excluded from metrics.
6. Replay the protected CPU regression selector and static checks from their recorded command/configuration files. Hardware-backed allocator registration is required by the inherited pinned-memory tests. Existing tests are unchanged.

## History and retained failures

The archived prior PR body retains all previous public evidence links and original revision scopes. Historical20/40-step results remain historical. The previous1.550× service-encode result was a batch1 geometry256/64→288/16 comparison, not a native-geometry batch4 comparison.

The initial isolated CPU environment failures were reproduced on untouched main; their Ascend allocator requirements were then validated. A first new runner lacked its multiprocessing main guard and failed; its guarded replacement passed. A resident-worker teardown accounting issue led to a cancelled first encode group. An accidental private pip write through NumPy symlinks was restored byte-for-byte from the original2.3.5 wheel; affected groups were cancelled and restarted. All these records remain archived and are excluded from current performance means.

The incomplete108frame auxiliary expectation was corrected to the model’s5+17n grid; the124frame observation is retained. The first analysis incorrectly demanded generated-video bitwise repeats beyond the encoder-layer claim; its failure and original formulas are retained, with a new analysis version reporting repeat variation. SDK setup failures and their real dependency fixes are preserved.

[Archived original PR body](history/PR_BODY.before.md) retains previous public evidence links. The complete G3 SDK is identified by its recorded file hashes; an inherited preflight version label is not a verified package version. Repository tests were never edited in this renewal.
