# Independent review of the standalone decoder validation harness

Reviewed on 2026-12-04, read-only. No NPU was used; no harness, production source or test was edited. Only this report was written. This review evaluates the experiment boundary and its proof obligations, not a completed experiment or a new performance score.

**Conclusion:** The harness reaches the genuine unpatched standalone decoder-pipeline boundary required by the preceding review. I found no concrete constructor, request, forward, postprocessor or distributed-VAE setup error that invalidates that boundary or requires another production injection. It is appropriate to run the next attempt. One output-proof gap must be closed before accepting a successful attempt: MP4 `-shortest` can conceal a short audio/video tail unless the saved tensors and ffprobe results are actually validated. The present source also requires a final source-identity check; recording only HEAD in the controller does not establish immutable imported bytes by itself.

## Reviewed identities

- Worker: `/opt/tiger/liangbowen/patches/lbw/pr11409-standalone-pipeline-20261204/harness/decoder_pipeline.py`, SHA-256 `b723f47053415813b9edd18c1b69159d998ed64177cb9f16ecf6549036d8bc0a`.
- Controller: sibling `queue_validation.py`, SHA-256 `d71b863ef4ad87e05af892a30e38f642c0959900d51bbdf60dca55cbb3fa2d73`.
- Production source: `/opt/tiger/liangbowen/patches/lbw/pr11409-review-fixes-20261203/omni`, HEAD `82d888d95c67eff83446695af2e9537ca66e056b`, clean worktree at review.
- Input: `benchmark/pr11409-minimal-validation-20261201/inputs/t2va/stock-A20/pipeline-latents.pt`. The supplied identity records SHA-256 `6c9dd70c3d24541c2c86813c7c429095e830e0ea80950629688b9bd1e1b30009`, size 30,862,765 bytes, video latent `[1,24,87,80,46]`, audio latent `[2,32,490]`.

I independently read the original `stock-A20/request.json`: the exact prompt, including its newline, is preserved by the harness. Width 736, height 1280, seed 1101, 20 generation steps and 12.25-second duration agree. The historical baseline ffprobe records 294 video frames at 24 fps and a 2-channel 32 kHz audio stream of 12.25 seconds. I did not rehash the large model weights; the existing model-input identity manifest includes their hashes and explicitly leaves official weight provenance unverified.

## Why the production boundary is valid

| Harness path | Independent contract check |
| --- | --- |
| `decoder_pipeline.py:78` constructs `DiffusionParallelConfig`, and `:79` constructs real `OmniDiffusionConfig` with boolean false/true | The option reaches the real shared constructor boundary. The argparse string is converted explicitly to a boolean at `:77`; it is not passed as a truthy string. |
| `:114`/`:115` initialize an eight-rank HCCL environment and model-parallel state | These are genuine production group initializers. The real registry at `registry.py:685` sets `model.vae.set_parallel_size(8, mode="tile")`. Merely instantiating the pipeline class would have left its VAE parallel size at 1; using the registry correctly closes that issue. |
| `:118`/`:119` call production `initialize_model(config)` under forward context and the BF16/default-device context | The actual constructor loads both native video and audio VAEs. `isinstance` and logged method owners verify the intended class. No fake VAEs, `object.__new__`, patched decoder implementation or direct leaf-only invocation is present. |
| `:93` builds real `DiffusionRequestBatch`/`OmniDiffusionRequest` | The prompt carries the same `minimax_h3_decode` payload shape consumed by production `MiniMaxH3DecoderPipeline.forward`. Both video and audio latents are supplied; `preencode_mp4=False` selects the existing raw-output branch. |
| `:155`/`:156` use the real pipeline call inside `set_forward_context` | This reaches real `forward`, shared `decode`, native VAE execution and public uint8 video preparation. It does not bypass the changed option consumer. |
| `:164` invokes `result.post_process_func(result.output)` | Production `_minimax_h3_post_process` defaults to NumPy output and supplies 24 fps/32 kHz. The harness compares processed content against the returned raw video/audio, then saves raw tensors and renders media. |
| `:135` adds observational forward hooks to `ff.w1` | Hooks count calls and input shapes only and return `None`; they do not replace outputs or decode methods. `:182`/`:185`/`:188` require 36 executed expansions, correct off/on adapter classes and actual NZ format for the fused arm. |
| `:152` performs two forwards per arm and compares hashes on the output owner | This verifies within-arm repeatability. It does not assert or imply that floating and W8A8 outputs are equal. |

The command route chains `runtime_route_atb.sh`, `runtime_route.sh`, and `atb_library_env.sh`. The inspected route selects the supplied Omni source and isolated MindIE runtime, adds the required ATB library directory and environment, and does not apply the excluded SHM/shutdown patch or a production decode monkeypatch.

The experiment remains **unpatched standalone decoder pipeline fixed-latent validation**, covering one T2VA input through the raw-output branch. It is not a three-stage HTTP success, a stage-0 transport test, a worker pre-encoding-branch test, a Ref2VA case or an E2E generation benchmark. The `num_inference_steps=20` field preserves origin metadata; this decoder run does not execute 20 DiT steps.

## Concrete acceptance gap: muxing can hide incomplete tails

At `decoder_pipeline.py:54`, ffmpeg uses `-shortest`; at `:62`–`:65`, ffprobe results are saved but not asserted. The harness asserts video tensor shape `(1,294,1280,736,3)` at `:168`, but audio is checked only for batch/channel count at `:169`. A shorter-than-required waveform can still satisfy those audio checks, and `-shortest` can produce a shorter playable MP4 with an otherwise successful codec exit. A ffmpeg exit code of zero therefore does not establish the required completeness/alignment artifact contract.

The smallest legitimate closure is an external artifact check after the successful run; it does not require modifying production code or rerunning an otherwise complete decoder result. Verify both arms' raw audio sample count/completeness against the captured input and reference, plus raw video dimensions/dtype; inspect the actual MP4 for 294 frames, 24 fps, 736×1280, 12.25-second video, and a 2-channel 32 kHz audio stream with the expected decoded duration/alignment. The existing baseline's audio duration corresponds to 392,000 samples; account explicitly for codec padding/priming when inspecting encoded audio. Open and play both videos. If these checks fail, the mux artifact does not close the gap even though raw tensors were saved.

Cross-arm PSNR/SSIM, audio preservation and media playback are final-analysis work; the worker currently computes no cross-arm quality metrics. This is acceptable for an artifact-producing functional harness, but those results must exist before the full evidence rating is upgraded. `wall_s` is an observed pipeline wall time with different cold/warm states; it is not a pre-registered same-window A/B/A performance result and must not be advertised as speedup.

## Controller and provenance review

`queue_validation.py:18`–`:28` waits until the next 600-second resource check and requires at least eight idle physical cards. `:35`–`:45` takes both established per-card locks nonblocking and closes all partially acquired handles if a candidate is reserved. It never changes another reservation. `:65` maps exactly the selected eight cards into the worker. The per-attempt directory includes a copied worker, worker hash, source HEAD, lease identity, command, launcher identity, complete logs and exit records. Both arms execute the same copied worker. A failed false arm does not run true; failure evidence remains and the loop retries. Success requires both launcher exits to be zero. `finally` releases the controller's own lock handles. There is no finite retry cap; the printed minimum retry budget of five is compatible with retrying until success.

The controller snapshots the **worker**, not the imported Omni/SDK bytes or the controller program itself. `:55` records HEAD once and does not enforce the expected HEAD or a clean/stable source before and after each arm. The current source is clean and matches the reviewed SHA, so no drift was observed and this is not a reason to invent a new failure. Before binding a future successful run to `82d888d95`, record/reverify the actual production source hashes and clean state and reference the immutable SDK/model/input manifests. Preserve the reviewed controller hash or its actual launch-version record. A later on-disk controller edit does not hot-update a running Python controller. Likewise, controller success alone does not prove physical-card release; use its post-run occupancy record with owned PID/start-time identities.

## First actual attempt

The retained attempt `benchmark/pr11409-standalone-pipeline-20261204/attempt-01-1796356528689357232` has false-arm exit 1 and no true-arm success. Its eight initialization records independently show ranks 0–7, VAE parallel size 8 on every rank, 36 native Linear expansions per rank and rank 0 as the unique output owner.

The stack reaches real `MiniMaxH3DecoderPipeline.forward:150`, shared `decode:3046`, then native audio decode at `vae.py:1569`. This establishes that the video decode returned and execution proceeded to the audio stage; it does not establish a complete returned pipeline output. The first error is the nonexistent `ASCEND_CACHE_PATH` directory, followed by TBE/GE compiler initialization errors. It is an environment-preparation failure, not a fusion numerical result. The current worker creates this path at `decoder_pipeline.py:75`–`:76`, before device/group initialization and constructor execution. The current constructor and forward context wrappers are also present. Their actual runtime success remains to be demonstrated by the next attempt.

No `successful-attempt.json` existed when this review inspected the packet. No standalone result or publication-score increase is claimed by this report. The previous production review's unresolved output-artifact gap remains pending the successful off/on outputs and the checks above.
