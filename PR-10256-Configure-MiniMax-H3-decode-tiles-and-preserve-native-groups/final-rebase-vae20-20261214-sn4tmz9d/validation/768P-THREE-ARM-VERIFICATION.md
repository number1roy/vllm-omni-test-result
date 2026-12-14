# Independent 768P verification: first three completed arms

**The first three 768P arms are independently substantiated: 15 complete media outputs, full raw/latent checks and actual execution logs passed.** Frozen H is `ad3db26b3126ab39a12d513bfe148711a87a70ae`; B is `e4e622cce2afa3e0821f7b794f62ee14575198f1`. The run is `npuq-6d5c059d63c24b2785aa4d214b80a218`.

This is a **three-arm provisional report**, covering only `p768-main-before`, `p768-288-native` and `p768-288-k4`. Main-after and the producer's final complete analysis were not read or counted. The whole managed job is not declared completed/drained here, and the baseline bracket is not yet validated. No NPU experiment was repeated.

## Actual output and source checks

The auditor reopened and fully decoded all **15 actual MP4s** (two warmups and three formal requests per completed arm). Every file has a successful actual HTTP 200/curl exit 0, **294 decoded frames, 24 fps, 1344×768, stereo 32000 Hz**, and A/V start/duration gaps of **0.0 seconds**. Independently decoded PCM is finite and byte-identical with the actual 768P baseline for all 15 files.

The service launches, captured `/v1/models` identity, requested model names and original request payloads agree with B/H, the frozen FL2VA weights, seed 1101 and 20 requested steps. All **120 per-rank VAE records** agree with the intended geometries, 8-rank parallelism and native stacked execution. The three completed services have stopped records; the main-after service/lease was left untouched.

Source H and baseline B were rechecked after the CPU audit and remain unchanged with empty tracked diffs. Actual logs in all three services show online INT8 loading (210-layer quantization path), RF target-video sparsity=0.80, MindIE sparse precision=bf16 and 20/20 completion traces. Requested start_step=12/end_step=0 is preserved; the wide-linear unquantized warning remains visible. This does not assert every DiT layer is INT8, every role sparse, or any DiT quality improvement.

K4's **40 actual per-rank/request records are active and complete**. Its native schedule has 15 spatial tiles, 17 native temporal groups, eight waves [32,32,32,32,32,32,32,31], and original native group sizes [2,2,2,2,2,2,2,1]. Thus the measured K4 path actually activates packing.

## Complete raw, latent and quality verification

Each capture contains the complete **910,393,344-byte native uint8 output** and **3,641,573,376-byte float32 callback stream**, [1,3,294,768,1344]. The actual tensor storage in all three `video-latent.pt` files is **33,675,264 bytes**, [1,24,87,48,84], and directly matches the canonical baseline bytes.

The auditor scanned the complete baseline→288/16 native and native→K4 raw files, checked finite values and counted differences. Native→K4 is **bit-exact for both complete native and float32 streams**, with zero different bytes/values, max error and RMSE. All 18 committed FP32 chunk descriptors match, covering 17×17+5 = 294 frames. The original delivered-native dump matches the fixed native output. All five MP4 files within each arm, and native/K4 MP4s across the two arms, were directly byte-compared and match.

Geometry changes remain lossy. Baseline→288/16 native has native RMSE 2.0672135779 and float32 RMSE 0.0079522816. The auditor independently streamed the complete native RGB frames directly into FFmpeg pipes, without creating or overwriting producer raw/preview files, and independently recomputed all **294-frame** PSNR/SSIM for both precodec and delivered video. All four metric commands exit 0 with ordered frame indices 1–294:

| Comparison | Precodec PSNR / SSIM | Delivered PSNR / SSIM |
| --- | --- | --- |
| B default → H 288/16 native | **41.823097 / 0.980546** | **38.858959 / 0.942212** |
| H 288/16 native → K4 | **∞ / 1.0** | **∞ / 1.0**, complete actual file/PCM equality |

Because native and K4 outputs are byte-identical, baseline→K4 has the same quality values. This is derived from complete candidate-output equality, not a summary/hash substitute. The returned CPU float32 callback stream does not establish an FP32-only decoder-internal computation policy.

## Provisional rank-max timings

All nine formal requests were read from their actual eight-rank timing/memory files and HTTP/server headers. The original algorithm `gain > 3*max(ranges)` plus `reference_min > candidate_max` was applied without changing thresholds or repetitions.

| Arm | VAE mean (s) | HTTP mean (s) | Peak allocated (MiB) |
| --- | ---: | ---: | ---: |
| B main-before | **7.5553874621** | **254.630129667** | 14108.609375 |
| H 288/16 native | **4.5682393427** | **253.302277333** | 13816.904785 |
| H 288/16 K4 | **4.3593721914** | **251.690000333** | 17476.317383 |

| Comparison | VAE speedup / reduction | Inter-arm VAE gate | HTTP mean reduction / gate |
| --- | --- | --- | --- |
| B before → H native | **1.653895× / 39.536664%** | Pass | 0.521483% / no |
| H native → K4 | **1.047912× / 4.572159%** | Pass | 0.636503% / no |
| B before → K4 | **1.733137× / 42.301143%** | Pass | 1.154667% / no |

The pure-packing VAE gain is 0.208867 s, above the 0.126645 s inter-arm threshold. HTTP gains are smaller than their original noise thresholds (10.664640–15.783939 s), so no stable HTTP improvement is claimed. The measured K4 memory cost is retained. These comparisons are provisional until main-after completes and the full baseline-drift gate is checked.

## Review and acceptance boundary

The parent's latest feedback snapshot `PR-FEEDBACK-FINAL-REVIEW.json` reports **FayeSpica 75/100 on db33bae7**, with Scope/Validation/Evidence ratings of 2 and an unresolved `discussion_r4909149131` suggestion to split the A3 Eagle fallback into another PR and add dispatch regression coverage. That older-head external rating is not mechanically applied to H or substituted for this new evidence. The user approved retaining the CI guard inside the fixed two-commit plan; its scope tradeoff and unresolved thread remain recorded. No thread was resolved or external comment posted by this auditor.

The latest facts for the recipe's 768P-coverage discussion are now these three complete H/B arm results, with main-after pending. The measured memory and non-significant HTTP gains are retained. H/B are pinned above, and the fixed evidence README remains the user-approved navigation strategy.

Upstream Actions approval and actual maintainer-triggered A3 H3-Image/PDD checks remain pending. Local CI passes, B4 data and simulated-A3 tensor dispatch are not a claim that all upstream CI or real A3 Image validation passed. No final full-rubric score or completed 80-request verdict is issued here; the old d249 experiment is not used as H data.

Detailed independent evidence is retained in `THREE-ARM-MEDIA-TIMING.json`, `THREE-ARM-RAW.json`, `THREE-ARM-QUALITY.json`, `THREE-ARM-ACTIVATION.json`, the four complete-frame metric logs, and operation-output packets. The CPU scripts used low concurrency and niceness. Only this operations directory was written; original source, tests, experiment data, other work and the running main-after arm were preserved.

