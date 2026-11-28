# PR #9413 — [Hardware][Ascend] Add online INT8 for MiniMax H3 Video VAE

PR: https://github.com/vllm-project/vllm-omni/pull/9413

Source commit: [10bd61c809487e8fc4269ee0cb6467c2241ced8b](https://github.com/number1roy/vllm-omni/commit/10bd61c809487e8fc4269ee0cb6467c2241ced8b), with code tree identical to the frozen NPU-tested implementation.

## Downloads

- [Evidence ZIP, without video files](pr9413-step2-evidence.zip): complete reports, inputs, launch configs, raw per-request/per-rank timing, per-frame quality logs, source fingerprints, regression records and reproduction scripts. The prior one-warm-up run that did not meet the stable gate is retained in the ZIP.
- Compressed previews, **each below 10,000,000 bytes**, 720 × 1280, 294 frames at 24 fps (12.25 s), with stereo audio: [main](main-preview-720x1280.mp4), [PR ON](pr-on-preview-720x1280.mp4), [PR OFF](pr-off-preview-720x1280.mp4).
- Original, unmodified service outputs for numerical reproduction, stored separately from the ZIP: [main](originals/main-native-736x1280.mp4), [PR ON](originals/pr-on-native-736x1280.mp4), [PR OFF](originals/pr-off-native-736x1280.mp4). These originals are 736 × 1280; apply the same center crop `crop=720:1280:8:0` for the reported quality metrics.
- [Raw VAE timing CSV](vae-samples.csv), [full service summary](service-summary.json), [quality and identity records](quality.json), [preview conversion manifest](preview-manifest.json), [file checksums](SHA256SUMS).

Previews have been recompressed for viewing. **Do not recompute the reported PSNR/SSIM from previews**; use the original files and crop above. No video content file is included in the evidence ZIP.

## Measured setting

Text-only FL2VA / T2VA; prompt `Two red balloons float up past a brick building at dawn.` Seed 42, **2 DiT steps**, USP8/ring1/text TP8/VAE tile8, eager, layerwise offload, TORCH_SDPA. Same DiT INT8 in all arms; only PR ON enables online Video VAE INT8. Eight Ascend 910B4-1 on physical 0–7; CANN 9.3.0, vLLM 0.34.0, torch_npu 2.10.0.post7.

Two serial windows with opposite ON/OFF ordering and main controls before/after; **2 warm-ups + 5 formal requests per arm**, 56 HTTP 200 responses / 40 formal samples.

| Window | Bracketed main (s) | PR ON (s) | Reduction | Speedup | 3× floor (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| W1 | 7.283142 | 6.927990 | 4.88% | 1.0513× | 0.218494 |
| W2 | 7.216744 | 6.937583 | 3.87% | 1.0402× | 0.216502 |

The claim is limited to synchronized `video_vae.decode_latent` (maximum of eight matching rank durations) after two explicit warm-ups. Outer decoder placement, DiT, audio decode, MP4 encoding and delivery are excluded. No end-to-end speedup is claimed.

INT8 is **lossy**: all-frame RGB PSNR **40.635171 dB**, mean RGB SSIM **0.949396**. Main repeats and OFF remain byte-identical; audio PCM and captured pre-VAE latents match. Each ON rank installs 144 decoder Linear replacements. These relative metrics do not certify overall two-step generation quality; the main video itself is blurry.

Files are stored without newline normalization. The original timing CSV uses CRLF; its bytes and checksum are preserved.
