# Preregistered decoder component validation

Input: the exact video/audio latents captured after the previous 20-step T2VA request, prompt `Two red balloons float up past a brick building at dawn.`, seed 42, requested 736x1280 / 294 frames / 24 fps / 12.25 s. The input-origin record supplies the old generator revision; no DiT step runs in this component replay.

Reference: main 8656334. Candidate: the frozen SHA in sources.json. Physical NPUs 0-7, 8x910B4-1; same CANN 9.3 and torch_npu 2.10 nightly bundle. VAE tile parallelism 8, decoder resident for measurement, FP16 autocast. Only Video VAE INT8 differs.

W1 main-A1 -> PR OFF -> PR ON -> main-A2; W2 main-A1 -> PR ON -> PR OFF -> main-A2. Every arm uses 2 excluded warmups and 5 formal decodes. Precision passes are separate and excluded.

Timing: synchronized VideoVAE.decode_latent wall-clock, maximum across 8 ranks; excludes loading, staging, DiT, audio, output encoding and precision dumps. Memory: per-rank allocator peak allocated/reserved bytes collected for each formal decode.

Controls: average of main-A1 and main-A2 means. Floor=max(1% control, absolute main-arm mean drift, largest within-arm sample SD). A stable component-level speedup requires saved time >3x floor independently in both windows and no detectable OFF regression. Counts and thresholds are fixed.

Quality: current main and PR decoded output RGB, same 720x1280 crop and 294-frame delivery scope; PSNR and SSIM, baseline/OFF equality, repeated-output hashes and audio parity. INT8 remains lossy; one scene does not establish general lossy acceptability. Output media are separate from the evidence ZIP.

This is an offline decoder component replay, not a new HTTP/full-pipeline or end-to-end speedup claim. Historical 20-step HTTP artifacts remain pinned to their original revisions.
