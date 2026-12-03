# PR #10256 review repair evidence — 2026-12-03

This version verifies the public review notes and the latest `z=` and redundant-normalization comments. The local repair is rebased onto upstream main `eefb7c58`; pre-repair head is `1ec5e0d7`, original remote PR head remains `bcfb578d`.

The factory, both public decode entries and native preparation ownership are repaired locally. Nine new CPU regressions pass. The existing suite plus the initial regressions has 323 passes and three protected old preparation assertions awaiting explicit permission to update. **Final acceptance and code push are pending; this is a local repair candidate.**

Paired 8×910B4-1 and single-rank decoder checks use the fixed T2VA20 latent. Full FP32 tensors, raw RGB and every native chunk are bit-exact across before/after and native/K4 modes. Active normalization calls decrease from 2 to 1; T86 full padding allocations decrease from 2 to 1. No OOM or new speed claim is made.

- [Review findings, repairs and validation report](report.md)
- [Core evidence ZIP, no video files](pr10256-review-repair-core-evidence.zip): source, patch, original input/prompt, scripts, all-rank records, comparisons and retained failed attempt.
- [Labeled preview video, 544,669 bytes](pr10256-repair-T87-preview.mp4)
- [Complete pr10256-T86-pad1-raw-float.zip output archive](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10256-review-repair-20261203-3df769d5/pr10256-T86-pad1-raw-float.zip) — 894,441,309 bytes, SHA256 `a7b78b8b8126dce470c01f925da70334fbbb46030c8021a5e21101fc940b256f`.
- [Complete pr10256-T87-raw-float.zip output archive](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr10256-review-repair-20261203-3df769d5/pr10256-T87-raw-float.zip) — 906,291,671 bytes, SHA256 `193c38b8b455d47ae99e930de0c704531d937da39e03136e641be650182bacf2`.
- [Artifact and source identity manifest](manifest.json)

Complete byte-identical floating outputs are deduplicated into one canonical archive per input case after direct byte comparison; the core comparison records every original alias. T86 and the single-rank case are explicit fixed latent crops. The preview passes full local H.264 decoding; GitHub browser playback has not been verified.

![Rebased before repair and after repair](preview-first-frame.png)
