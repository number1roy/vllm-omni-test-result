# Independent evidence-package verification

**Archive integrity, actual members and complete data mappings pass. One bounded reproduction-documentation issue is confirmed and remains pending the parent's public clarification/offline Git-identity proof.** The original ZIP was not modified.

Archive: `benchmark/pr10256-final-rebase-vae20-sn4tmz9d/publication/assets/pr10256-ad3db26b-evidence.zip`.
Size: **339,502,905 bytes**. SHA256: **622a316229df1ef845e1cad68708fddcd650bad9f6a7143a122ebecc71fe3366**.
Source H: `ad3db26b3126ab39a12d513bfe148711a87a70ae`; baseline B: `e4e622cce2afa3e0821f7b794f62ee14575198f1`.

| Checked archive content | Independent result |
| --- | --- |
| Complete archive | **2517 actual members** fully read with CRC validation; **2516 manifested members** match every declared SHA256 and uncompressed size. The manifest itself is the remaining member. No duplicate, absolute or parent-traversal member names. |
| Source patches/freeze | Both actual patch bodies match the two frozen Git commit diffs, a6bcad99 and ad3db26b. Patch From/Signed-off identities match the approved source. All **19 source-freeze file hashes** match H's Git blobs; source tree, H/B and two-commit chain are retained. |
| Actual run metadata | All **16 arms / 80 requests** have the expected H/B, model/label, original request settings, success result/header and eight-rank timing/decoder metadata. Captures for all arms are present. |
| Actual latent PT members | Exactly **16 video-latent.pt members**; each file hash matches its capture. Nested tensor storage bytes match canonical latent-value hashes and the two recorded sizes, 13,530,240 or 33,675,264 bytes. They are input tensors, not model weights. |
| Raw/media mappings | **48 raw references / 80 original MP4 references**, with **10 unique raw payloads / 5 unique MP4 payloads**, match their capture/request metadata. Source head, shape and dtype are correct per original path, including aliased B/H data. |
| Raw layout | Correct **contiguous [B,C,F,H,W]** metadata. FP32 callbacks populate temporal slices within channel planes; callback arrays are not concatenated linearly. External gzip parts are concatenated before decompression, as explicitly recorded. |
| Original methods | All **15 reproduce/*.py or *.sh files** match the producer's original method bytes. Source/model/runtime dependencies and media/raw payloads are explicitly external. |
| Runtime/build provenance | CMakeCache/compile_commands plus the actual Torch213 runtime preflight are archived. The preflight records Torch 2.13.0+cpu, Torch-NPU 2.13.0, ABI true, Ascend910B4-1 and successful RF finite-tensor/shape validation. Source archive identities are recorded in source-evidence/SOURCE-ARTIFACTS.json. |
| CPU/local CI/NPU evidence | H-bound 2480-pass CPU, original local CI receipts, detailed independent audits and 90-point advisory review are present. Both scheduler completion receipts retain **84+28 phases**, all command exits 0, **60+20 request validation exits 0**, success/drain/engine-drain/guardian-drain. |
| Exclusions | No actual encoded MP4, raw RGB/FP32 video, safetensors/ckpt/GGUF/ONNX weight payload or symbolic-link member is present. Model-weight path/hash strings in manifests remain metadata. Source archives and isolated runtime are separate release assets by design. |

The audit examined actual ZIP content rather than the producer's summary alone. It did not re-run code, CPU tests, NPU experiments or full raw-video analysis. It did not extract over source/data or change any original artifact. The initial audit script queried guardian_drained in engine-result.json and failed; that original tool output is retained. The field belongs to final completion.json, and the corrected audit independently passed against that original schema. This was an auditor-script lookup error, not archive corruption.

## Confirmed bounded reproduction issue

The root README says to run `reproduce/analyze.py --jobs ...`, but that unchanged script sets `ROOT = Path(__file__).resolve().parent` and immediately reads `ROOT/experiment.json`. The ZIP contains root `experiment.json`, not `reproduce/experiment.json`. Its runs/ and analysis/ inputs likewise live at the packet root. The literal documented path therefore cannot execute against the archive layout as written. The parent independently confirmed the v1 import/preflight failure.

Preserve the original ZIP and method bytes. A minimal public clarification should first copy or link reproduce/*.py and *.sh into the packet root, then invoke root analyze.py and the other original methods from the correct layout. No flag, geometry, seed, warmup or noise gate should be changed.

The original setup also verifies Git HEAD/status. Source git-archive trees alone do not provide .git identity. The parent has approved a separate minimal source-git-metadata archive and a restore proof for exact H/B, tree, clean status and two-commit identity. That proof was not yet supplied to this audit. External model provisioning must also respect the original MODEL-MANIFEST resolved-path/size/mtime gate or rebind only after verifying the original hashes; the gate must not be disabled.

Disposition: **pending public REPRODUCE-CLARIFICATIONS.md plus the separate offline Git metadata/restore proof**, while original ZIP, scripts, results and source remain immutable. This is a reproduction instruction/context issue, not a missing NPU output or an invalidated performance result.

## Remaining boundaries

The initial SOURCE-FREEZE code-only 93/pending-evidence snapshot is historical and is retained alongside the final local advisory 90 report. The archive correctly preserves the final review's open upstream CI/A3/scope/publication gates; it does not declare all CI or complete acceptance passed.

Public download/hash verification and actual GitHub image/video playback are owned by the parent and were not performed here. External source/runtime assets and raw gzip streams/MP4s are referenced rather than included in this metadata ZIP; their remote payload checks remain separate. New Git-metadata contents and restore proof will receive a later bounded audit when supplied.

Detailed proof: ARCHIVE-CONTENT-VERIFICATION.json and retained operation-output packets in this directory. No source, old tests, original ZIP/data, branch, PR or external comment was modified.
