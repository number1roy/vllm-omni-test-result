# Reproduce PR #10256 final-head validation

Use the pinned source base/head and source/model/harness SHA256 records in freeze.json and timing-freeze*.json. Install the recorded vLLM/Torch/TorchNPU/CANN runtime and provide the external MiniMax-H3 task partitions; weights are not included. inputs/latents.pt is the full frozen T2VA20 decoder input, and inputs/prompt is the original text.

All model options use --additional-config with only video_vae_decode.tile_size, tile_min_overlap and tile_batch_size. Omitted batch retains native scheduling; explicit positive batch enables the NPU scheduler. Geometry changes are lossy. Native fallback retains native groups, including groups above the requested cap.

Correctness: submit run_correctness.sh with8cards under npuq. It compares10native/default/K1/K2/K4/unstacked modes, complete uint8 and FP32 streams, repeated captures, unchanged input and80rankrecords. Submit run_topologies.sh with2cards; its stage_subset.py uses only the assigned lease for1/2card stages and records15rankresults.

Timing and T2VA: submit performance-plan.json as one exclusive16card npuq performance job. The plan uses the assigned8card subset, validates two complete warmups and retains three formal measurements per arm. Allresident/video stages and bothT2VA arms are continuous within that lease. Main uses defaults; candidate uses {"video_vae_decode":{"tile_min_overlap":16,"tile_batch_size":1,"tile_size":256}}. T2VA uses20DiTsteps,seed1101,864x480,24fps,294frames,12.25s and the same model/service settings.

Postprocessing: analyze.py verifies full-output identities; analyze_timing.py reduces slowest-rank resident samples; analyze_media.py geometry/t2va computes all294alignedframes in explicitgbrp channels; analyze_topologies.py records same-topology full-output parity and288/16quality. Previews are separateH264 viewing copies. No cropping/resizing is used for metrics. CPU/platform tests run through run_cpu_host.sh on the nativeNPU host withCPU data and native lifecycle; compare its receipt and exacthead.

Release every owned scheduler job after completion and end the task. Historical successful/failed/cancelled rounds and original PR text remain archived, with original versions and configurations.

Before topology submission, materialize `topology-p1/inputs` and `topology-p2/inputs` from the same `inputs` directory (hard links or byte-identical copies); verify the frozen latent SHA256. A first f283 topology setup attempt omitted these directories and failed before decode; its drained receipt and log are retained as `topologies-attempt1-*` and in the evidence archive. No production source or experiment harness bytes changed for the retry.

Create `ascend-cache/<arm>` for every timing label and for `main` and `pr` before submission. CANN Audio VAE Conv1d compilation requires the exported per-arm path to exist. First final-head performance attempt failed in main warmup because this setup directory was missing; its full logs, completed resident data and drained receipt remain archived, with no final speed claim. The complete plan is rerun after directory provisioning.
