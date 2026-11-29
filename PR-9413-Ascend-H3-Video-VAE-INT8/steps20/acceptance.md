# PR9413 twenty-step rerun protocol

The source, checkpoint, prompt, seed42, 736x1280 native / 720x1280 delivery, 24fps, 294 frames /12.25s, USP8, VAE tiling8, eager/layerwise offload/TORCH_SDPA and DiT INT8 are unchanged from the prior authoritative experiment. Only request num_inference_steps changes to20. PR ON alone enables Video VAE INT8. Published code10bd61c has the identical tested source tree.

Two serial windows on continuously locked physical0-7: main-A1 -> PR OFF -> PR ON -> main-A2; then main-A1 -> PR ON -> PR OFF -> main-A2. Per arm2 excluded warm-up requests and5 formal requests. Preserve all56 outputs and40 formal samples. Request timeout extended to1800s for the longer workload, without altering the measured boundary.

Primary timing only synchronized MiniMaxH3Pipeline.video_vae.decode_latent, maximum of8 ranks per request. Bracketed main = mean of the two main arm means per window. Noise floor=max(1% bracketed main, absolute main arm drift, maximum within-arm sample SD); net saved time must exceed3x floor in BOTH windows. Do not reuse any steps2 timing or PSNR/SSIM. Report any newly activated step-dependent feature from logs; do not force a speed claim if the gate fails.

Fresh all-frame RGB PSNR/SSIM on the same720x1280 ROI, main/OFF and repeated-main identity, repeated-ON identity, captured pre-VAE video/audio latent equality and audio PCM checks. Produce originals, previews below10,000,000bytes, and a video-free evidenceZIP. New results are uploaded under the existing PR result directory in a steps20 subdirectory; previous materials remain history. PR current experiment claims are updated by an append-only superseding report.

The runner blocks on workspace device locks and checks true NPU occupancy before launch. It never stops existing jobs. Own services are released by UID/PID/start-time/process group after each arm. The body/code of protected tests and production code are not modified.
