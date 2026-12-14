# Independent final 768P and full-matrix verification

**The final main-after and full local NPU evidence are substantiated: 16 arms / 80 requests at H `ad3db26b3126ab39a12d513bfe148711a87a70ae`, against B `e4e622cce2afa3e0821f7b794f62ee14575198f1`. No artifact or arithmetic mismatch was found.** This new report preserves the earlier THREE-ARM report and receipt.

The auditor independently decoded the five remaining actual main-after MP4s and read its complete raw/latent files. All five have HTTP 200/curl exit 0, 294 decoded frames, 24 fps, 1344×768, stereo 32000 Hz and zero measured A/V start/duration gap. Actual decoded PCM and MP4 bytes match main-before. The complete 910,393,344-byte native output, 3,641,573,376-byte float32 stream, delivered-native dump and 33,675,264-byte latent storage also match baseline byte-for-byte. All 18 callback chunks cover 294 frames and retain matching descriptors.

| Baseline field | Before mean | After mean | After change | Original threshold |
| --- | ---: | ---: | ---: | ---: |
| Rank-max Video VAE | 7.5553874621 s | 7.5729234050 s | **+0.0175359430 s / +0.232099%** | **0.0834229889 s** |
| HTTP | 254.630129667 s | 255.241755000 s | **+0.611625333 s / +0.240201%** | **10.664640 s** |
| Server inference | 254.617333333 s | 255.228000000 s | +0.610666667 s | 10.662000 s |

All drift magnitudes are below the original thresholds. Before/after allocated/reserved memory remains 14108.609375 / 14552 MiB. Baseline raw/MP4/PCM outputs are identical, so before/after quality is infinite PSNR and SSIM 1.0.

| Final 768P comparison | VAE speedup / reduction | VAE original gate | HTTP mean reduction / gate |
| --- | --- | --- | --- |
| B before → H 288/16 native | 1.653894837× / 39.536663531% | Pass | 0.521482801% / no |
| H native → H K4 | **1.047912209× / 4.572158673%** | Pass | **0.636503160% / no** |
| B before → H K4 | **1.733136592× / 42.301143214%** | Pass | **1.154666707% / no** |

Pure packing gains 0.208867151 s against a 0.126645390 s threshold. HTTP gains remain below the original noise gates. K4's measured allocation cost is retained: native 13816.904785 MiB → K4 17476.317383 MiB. Actual K4 scheduling has 40 active/complete rank-request records, 15 tiles, 17 native temporal groups and eight waves [32,32,32,32,32,32,32,31].

Geometry remains lossy: complete 294-frame independent metrics are **41.823097 / 0.980546 precodec** and **38.858959 / 0.942212 delivered**. Native→K4 is bit-exact for complete uint8/float32 streams, actual MP4s and PCM, hence infinite PSNR / SSIM 1.0. No DiT quality or FP32-only decoder-internal precision claim is made.

## Complete matrix and release

The auditor checked all current request/model/header metadata and every MP4 hash/size against validated originals. The cumulative independent audit fully decoded all 80 actual media files: 60 at 480P, 15 in the earlier 768P stage and 5 here. The matrix has 60 H requests, 20 B requests, 32 complete warmups and 48 formal requests; all 16 services have stopped records.

The 480P job has 84 phases. Independent final status for `npuq-6d5c059d63c24b2785aa4d214b80a218` records **28 phases**, all command exits 0, all 20 business validation exits 0, succeeded, simulation=false, 8 complete warmups, and drained/engine_drained/guardian_drained=true. Its last observation has no active NPU processes. The two matrices total 112 phases; task-end was also confirmed by the parent. The auditor submitted/canceled no job.

## Merged analysis and negative results

The producer's merged analysis has **16 records / 16 comparisons**. All summaries, rank-max timings, memory values and original 3×range/non-overlap gates exactly match independently computed values. All 480P comparisons remain unchanged. All **128 metric frame logs** contain ordered indices 1–294 and matching global values. All 16 raw comparison results match actual full-file proofs: 11 exact comparisons, 5 geometry-loss comparisons and all seven packing comparisons exact.

Negative results remain explicit: 480P pure packing improves VAE by 13.811557% while HTTP is **1.821437% slower**; unstacked K4 has no stable VAE gain and HTTP is **3.654164% slower**; 192/64 has greater quality loss. The 768P HTTP improvements are not stable. No arm, threshold or historical result was changed to improve outcomes.

## Publication and acceptance boundary

The current manifest has **16 arms, 80 original MP4 references, 48 raw references, 10 unique raw payloads and 5 unique MP4 payloads**. Every raw reference's shape/dtype/source-head matches the actual capture. The verified layout is **contiguous [B,C,frames,H,W]**, with temporal-slice writes within each channel plane, not linear concatenation of callback chunks. Gzip parts must be concatenated before decompression. Actual final ZIP members and remote re-download/rendering remain the next publication audit.

The full local technical advisory rubric is **90/100**, documented separately in FINAL-INDEPENDENT-REVIEW.md. This does not mean complete acceptance: upstream three Actions remain action_required; real new-H A3 H3-Image/PDD has not started; the scope thread remains unresolved; final ZIP/publication verification is pending. Old db33 or d249 evidence is not substituted for H.

Source H/B remain unchanged; no original source, tests, experiment data, branch, PR or external comment was modified. New evidence packets are MAIN-AFTER-VERIFICATION.json, FULL-MATRIX-BINDING.json, MERGED-ANALYSIS-VERIFICATION.json and FINAL-RAW-AND-MAPPING-CHECK.json. Earlier 480P and THREE-ARM materials remain intact.
