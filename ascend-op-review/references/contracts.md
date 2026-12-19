# Follow one operator contract end to end

For the changed path, choose the smallest supported example that distinguishes
the old and new behavior. A deleted implementation can still be selected by
an unchanged registration. A deleted registration can be an intentional API
removal. Check compatibility and migration policy before ruling on either.

## Interface, registration and compatibility

- Match the operator name, overload, argument order, defaults, optional values,
  dtype, layout, strides, aliasing, mutability, outputs and error behavior
  across the public schema, binding, shape inference, Fake/Meta and actual
  device implementation. Follow backward and graph capture paths when used.
- Resolve the target dispatch key and fallback. Verify a representative
  registered call reaches the packaged implementation on the supported
  version. A successful CPU fallback or a direct call to a helper can hide
  a broken device registration. Check the stream and device of the actual
  inputs, including non-default streams and asynchronous launches.
- Examine the effect on existing supported callers and saved or compiled
  consumers. For a build-only change, follow flags, generated names, selected
  sources, symbols and package loading to the resulting entry point.

## Inputs, arithmetic and buffers

- Work from the legal input domain. Check rank before indexing, optional
  pointers before use, broadcasting, empty or dynamic dimensions, alignment,
  contiguity, overlapping views and in-place outputs. Locate enforced guards
  on each reachable ingress. Keep validation at a genuinely independent
  boundary. Avoid a new duplicate check behind an enforced invariant.
- Bound products and additions in the type in which each expression executes.
  Check signedness, widening order, narrowing to API fields, element-to-byte
  conversion, ceil division, shifts and zero divisors. For an overflow claim
  supply values accepted by the interface. For example, assigning a 32-bit
  product to a 64-bit destination can still lose information before assignment.
- Derive per-buffer access intervals from offsets, strides, actual transfer
  width, layout padding, vector masks and last active lane. Compare both the
  allocation and the logical region owned by this block. Padding a destination
  never proves that the source has enough readable bytes.

## Host tiling, launch and lifetime

- Reconstruct the split for a full tile, one partial tile and a core with no
  work when reachable. Check that the union covers the required elements and
  that concurrent writers are disjoint or perform a valid reduction. Verify
  any initialization, identity and finalization of split reductions.
- Match the serialized tiling struct, field widths, layout, alignment,
  workspace offsets, block count, launch arguments and key to the consuming
  kernel and compiled variants. Check key transition boundaries and emitted
  TILING_KEY_IS predicates. For an implicit default branch verify the target
  compiler's dispatch rules and the set of keys the host can actually emit.
- Trace allocation, ownership, cleanup and reuse through error exits, parallel
  invocations and asynchronous completion. Check persistent state, scratch
  buffers, captured pointers and cross-stream use. A returned launch does
  not by itself mark completion. Check runtime lifetime guarantees before
  requiring a synchronization or copy.
