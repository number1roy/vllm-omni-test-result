# Independent 480P NPU evidence verification

**The complete 480P evidence is substantiated: 12 arms, 60 complete business requests, and no artifact or arithmetic mismatch found.** This verifies the 480P portion at H `ad3db26b3126ab39a12d513bfe148711a87a70ae` against B `e4e622cce2afa3e0821f7b794f62ee14575198f1`. It is not a final full-matrix/rubric verdict. No NPU experiment was rerun; this auditor used only CPU reads, complete-file comparisons, media decoding and metric recalculation.

The source and baseline HEADs were independently rechecked after the audit and remain H/B with empty tracked diffs. The original analysis was compared against `analyze480.py`; only the two output-directory strings differ. The original repeat/noise algorithm was retained.

## Completion, workload and actual outputs

The managed job `npuq-ba58b7d621474bc78d5b81703337fb1f` has **84 phases**: setup, two warmups, three formal requests and teardown for each of 12 arms. All command exits are 0 and all **60 request validation exits are 0**. The completion receipt records succeeded, simulation=false, 8 leased devices, 24 complete successful warmups, and engine/guardian/resource drain. Task-end completion was provided by the parent; the auditor did not submit or cancel any job.

The auditor independently reopened and fully decoded **all 60 actual MP4s**, including both warmups and three formal requests for every arm. Each has HTTP 200/curl exit 0, the expected served-model identity, **294 decoded frames, 24 fps, 864×480, stereo 32000 Hz**. Both measured stream-duration and start-time A/V gaps are **0.0 seconds**. The audio PCM was independently decoded, checked finite, and directly compared with actual baseline PCM: **all 60 are byte-identical**, 3,137,536 bytes and 392,192 samples/channel. These conclusions are based on actual file contents and full decode, not just stored probes or hashes.

Actual request JSON retains seed 1101, T2VA, 20 requested steps and the fixed media dimensions. Service launches, `/v1/models` captures, source paths and request model names agree with B for the two main brackets and H for the ten PR arms. The actual 480 per-rank VAE records (12×5×8) match the requested geometry, 8-rank VAE topology and stacked/unstacked setting.

Actual server logs for all 12 arms contain online INT8 weight-loading execution, 20/20 completion traces, target-video RAINFUSION sparse activation at sparsity=0.80, and MindIE sparse precision=bf16. The launch configuration preserves the common start_step=12/end_step=0 window; the first sparse activation occurs at the displayed 12/20 point. The role without a video segment stays dense. The logs also retain the eligible-layer limitation: a 96768-wide linear remains unquantized. This verifies online INT8 mode and the actual RF target-video background, not an assertion that every DiT layer is INT8 or every attention role sparse. Exact per-layer sparse call counts are not recorded. DiT quality and a DiT on/off matrix were not evaluated.

Observed Video VAE native output is uint8; the retained complete callback stream is CPU float32, produced by the original explicit callback cast. That stream does not by itself establish an FP32-only internal decoder computation policy. No new decoder-internal precision claim is made.

## Full latent, native and FP32 output proof

For all 12 captures the auditor read the actual `video-latent.pt` tensor storage bytes and compared them with the canonical baseline storage: all are identical, with shape [1,24,87,30,54]. Fixed-input VAE attribution is therefore supported by actual tensor contents.

Every capture contains the full **365,783,040-byte uint8 native output** and **1,463,132,160-byte float32 callback stream**, shape [1,3,294,480,864]. The float stream is finite. There are **18 committed callback chunks covering all 294 frames**; the fixed-geometry comparisons retain the same complete chunk partition and descriptors.

The auditor directly scanned every byte of both raw outputs for all **12 comparisons**, including non-identical geometry comparisons, and independently recomputed different-byte/value counts, maximum difference and RMSE. All published results match. There are **9 bit-exact comparisons** and **3 geometry-loss comparisons**. In particular, all six packing comparisons (256/64 native→K4; stacked 256/16 native→K1/K2/K4; unstacked native→K1/K4) have zero differing native bytes and zero differing complete float32-stream bytes.

For all 12 arms, the retained precodec RGB file was checked against all 294 native frames after the exact channel/frame transpose, the delivered native dump matches the same native output, and all five actual MP4 files within each arm were directly byte-compared and match. All 12 fixed-latent preview MP4s were independently fully decoded and have correct dimensions, frames/fps, and sizes below 10 MB.

## Complete-frame quality verification

All **96 metric frame logs** were inspected: each has the ordered indices 1 through 294. The corresponding global metric logs match every reported value for the **48 precodec/delivered comparison instances**.

The native and delivered contents form three actual byte-equivalence classes: default geometry (four arms), 256/16 (seven arms), and 192/64 (one arm). The auditor independently reran full 294-frame FFmpeg PSNR/SSIM for both nontrivial geometry pairs in both precodec and delivered domains: **8 fresh metric runs**, all exit 0 and all values exactly match. Direct full-file equality maps repeated/native/packing cases to the same inputs; identical pairs have infinite PSNR and SSIM 1.0.

| Geometry comparison | Precodec PSNR / SSIM | Delivered PSNR / SSIM |
| --- | --- | --- |
| Default 256/64 → 256/16 | **47.188001 / 0.993749** | **41.678231 / 0.962941** |
| Default 256/64 → 192/64 | **38.949643 / 0.971554** | **37.644656 / 0.944200** |
| Fixed-geometry packing | **∞ / 1.0** | **∞ / 1.0**, actual MP4 and audio PCM byte equality |

The 192/64 quality loss is visibly retained in the results and is materially larger than the 256/16 loss. Geometry changes are lossy; fixed-geometry packing is byte-preserving for these tested complete outputs. No DiT quality attribution is inferred. The auditor also viewed actual delivered frames 0,147,293 for main/default and 256/16 K4; the samples render coherently. This is bounded visual sampling, not human inspection of every frame or a separate universal acceptance threshold.

## Rank-max timing, drift and negative results

All 36 formal requests were recomputed from their **eight actual rank timing/memory records** and HTTP/server headers. Every per-request rank-max Video VAE time, peak allocated/reserved memory, summary value and comparison matches `RESULTS.json`.

The exact original criterion is `gain > 3*max(reference_range,candidate_range)` and `reference_min > candidate_max`. No thresholds or repetitions were retuned.

| Comparison | VAE reduction / speedup | VAE original gate | HTTP mean change |
| --- | --- | --- | --- |
| Main/default → 256/16 K4 | **49.625088% / 1.985115×** | Pass | **3.594603% faster** |
| 256/64 PR native → K4 | 8.121144% / 1.088390× | Pass | **2.077866% slower**; mean negative result retained |
| 256/64 native → 256/16 native | 41.142094% / 1.699007× | Pass | 3.135991% faster |
| 256/16 stacked native → K1 | **−2.455626% / 0.976032×** | No | **2.802106% slower** |
| 256/16 stacked native → K2 | 13.911456% / 1.161595× | Pass | **1.056715% slower** |
| 256/16 stacked native → K4 | **13.811557% / 1.160248×** | Pass | **1.821437% slower** |
| 256/16 unstacked native → K1 | **−0.542441% / 0.994605×** | No | **2.091344% slower** |
| 256/16 unstacked native → K4 | 3.323237% / 1.034375× | **No** | **3.654164% slower** |
| Default native → 192/64 native | 7.626799% / 1.082565× | Pass | **0.458251% slower**, larger quality loss |

The central measured VAE means are **3.977328 → 2.003575 s** for main/default→256/16 K4, and **2.324645 → 2.003575 s** for pure packing at 256/16. The packing HTTP means go **54.849861 → 55.848917 s**: a **0.999056 s slowdown**, greater than the original 0.555777 s range threshold, with nonoverlapping formal ranges. Thus the stable VAE gain must not be presented as an HTTP improvement. Unstacked K4's 0.078550 s VAE gain is below its 0.134147 s threshold. K1's observed native-fallback statuses are retained. The matrix is not retuned to choose a more favorable arm.

Main/default before/after VAE drift is **+0.740958% / +0.029470 s**, below **0.095733 s**; HTTP drift is **−0.466688% / −0.270359 s**, below **0.522750 s**. Full raw/MP4/PCM outputs are identical across that baseline bracket. The bracket therefore supports the original drift/noise interpretation rather than concealing a baseline change.

Formal peak allocation increases from **12,509.113 MiB** on main/default to **15,858.444 MiB** on 256/16 K4. At fixed 256/16 geometry, native is **12,291.892 MiB** and K4 **15,858.444 MiB**. The performance gain carries this measured memory cost; it is not a free-resource claim.

## Boundary and retained evidence

No mismatch or missing 480P business output was found. The original analysis and all negative/unstable arms remain intact; the auditor wrote only this new operations directory. Complete experimental outputs remain in the benchmark run and analysis directories.

This audit covers **480P only**. The 768P four-arm/20-request results and full 80-request verdict are not supplied here. Supplementary B4/simulated-A3 tensor and Ref2VA/FL2VA CI checks do not establish a real A3 H3-Image/PDD run; maintainer-triggered actual A3 evidence remains pending. No final full-rubric score, no old d249 substitution, no NPU resubmission and no external publication occurred.

Independent proof packets: `MEDIA-TIMING-VERIFICATION.json`, `RAW-QUALITY-VERIFICATION.json`, `FRESH-METRIC-VERIFICATION.json`, `CONTENT-CLASS-VERIFICATION.json`, and `GEOMETRY-RUNTIME-VERIFICATION.json`. The new CPU audit scripts, operation outputs and two bounded visual samples are retained alongside this report.

