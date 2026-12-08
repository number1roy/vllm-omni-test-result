# PR #10256 final InferMatrixCopilot Direct review

| Item | Value |
| --- | --- |
| Tested main | `a129b75a1d9c9f84b7b8dfae538ed01d07f1859f` |
| Tested PR head | `f7eda4f24d5a3e58b61dcb507810813b01d84829` |
| Direct completion result | Complete, no missing checks |
| Local advisory code score | **95/100** |
| Local advisory code and evidence score | **97/100** |

| Dimension | Rating | Supporting evidence |
| --- | ---: | --- |
| Scope | 3/3 | The two Video VAE decoder construction paths use the stage-local decoder options. The confirmation limited this round to the benchmark explanation and recipe evidence. |
| Correctness | 3/3 | Exact-head CPU and eight-rank NPU tests cover the native and packed paths, full uint8 and streaming FP32 equality, K1 fallback, and configuration precedence. |
| Validation | 3/3 | 687 passed and 17 platform-gated skips. Ruff and repository mypy checks passed. All six scheduler phases in the completed T2VA comparison passed command and output validation. |
| Claim evidence | 3/3 | The local review opened the complete media and verified the artifact hashes and raw rank records. Both separate geometry comparisons and the T2VA arm outputs are backed by the pinned full frames. |
| Simplicity | 2/3 | The explanation after the existing lint directive was removed. The live benchmark still duplicates its phase-label expression. |

The weighted total is 96.67 before rounding. The locally graded evidence
binds the scoped workload and both revisions. The GitHub advisory review
and thread state are tracked separately.

- Dong's request for exact-head native/K2/K4 outputs is backed by 56
  correctness and 168 timing rank records, full FP32 and RGB artifacts,
  SHA-256 values, and a versioned report.
- Amy's request for measured evidence on the rebased head is backed by the
  same outputs. The unstacked K1 case returns the native fallback and
  matches its native reference bytewise. The existing CPU regression
  covers the grid with fewer tiles than ranks.
- The full-request comparison records 1.767× Video VAE and 1.021× HTTP for
  this sample window. Geometry loss is measured over all 294 paired RGB
  frames. Positive, negative, and terminated attempts remain archived locally.
