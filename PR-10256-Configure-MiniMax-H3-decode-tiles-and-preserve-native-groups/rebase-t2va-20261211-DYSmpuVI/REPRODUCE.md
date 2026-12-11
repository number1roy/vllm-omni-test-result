# Reproducing the frozen-head T2VA campaign

Source head: `d2499d56cdfa9c3b72f62215a97ba2c97c9919c8`; baseline: `da604a88d672aaa3694ebf9d9c0a221c5e32bc1a`. The source bundle preserves exact commit objects and author/committer metadata. Fetch baseline from upstream, then fetch the bundle's `HEAD` into a local branch. Applying the mbox is an alternative that reproduces the changes but need not preserve the commit SHA.

```bash
git fetch https://github.com/vllm-project/vllm-omni.git da604a88d672aaa3694ebf9d9c0a221c5e32bc1a
git fetch /path/to/final-source.bundle HEAD:refs/heads/pr10256-final
git worktree add /path/to/head pr10256-final
git worktree add --detach /path/to/main da604a88d672aaa3694ebf9d9c0a221c5e32bc1a
```

Use Torch 2.13.0+cpu, torch-npu 2.13.0, vLLM core `9d86a6a39254f81fc16a0d45b6c1c4c6162f9d27`, Ascend `d74134525104d95262a61d1970d44152cb2c281a`, CANN 9.0.1 and driver 25.5.0. The core was built using its empty backend; the adapter is a Python-only build with custom kernels disabled. `api_compat.py` exports the exact upstream moved class; it does not create an alternative implementation. `API-COMPAT.md` records this inherited runtime mismatch.

Update only local paths in the copied experiment configuration, launcher and scripts when moving machines. Keep source/model identities, prompt bytes, 20 steps, seed, frame count, shapes, geometry, stacking, parallel topology and ordering unchanged. Model files must match `MODEL-MANIFEST.json`. The initial machine uses the prompt under `benchmark/PR#10265-t2va/prompt`; its SHA256 is `ad2af8da559544d60be38557af4956aea4f446d92ae4b36c261accf77317bd4c`. All actual request payloads are retained.

Submit each complete comparison group with the shared scheduler under one eight-card medium-priority lease. Setup, two full validated warmups, three formal requests and service teardown are in the same plan. On this machine, the 480P occupation estimate is 8000 seconds with an 11500-second runtime bound; the 768P estimate should include the larger canvas, all four stages and cleanup. Never run request stages against an unmanaged resident service.

```bash
npuq submit --agent YOUR_AGENT --task pr10256-rebase-t2va --priority medium --kind performance --cards 8 --purpose 'Frozen-head 480P complete T2VA comparison' --estimated-seconds 8000 --max-run-seconds 11500 --cwd /path/to/head --plan /path/to/plan-480p.json
npuq submit --agent YOUR_AGENT --task pr10256-rebase-t2va --priority medium --kind performance --cards 8 --purpose 'Frozen-head 768P complete T2VA comparison' --estimated-seconds 8000 --max-run-seconds 14400 --cwd /path/to/head --plan /path/to/plan-768p.json
```

Warmup2 captures an additional complete native decode and FP32 chunk decode of the first arm's canonical T2VA latent. Formal runs do not perform those extra passes. Full native bytes and all floating-point bytes are compared across all 294 frames. VAE timing takes the maximum stage duration over eight rank records. The stable-speedup gate requires separated formal ranges and saving greater than three times the larger range. Negative results and gate failures are retained.

After both jobs finish and release cards, run the analyzer with the two successful job IDs, then generate the report and paired full-resolution frames:

```bash
python analyze.py --jobs JOB_480P JOB_768P
python make_report.py
python make_contact_sheets.py
```

The analyzer requires all three formal outputs per arm, verifies actual video and raw-output SHA256 values, and measures all-frame pre-codec and delivered PSNR/SSIM plus complete decoded audio PCM parity. The report requires exactly all 16 configured arms. Per-request validation checks 294 frames, 24 fps, complete video/audio decode, canvas, stereo 32 kHz audio, start/duration alignment and exactly eight rank metadata files. Preserve both successful job receipts and earlier failed attempts.

## Evidence snapshot layout

The snapshot root contains `experiment.json`, `MODEL-MANIFEST.json`, `analyze.py`, `make_report.py` and `make_contact_sheets.py`. Original successful run directories are under `runs/`. The offline commands above can run from the snapshot root without NPU imports; their new derived outputs are written under `analysis/`, preserving the supplied root report and original runs. NPU launcher/capture scripts and plans are under `reproduce/`. Copy those scripts into a new experiment directory and update local path references before starting fresh NPU jobs. Keep the pinned source/model identities and experiment parameters unchanged.
