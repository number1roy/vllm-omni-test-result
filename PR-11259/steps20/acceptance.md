# PR11259 20-step rerun

The one-step service timing and forty-step quality experiments share the same source, prompt, input reference video, seed1101, 736x1280 output, 294frames/24fps/12.25s, Ref2VA checkpoint, FLASH_ATTN, USP8 and DLO. This fresh run uses20 steps, main -> PR288/16 -> main, one warm-up+three formal requests per arm; all12 outputs are retained. Component-only encoder cases (original/480p2s/768p5s) are rerun unchanged because they do not execute DiT. Their input tensors are preserved. Fresh service encode timings and 20-step pair PSNR/SSIM are computed separately; no old1/40-step timing or output is relabeled.

Future assets go under PR11259/steps20, with video-free evidence/tensor ZIPs and separate originals/previews <10MB. Source module parity to the published head is rechecked. Existing Arnold and other tasks are not stopped; only this run's own services are cleaned after their PID/start identity is checked.
