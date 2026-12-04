# PR #11587 RGB follow-up: final independent review

Local head: `f8341553f0bb4c5207be815fe69aca4b9adfd139`. Pre-RGB baseline: `38f185ad2ae749c5f3d2ffc372fc7e17b0eadbed`.

Final score: **93/100** (>=90 gate met). P0: none. P1: none. P2: the appended table lacked comparison identity and a reproduction entry; closed in draft v3 and confirmed by the reviewer. The score remained 93.

| Dimension | Weight | Rating |
| --- | ---: | ---: |
| Scope and intent | 15 | 3/3 |
| Correctness and safety | 25 | 3/3 |
| Validation | 20 | 2/3 |
| Claim evidence | 30 | 3/3 |
| Simplicity | 10 | 3/3 |

Weighted: 280/300 -> 93.33 -> 93.

Primary scope (NPU MP4 consumer): window 1 5.80% (10.71 ms, lower99 6.48 ms, r=6), window 2 4.88% (8.87 ms, lower99 7.74 ms, r=6), window 3 4.82% (8.68 ms, lower99 6.83 ms, r=3); all 8/8 positive blocks, null-neutral, above matched-r floor. Whole-VAE resident/offload scopes are descriptive only and show no stable speedup. CPU three-window stability gate is false; no CPU speedup claim.

Accuracy/cleanup: 1,332 consumer MP4s match the CPU uint8 oracle; 360 native MP4s byte-identical; 18 full tensor files bitwise; audio hash equal; resident/offload witnesses; final cleanup in timer; workers exited; leases released.

Unverified: remote CI, CUDA runtime combinations, actual GitHub rendering. This is an advisory review, not merge approval.
