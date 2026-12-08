# Publication-target compatibility at 618418b2

The experimental baseline and merge-base remain `33e717a65fca182645ba992587ee393cb7fea4ec`; the tested and published candidate remains `48acaa5413c7d721dded3fb2c74daca04be8c20e`. All current CPU/NPU outputs and measurements belong to those revisions.

The independent review checked the first publication-target advance to `5167974e7f9ed945420a11324c6fa8f731958f65`: six TTS benchmark and Hy-SimulMT paths, with no H3/common configuration interaction. That review and its score are preserved without modification.

A subsequent live API refresh reports target `618418b2343a05a1484dc13382868f3d4ace36a1`. The complete comparison from 5167974e contains one commit, `[Bugfix] Avoid fixed default noise for Ming-Image edits (#11849)`, and exactly two changed files:

- `recipes/inclusionAI/Ming-Image.md`: explain fresh edit noise and change the example edit seed from 42 to 43.
- `vllm_omni/deploy/ming_image.yaml`: remove the Ming-Image deployment's fixed default seed.

The root reviewer inspected both complete patches in `main-516-to-618.json`. Neither changes Python code, the H3 deployment, decoder, CLI, review rubric, tested harness, or any of the fifteen outgoing PR paths. H3 requests use their explicit seed 1101. No interaction requiring source changes or new H3 experiments was identified. The local code95/full97 scores remain supported by the same tested source and evidence; this additional compatibility check is performed by the root reviewer, not attributed to the independent reviewer.

This check does not relabel the experimental baseline as 618418b2 and does not claim that the candidate was rebased or benchmarked against that later target. No source, test or experimental result was changed during the check.
