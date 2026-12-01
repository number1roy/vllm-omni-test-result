# PR #10256 review-fix revalidation

Scope: local fix head `bcfb578da8e447818569ebce4ec0b63d9bb34e32`, revalidated on the same frozen input and eight-card window as the original `b5cc9852` measurement.

This package contains metadata, logs, scripts and per-rank JSON only. It contains no videos, images, raw RGB, decoded FP32 payloads, model weights or source checkout. The generated output uses the T2VA balloon prompt (`Two red balloons float up past a brick building at dawn.`); no human-face or Samoyed media is included.

- Input: complete latent `[1,24,87,30,54]` FP32, SHA256 `ad2c2a9b3d78c4e7acbeb2738c9c348f2ec5d9dc11fc3490021b0fff7289c549`, reused from the original parameter-claims package.
- Five arms: native-default, native-overlap, native-tile-size, batch-2, batch-4.
- FP32/RGB hashes match the `b5cc9852` baseline; timing deltas are within ±0.6%.
- `timing-result.json` contains the per-arm hot samples and geometry comparisons.
- `freeze.json` binds the source files, input, model files and configurations used for this run.
- `outputs/*/precision-*.json` and `outputs/*/rank-*.json` are the per-arm precision and rank records; raw tensors are not included.

The original evidence package remains at `number1roy/vllm-omni-test-result` commit `171ce52288d083189e45561fc817c7f07df08449`, directory `PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201`.
