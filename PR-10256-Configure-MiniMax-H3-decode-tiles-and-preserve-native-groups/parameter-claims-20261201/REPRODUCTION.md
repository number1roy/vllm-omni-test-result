# PR #10256: reproducing the T2VA20 decoder evidence

The input is a captured complete T2VA latent, generated with 20 DiT steps, seed 1101 and the published balloon prompt. Replaying the frozen decoder input does not rerun DiT. Generation provenance remains in `input-provenance.json` and the original `steps20` archive.

## Package layout and integrity

The small evidence ZIP includes `inputs/latents.pt` once, exact experimental code, tests, source/model signatures, all rank records and per-frame quality. It contains no videos, raw RGB or decoded FP32 output payloads. `tensor-index.json` maps 13 logical FP32 outputs to seven unique complete archives; `media-index.json` maps the corresponding viewing/precision video material. Download those artifacts separately.

```bash
unzip pr10256-parameter-claims-evidence.zip -d replay
cd replay
sha256sum -c SHA256SUMS
```

The outer repository `SHA256SUMS` verifies the downloaded ZIP and previews. The ZIP's `SHA256SUMS` verifies its inner files. Original absolute paths and process identities in the retained logs describe the actual run; use a new directory for replay and preserve the original evidence.

## External dependencies

The measured source is `b5cc9852776b8019988f0bf9ef672698ff18c1b7`. Fetch that exact commit, rather than assuming the current PR head or main is identical:

```bash
mkdir -p runtime
git clone https://github.com/number1roy/vllm-omni.git runtime/source
git -C runtime/source fetch origin b5cc9852776b8019988f0bf9ef672698ff18c1b7
git -C runtime/source checkout --detach b5cc9852776b8019988f0bf9ef672698ff18c1b7
```

Weights are not bundled. The recorded FL2VA checkpoint is `/opt/tiger/models/minimax-h3-whole/FL2VA`, with the native Video VAE source/weights described in `freeze.json`. `model-code/` supplies the small native Python/config files for audit; it does not replace the required checkpoint. Verify their recorded hashes before replay.

The runtime is Python 3.12, vLLM 0.34.0 at `62d4bc3c7e33b1b6c906e233e6af2d3506c482ca`, vLLM-Ascend at `19c063b5471f90e158e163d27c2e0cc54af1700e`, torch 2.10.0+cpu, torch_npu 2.10.0.post7, CANN/ATB 9.3 and driver 25.5. The historical runtime root is `/tmp/h3-omni-nightly.BDf1yq/bundle/rootfs`; the captured environment loader is included as `environment/nightly_env.sh`. The native checkpoint and the runtime must be provisioned separately.

On another machine, relocate only dependency paths in a fresh copy of `env.sh`/`freeze.json`, set `ROOTFS` to the equivalent prepared runtime, and record the resulting replay configuration. The original `env.sh` sources the historical absolute environment-loader path; point that line at the supplied `environment/nightly_env.sh`. Update absolute checkpoint keys in `freeze.json` only if the verified checkpoint was relocated. Keep the original package and its hashes intact as evidence; record any relocation separately. The experiment is not advertised as compatible with arbitrary package versions or devices.

## CPU capture checks

With the recorded torch runtime available, run:

```bash
python3 -m pytest -q test_measurement.py test_diagnostics.py test_precision_capture.py
```

The retained result is ten passes. The capture tests include a signed-zero negative control and a missing-tail negative control. Existing test files were copied unchanged; `validation/` contains the test and code fingerprints.

## NPU decoder replay

Use eight idle Ascend 910B4-1 cards, physical 0–7, with exclusive device leases. The driver utility must be available at the recorded `/usr/local/sbin/npu-smi` path, or relocate that path explicitly in a fresh replay copy. Do not stop another user's jobs to obtain cards.

Create fresh output/cache directories, then run the primary five configurations:

```bash
mkdir -p logs outputs hf ascend-cache ascend-process-logs
python3 run_window.py
```

`run_window.py` leases both recorded lock families, checks source hashes and device occupancy, and launches each configuration in `configurations.json`. Each has one excluded full-shape warmup, three synchronized hot calls, two separate precision captures, and diagnostics outside timing. Timings use the maximum rank per call. A conditional A/B/A extension runs if the predeclared separation or drift conditions require it; the retained run did not trigger it.

Set up the one/two-rank replay roots with shared complete input and measured source:

```bash
for world in 1 2; do
  mkdir -p "historical-compat/world-$world/inputs" "historical-compat/world-$world/runtime"
  mkdir -p "historical-compat/world-$world/logs" "historical-compat/world-$world/outputs"
  ln -s ../../../inputs/latents.pt "historical-compat/world-$world/inputs/latents.pt"
  ln -s ../../../runtime/source "historical-compat/world-$world/runtime/source"
done
PYTHONPATH="$PWD" python3 historical-compat/run_compat.py
```

The archived world-specific `freeze.json` and `configurations.json` define default, equivalent JSON, batch JSON and geometry JSON. Relocate their dependency paths consistently when replaying elsewhere. P1/P2 batch cases use native fallback and are not evidence of active packing or cross-topology bit equality. All launcher ownership/exit records are retained. Release only the processes and resources created by the replay.

## Full precision and video checks

Each unique FP32 archive contains a complete `video-float.pt` tensor of shape `[1,3,294,480,864]`, dtype FP32. Use `tensor-index.json` for the archive SHA256 and the tensor's raw-byte SHA256; serialized file hashes and raw-tensor hashes are different identities. The complete raw FP32 payload contains 1,463,132,160 bytes.

For a downloaded tensor, verify its raw bytes with a torch version compatible with the archive:

```python
import hashlib
from pathlib import Path
import torch

tensor = torch.load(Path("video-float.pt"), map_location="cpu", weights_only=False)
assert tensor.shape == (1, 3, 294, 480, 864)
assert tensor.dtype == torch.float32
raw = tensor.contiguous().view(torch.uint8).numpy()
print(hashlib.sha256(memoryview(raw)).hexdigest())
```

Comparisons must use uint8 views of FP32 storage or byte hashes, so signed zero is distinguished. The retained `precision_capture.py` additionally binds chunk order, full output shape and RGB identity. Repeated logical outputs can legitimately share one complete archive.

The lossless masters use H.264 RGB lossless encoding; `deliverable/lossless-integrity.json` and `historical-media-integrity.json` verify that their decoded RGB hashes equal the actual raw outputs. To recover metric input:

```bash
ffmpeg -i native-default-lossless.mp4 -pix_fmt rgb24 -f rawvideo native-default.rgb
```

Compare all 294 aligned frames at 864×480 using explicit RGB/gbrp channels, without crop, resizing, frame selection or preview files. The complete per-frame PSNR/SSIM logs and summary JSON are under `quality/`. Seven small H.264 YUV420 previews are lossy viewing copies below 10 MB; they are not precision metric inputs.

## Evidence scope

K2/K4 bit equality applies at matching 256/16 geometry within the measured model/shape/dtype/P8 envelope. Geometry changes are lossy. The timing claim covers resident Video VAE decode in the measured window; no whole-inference, cross-shape, long-term or cross-chunk stable speedup is claimed. The earlier modified-input 30-case fixture campaign remains an engineering audit and was not relabeled as this complete-input T2VA20 replay.
