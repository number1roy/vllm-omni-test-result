# Review-fix validation at main 69dc175 / PR 114b74f (2026-12-03)

Purpose: supply the complete service output that the 2026-12-03 review found missing for the post-split head (Claim evidence 0/3), and confirm the P2/P3/scale fixes do not change generated output.

Arms (serial, cards 8-15 held for the whole run): main `69dc1756fe5a43c1d64493659517985b0ae9698f`; PR `114b74f7abc30025b32b40c5293ba2bfaa2f825b` OFF; PR ON. One cold 20-step T2VA request per arm: prompt `Two red balloons float up past a brick building at dawn.`, seed 42, 294 frames, 24 fps, 12.25 s, native 736x1280, crop 720x1280 for comparison. Only PR ON enables Video VAE INT8.

Acceptance: every arm HTTP 200 with decodable video/audio; main/OFF latents and pixels identical; ON differs from main; PSNR/SSIM computed on the original MP4s before preview encoding. Cold latency is not a performance sample; the stable decode speedup remains bound to the earlier 40-formal-decode component replay. INT8 is lossy.
