# PR #9413: validation after rebase onto main 8656334

Reference: `8656334235dcd1c034dc61443fbcf6e3c4550ce3`; PR: `25218f1bff7c47c09048c97d7ae1a5d536d9f845`.

The rebase preserves the upstream MXFP8 path and its A5 gate, while routing explicit native Video VAE INT8 through its own validator and converter. The duplicate decoder load-device variable was removed. Existing protected PR tests remain unchanged; two new dispatch regressions fail before the integration fix and pass afterward.

## Decoder component replay

Input is the exact video/audio latents captured after the earlier 20-step T2VA request, prompt `Two red balloons float up past a brick building at dawn.`, seed 42, FL2VA checkpoint, 736x1280 native output, 294 frames at 24 fps / 12.25 s. No DiT denoising runs in this replay; the input generator revision is recorded in request-origin.json.

Hardware: 8xAscend 910B4-1, physical devices 0-7; CANN 9.3.0 and torch_npu 2.10 nightly stack. The decoder is resident for measurement, VAE tile parallelism is 8, and autocast is FP16. Only PR ON enables Video VAE INT8. Each arm uses 2 excluded warmups plus 5 formal decodes; precision passes are separate.

Timing is the synchronized wall-clock of VideoVAE.decode_latent, maximum across 8 ranks. Loading, staging/offloading, DiT, audio, precision dumps and media encoding are excluded. This table does not claim an E2E speedup.

| Arm | Mean +/- SD (s) | P50 / max (s) | Peak allocated (GiB) | Peak reserved (GiB) |
| --- | ---: | ---: | ---: | ---: |
| w1-main-a1 | 7.183264 +/- 0.001484 | 7.183610 / 7.185160 | 16.238 | 17.514 |
| w1-pr-off | 7.188991 +/- 0.001073 | 7.189284 / 7.189758 | 16.238 | 17.514 |
| w1-pr-on | 6.914368 +/- 0.000684 | 6.914777 / 6.914978 | 4.990 | 5.639 |
| w1-main-a2 | 7.188737 +/- 0.000944 | 7.188328 / 7.190399 | 16.238 | 17.514 |
| w2-main-a1 | 7.180825 +/- 0.001283 | 7.180676 / 7.182494 | 16.238 | 17.514 |
| w2-pr-off | 7.189917 +/- 0.001471 | 7.190411 / 7.191646 | 16.238 | 17.514 |
| w2-pr-on | 6.916424 +/- 0.000992 | 6.916440 / 6.917941 | 4.990 | 5.639 |
| w2-main-a2 | 7.196782 +/- 0.001520 | 7.196335 / 7.199169 | 16.238 | 17.514 |

| Window | Bracketed main (s) | PR ON (s) | Saved (s / %) | Speedup | 3x noise threshold (s) | Result |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| w1 | 7.186001 | 6.914368 | 0.271632 / 3.78% | 1.0393x | 0.215580 | Pass |
| w2 | 7.188803 | 6.916424 | 0.272380 / 3.79% | 1.0394x | 0.215664 | Pass |

The control is the average of main-A1 and main-A2 means in each window. The noise floor is max(1% of control, main-arm mean drift, largest within-arm SD). A positive gain must exceed 3x the floor independently in both windows; OFF must have no detectable regression. Counts and thresholds were not changed.

Allocator memory is measured per rank for the resident VAE-only component. These peaks exclude DiT and are not complete-service HBM/capacity claims. Per-rank raw values are in the sample CSV and JSON records.

## Lossy precision and parity

INT8 remains lossy. Metrics below use all 294 decoded RGB frames on the identical crop=720:1280:8:0 ROI of the original MP4s, before preview re-encoding. Native component videos are encoded with identical libx264 ultrafast/CRF18 settings and AAC audio.

| Comparison | RGB PSNR (dB) | RGB SSIM | Minimum frame SSIM | Zero-based frame |
| --- | ---: | ---: | ---: | ---: |
| component-main-vs-on | 39.096289 | 0.961818 | 0.953029 | 120 |
| component-main-vs-off | inf | 1.000000 | 1.000000 | 0 |

Native main/OFF pixel tensors are identical across both windows; ON repeats are identical to each other and differ from main. Audio float tensors are bitwise identical across main/OFF/ON. ON installs 144 native decoder linears per rank. Keyframes 0, 120 and 293 were inspected side by side: overall layout and colors match, with no obvious added artifact in the sampled frames. This single scene does not establish general acceptance of lossy quality.

The first baseline attempt completed video decoding but failed during audio ACL initialization because the new CANN cache directory did not exist. Failed records were retained and excluded; after creating the configured directory, all eight arms were rerun at the unchanged counts and thresholds. All native experiment-owned processes exited and released the selected cards.

## CPU regression and CI

91 affected contract tests, 90 loader tests and 494 broader H3 tests passed; two inherited cases were skipped, and four unrelated external-HF cases were deselected. An additional offline run passed all 17 model-path/config cases. CodeQL, Analyze, pre-commit, Python3.11/3.12 wheel builds and DCO passed specifically on `853d07f22f1a8269addfef4b36eb249f151cf82c`; these results are not attributed to the final outgoing head. Current-candidate remote CI is unavailable before push. Local diff-scoped hooks were run; mypy remains failed at unchanged loader lines844/845, reproduced on main lines813/814, while all other applicable hooks passed.

The complete current-head T2VA HTTP functional check is recorded separately under http-smoke. Its one cold request per arm is a functional/media population, not a warmed performance benchmark; component replay counts above remain unchanged.

## Reproduction and artifacts

Run `run_windows.py` with the pinned source paths in sources.json and the verified nightly environment. Model weights and the CANN/Python runtime are external dependencies. `inputs.pt` contains generated latents, not model weights. `summary.json`, `per-rank-samples.csv`, `native/<arm>/` records, `quality-component.json`, `parity.json` and the source patch provide the provenance chain. Videos are separate from the evidence ZIP; raw RGB/float frame caches and model weights are excluded from the ZIP.

The three component previews are below 10,000,000 bytes and preserve 720x1280 / 294 frames / 24 fps with stereo 32000 Hz audio. Preview re-encoding is excluded from PSNR/SSIM.

## Checkpoint after the documentation-only main update

Candidate at that checkpoint: `2bec2fffbf4bf2268eaab625d02338b0228b10f3`; target and merge base at that checkpoint: `3a8a9ea9047387977385ec8c3121b00776f156cd`. The second rebase adds the upstream independent AI pre-review policy. It changes no production, tests, dependencies or deployment settings. The candidate additionally removes one redundant Markdown blank line required by markdownlint. All PR Python file blobs are identical to the successfully tested `853d07f` snapshot. See `final-source-equivalence.json` and `active-path-equivalence.json`; measurement source pins above are retained.

At `853d07f`, a shared active-override selector fixes disabled `video_vae.decoder: null` routes while preserving the original strict INT8 resolver. Two new cases fail at `25218f1` and pass at `853d07f`; existing PR-only test files are byte-identical to the pre-rebase revision. Final regression records contain 93 affected and 584 broader/loader passes, 2 inherited skips, and 4 external-HF deselections. An additional offline subset passed19 cases and overlaps the other suites. The second rebase was checked by62 focused passing cases; no test or assertion was changed.

### Complete 20-step T2VA functional/media population

This population runs real DiT denoising at **20 steps** with the requested prompt, seed42, 24fps, 294frames/12.25s, native736x1280, identical720x1280 center-crop ROI, and FL2VA checkpoint. Main8656334, PR25218f1 OFF/ON, and final853d07f ON each completed one cold HTTP200 request with matching video/audio latent tensors. The final-head ON request exited0 and released physical cards0-7. It matches the preceding ON video's decoded pixels exactly. The current-main generated latents differ from the older component replay input; the populations are explicitly separate. Cold HTTP latency is excluded from the stable acceleration claim.

| Comparison | PSNR(dB) | SSIM | Minimum frame SSIM | Zero-based frame |
| --- | ---: | ---: | ---: | ---: |
| HTTP main8656334 vs PR853d07f ON | 39.193475 | 0.963656 | 0.955367 | 120 |
| HTTP main8656334 vs PR25218f1 OFF | inf | 1.000000 | 1.000000 | 0 |
| PR25218f1 ON vs final853d07f ON | inf | 1.000000 | 1.000000 | 0 |

These are RGB full-frame aligned metrics on the original HTTP MP4s after the identical crop, before preview encoding. INT8 is lossy; single-scene PSNR/SSIM are fidelity evidence, not a universal perceptual acceptance threshold. No full-service/E2E speed or full-service memory claim is made.

### Reproduction and public delivery

Extract `pr9413-main-rebase-evidence.zip` into one directory. `tensor-index.json` records a canonical saved latent file for each logical HTTP capture path; copy it to the listed logical paths before rerunning the comparisons. The component input `inputs.pt` is a separate older20-step capture. Reproduction scripts, environment, checkpoint manifest, per-rank raw measurements, retained failures and exact commands are included. Model weights and the pinned CANN/Python runtime remain external dependencies.

The ZIP excludes all videos, raw RGB/float frame buffers, model weights and runtime caches. Videos are separate under `deliverable/` and `http-smoke/`; previews retain720x1280,24fps,294frames and stereo audio and are below10,000,000 bytes. They are generated model output, with an additional lossy preview encoding.

```bash
python3 run_windows.py
bash http-smoke/run_smoke.sh /path/to/main main 0
bash http-smoke/run_smoke.sh /path/to/pr pr-off 0
bash http-smoke/run_smoke.sh /path/to/pr final-pr-on 1
python3 quality.py
```

Update the frozen source paths in `sources.json` and provide the runtime referenced in `nightly_env.sh`. Run only after acquiring the documented eight card leases and confirming they are idle. `run_windows.py` manages the leases for the resident replay; use `http-smoke/run_final.py` as the lease-owning template for HTTP requests. Existing result directories must be moved or a fresh experiment directory used before reproduction.

## Checkpoint at main 11d4767

Candidate at that checkpoint: `976bf00e89506ad31843d19aabfbc00724242406`; target/merge base: `11d47672099eb09c1625a2c6f981aebd24947906`. This last rebase adds upstream CUDA host-pinning defaults and an opt-in ffmpeg encoder. All14 PR file blobs are unchanged from reviewed2bec2ff; all12 PR Python blobs match the final853d07f HTTP snapshot. The baseline and candidate VideoVAE implementations used by the resident benchmark are unchanged. CUDA host allocator setup is guarded by `is_cuda()` and is inactive on the tested AscendNPU. The new encoder defaults to `pyav`; the experiment never selects `ffmpeg`. These guards/defaults are checked at the final source; blanket equivalence of all upstream runtime files is not claimed.

Final committed-source checks:490 PR/media/video-API tests passed. The adjacent DLO group has3 passing guard cases and8 failed CUDA allocator-choice cases because the NPU torch build lacks `_accelerator_getAllocatorSettings`. The failures occur identically on main11d4767 and remain failures, with no skipped or edited tests. Local hooks retain the two inherited mypy errors described above.

Native latency measurements remain pinned to main8656334/PR25218f1; full20-step HTTP outputs remain pinned to main8656334/PR25218f1 and final853d07f. Their source records are preserved. The VAE-only performance claim carries to the outgoing source through identical decoder/INT8 compute code; loading/offload and encoding remain excluded. Latest-target NPU/default-PyAV compatibility has source and CPU-regression evidence, rather than a newly run full HTTP request on976bf00/11d4767. BF16, A5MXFP8, CUDA execution, additional scenes/shapes and maintainer CI admission remain outside the verified runtime scope.

## Published submission revision

Published PR head: `a4c0761184b8b6b19fa24b15337909105b539be9`; target/main and comparison merge base at submission: `2031fa4e4d3e522935fd663a699b65fc2390f9f3`. The last main delta only changes an unrelated OmniVoice expansion test. The complete14-file PR diff and every PR file blob are identical to the reviewed976bf00/main11d4767 checkpoint. All relevant runtime, H3/media-test, dependency and hook files are unchanged by that last target update. `submission-rebase.json` records this proof.

At the published candidate,62 focused tests passed;490 broader PR/media/API passes from976bf00 remain mapped to identical source. The full local hooks ran again and retain only the two inherited mypy errors. The independent final review gives93/100 overall and90/100 code-only, with no introduced blocking source findings. It retains8 upstream CUDA-fixture failures and3guardpasses, reproduced on main, as explicit validation limits. No new NPU/HTTP run at a4c0761/2031fa4 or general lossy-quality acceptance is claimed.
