# DSL and generated kernels

Follow the source that determines the executable kernel. For a generator
change compare emitted code, launch values and reachable specializations
where available. Treat debug output or cached binaries from another build
as separate evidence.

## Triton and Triton-Ascend

- Reconstruct grid, program IDs, block indices, loop step and number of
  programs. Check coverage with fewer work items than programs, a partial
  final block and a non-divisible persistent loop. Show any duplicate writes
  or missed output indices. Excess programs alone do not prove a bug.
- Trace pointer expressions in their actual integer width. Verify strides,
  broadcast axes, gather indices, contiguity promises, load and store masks,
  and the fill value for masked reductions. A select after a load does not
  guard the load. For max over negative inputs, padding with zero can change
  the result even with a correctly masked store.
- Compare constexpr arguments, specialization and cache keys with runtime
  attributes. Inspect each reachable autotune variant affected by the change.
  Check reduction dtype and identity, dot shapes, admissible layouts,
  accumulator type, empty masks and the output cast.
- On Ascend, verify the actual lowering of dot and vector operations,
  alignment, scratch and temporary pressure, any fallback and the effect of
  scheduler knobs in the selected compiler. Estimate live tiles including
  intermediate casts and buffering, then check compiler evidence before
  asserting a spill, a fallback or a resource failure.

## TileLang, PyPTO and other generated code

Follow partitioning, layout transforms, block binding and predicates into
the generated code or documented lowering. Verify the relationship between
logical slices and physical memory, pipeline stages, scratch reuse and
inserted barriers. Missing source-level fences can be covered by the
compiler. A compiler-inserted copy, scalar path or layout transform needs
target evidence before attributing a performance loss.
