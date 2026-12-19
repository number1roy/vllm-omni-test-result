# Ascend target and memory checks

Resolve SoC, architecture macros, CANN and compiler versions, implementation
family, and actual API overload from the build and runtime dispatch. Check
each affected target separately. Use the shipped headers, target capability
queries and project support matrix to verify version-sensitive limits.

## Capacity, transfer and compute

1. Account for GM workspace separately from each per-core pool (UB, L1,
   L0A/B/C and relevant scratch). Derive the usable budget from the actual
   query and reservations. Count reserved space once. For each pool sum
   aligned, simultaneously allocated regions, including queue slots,
   ping-pong buffers, temporary workspaces and padding. Deduplicate aliases
   only with proof of storage reuse. Non-overlapping variable uses alone do
   not reclaim statically allocated space.
2. Identify units in each DataCopy, DataCopyPad, vector repeat, gather and
   Fixpipe variant. Check source and destination offsets, block lengths, gaps,
   valid lanes and write bounds. For a partial tile check the masked access
   or the padded transfer itself. A later mask cannot repair an earlier
   out-of-bounds load. Derive alignment per engine, address space and API.
3. Check data layout and conversion at every relevant transition. For Cube
   or Catlass verify logical M/N/K versus padded shapes, transpose and stride,
   accumulator initialization, accumulation precision, epilogue scaling,
   quantization parameters, saturation and final writeback. For Vector paths
   check mask restoration, repeat limits, Cast direction and rounding.

## Architecture-specific questions

| Target | What to verify on the actual route |
| --- | --- |
| 910B / A2, 220x | Distinguish physical and usable UB. Check Memory Vector dtype support per instruction, BF16 conversion paths, L1 to L0A/L0B transforms, Fixpipe output alignment and GM handoff for mixed cores. Investigate accidental use of a 950-only MODE 4 or per-AIV flag mapping. |
| 950 / A5, 351x | Check UB after platform and optional reservations, including any SIMT cache. Recheck operand layouts, Reg Vector versus Memory Vector, Fixpipe destinations, AIC/AIV topology and MODE 4 routing. For VF changes check the target compiler's free/static entry requirements, specializations, allowed arguments, register lifetime, mask usage and loop legality. |
| Other or unknown | Resolve the actual target independently. Treat missing evidence as a scoped limitation only where it affects the verdict. |

Do not assume universal UB size, core count, alignment or BF16 support.
For example, when an actual build reports 248 KiB usable, two simultaneously
allocated 120 KiB queue slots and 12 KiB extra scratch require at least
252 KiB. Show that they share a pool, are actually allocated and that the
launch is reachable before reporting a 4 KiB excess. A smaller tile selected
on that target can disprove the issue.
