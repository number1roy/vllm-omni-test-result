# Retained earlier attempts

Final source head is `d2499d56cdfa9c3b72f62215a97ba2c97c9919c8`. All final measurement groups restart from their beginning; partial earlier groups are excluded from performance and quality comparisons. No original result was deleted.

Earlier runtime preflight identified incompatible old vLLM 0.34 APIs, Torch 2.10 versus vLLM 0.35 opaque classes, and an Ascend adapter/core API mismatch. Private Torch/NPU 2.13 and the adapter's verified core pin resolve the pairing. Restoring full core tag history fixes the shallow-build development version. The inherited moved AsyncIntermediateTensors class is re-exported exactly, identically for baseline and head. Runtime preflight receipts and logs remain in this task's directory.

Earlier full T2VA attempts found a missing ASCEND_CACHE_PATH directory and a race between HTTP completion and eight-rank metadata file visibility. The experiment harness now creates cache/log directories and waits at most 30 seconds for all eight memory records, retaining the strict count assertion. The complete 480P comparison group was restarted. These fixes affect the new harness only; the frozen source and existing tests remain unchanged.

Benchmark attempt snapshots are under `benchmark/pr10256-rebase-t2va-20261211-DYSmpuVI/attempts/`:

- `npuq-9854af07cb5e4527b7169b51e3cde46f`
- `npuq-f8bb20d5a00e4f0a96f0a53ce85f3aea-harness`
- `npuq-b73c42f97acb4953bf2dbf93bb21f41e-harness`
- `npuq-8fa2d4a4a78446e5b9ac8fb952e210fc`
- `npuq-13747363c029470082c03171c453fe00-harness`

Actual negative formal results, baseline drift and failed noise gates in successful groups are retained in the final analysis rather than classified as harness failures.
