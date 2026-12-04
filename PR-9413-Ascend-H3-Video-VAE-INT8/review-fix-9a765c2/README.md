# PR #9413: review fixes and 20-step T2VA service output at main 9a765c2

Published head `ed3a83bddc967c85f0915816cf1442e64a57e0db`, based on main `9a765c28066fdca3f96f6e7bc2a9a3f756dfbc21`. The PR is 15 files, all INT8-scoped. This directory is a new, versioned evidence set; earlier directories are unchanged.

## What changed in this round

| Finding (2026-12-03 notes) | Fix | Commit |
| --- | --- | --- |
| P2: replaced FP32 Linears survived until the installer returned | Install plans keep only parent and leaf; each source is resolved at conversion time, so a replaced Linear is released before the next layer converts. Structural, alias and shape prechecks still run before any replacement | `4690a77` |
| P3: a registered state-dict save pre-hook was silently dropped | `_state_dict_pre_hooks` is rejected like the other registered hooks | `4690a77` |
| Redundancy: `weight_scale` registered as a `None` placeholder | Placeholder removed; post-load creates the scale by name and bias registers afterward. Key order and values unchanged | `114b74f` |
| Redundancy: outer VAE kept a second `_int8_report` copy | Write-only attribute and its self-referential test assertion removed; the decoder keeps the report for idempotent re-entry | `dd475e8` |

Two regression tests were added and no existing test was modified: `test_installer_releases_replaced_source_weights_before_later_layers_convert` (live source weights before each conversion: 8,7,6,5,4,3,2,1; previously 8 throughout) and `test_state_dict_pre_hook_is_rejected_before_any_conversion`. Focused regression: 161 passed; 2 loader setup errors are the known offline Hugging Face fixture.

## Service output

Three cold 20-step T2VA requests on 8x Ascend 910B4-1. Prompt `Two red balloons float up past a brick building at dawn.`, seed 42, 294 frames at 24 fps / 12.25 s, native 736x1280, crop 720x1280 for comparison. Only PR ON enables Video VAE INT8. The run was executed at `114b74f`; `dd475e8` and the rebase to `9a765c2` change no executed code path (a removed write-only assignment and a clean rebase), so the outputs map to the published head.

Cards were taken only when at least 8 of 0-15 were idle (`npu-poll.log`); no other job was preempted. main and PR OFF ran on cards 8-15, PR ON on cards 0,3-9.

| Arm | Source | HTTP | Bytes | MP4 SHA256 | Latents vs main |
| --- | --- | ---: | ---: | --- | --- |
| main | `69dc175` | 200 | 29,748,003 | `3d92ab73d2567b25804483942d7a6a22f982ffe63fb411ba76bcae8291c2e4f0` | reference |
| PR OFF | `114b74f` | 200 | 29,748,003 | `3d92ab73d2567b25804483942d7a6a22f982ffe63fb411ba76bcae8291c2e4f0` | video and audio bitwise identical |
| PR ON | `114b74f` | 200 | 29,810,903 | `3d3e986982fb1a8b02877fb67bb35f3bda6da9ec087973f156441e098b560de6` | pre-VAE latents bitwise identical; decoded output differs |

| Comparison (original MP4s, 294 frames, crop 720x1280) | RGB PSNR (dB) | RGB SSIM | Minimum frame SSIM | Zero-based frame |
| --- | ---: | ---: | ---: | ---: |
| main vs PR ON | 39.193475 | 0.963656 | 0.955367 | 120 |
| main vs PR OFF | inf | 1.000000 | 1.000000 | 0 |

These match the earlier 20-step measurement at `853d07f`, as expected: the fixes change object lifecycle and hook rejection, not numerics. INT8 is lossy. Cold request latency is not a performance sample; the stable VAE decode speedup remains bound to the earlier 40-formal-decode component replay. No end-to-end speedup is claimed.

## Files

- `quality.json`, `metrics/`: PSNR/SSIM totals and per-frame logs.
- `latent-parity.json`: bitwise latent comparison across arms.
- `service/<arm>/`: request, launch, response metadata, exit code, NPU occupancy before/after, the original MP4 and a preview below 10 MB.
- `service/shared-fixed-latents.pt`: the generated latents; identical across all three arms, stored once.
- `npu-poll.log`, `arms-exit.json`: card polling and arm exit status.
- `pr9413-review-fix.patch`: full main-to-head diff.
- `SHA256SUMS`: checksums of every file.

Model weights and the CANN/Python runtime are external dependencies. The videos are generated model outputs; previews add a further lossy encoding and are not used for the metrics.
