# Independent final local review — PR #10256, 48acaa54

**Full local code-and-evidence advisory score: 100/100. No remaining actionable source finding or merge-blocking defect was found within the reviewed scope.**

This score evaluates the pinned local candidate and its accessible current-head artifacts. **It does not certify publication, public links, GitHub rendering, remote CI or merge readiness.** Public URLs in the contributor report/draft were still planned when this review completed.

- Experimental baseline/comparison and merge-base: `33e717a65fca182645ba992587ee393cb7fea4ec` (also the target at code freeze)
- Current publication target: `5167974e7f9ed945420a11324c6fa8f731958f65`; compatibility addendum below
- Candidate: `48acaa5413c7d721dded3fb2c74daca04be8c20e`
- Tree: `7eb677ccbd07b205409fd6f8e33d2c85c2826f04`
- Repository: `/opt/tiger/liangbowen/session/2026-12-08-pr10256-rebase-closure/vllm-omni`
- Current experiment: `/opt/tiger/liangbowen/benchmark/pr10256-functional-cleanup-20261208/final-48acaa54`
- Successful final performance lease: **npuq-676c2b4dbd874b5098bd79cddebf3b20**
- Reviewer independence: the reviewer did not contribute to the implementation.

The source remained clean and at the pinned head/base through the final recheck. Only this report was written during final grading. No source, tests, experimental artifacts, NPU jobs or GitHub state were changed by the reviewer.

## Source and identity conclusion

The complete source tree matches the previously reviewed f283 tree byte for byte; only commit metadata changed. The three functional commits—29e8623b, 99b6763a and 48acaa54—have Author, Committer and Signed-off-by **liangbowen <liangbowen.roy@gmail.com>**, with no Co-authored-by trailers.

The earlier bounded documentation/type finding is resolved: all 34 new production class/function definitions, including nested wrappers, have docstrings; the installer adapter boundary is typed through a TYPE_CHECKING-only import. The native decoder itself packs latent input with patch size 1 and unpacks output at the spatial ratio, consistent with the reviewed geometry-alignment rule.

The reviewed behavior remains aligned with the instructed contract:

- The JSON object accepts only tile_size, tile_min_overlap and tile_batch_size. Omission retains native scheduling; scheduling installation is NPU-only.
- K1 is a scheduler packing limit with the documented native-fallback exception. Native fallback retains original groups even above the requested limit.
- Native group membership/order, sensitive projection batches, native spatial merge, public latent/z keywords and request-local restoration remain protected.
- The native denormalized/padded storage is shared; encoder staging clears decoder-only configuration.
- Removed environment/uppercase JSON/cross_chunk controls have no compatibility obligation under the explicit user scope.
- No policy allowlist/budget expansion or explanatory-comment simplicity hard-zero applies. No further supported simplification candidate was found.

The related OPEN, RFC-labeled public discussion #5948 covers this runtime design area. The implementation remains model-local and does not claim acceptance or full implementation of the wider RFC.

## Current validation actually reviewed

The reviewer inspected current receipts, raw records, scripts, derived reports and actual local media. Earlier EF/cf9/f283 runtime results were not relabeled current.

| Validation | Current evidence |
| --- | --- |
| CPU/platform tests | 677 passed, 17 platform skips; exact-head log and succeeded/drained CPU receipt 2c541 |
| Source gates | Current static JSON records zero exits for Ruff/format, selected mypy, SPDX/import/device policy and Markdown |
| Test marks | Reviewer independently ran check_test_marks.py on all eight changed test modules; exit 0 |
| Eight-rank precision | Reviewer independently checked all 80 records from dc532, ten modes, repeated complete uint8/FP32 outputs and chunk identities |
| P1/P2 | Reviewer independently checked all 15 records from 8070; default/native/equivalent/batch JSON match same-topology main |
| Resident timing | Reviewer independently checked all 192 new records and actual frames.rgb hashes from successful lease 676c |
| T2VA | All 14 responses completed; reviewer checked all formal-stage requests/hashes and the six formal MP4 files |
| Local media | Full software decode of both unique produced A/V clips; 294 decoded frames, H.264/AAC, stereo 32 kHz, matching 12.25-second starts/durations |
| Browser evidence | Inspected current Chrome receipts for both produced clips: readyState 4, time above one second, 864×480, duration 12.25, no error |
| Formal quality | Three pairs, each 294 PSNR rows and 294 SSIM rows; source/head, paths and identical per-arm file hashes verified |
| Archive | 741-member ZIP integrity passes; videos/full RGB/full FP32 excluded, frozen input included |

The two unique MP4 binaries represent all six formal outputs because every formal file within an arm has the same verified SHA256. Audio was also decoded independently: both arms produce 3,137,536 PCM bytes with SHA256 `0a3f33c6e17219c8d6af471bb25083e7e818a95d1c8e62132ba8d6e3598e89db`. The decoded PCM is finite and byte-identical; A/V metadata start and duration differences are zero.

The supplied runtime model manifest records 18 matching Video VAE files in the resident and T2VA partitions, including weights. The reviewer inspected that manifest and source/runtime binding checks rather than repeating the expensive weight-file hash pass.

## Measurement validity

Lease 676c succeeded and fully drained in approximately 4235 seconds. All 30 command/validator stages returned zero. It reserved physical NPU 0–15 exclusively and used the fixed first-eight subset 0–7 for decoding and T2VA.

The resident benchmark has two validated external warmups per arm and, in each formal process, two successful output-validated warmups followed by three synchronized samples. Timings reduce each iteration by its slowest rank. Source/harness/input identities, complete output shapes and repeat hashes are checked outside the timing boundary. Memory uses the formal samples’ maximum allocated/reserved bytes.

Native default controls bracket the ablations. Their mean drift is only **0.000014 s**. Geometry improvements clear the script’s separation and three-times-within-window-range noise gate.

T2VA uses the same model/service settings and request except served-model identity and the instructed decoder controls: 20 steps, seed 1101, 864×480, 24 fps, 294 frames and 12.25 seconds. Each formal service completes two warmups before three measured requests.

The resident input is explicitly the frozen latent captured from the earlier November 28 balloon case. Its reuse provides a controlled component comparison. **All reported outputs and timings are regenerated on the pinned current heads; the actual T2VA requests are regenerated in this round.**

## Observed resident results

| Arm | Mean ± sample SD (s) | Peak allocated/reserved (GiB) |
| --- | ---: | ---: |
| Native default before | 3.660061 ± 0.000472 | 14.80 / 15.48 |
| Native 256/16 | 2.072673 ± 0.000720 | 14.59 / 15.01 |
| Native 192/64 | 3.322514 ± 0.000558 | 14.91 / 15.77 |
| Packed K2, 256/16 | 1.862610 ± 0.000268 | 14.80 / 15.30 |
| Packed K4, 256/16 | 1.867720 ± 0.000176 | 15.54 / 16.05 |
| Packed K4, default geometry | 3.450700 ± 0.000594 | 15.87 / 16.42 |
| Native default after | 3.660075 ± 0.000349 | 14.80 / 15.48 |

Against the bracketed native default mean 3.660068 s, overlap64→16 reduces resident latency **43.370651%**; tile256→192 at overlap64 reduces it **9.222622%**. At fixed 256/16 geometry, K2 and K4 reduce latency **10.134869%** and **9.888337%** relative to native execution. Default-geometry K4 improves the observed mean **5.720333%** while preserving matching-geometry outputs.

K2 is slightly faster than K4 in this window. K4 at 256/16 adds **0.950407 GiB** peak allocated memory over same-geometry native execution; default-geometry K4 adds **1.066403 GiB** over native default. A larger requested batch is not uniformly preferable.

Complete uint8 and FP32 stream identities agree in the tested same-geometry/topology groups, including active default/K2/K4 and unstacked K4. Geometry changes are separately lossy:

| Geometry comparison | Full pre-codec RGB PSNR / SSIM |
| --- | ---: |
| 256/64 → 256/16, P8 | 48.053801 dB / 0.995137 |
| 256/64 → 192/64, P8 | 39.897588 dB / 0.976664 |
| 256/64 → 288/16, P1 | 45.087607 dB / 0.990669 |
| 256/64 → 288/16, P2 | 45.087579 dB / 0.990669 |

## Observed complete T2VA results

The candidate uses 256/16/K1, whose native fallback retains original groups. The end-to-end experiment therefore qualifies the geometry controls and integration; K2/K4 speed claims remain component measurements.

| Metric | Main mean ± SD (s) | Candidate mean ± SD (s) |
| --- | ---: | ---: |
| Video VAE | 3.709125 ± 0.025222 | 2.163282 ± 0.022611 |
| Server inference | 76.014333 ± 0.427440 | 74.573333 ± 0.398530 |
| HTTP request | 76.020693 ± 0.427381 | 74.579666 ± 0.398413 |

Video VAE latency decreases **41.676753%**, or **1.714582×**. HTTP latency decreases **1.895572%**, or **1.019322×**, in this three-sample window.

HTTP P50/P100 are **76.072980/76.419525 s** for main and **74.585161/74.975303 s** for the candidate. Video VAE P50/P100 are **3.720853/3.726348 s** and **2.152236/2.189293 s**.

The stage means show where the gain comes from:

| Scope | Main (s) | Candidate (s) |
| --- | ---: | ---: |
| Prompt encode | 0.344540 | 0.365039 |
| Diffusion | 66.590654 | 66.718244 |
| Video VAE | 3.709125 | 2.163282 |
| Audio VAE | 2.416639 | 2.417123 |
| Pipeline forward | 74.792419 | 73.347752 |
| Server total | 76.014333 | 74.573333 |
| HTTP total | 76.020693 | 74.579666 |

These are nested scopes and must not be summed. The Video VAE saves approximately 1.546 seconds; diffusion is approximately 0.128 seconds slower, while Audio VAE is essentially unchanged. The full-request improvement is much smaller than the component improvement.

All three produced MP4 pairs measure **42.265893 dB PSNR / 0.961122 SSIM** across every aligned frame. Metrics use complete gbrp frames with no crop or resampling. The unresized comparison at frames 24, 147 and 276 was visually inspected: both variants show the same two balloons and brick-building scene, without gross corruption at those sampled frames. This is not a universal perceptual-quality acceptance guarantee.

## Failure history and limits

The first combined attempt, 8453, failed during the main baseline’s T2VA warmup because ASCEND_CACHE_PATH pointed to a missing task-owned directory. Its HTTP500 response was JSON bytes, not video. It drained normally. Directory provisioning fixed the setup without source/harness/validator changes. The failed receipt and raw 192 resident records remain archived; **none of those timed samples is used for the final results above**.

The supported evidence envelope is the measured model/input, FP16 decoder, batch-one workload, P1/P2 fallback checks and P8 scheduling/measurement. Four-/sixteen-rank decoding, other hardware, broader prompts/resolutions and concurrency are not qualified here. Sixteen cards were leased for isolation, not measured as a sixteen-rank inference result. Three repetitions establish this run window rather than production tail/SLA behavior. No complete Ref2VA serving run or end-to-end active K2/K4 comparison is claimed.

## Numerical rubric

Applied current-target source: `5167974e:.claude/skills/review-pr/references/checks/review-score.md`, verified byte-identical to the originally applied 33e717a6 rubric.

| Dimension | Weight | Rating / 3 | Basis |
| --- | ---: | ---: | --- |
| Scope and intent | 15 | 3 | The pinned model-local change, three-option interface, explicit compatibility scope and related RFC align with the task. |
| Correctness and safety | 25 | 3 | Source/caller/storage/group/cleanup review, current precision/topology results and complete current T2VA integration show no confirmed defect. |
| Validation | 20 | 3 | Exact-head CPU/static/test-mark gates, 80+15 precision records, 192 current resident records, successful full lease and actual decoded/browser-tested outputs support the declared scope. |
| Claim evidence | 30 | 3 | Matching revisions/weights/input/methodology, ablations, variability, memory tradeoffs, complete paired media and full-frame quality artifacts are accessible locally and inspected. |
| Simplicity | 10 | 3 | The bounded docstring/type finding is closed; no supported remaining simplification, policy expansion or explanatory-comment hard-zero was found. |

`100 × (15×3 + 25×3 + 20×3 + 30×3 + 10×3) / (3×100) = 100`.

**Final local advisory score: 100/100.** The maximum follows the rubric’s highest supported ratings for the explicitly qualified local scope; it is not a claim of universal correctness/performance or publication approval.

The remaining publication work is to publish the versioned evidence and verify the actual public links, GitHub body/rendering and playback/access. No publication certificate or remote CI/merge verdict is issued by this report.

## Publication-target compatibility addendum

The current publication target advanced after the source and experiment freeze:

- Publication target: `5167974e7f9ed945420a11324c6fa8f731958f65`
- Candidate remains: `48acaa5413c7d721dded3fb2c74daca04be8c20e`
- Verified merge-base: `33e717a65fca182645ba992587ee393cb7fea4ec`
- Actual experiment baseline remains 33e717a6. No output, measurement or source identity is relabeled as a 5167974e run.

The independent target refresh found exactly six upstream paths: benchmarks/tts/bench_tts.py, docs/design/feature/hy_simulmt_streaming.md, docs/design/index.md, tests/benchmarks/test_bench_tts_cli.py, tests/entrypoints/test_hy_simulmt.py and vllm_omni/entrypoints/hy_simulmt.py. Their intersection with the PR's fifteen outgoing paths is empty; the current-target three-dot diff still contains only those fifteen PR files.

The new Hy-SimulMT module imports only dataclasses, enum and typing, defines metadata/configuration/protocol/state-machine scaffolding, and enables no route, queue or model execution. A bounded production search found no importing live consumer. The TTS change affects standalone benchmark output-directory defaults and saved sweep metadata; no production import from vllm_omni was found. The design-index change adds only the Hy-SimulMT feature link. No H3/VAE, common CLI/configuration, tested caller or producer-consumer interaction was identified.

Whole-file comparisons confirm that the current target's review-pr skill, numerical rubric, general-checks reference, owning diffusion-model design and VAE feature design are unchanged from 33e717a6. Current-target diff hygiene passes. No new source finding or incompatibility was found, so all five local dimension ratings remain 3/3 and the **full local advisory score remains 100/100**.

The latest-main-before-code condition was satisfied at the 33e717a6 freeze. This later, noninteracting target refresh does not change that chronology or the recorded experimental baseline. No source change, rebase, test edit or NPU rerun was performed during this compatibility recheck. Publication/public-access certification remains withheld as stated above.
