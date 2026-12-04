# Independent publication-readiness review of PR #11409

Reviewed on 2026-12-04. This is an independent, read-only review of the full local fusion PR. I did not implement the changes or run its tests. I inspected source, test code, saved raw logs and source identities. I made no source/test edits, used no NPU, and made no remote writes. Only this report was written.

**Verdict:** No remaining high-confidence code defect was found in the reviewed diff. All three archived code findings are closed. The current full code/evidence score is **70/100**, because the required unpatched standalone decoder-pipeline output artifacts are still absent. The code-only score is **100/100** under the bounded advisory rubric. The combined publication gate of at least 80 is **not satisfied by the presently supplied packet**. This is an evidence gap, not a request to merge the excluded runtime patches into this fusion PR.

## Frozen scope and authority

- Repository: `/opt/tiger/liangbowen/patches/lbw/pr11409-review-fixes-20261203/omni`.
- Base and merge base: `b9303ed9b97615dc9304bf0470a1bcff97d12db6`.
- Head: `82d888d95c67eff83446695af2e9537ca66e056b`.
- Full diff: 10 files, 523 additions; four production files, four tests, two user-guide documents. The commit history contains the six inherited commits followed by three local fix commits.
- Worktree and index are clean. All ten changed files match the pinned HEAD. Initial and final read-only checks agree on index SHA-256 `f002687c5230741f59f16add950456ae11aec072aea57b9eddb5284db2d0d56a` and full binary-diff SHA-256 `ae31fdd30714f28ed4a7c8ad20277cd28a7c6654fab46c7d6650a826222a2201`.
- CI and remote mergeability for this unpublished local head were not checked; they are not established by earlier remote-head checks. This report is a local-branch review, not a GitHub approval event.

I read workspace and repository `AGENTS.md`, `CONTRIBUTING.md`, `.claude/skills/review-pr/SKILL.md`, its process, diffusion, evidence, scoring and delivery references, the diff-scoped simplification skill, relevant review lessons, the branch-local design index, and the owning diffusion model-integration page. The primary owner is diffusion model integration; quantization and diffusion acceleration are applicable overlays. The module page is draft and its candidate rules are not promoted into new blockers. Lessons L002 and L004 apply: evidence must match the changed path and a related fix does not establish complete resolution.

The numerical score follows `.claude/skills/review-pr/references/checks/review-score.md`, with weights 15/25/20/30/10 and ratings 0–3. Its hard zero rule applies when a required output artifact is absent. `perf-verification.md` requires real outputs for each path covered by the claim and permits representative cases for shared changes. Earlier host scores and the archived 55 score were not reused as authority.

## Closure of the archived findings

| Archived issue | Independent source check at this HEAD | Evidence and closure |
| --- | --- | --- |
| P2: string `"false"` enables lossy quantization | `vae.py:383` checks `isinstance(use_w8a8_swiglu, bool)` before any component checkpoint load. Both callers pass their raw additional-config value to this one constructor boundary: `pipeline_minimax_h3.py:1549`, `pipeline_minimax_h3_decoder.py:105`. | `test_minimax_h3_vae_w8a8_review.py:18` covers string, integer and explicit-null rejection on CPU/NPU constructor boundaries; `:27` covers default/False/True reaching checkpoint lookup. Closed. |
| P2: unsupported NZ intermediate width accepted | `vae_w8a8_swiglu.py:47` collects FFNs once. Structural validation at `:53` requires positive `w2.in_features` divisible by 16, as well as the expansion-width relation. All adapter construction is at `:69`, and assignment begins at `:70`, after validation. | CPU tests at `test_minimax_h3_vae_w8a8_review.py:35` reject 0/17 with an earlier valid block unchanged; `:48` accepts 16. Real NPU tests at `test_minimax_h3_vae_w8a8_review_npu.py:31` cover width 16/32 and rows 1/256/257/1797 against the native split reference. Paired SDK tiler source independently confirms the NZ `N/2 % 16` constraint. Closed. |
| P3: process-global NPU format flag leaks | `test_minimax_h3_vae_w8a8_swiglu_npu.py:23` saves `torch_npu._C._npu_getOption("ALLOW_INTERNAL_FORMAT").decode()`, enables the flag, then restores it through public `torch.npu.set_option` in `finally` at `:44`. | The six original assertions are byte-equivalent except indentation. Real success restoration is tested at `test_minimax_h3_vae_w8a8_review_npu.py:55`; failure cleanup is checked at `test_minimax_h3_vae_w8a8_review.py:60` for both initial boolean states. The saved native-API probe verifies enable/disable/default restoration without device initialization. Closed. |

The CPU failure-cleanup test replaces only the imported residency module's `torch` binding with a `SimpleNamespace` at `test_minimax_h3_vae_w8a8_review.py:63`. It does not add or replace global `torch.npu`. It similarly confines platform and import probes to that module; pytest monkeypatch restores these bindings. This preserves CPU-only torch isolation. The saved no-global-`torch.npu` probe reports two passes.

The source retains the native small-M fallback, FP32 bias, FP16 projection boundary, `[N,K]` INT8 storage and `transpose_x2=True`. Adapter construction occurs for all blocks before assignment; idempotent and partial-install behavior remain tested. The existing clone before NZ packing has a demonstrated byte-backed residency purpose and is not removable duplication. I found no additional justified subtraction candidate. The full diff adds no explanatory source/test comments; SPDX headers and the import lint directive are exempt under the rubric.

## Evidence independently checked

- `benchmark/pr11409-review-fixes-20261203/cpu-final-82d888d95.log`: **490 passed, 2 skipped**. The two explicit skip reasons remain in the existing contract test at lines 613 and 2603; they were not introduced by this PR.
- `session/pr11409-review-fixes-20261203/precommit-final-82d888d95.log`: every applicable hook passes, including mypy, SPDX, forbidden imports, `torch.cuda`, test marks and Markdown lint. Hooks with no relevant files are explicitly skipped.
- `benchmark/pr11409-review-fixes-20261203/native-option-api.log` and `cpu-no-npu-attribute.log`: native option round trip succeeds without initializing a device; CPU cleanup probes report **2 passed**.
- `benchmark/pr11409-review-fixes-20261203/npu-device-0-1796308855017277655/{run.log,owner.json,exit.json}`: **10 passed, no skips, exit 0**, source `b6d5256a87c9068e9c648b0a670b502f6bbd01e5`, physical card 0. The owner receipt includes UID, PID, start ticks and the exact two-file pytest command.
- I independently fetched Git blobs at `b6d5256a8` and `82d888d95`, compared all four production VAE files and three related test files byte-for-byte, compared current worktree bytes with HEAD, and verified every supplied SHA-256 against `final-rebase-source-identity.json`. All comparisons match. The device result is valid source-identity reuse for the changed semantics; it is not a fresh NPU run after rebase.
- I inspected the historical MindIE compatibility receipt and matching NZ tiler source. The receipt labels its sampled legacy-operator/schema compatibility and small-M/fused coverage honestly. I did not rerun or exhaustively verify that external SDK packet.
- `PR_BODY_CANDIDATE_LOCAL_82d888d95.md` preserves the exact byte prefix of `PR_BODY_REMOTE_SNAPSHOT.md`, independently verified. I read the historical paired component performance and quality statements as historical results. No new E2E speed or floating-point losslessness claim is justified by this round.

The engine shutdown and SHM transport files have no diff between the supplied base and head. Historical patched serving successes remain explicitly assigned to the validation-only patch. They are not evidence of an unpatched three-stage service succeeding. I did not open historical media or verify current GitHub rendering/permissions; the publisher must complete those checks before claiming publication verification.

## The smallest legitimate standalone evidence boundary

**A full three-stage HTTP service is not required to establish the specific standalone decoder-stage behavior added by this PR.** The PR changes one additional-config argument in an existing `MiniMaxH3DecoderPipeline`; it does not introduce or modify stage-0 SHM transport, the three-stage topology or engine shutdown ownership. The actual production API is `pipeline_minimax_h3_decoder.py:126`, not a leaf VAE or kernel helper.

The production constructor at `:78` resolves native model assets, constructs both video and audio VAEs at `:97`/`:108`, and passes this PR's option at `:105`. `forward` consumes `DiffusionRequestBatch.prompts[0]["additional_information"]["minimax_h3_decode"]`, decodes paired video/audio latents, prepares the public video output and returns a real `DiffusionOutput` with the native post-process function at `:166`. This is a genuine final decoder-pipeline output boundary.

The minimum sufficient supplement is:

1. Construct the real unpatched `MiniMaxH3DecoderPipeline` using the pinned HEAD, real `OmniDiffusionConfig`, real native checkpoint and matching SDK. Run separate JSON-boolean false/true configurations with identical captured video **and audio** latents from the documented 20-step generation. Preserve latent hashes, origin, input shapes, task, resolution, FPS and seed. The decoder itself does not execute 20 DiT steps; describe the input as captured from a 20-step generation.
2. Use a real `DiffusionRequestBatch`/`OmniDiffusionRequest`, with the same decode payload fields the existing `diffusion2decoder` consumer supplies. Call the normal `forward` path. Do not use `object.__new__`, fake VAEs, patched `decode` methods, injected fusion consumers or the excluded runtime patch. Ordinary experiment code that instantiates and calls this public class is sufficient; no production injection is needed.
3. Use the existing raw-output branch (`preencode_mp4=False`) to retain returned video and audio tensors, then use the returned native post-process function for the output's FPS/audio-rate and layout contract. Save playable audio-video files from those returned outputs and record the encoding command. If the appended claim also covers worker pre-encoding, run the existing `preencode_mp4=True` public branch and retain its returned MP4 bytes; raw-output evidence alone must not certify that distinct encoding branch.
4. Record all-rank participation, the real VAE parallel configuration and output owner, off/on adapter counts and actual native execution. Check raw dimensions/completeness, decoded frames/FPS/duration, audio sample rate/channel count/duration and audio-video alignment. Preserve per-rank logs, normal process exit/cleanup and final output-file hashes. At the caller's requested eight-card topology, use eight idle, reserved cards and the same process-group setup used by the normal decoder pipeline.
5. For off/on outputs, report floating-versus-W8A8 PSNR and SSIM and provide both playable files. Equality is not expected across these arms because INT8 quantization is lossy. If asserting a numerical acceptance verdict, define its threshold before the run; existing historical fusion-vs-split bitwise evidence cannot prove floating-point losslessness. A functional fixed-latent run creates no new performance claim.

Label this supplement **“unpatched standalone decoder pipeline fixed-latent validation.”** It can close the missing decoder-stage output-artifact gap under the actual changed scope. It cannot close three-stage SHM transport, API response, scheduler/handoff or engine-shutdown validation. Keep the unpatched three-stage HTTP limitation and patched-history paragraphs intact, and append the new narrower result. Historical `VideoVAE.decode_latent`/adapter tests alone do not reach the production constructor/request/output boundary and cannot substitute for this supplement.

## Scores and publication gate

| Dimension | Weight | Code-only | Final code/evidence | Basis |
| --- | ---: | ---: | ---: | --- |
| Scope and intent | 15 | 3 | 3 | One model-local shared adapter, two actual config consumers, explicit opt-in and exclusions. |
| Correctness and safety | 25 | 3 | 3 | All archived code defects closed; construction/preflight ordering and unchanged numerical/storage path verified. No new reachable defect found in the supported reviewed scope. |
| Validation | 20 | 3 | 3 | Meaningful constructor, atomicity, shape, cleanup, CPU-only isolation and real native device regressions; final source identity independently verified. |
| Claim evidence | 30 | N/A | 0 | Code-only excludes product/performance delivery. Full PR still lacks actual unpatched decoder-pipeline off/on output artifacts. Required-artifact zero applies even though component metrics and patched outputs exist. |
| Simplicity | 10 | 3 | 3 | Single FFN census, no redundant validation boundary, necessary materialization, no explanatory-comment hard-zero trigger. |

Code-only formula: `100 × 210 / 210 = 100`. Final formula: `100 × 210 / 300 = 70`. These are advisory scores for the stated bounded review, not a claim of exhaustive platform or workflow validation. The missing decoder output is counted in Claim evidence once, not also deducted from Validation. It cannot be marked N/A for the full fusion PR because the committed standalone caller is in the changed production surface. A local review-fix-only score would not replace the requested full-PR score.

**Code finding closure is satisfied. Full code/evidence acceptance and the combined push gate are not satisfied yet.** Completing the genuine unpatched pipeline supplement, publishing accessible required artifacts and verifying their identity/playback permits a new final evidence rating. There is no automatic prospective pass or predetermined score; re-review the actual result. Maintainer CI/merge gates remain separate.

## Precise minimum remaining work

No further production or test fix is currently required by this review. Keep the excluded transport/shutdown patch separate. Add only the public decoder-pipeline evidence described above, with new versioned experiment materials.

Before publishing the new append, replace its unpublished preparation-status sentence (`PR_BODY_APPEND_LOCAL_82d888d95.md:3`, “Prepared locally; this section and the local commits have not been pushed.”) with a neutral validation statement: that sentence becomes false once it is published. This changes only new unpublished append text and requires no modification of inherited body paragraphs. Add stable links to the new CPU/NPU/source-identity packet and any decoder-pipeline supplement. Recheck the exact old-body prefix, current head and actual rendered GitHub links/media after publication. These publishing tasks are assigned to the parent; this reviewer performs no external write.
