# PR publication and review closure (2026-12-04)

The reviewed Omni fixes and versioned evidence are published. Both GitHub PR bodies preserve their complete previous text and append the new English sections. All applicable GitHub review threads are closed. GitCode follow-up remains a user-executed browser script, as requested.

## Source, reviews and checks

- [Omni #11409](https://github.com/vllm-project/vllm-omni/pull/11409): HEAD `82d888d95c67eff83446695af2e9537ca66e056b`; all ten changed files match the reviewed local source byte for byte. The JSON boolean finding has a [published validation reply](https://github.com/vllm-project/vllm-omni/pull/11409#discussion_r4801388283) and is resolved. Zero unresolved review threads remain.
- [GitHub MindIE-SD #3](https://github.com/Ascend/MindIE-SD/pull/3): HEAD `7e4978dfd4b9cd02550d65d1f36554f0c10af738`; the consumer evidence follow-up is appended. No inline review threads exist. The validated operator source and historical fresh-build legacy compatibility evidence remain applicable; no new SDK build was claimed.
- Omni has eight successful current-head checks. It is mergeable against observed main `5496855c9cbe1391c28195701ab7641358308a84`. Both PRs retain their prior Draft state; repository merge/approval gates still apply.
- [Independent review history](https://github.com/number1roy/vllm-omni-test-result/tree/e567df343ae688c9c4dd3d07b01d9f1f8c908be5/pr-review-notes/pr11409-review-closure-20261204): code **100/100**, final code/evidence **90/100**, exceeding the technical threshold. The earlier 70/100 missing-output review and harness assessment are preserved.

## Validation and published evidence

[Versioned Release](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr11409-review-fixes-20261204) contains ten assets: source/regression archive, standalone success/failure evidence, raw tensor files, both MP4s, identities, checksums and final independent review.

| Validation | Result |
| --- | --- |
| CPU tests at final source | 490 passed; 2 inherited explicit skips |
| Targeted 910B4 tests | 10 passed, no skips; source-identical final VAE/test files |
| Native unpatched decoder pipeline | Two complete off/on forwards per arm, eight ranks, actual video/audio output and normal exits |
| Media completeness | 294 frames, 736×1280, 24 fps; 12.25 s stereo 32 kHz audio; full ffmpeg decode |
| Accuracy boundary | Within-arm hashes repeat; audio bitwise equal; floating/W8A8 RGB PSNR 53.452511 dB |
| Release assets | All ten uploaded sizes and SHA-256 values match local files |
| Public retrieval | All ten CDN assets read without credentials; both complete MP4s retrieved in checked ranges and rehashed |
| Actual playback | Publicly retrieved MP4 copies play in Chromium; both advance beyond one second, readyState 4, no media error |
| Actual GitHub rendering | Both appended sections are visible on the real PR pages; Omni has five rendered tables and the mirror has one |

Public API access initially succeeded, then hit the shared-egress rate limit. API authentication was used to resolve asset redirects; every CDN data request carried no credential. Direct CDN streaming timed out. The complete ranged downloads and playback of retrieved files passed; direct streaming is not relabeled as a success. The failed and cancelled full-download attempts are retained in the local publication record.

This round validates the unpatched standalone decoder pipeline on captured **20-step** T2VA latents. It does not certify the full three-stage HTTP/SHM/shutdown topology. Those repairs remain a separate validation-only patch excluded from fusion production source. W8A8 is lossy relative to floating point; no new speed or calibrated quality verdict follows. Previous 6.1–6.4% figures remain historical Video VAE component measurements, with their original sources and windows. Official checkpoint provenance remains unverified.

## GitCode follow-up

[GitCode MindIE-SD #999](https://gitcode.com/Ascend/MindIE-SD/pull/999) remains the primary community submission. No GitCode write was attempted in this publication round. The final browser snippet has passed syntax and offline checks: it retains the old body, creates or reuses one tracking issue, appends the new evidence, replies once to each ordinary summary/audit note, preserves the resolved P2 and guards new unresolved threads. Maintainer approval and audit reruns are maintainer actions.

The user will execute `gitcode-pr999-append-review-closure.js` in the logged-in PR page using Sources → Snippets. The script and its instructions are in the corresponding local publication session; a fresh live GitCode verification remains pending after execution.

## Preservation and resources

All source versions, previous bodies, review states, failed attempts and original experiment outputs are retained. New reports were added through a Git tree based on the current evidence repository tree. No original body paragraph or old evidence asset was overwritten. No new device work ran in this publication round; the scheduler reports no task owned by this agent. Only the identified owned stalled CPU verifier was stopped after the successful bounded alternative, and the scheduler task was ended. Other processes and devices were left undisturbed.

The exact source/body hashes, asset identities, playback receipts, render checks and review dispositions are in [the publication manifest](FINAL_PUBLICATION_MANIFEST.json).
