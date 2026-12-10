# Supplemental resolution and geometry comparison

Frozen candidate: `8c8cbaf63ee446a4aea88c3359789b2040136076`; original baseline: `6159c5029895cd22b531d0516909a7755d042ba5`. Use the previously verified vLLM 0.34 runtime and unchanged source. No production source or existing test changes.

The complete eight-rank lease runs four same-head arms in order: native 256/64 before, 256/16, 288/16, native 256/64 after. Each arm has two output-validated warmups and three formal calls. Both inputs run in every arm:

| Input | Provenance |
| --- | --- |
| 22 frames; W480/H864 | Exact frozen `short22.rgb` pixels from the previous five-case campaign. |
| 294 frames; W768/H1376 | Original 720x1280 reference resized with FFmpeg bilinear scaling to the previously documented 768P shape. Exact RGB bytes and command are in `input-manifest.json`. |

Batch size stays 1. Timing covers synchronized `encode_video` and uses the maximum across ranks; DiT, decoding, model startup, captures and raw-output comparison are excluded from formal timing. Peak allocated memory and all rank samples are retained. Warmup2 captures the active checkpoint tile layout and raw moments, sampled latents and conditioning. Physical overlap can exceed the configured minimum.

The existing 294-frame W704/H1280 encoder comparison is reused separately as the original 720P-reference case. It is not relabeled 768P, and ratios never combine timing windows. Both new resolutions compare the two optional geometries within their own native-before/native-after measurement window.

Geometry changes are lossy. This study measures encoder behavior and component latency, and does not establish generated-video quality acceptance or end-to-end speedup. The existing original-reference PSNR/SSIM/video comparison remains source-bound to its own input. Retain all positive, negative and failed results. Release only the managed job's own resources.
