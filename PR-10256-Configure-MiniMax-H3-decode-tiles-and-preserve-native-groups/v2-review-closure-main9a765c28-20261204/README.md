# PR #10256: v2 review closure validation

Accepted code: `846d6bc45a4d499bc1ed5659beeb283a7f1e1f93`, rebased onto `main@9a765c28066fdca3f96f6e7bc2a9a3f756dfbc21`. The eight earlier PR commits are unchanged in the rebase range-diff.

The NPU run executed runtime source `7368434b400bbbbff326b20c674e449f8097004a`. The seven runtime files have the same SHA256 at both commits; the later commit changes tests only (type annotations, stand-in completeness, docstrings). See `final-source-binding.json`.

This round closes seven findings from the v2 review note and two remote review threads:

- Cross-chunk scheduling is installed only for the native video decoder. LiteVAE and replacement decoders are excluded even with the environment opt-in.
- `video_vae_decode.cross_chunk` is a boolean. An explicit value overrides `H3_VIDEO_DECODER_CROSS_CHUNK`; an omitted field keeps the environment fallback, which defaults to off. A non-boolean value is rejected before any geometry changes.
- Streaming decode replaces the pool's input with the native padded tensor and releases the pre-padding reference before the context suspends.
- An unstacked single-tile plan keeps native execution when it reduces neither the round count nor the maximum rank tile load.
- The benchmark selects its device from `LOCAL_RANK`, releases saved video pixels before the audio stage, and rejects an empty formal sample count before device setup.
- A tautological plan assertion was replaced by a test of the projection groups the scheduler really passes.

Validation: 393 affected CPU cases pass. Ruff, mypy 1.11.1 and the other repository pre-commit gates pass on the changed files.

NPU correctness: seven configurations on eight Ascend 910B4-1 cards, 56 complete rank records, using the complete fixed T2VA20 latent. Every arm reproduces the published canonical FP32 hashes for the 256/16 geometry. No timing or speed claim is made.

Independent review of the final head: no blocking findings, advisory score 87/100 before publication.
