# Evaluate validation for the changed operator

Use these checks only after the operator qualifies. A test change alone does
not activate the specialist. Test evidence can expose an implementation
defect, a lost regression check, or a gap. Distinguish the three.

## Bind tests to production

- Match revision, build options, device, loaded binary, registration and
  execution path. Verify that tests reach the changed branch through the
  intended entry point. A mock, direct helper call, unintended fallback or
  stale extension can bypass it. Identify a change that would make a sound
  regression test fail and inspect whether the actual assertion catches it.
- Prefer inputs bracketing the changed boundary. For tile size T, try
  T-1, T and T+1 when legal. Add non-contiguous layouts, unsupported
  combinations, empty work, last core, key transitions or multi-output
  paths only when relevant. Explain what distinct regression each adds.
- For MindIE-SD operator changes, use the installed ascend-op-testing
  references for applicable project acceptance criteria when available.
  Preserve existing tests and thresholds. Its development steps and defaults
  do not govern framework callers or other repositories. Missing a particular
  tool or an optional handbook scenario alone is no finding.

## Numeric evidence

- Trace input generation, scaling, casts, accumulation, rounding, quantization
  and writeback per output. Compare the reference with the actual arguments
  and production math. A golden that calls the same faulty implementation or
  clips errors away cannot establish correctness. Verify NaN, Inf, signed
  zero and degenerate norms where supported and consequential.
- A small CPU reference can isolate an arithmetic change. For production
  shapes verify an equivalent trusted implementation and its known error.
  Apply per-output criteria from the supported contract. Preserve exact checks
  for pure copies when required. Aggregate similarity can hide a corrupted
  lane. Numerical tolerance, repeatability with fixed inputs, bitwise identity
  and end-to-end equivalence answer different questions.
- For approximate math such as rsqrt, check the valid range, epsilon,
  expected accuracy and boundary observations. For instability, control the
  inputs, mask, seed, stream, reduction order and allocator state. A changed
  hash alone does not prove a race. Seek a repeatable location or a feasible
  schedule. Do not prescribe universal thresholds, distributions or counts.

## Performance evidence

- Compare equivalent work on the same target, dtype, layout, shape, flags
  and path. Check warmup, synchronization, independent repetitions, dispersion,
  cache policy, contention and reporting statistic. Inspect raw evidence for
  the claim. Separate experiment results from author claims and static risks.
- Match the measurement boundary. A single kernel duration from msprof op
  cannot by itself establish an end-to-end gain. Layer timing must include
  the relevant preprocessing, transfers, launches and postprocessing on both
  paths. Exclude accidental extra validation from the timed workload and
  distinguish simulation from on-board measurements.
- For repeated copies or casts, show the prior value is still resident,
  valid and accessible. For barriers, identify the last reader and next
  writer. For block size, Scalar round trips, GetValue, unrolling or ICache
  pressure, verify target behavior and tradeoffs. Consider a controlled
  comparison. Neither a pipeline utilization ratio nor fewer source lines
  alone establishes a speedup.
