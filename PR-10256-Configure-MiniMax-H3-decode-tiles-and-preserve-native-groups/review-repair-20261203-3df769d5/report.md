# PR #10256 review verification and local repair

## Frozen revisions

- PR head: `bcfb578da8e447818569ebce4ec0b63d9bb34e32`
- Latest main fetched for this round: `eefb7c582be888232da1923e8312a7e4ea8caa7e`
- Rebased before repair: `1ec5e0d7ca45ff684f3c0d0cd1fb3702b2b57e9c` (seven commits replayed, no conflicts)
- Repair: unstaged local diff, isolated source; original remote PR has not been changed.

## Findings and dispositions

| Source | Finding | Verification | Repair |
|---|---|---|---|
| Public review notes | Shared file-backed factory leaks video_vae_decode into encoder-only construction | Source and executed factory regression | Encoder-only call explicitly overrides decode_tiling=None |
| Public notes + latest r4782296411 | Wrapped streaming no longer accepts z= | Rebased pre-fix keyword regression fails | Separate entry wrappers preserve latent= and z=; shared dispatch retained |
| Public review notes | Replaced projection fallback holds a full helper-owned padding tensor | Pre-fix allocation regression fails | Scheduler plans padding arithmetically; native temporal owner materializes it |
| Latest r4782296421 | Active packing denormalizes a full latent a second time | Pre-fix total-call regression fails | First native clip supplies a view of the same prepared storage |
| Public notes, synchronized-cost counterexample | Equal-wave schedule compares maximum cumulative load instead of each wave's rank maximum | Four ranks, ten tiles, three chunks, K4 reproduces native 9 vs candidate 10 synchronized tile costs | Sum per-wave rank maxima; reject this no-gain plan |

The earlier resolved NPU installation gate, replaced-projection fallback and request-local method restoration remain. No OOM was observed or claimed. The memory finding concerns extra preparation allocation and lifetime.

## CPU validation

All five original new regressions fail against the rebased pre-fix version. After repair they pass. Four additional public-entry tests run the production temporal helper with multiple batches/channels and padded/unaligned lengths, verify exact returned bytes and native storage reuse; all pass. Full existing three-file suite plus initial regressions: 323 passed, 3 failed. The remaining failures are the protected tests that require one-total-normalization and preparation-ownership updates, not silently modified. Ruff passes on the changed implementation and new test file.

Protected test changes are pending explicit permission, in accordance with code-change-protocol. This artifact is a repair candidate and evidence record, not a completed acceptance claim.

## NPU validation

Frozen T2VA20 latent file: SHA256 ad2c2a9b3d78c4e7acbeb2738c9c348f2ec5d9dc11fc3490021b0fff7289c549. Video tensor SHA256 d0393005b059bbaabbe90b07226e9f8574f0550099a07cc38b2b732dbe550fdf; shape [1,24,87,30,54]. Decoder geometry 256/16, K4. No new DiT synthesis. The T86 padding edge and single-rank 256x256/T12 case are fixed crops of the same latent and are labeled module-validation derivatives.

The corrected NPU attempt completed all paired before/after native/packing modes, with two repeats each for both complete and streaming public decode. Complete retained FP32 tensors were loaded and compared byte-for-byte; raw RGB files were also compared byte-for-byte. Every recorded native chunk identity matches. All ranks agree on preparation counts.

| Case | Ranks | Output shape | FP32 / RGB / chunks |
|---|---:|---|---|
| T87 | 8 | [1, 3, 294, 480, 864] | bit-exact across all four before/after/native/packed modes |
| T86-pad1 | 8 | [1, 3, 290, 480, 864] | bit-exact across all four before/after/native/packed modes |
| single-crop-T12 | 1 | [1, 3, 39, 256, 256] | bit-exact across all four before/after/native/packed modes |

Active packing denormalization count is 2 before repair and 1 after repair for both public entries. T86 full padding allocation count is 2 before repair and 1 after; after repair the scheduler's complete prepared view shares the first native clip's storage, stride and offset. No OOM or end-to-end speedup is claimed.

First attempt and the comparison launch missing its isolated PYTHONPATH are retained as experiment-tool failures; successful corrected commands/results are recorded separately. All owned NPU launchers exited 0 after the corrected run; device-release snapshots confirm cards 8–15 idle. The original failed attempt's launchers also exited and released their devices.

The labeled preview is 544,669 bytes, H.264/yuv420p, 1,728×480, 24 fps, 12.25 seconds. Full decoding and first-frame visual inspection pass. Browser playback on GitHub has not been verified.


## Acceptance status

Source fixes and new regressions are complete locally; NPU parity/allocation evidence passes. Existing test adjustment authorization is still pending, so the complete code-change-protocol gate and final acceptance score are withheld. The candidate has not been committed or pushed to PR #10256. Public evidence publication does not change the PR code, body or review threads.
