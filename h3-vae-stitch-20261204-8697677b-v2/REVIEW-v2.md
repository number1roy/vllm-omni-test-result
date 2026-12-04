# Final independent local review: MiniMax-H3 stitched spatial merge

**No unresolved finding or blocker. Overall: 93/100. Code-only: 90/100.** The final local artifact set supports the stated bitwise-parity and resident Video VAE decode measurements. This score applies to the pinned code and accessible local artifacts. Public release access and final GitHub rendering have not been verified and remain a separate publication check.

## Snapshot and independence

| Item | Reviewed value |
| --- | --- |
| PR target/main | `b78f2a1ae915c373ac44c0417bb32cf6e32f300f` |
| Comparison merge base | `10554d6285e270ada19e17712db25cb0d8ac6fd8` |
| Candidate head | `8697677bc0b1d40767d563c98a90784754a6e58a` |
| Mode | Local branch; committed seven-file diff; no remote review event |
| Reviewer | A separate agent that did not implement or edit the submitted code/tests/docs |
| Current NPU job | `npuq-5edbfe5328264bfd98ee5d3f32e79af1` |
| Current evidence ZIP | `h3-vae-stitch-8697677b-evidence-v2.zip` |
| ZIP size / members | 80,146,423 bytes / 67 members |
| ZIP SHA256 | `209f7c60fbadce1cf69c2fe2f5c066ab7e04d01f0a4b224ac858b9a7241d1218` |
| Intended body | `pr-body-draft-v3.md`, SHA256 `bb1d56c19f7bba329ffc462fc47d2b45e98552ffc9cae4d6e4b8151b3a5317a3`; contains only the expected final-score placeholder |

The current target's `review-pr` skill and scoring rubric were read directly. The process, lessons, design, and simplification references used in round 2 are byte-unchanged between comparison base and current target. Their earlier application remains valid. The target's three new commits affect only six Wan/ROCm, speech-serving, and FishSpeech/DAC files; there is no changed-path intersection with H3 or the seven task files. Target and comparison base are distinct and are not conflated in this review.

The candidate is unchanged since round 2. Both the review checkout and the actual NPU execution checkout remain at `8697677`; all seven task files match the candidate's Git blobs, the execution-source freeze, and the source archive. Clean index, worktree, in-scope untracked state, and the complete tracked/untracked/ignored file manifest were frozen and checked again before delivery. The commit has DCO and AI coauthor trailers.

## Findings and resolved feedback

There are **no outstanding findings** on the reviewed snapshot.

All actionable earlier code issues remain closed: explanatory comments were removed from the added Python diff; the adapter test executes decoding rather than only checking a binding; dispatch/gather unit coverage was added; timed uint8 hashes are now retained; the empty first-row reference was corrected; and the one-card example uses `torchrun --nproc-per-node 1`. The independent CPU metadata-loop check actually executed in round 2, reproducing the old `IndexError` and verifying normal and deliberately mismatching hashes on the final head. This review does not present that check as model or device execution.

The first-round missing-video evidence issue is now closed locally by six actual, decoded MP4 files. The body gives both full CPU summaries and the unchanged failures/errors. Source and tests were not modified by this reviewer. Scope, call-chain, feature-off, checkpoint-merge, instance isolation, stacked-tile and persistent-gather conclusions from round 2 remain unchanged.

## NPU run identity and completion

The current scheduler receipt is non-simulated, medium priority, and reserves all 16 physical cards while the command runs eight ranks. Its purpose explicitly names the final candidate's OFF/ON timing, uint8/FP32 comparison, and MP4 evidence.

| Phase | Command exit | Business-validator exit | Elapsed seconds |
| --- | ---: | ---: | ---: |
| `stitch-off-on.warmup1` | 0 | 0 | 93.241309 |
| `stitch-off-on.warmup2` | 0 | 0 | 93.536820 |
| `stitch-off-on.formal1` | 0 | 0 | 394.390633 |

The receipt reports two successful complete warmups, success, and engine/guardian drain. The warmup launches validate the full latent at the 256/64 grid; the formal process additionally performs two untimed warmups per arm for each of its three grids. Current final record dictionaries are present verbatim in `formal-job-v2.log`; its validators report both warmups and the final three-configuration record as successful.

`environment-formal.txt` records `source_head 8697677...`, Python 3.12.13, torch 2.10.0+cpu with torch_npu 2.10.0.post7, vLLM 0.34.0, CANN 9.3.0, and Ascend 910B4-1 hardware. The launch and validator in the ZIP match the actual task driver files. The native checkpoint `klvae.py` digest still matches the retained contract evidence. This reviewer did not start a model process, submit an NPU job, or access a device.

The successful older `c125be2f` record is under `history-c125be2f/`. The failed intermediate `35cb74f` job and earlier attempts are retained separately. None supplies a numerator, denominator, or output-equality result for the final-head table.

## Independent statistics and claim audit

The same loaded final-head VAE is toggled OFF/ON in one process, with two untimed calls per arm and ten timed pairs per tile configuration. Adjacent pairs alternate OFF/ON and ON/OFF. The timer surrounds `decode_latent` and device synchronization; the maximum across eight ranks is recorded. Hashing and MP4 encoding execute outside the timer. The scope excludes loading, DiT, audio, HTTP, and media encoding.

Every summary field was recomputed from the original per-call rows. The recomputed fields equal `results.json`, and every formatted table cell matches both the intended English body and `REPORT-v2.md`.

| Tile / overlap | Off (s) | On (s) | Saved (ms) | Saved ± 3 SE (ms) | Share of off | Faster pairs | Peak allocated off / on (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 256 / 64 | 3.639822 | 3.618913 | 20.909 | ±0.953 | 0.574% | 10/10 | 14.799 / 14.799 |
| 256 / 16 | 2.067486 | 2.058867 | 8.620 | ±0.637 | 0.417% | 10/10 | 14.587 / 14.430 |
| 192 / 64 | 3.310544 | 3.296376 | 14.168 | ±1.239 | 0.428% | 10/10 | 14.915 / 14.915 |

The ± values are three standard errors of paired differences, not a universal confidence bound. The 20 formal calls per grid form five ABBA blocks; all five block means are positive in every grid. Independently computed block means and three-SE dispersions are retained in `stats-and-claims.json`. Observed same-arm SD is approximately 0.022%–0.030%, and the paired/block dispersions are substantially smaller than the measured effect. These checks support a positive effect in this fixed-latent resident-decode window. The historical approximately 1% noise observation for a different complete-generation workload is not imported as this component's noise floor. No cross-window or end-to-end gain is asserted.

The three per-grid savings, their ranges, memory values, and 8,704 allocated bytes retained on rank 0 after offload/latent release are all consistent with the raw result. The report keeps the switch default off and does not infer default enablement from these measurements.

## Independent media and input verification

All six final MP4 files were independently decoded in full with CPU FFmpeg, with `-hwaccel none`; each returned zero. Independent FFprobe frame counting confirms **294 frames, 24 FPS, 12.25 seconds, 864×480** for every file. Per-file bytes and SHA256 values agree with the raw record, staging directory, and ZIP.

Each OFF/ON pair has identical MP4 bytes. The three unique outputs were opened through contact sheets containing frames 0, 73, 146, 220, and 293. The continuing red-balloon scene is present in the first, middle, and final samples; there is no blank or visibly collapsed tail. This is a corruption sanity check, not a prompt-fidelity or broader generation-quality claim.

All 24 rank-0 uint8 call digests per grid agree, including the four internal warmup calls and twenty formal calls. Each grid's FP32 OFF/ON/ON captures agrees in shape, dtype, byte digest, and equality flag. Equality is checked within each grid; different tile configurations are not claimed to produce identical pixels.

The fixed input file SHA256 is `ad2c2a9b3d78c4e7acbeb2738c9c348f2ec5d9dc11fc3490021b0fff7289c549`. Its video storage was read directly from the PyTorch ZIP without unpickling or importing torch: 13,530,240 bytes, matching `[1,24,87,30,54]` FP32 storage. Its SHA256 is `d0393005b059bbaabbe90b07226e9f8574f0550099a07cc38b2b732dbe550fdf`, exactly the result's tensor-byte provenance. The file digest and tensor digest are different because they hash different representations.

## Package, CPU, and public-body integrity

- ZIP CRC, all 67 member contents, 65 manifest entries, and `SHA256SUMS` pass. Every ZIP member equals its corresponding staged file. The candidate source archive contains all 6,943 tracked Git blobs, including symlink entries, and every blob and executable mode matches the full pinned head tree. The patch identifies the same head. Current raw results in the ZIP equal the top-level final `results.json`.
- Current CPU and static evidence remains bound to `8697677`. The author runs report `3 failed, 736 passed, 19 skipped, 43 errors` on head versus `3 failed, 635 passed, 19 skipped, 43 errors` on comparison base. The independent per-case reconciliation adds exactly 101 PASSED cases and changes no old status. Nine local static commands return zero. The three existing failures and 43 missing-fixture errors are explicitly disclosed; neither run is called all-green.
- This reviewer did **not** independently rerun the model unit tests. The earlier CPU/gloo preflight was rejected before execution by the scheduling hook; author-run results, matching source fingerprints, and the independently executed CPU metadata-loop smoke are attributed separately. Earlier independent real-checkpoint CPU checks are reused only for their unchanged executable stitch logic.
- The intended body answers the confirmed contributor-intent questions, explains the default-off public switch and before/after behavior, gives the tested scope, exact table, CPU summaries, limitations, and a reproducible command. Its release URLs are a publication plan and are not represented here as already accessible. The only expected placeholder is the final review score; replacing it with this score does not change the technical claims.
- `direct-completion-v3.json` reports structural completion, `publish_ready=true`, `missing=[]`, and final head `8697677`. Its `final_comment_count=1` means one consolidated report, not one finding. The knowledge trace has zero per-rule assessments and 48 unassessed rules because the optional host usage-record command was rejected before execution. This is disclosed as a bookkeeping limitation; the receipt is not used as a substitute for this independent review.

## Advisory score

The current target's scoring formula is `100 * sum(weight * rating) / (3 * sum(applicable weights))`, rounded to the nearest integer with halves up. The two hard-zero conditions do not apply to this local review: all required video/benchmark artifacts are accessible and inspected, and the committed added Python diff contains no explanatory code comments.

| Dimension | Weight | Rating | Evidence and limitation |
| --- | ---: | ---: | --- |
| Scope and intent | 15 | 3 | Confirmed human intent; seven focused files; default-off boolean; both decoding ingress sites; accurate user docs; target advancement has no intersecting changed path |
| Correctness and safety | 25 | 3 | Current call-chain/merge review; unchanged stitch AST; CPU parity and isolation; current real NPU uint8/FP32 equality; earlier benchmark defects resolved |
| Validation | 20 | 2 | 101 current new CPU cases pass; old statuses match base; nine gates pass; independent metadata smoke; current two warmups and formal business validation. The regular pipeline constructor is inspected rather than unit-tested; no independent model-pytest rerun or unclaimed platform/decoder-combination validation. |
| Claim evidence | 30 | 3 | Same-process comparable OFF/ON samples, dispersion and ABBA signs; actual videos decoded; full input/source/env/run pins and reproducible package; exact body/report statistics. Claims stay within the fixed-latent resident-decode experiment. |
| Simplicity | 10 | 3 | No added explanatory comments; one instance-bound local merge module; no supported further subtraction; no unrelated API/state/dependency expansion |

**Overall:** `100 * (45 + 75 + 40 + 90 + 30) / 300 = 93.333...` → **93/100**.

**Code-only:** the pinned rubric has no separate code-only definition; the requested workspace score excludes Claim evidence and renormalizes the other weights: `100 * (45 + 75 + 40 + 30) / 210 = 90.476...` → **90/100**.

Both exceed the 80/100 independent precheck threshold and meet the user's preferred 90-point level. They are advisory local review results, not a GitHub approval or maintainer merge decision.

## Remaining publication check and retained gaps

The remaining action is to publish the exact reviewed assets and verify public download access, hashes, video playback, and final PR rendering without changing technical claims. The ZIP does not contain this newly generated round-3 report/score; publishing the final report as a separate asset is consistent with retaining the reviewed ZIP unchanged. Public access has not been predicted or scored as completed.

End-to-end generation latency, CUDA, multi-node, XPU persistent gather, LiteVAE/NVFP4/MXFP8 combinations, legacy temporal mode, and combination with #10256 remain unverified, as the body states. The regular pipeline VAE-factory wiring lacks a constructor unit test, and `typos` was not locally run. These limitations are bounded and do not contradict the measured claim.

Only review records and CPU media-validation artifacts under `independent-review/round-3/` were written. No production/test edit, NPU submission, PR mutation, or remote write was performed by this reviewer.
