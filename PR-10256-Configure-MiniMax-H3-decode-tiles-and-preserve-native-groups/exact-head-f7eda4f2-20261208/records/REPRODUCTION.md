# Reproduce the PR #10256 final-head comparison

The three run receipts and the freeze manifests identify the source, prompt,
seed, Video VAE checkpoint files, complete video/audio latent, and runtime
configuration. Check out the base and candidate SHAs recorded in the manifests.
The source patch applies to the pinned base and the committed candidate tree
is `6e2cef1467366769165275a81a1190792f35db98`.

Use MiniMaxAI/MiniMax-H3 revision
`12253298adb81e36757eabebb81d2ba1c0cc70cc` and its FL2VA partition for
T2VA serving. The resident Video VAE harness used the local Ref2VA copy of the
same decoder. Every decoder source and weight file matches the pinned FL2VA
hashes in the resident manifest. Keep the archived latent and prompt unchanged.

The measured workload uses eight Ascend 910B4-1 devices for the model. The
correctness matrix uses an eight-card lease. The two timing jobs each reserve
all 16 cards and give every stage the same eight assigned cards. Source the
Ascend environment and use the TorchNPU/vLLM versions from the receipts and
runtime preflight log. Adjust the recorded checkout, interpreter, model and
scheduler paths for the reproducing machine. Refresh source and harness hashes
after updating those absolute locations.

1. Run the affected H3 VAE/offload regression files and environment inventory
   tests listed in the CPU log. Load the pinned `pytest-mock` fixture plugin.
2. Run the seven cases in `configurations.json` through
   `run_correctness.sh`. Save all rank records and verify `analysis.json`.
   The saved complete native/K2/K4 FP32 tensors are ordered BCTHW.
3. Submit `timing-plan.json` as one exclusive performance job. Each stage
   validates two full scheduler warmups. The resident formal process also
   warms twice and records three synchronized samples per rank. Run
   `analyze_timing.py` and `analyze_media.py geometry` on the completed receipt.
4. Submit `t2va-plan.json` as one exclusive performance job. The main and
   candidate start with the same serving configuration. Each formal process
   runs two complete warmups and three measured HTTP requests. Run
   `analyze_media.py t2va` on the completed receipt for stage timing and
   decoded RGB quality. Keep the responses with their original audio tracks.

Raw RGB files use frame-height-width-channel order, `uint8`, 864×480,
24 fps, and 294 frames. The compressed preview MP4s are for viewing.
The stage reports use the raw saved RGB for quality metrics. The HTTP
comparison uses the videos returned by the application.
