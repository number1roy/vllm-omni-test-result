# PR #11587: RGB buffer follow-up evidence (2026-12-04)

[Draft PR](https://github.com/vllm-project/vllm-omni/pull/11587): borrow packed RGB storage in the chunked MP4 encoder when the row stride is positive and the pixel/channel strides are `(3, 1)`; other layouts keep the copying constructor. Both optimization booleans remain default-off.

Head: `f8341553f0bb4c5207be815fe69aca4b9adfd139`
Pre-RGB baseline: `38f185ad2ae749c5f3d2ffc372fc7e17b0eadbed`
Final independent advisory score: **93/100** (>=90 gate met); P0/P1 none; P2 closed.

## Primary result (NPU MP4 consumer component)

| Window | Positive blocks | A (s) | B (s) | Saved (ms) | Reduction | Paired 99% lower (ms) | r |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8/8 | 0.184667 | 0.173962 | 10.71 | 5.80% | 6.48 | 6 |
| 2 | 8/8 | 0.181731 | 0.172859 | 8.87 | 4.88% | 7.74 | 6 |
| 3 | 8/8 | 0.180220 | 0.171541 | 8.68 | 4.82% | 6.83 | 3 |

All three windows pass the preregistered gate: every formal block favors the borrowed-buffer arm, the paired 99% one-sided lower bound is positive, the effect exceeds the matched-r null floor, and the null 99% band contains zero. This is a component-level result for frame quantization, D2H, encode/mux, final cleanup and sync; it is not an end-to-end or full-generation claim.

## Accuracy and cleanup

- 1,332 NPU consumer MP4s match the CPU uint8 oracle byte-for-byte.
- 360 native MP4s are byte-identical.
- 18 full pre-quantization tensor files are bitwise identical; audio hashes match.
- Resident/offload witnesses are present; final cleanup is inside the timer; all workers exited; all window leases were released.

## Limits

- Whole-VAE resident/offload scopes are fixed-r1 descriptive supplements and show no stable speedup (0.03-0.18%, intervals crossing zero).
- The CPU three-window stability gate is false; no CPU speedup claim.
- Remote CI, CUDA runtime combinations and actual GitHub rendering remain unverified.

## Archive contents

- [Metadata package](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-rgb-multiwindow-20261204-f834155/metadata.zip): verification JSON, manifests, preregistration clarifications, logs, per-window receipts, PR draft, final review.
- [Window 1 raw evidence](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-rgb-multiwindow-20261204-f834155/window-01.zip), [Window 2](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-rgb-multiwindow-20261204-f834155/window-02.zip), [Window 3](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-rgb-multiwindow-20261204-f834155/window-03.zip): all raw MP4s, precision tensors, logs and receipts for each window.
- Representative media: [consumer baseline](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-rgb-multiwindow-20261204-f834155/consumer-baseline-A.mp4), [consumer candidate](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-rgb-multiwindow-20261204-f834155/consumer-candidate-B.mp4), [native baseline](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-rgb-multiwindow-20261204-f834155/native-baseline-A.mp4), [native candidate](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-rgb-multiwindow-20261204-f834155/native-candidate-B.mp4).
- [Tree metadata directory](https://github.com/number1roy/vllm-omni-test-result/tree/main/PR-11587-H3-MP4-output-overlap/20261204-rgb-multiwindow).

The raw ZIPs are Release assets because the repository tree enforces a 100 MB per-file limit; the tree keeps the verification, manifests, logs, draft, review and representative media.
