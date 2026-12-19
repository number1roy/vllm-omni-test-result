# Prove the handoff before diagnosing a race or hang

For each changed dependency record the buffer slice and iteration, producer,
consumer, completion condition and first reuse. Consider implicit ordering
from the queue or library and any documented device guarantees. Use a
concrete feasible schedule when claiming a hazard.

## Within a core

- For TPipe / TQue, follow allocation, enqueue, dequeue and release through
  the actual ownership transfer. Account for queue depth, warmup, steady
  state and drain. Producer and consumer can operate on different iterations.
  Look for a full queue or reuse before the last read.
- For manual flags, resolve the ordered producer and consumer pipelines,
  HardEvent direction, event allocation, identifier and lifetime. Compare
  Set and Wait counts per path, including skipped work, conditional tails,
  early returns and zero trips. Confirm a wait lacks any valid producer
  before calling it a deadlock.
- In a ring of depth D, check write → read for tile i and last read of i →
  overwrite by i+D. Try D-1, D and D+1 meaningful iterations. Respect the
  actual scope of a PipeBarrier and prove the dependency it covers. Check
  atomic mode transitions and restoration on later writes.

## Between cores

- Separate Vector-only execution from a Cube/Vector handoff. Map physical and
  logical participants, producer visibility, mode, flag routing, count limits
  and consumer reads. Verify per-participant progress and barrier membership
  when blocks have different amounts of work.
- For mixed kernels trace Fixpipe or GM write completion, both AIV consumers
  where applicable and the ack before the producer reuses a slot. For MODE 4
  resolve each side's ID mapping on the target. Check concurrent handshakes
  for collisions, including IDs reserved by other APIs. For collective or
  SHMEM paths verify peer sets, offsets, visibility and completion semantics.
- **CrossCore caveat.** The handbook's 950 checklist and its dedicated
  synchronization discussion disagree about PIPE equality. Compare the API
  contract for the precise release, effective flag mapping and actual
  producer/consumer pipelines. PIPE equality or inequality alone proves
  neither a valid handoff nor a defect.

For example, if only the last partial tile skips Set while a launched
consumer still waits, show a reachable length, the last event's initial
state and why no other signal is available. If both participants skip the
tile, discard that claim. Avoid inserting a global barrier without showing
that every required participant reaches it and that it fixes the hazard.
