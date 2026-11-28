# PR #11259 — MiniMax H3 reference-video VAE encode evidence

[Source PR: Schedule MiniMax H3 video VAE encoder tiles across clips and ranks](https://github.com/vllm-project/vllm-omni/pull/11259)

Published implementation: `639e8f632fbc84f132d02e24ff8d50ed50959374`, rebased on `f171117291cd40e2d5f877069520cdb8583deb26`. The geometry measurements used the frozen baseline `0480acbacd55ce1659ee3b024608acf9663810e6` and local candidate `9ecd95a84549d65f9041107282e606546981892c` with the namespace patch. The relevant encoding/input-processing modules were verified byte-identical to the published implementation. Measurement records retain their actual revisions.

## Evidence archive

[Download records, scripts and manifests: PR11259-evidence.zip](PR11259-evidence.zip)

- [Tensor payload archive 1: PR11259-tensors-01.zip](PR11259-tensors-01.zip)
- [Tensor payload archive 2: PR11259-tensors-02.zip](PR11259-tensors-02.zip)

The evidence set contains reports, exact request/launch configuration, runtime and stage logs, raw per-rank timing and tile schedules, original conditioning/latent/moments tensors, source patches/snapshots, frame-level PSNR/SSIM records, and local regression/publication checks. All ZIPs contain **no video files**, model weights or runtime/compiler caches. Reference MP4s and generated videos are separate files below. Regenerable pixel-frame caches are omitted; their signatures and preparation scripts are retained.

Tensor payloads are deduplicated by the SHA-256 of the complete `.npy` file. `evidence-manifest.json` maps every original experiment path to its unchanged payload, size and hash; the per-rank JSON records also retain raw tensor-value hashes. The complete tensor evidence exceeds GitHub's single-file limit, so payloads are provided in two independent ZIPs. Extract the records ZIP and both tensor ZIPs into the same folder, then restore the original logical paths:

```python
import json
import os
from pathlib import Path

root = Path("extracted-evidence")
manifest = json.loads((root / "evidence-manifest.json").read_text())
for name, entry in manifest["tensor_paths"].items():
    destination = root / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    os.link(root / entry["payload"], destination)
```

The reproduction scripts preserve the original execution paths and pinned software. Recreate those paths or adjust model/source/runtime paths for the local environment. The reference input files below reproduce the corresponding frozen frame inputs through the recorded preparation commands. The historical batching probes generate their uint8 input from the recorded NumPy seed. Model checkpoints must be supplied separately.

## Compressed previews

These previews are derived from the **40-step** Ref2VA comparison, seed 1101, 294 frames at 24 fps, 12.25 seconds. Encode batch size is 1; geometry is 256/64 versus 288/16; decoder settings remain unchanged. Each preview is below 10,000,000 bytes. Individual previews retain audio; the labeled side-by-side preview is silent and scaled for viewing.

- [Baseline, main 256/64 preview](ref2va-main-256-64-preview.mp4)
- [Candidate, PR 288/16 preview](ref2va-pr-288-16-preview.mp4)
- [Synchronized side-by-side preview, main left / PR right](ref2va-side-by-side-preview.mp4)

[![Matched-frame comparison: main on top, PR below](ref2va-contact-sheet.jpg)](ref2va-side-by-side-preview.mp4)

## Original videos and inputs

The full-resolution originals below are the evidence used for the reported metrics. They are larger than the compressed previews and are outside the ZIP.

- [40-step baseline original](originals/ref2va-main-256-64.mp4)
- [40-step candidate original](originals/ref2va-pr-288-16.mp4)
- [One-step service baseline output](originals/dit1-main.mp4)
- [One-step service candidate output](originals/dit1-pr-288-16.mp4)
- [Exact user-supplied reference video](inputs/reference-input.mp4)
- [Reference video for the namespace parity probe](inputs/namespace-parity-reference.mp4)

All repeated outputs within each one-step arm had identical file hashes, so one original per arm represents those responses. One-step outputs are execution/timing evidence only, not visual-quality results.

## Measured results

| Video-only encode measurement | Baseline control | PR 288/16 | Speedup |
| --- | ---: | ---: | ---: |
| 704×1280, 294 frames, second window | 15.308030 s | 9.838038 s | 1.556× |
| 480×864, 48 frames | 1.275751 s | 0.816360 s | 1.563× |
| 768×1376, 120 frames | 5.965956 s | 3.832002 s | 1.557× |
| One-step service, video-only encode | 15.623508 s | 10.082688 s | 1.550× |

Component arms use two warmups and three timed repeats; the main controls bracket the candidate and the same-PR 256/64 attribution control. Each repeat uses the slowest synchronized rank. The service uses main → candidate → main, one warmup and three timed requests per arm. All twelve requests succeeded with verified 294-frame output. Original-input ratios reproduced at 1.561×/1.556× across two windows/card groups. The tested platform is eight Ascend 910B4-1 devices with driver 25.5.0, CANN 9.3.0 and torch_npu 2.10.0.post7.

Geometry tuning is **lossy and opt-in**: conditioning changes. The 40-step original MP4 pair measures **PSNR 40.439381 dB, SSIM 0.984474**, using all 294 aligned decoded native YUV frames, audio excluded. These metrics are computed on the original videos, not the compressed previews. No general quality-acceptance or stable end-to-end speedup is claimed.

The archive includes the inherited mypy finding in the prior PR test and preserves the actual validation limits. The invalid first minimum-validation setup is documented and excluded from accepted measurements. No existing tests were altered to hide failures.

## Integrity

`SHA256SUMS` and `artifact-manifest.json` give the size and SHA-256 of every published artifact. The archive passed a full ZIP CRC check and was checked for absence of video entries; previews and original video identities were independently verified before publication.
