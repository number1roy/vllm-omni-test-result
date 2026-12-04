# Final independent publication-readiness review of PR #11409

Reviewed on 2026-12-04 against base `b9303ed9b97615dc9304bf0470a1bcff97d12db6` and clean HEAD `82d888d95c67eff83446695af2e9537ca66e056b`. This is an independent read-only review. I did not implement the PR, run NPU/GPU work, edit production/tests/harnesses, or make remote writes. This round read actual output tensors on CPU, inspected source and rank records, independently probed/decoded both media files, and inspected the saved browser playback receipt and screenshot. Only this final report was written.

**Verdict: the technical code/evidence gate is now satisfied for the genuine standalone decoder-pipeline scope. Code-only: 100/100. Final code/evidence: 90/100. No remaining blocking code finding or required decoder-stage output-artifact gap was found.** This supports the authorized code push and append-only evidence publication. Publication completion still requires stable release links, actual public media/link/render verification and a final remote-head/body check; those are publisher actions, not completed by this reviewer.

This report appends a new review state. [INDEPENDENT_REVIEW.md](INDEPENDENT_REVIEW.md) remains the earlier 70/100 state with missing decoder-stage artifacts; [HARNESS_REVIEW.md](HARNESS_REVIEW.md) retains the pre-run harness assessment. The missing artifact has now been supplied and verified. The previous scores and failed attempt are preserved.

## Scope and code closure

The reviewed change is the default-off H3 Video VAE W8A8 expansion/SwiGLU adapter and its option consumers in the full H3 pipeline and the existing standalone decoder pipeline. It does not add or alter the three-stage HTTP topology, SHM handoff or engine shutdown ownership. The previously excluded transport/shutdown fixes remain validation-only; their historical successes are not relabeled as unpatched results.

The preceding full source review found all three archived code defects closed: strict JSON boolean validation in the shared VAE constructor before checkpoint loading; positive NZ intermediate width divisible by 16 before adapter construction/assignment; and native option save/restore in the original NPU test. One FFN census is reused; the CPU cleanup test isolates the residency module's `torch` binding. The original NPU assertions remain intact. This source has not changed, so those conclusions remain applicable without rerunning device work.

Current evidence retained from that review includes 490 CPU passes with two inherited explicit skips, all applicable pre-commit hooks passing, native option/default restoration, CPU-only cleanup probes, and the 10-pass/no-skip native device packet at `b6d5256a8`. All four changed production VAE files and three related test files at that device-tested version were independently verified byte-identical to final `82d888d95`.

The final source check again confirms all ten changed files match HEAD; all six production/request files in `standalone-source-post-run-identity.json` match their frozen Git blobs. Index SHA-256 remains `f002687c5230741f59f16add950456ae11aec072aea57b9eddb5284db2d0d56a`; the complete base/head binary-diff SHA-256 remains `ae31fdd30714f28ed4a7c8ad20277cd28a7c6654fab46c7d6650a826222a2201`.

## Genuine unpatched decoder-pipeline proof

Successful experiment:

`/opt/tiger/liangbowen/benchmark/pr11409-standalone-pipeline-20261204/attempt-01-1796357732459983771`

The successful worker snapshot hashes to `b723f47053415813b9edd18c1b69159d998ed64177cb9f16ecf6549036d8bc0a`, matching its lease. It uses the real production registry to initialize `MiniMaxH3DecoderPipeline`, including native video and audio VAEs and registry-owned VAE parallel setup. The real `DiffusionRequestBatch`/`OmniDiffusionRequest` enters ordinary `pipeline(request)`, `forward`, shared `decode`, output preparation and returned native postprocessor. The only added module hooks observe FFN calls/input shapes and return no replacement output. No fake VAE, `object.__new__`, patched decode consumer or validation-only runtime fix is present in the executed snapshot.

The input is the captured stock T2VA 20-step latent pair, not a new DiT generation. The exact prompt/newline, seed 1101, portrait width 736/height 1280 and 294 frames agree with the original request. I independently rehashed the latent file: `6c9dd70c3d24541c2c86813c7c429095e830e0ea80950629688b9bd1e1b30009`. I checked all 31 model/config file sizes and real paths and independently rehashed the 29 small source/config files. The two large weight hashes are reused from the existing model-input identity manifest; I did not rehash approximately 11 GB of weights. Official checkpoint provenance remains explicitly unverified.

I inspected all 16 final per-rank records, both launcher exit receipts and both complete logs:

- Ranks 0–7 are present for each arm, all with world size and VAE parallel size 8.
- Rank 0 is the unique output owner.
- Every rank records 36 expansion layers and 34 calls per layer over two complete forwards, 1,224 calls per rank.
- Off-arm layers are native `Linear`; on-arm layers are `_W8A8SwiGLU` with actual format 29 weights.
- All eight ranks log normal completion in each arm; both launcher exits are 0.
- The post-run occupancy record shows all eight owned physical cards 0–7 empty.

The source-root command argument, source-root import warning, per-rank callable modules, original source manifests and final exact source check agree with the pinned clean `82d888d95`. This is sufficient traceability for this same-source experiment. It is not an assertion that an on-disk HEAD receipt alone would protect every future run from source drift.

## Independent CPU inspection of raw tensors and media

I used PyTorch `2.10.0+cpu` with `TORCH_DEVICE_BACKEND_AUTOLOAD=0`, `map_location="cpu"`, `weights_only=True` and memory-mapped tensor loading. `torch_npu` was not imported. Both raw artifacts were read directly and hashed independently.

| Check | Switch false | Switch true |
| --- | --- | --- |
| RGB tensor | uint8 `(1,294,1280,736,3)` | same |
| Audio tensor | finite FP32 `(1,2,392000)` | same |
| Raw RGB SHA-256 | `9a847f72617ae58e8cecc063397a675dc488741bdf8cb9b0b565c08892d79b14` | `6c0263d7acff4d05332385c188225fd7df3f18cf1579c52cb1d4a3aca46648e0` |
| Raw audio SHA-256 | `0ffcda49c42f7f8c3b478a2d63d487276caea945534d1a9098a54575acd9bd06` | same |
| Within-arm repeats | both raw hashes agree with both owner records | same |
| Actual MP4 | 294 frames, 736×1280, 24 fps, 12.25 s | same |
| Actual encoded audio | 2 channels, 32 kHz, 12.25 s | same |
| PCM WAV | 392,000 frames, 2 channels, 32 kHz | same |
| Full ffmpeg video/audio decode | exit 0, no errors | exit 0, no errors |

I compared raw FP32 audio as integer bits: it is identical between arms. This verifies unchanged audio computation for this case, separately from lossy AAC encoding. The two raw video tensors differ as expected. A full-frame streamed CPU comparison gives MSE **0.2936494758** and RGB PSNR **53.452511 dB**, using uint8 RGB with data range 255 across every output value. It changes 197,235,842 RGB channel values. This is evidence of expected W8A8 lossiness, not floating-point losslessness or a calibrated quality acceptance verdict. SSIM was not recomputed by this final reviewer; the historical quality packet retains its PSNR/SSIM measurements and limits.

I independently ran ffprobe against the actual MP4 files and checked frame count, dimensions, FPS, audio parameters and both stream durations. I also fully decoded both video and audio streams with ffmpeg to a null sink on CPU. Media hashes match the summary: false `f89641a86864b862dc231daff1beb41978eaad493d48019b3a0fd7e7a5f8eb86`, true `9ee1d03676cf6f7bd68c25a314d5ef3da6de7b34f9e36113706a7e51fe997604`.

These checks close the harness review's `-shortest` concern for the actual successful outputs: neither playable video is truncated, both have the full raw audio duration, and their audio/video durations align. Merely having a successful mux exit would not have established this.

I inspected `actual-playback-local.json`: both local videos have readyState 4, current time beyond one second, duration 12.25, dimensions 736×1280 and no browser media error. The saved `standalone-local-playback.png` visibly contains both corresponding video elements and the stated unpatched decoder-pipeline scope. I inspected these saved browser records; I did not launch another browser playback session. Actual public playback must still be verified after upload.

The first cache-directory failure is preserved in `attempt-01-1796356528689357232`, with false-arm exit 1. The corrected successful worker creates the configured cache path before device/model initialization. That earlier error remains an environment-preparation failure and is not counted as a passed decoder run.

## Scope-specific scoring and gate

The score follows the pinned repository `review-score.md` rubric and its required-output rules in `perf-verification.md`. The genuine standalone decoder API is the changed boundary. Requiring a newly successful three-stage HTTP topology would add a transport/shutdown acceptance scope that this PR and the user's instructions explicitly exclude. Direct leaf adapter/VAE tests alone were insufficient; the now-supplied real constructor/request/pipeline/output artifacts are sufficient for the decoder-stage claim.

| Dimension | Weight | Code-only | Final code/evidence | Rationale |
| --- | ---: | ---: | ---: | --- |
| Scope and intent | 15 | 3 | 3 | Shared model-local adapter, explicit opt-in, actual full/decoder callers, preserved runtime exclusions. |
| Correctness and safety | 25 | 3 | 3 | Archived findings closed; shape/preflight/state ownership and unchanged numerical/storage contract verified. |
| Validation | 20 | 3 | 3 | Meaningful CPU/native device regressions plus real eight-rank decoder API runs, repeats, full outputs, normal completion and source identity. |
| Claim evidence | 30 | N/A | 2 | Required decoder-stage outputs now exist and were inspected. Performance remains historical component evidence; no calibrated floating/W8A8 quality gate or official provenance is established, and coverage remains bounded. |
| Simplicity | 10 | 3 | 3 | Single FFN collection and validation boundary, necessary residency materialization, no explanatory-comment hard-zero trigger. |

Code-only: `100 × 210 / 210 = 100`. Final: `100 × 270 / 300 = 90`. The required-artifact hard zero no longer applies. The final 2/3 Claim rating preserves the material limits rather than awarding a predetermined perfect score. These are advisory scores for the reviewed scope, not certification of every model, device, deployment or API topology.

**Both the code-only and final code/evidence scores exceed 80; all blocking code findings are closed, and the missing decoder-stage output artifact is closed. The technical push gate is satisfied.** No further production or test fix is required by this review.

Keep the wording precise in the new append: **“unpatched standalone decoder pipeline fixed-latent validation.”** Do not call it unpatched three-stage HTTP success, end-to-end generation validation, transport/shutdown resolution, worker pre-encoding validation, a new speedup, or floating-point losslessness. Full unpatched three-stage HTTP and inherited shutdown limits remain disclosed. Existing historical body/evidence must remain intact.

Before completing publication, add stable release links to this final report and the versioned evidence packet, including raw identities, both media files, the successful/failed runs, and original CPU/NPU evidence. Verify actual public access/playback and GitHub rendering, and recheck exact old-body preservation plus the pushed source HEAD. This reviewer has not performed those remote actions or asserted that they already passed. Maintainer CI admission and merge gates remain separate from this technical gate.
