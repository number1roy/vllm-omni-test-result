# Independent 32-block confirmation

Frozen before launch. R3's8-block window remains inconclusive:mean5.258ms,
floor3.527ms,7/8 positive and99% interval[-1.736,12.252]ms. It is not relabeled.
Its small effect and uncertainty justify increasing sample size with unchanged
source and binaries, rather than introducing more kernel complexity.

Use the exact R3 package, frozen r8/candidate source on Omni main7e33b860 and
MindIE devb4544d3, same model and captured480p inputs. One eight-rank resident
model, same physical group throughout this new window,600-second resource polls,
at least8 idle/unreserved devices and both local lease conventions.

Schedule:3 excluded warmups per mode;5 OFF controls;32 A/A four-call blocks;
32 ABBA blocks(r8,candidate,candidate,r8);5 OFF controls;two complete FP32/RGB
precision runs per mode. Hashing is identical in calibration and formal requests
and outside timing. Profiler is outside this experiment. Prior35 NPU cases and
same-source final fallback cases already passed; no unchanged tests are rerun.

Acceptance requires mean gain above max(abs(AAmean),3*AAstdev/sqrt32), positive
lower99% paired Student-t endpoint(df31,multiplier2.744041919), and at least24/32
positive paired gains. The one-sided binomial probability for24/32 or stronger
is0.00350018, slightly stricter than8/8's0.00390625. The statistical significance
requirement is retained while using more data to reduce sampling uncertainty.

All raw records and six complete FP32/RGB tensors remain. Failure remains a
negative/inconclusive result; do not repeat until a favorable sample appears.
Further work requires a new justified source or measurement hypothesis. These
are video decoder component results, not HTTP E2E or other topology claims.
No remote writes or pushes; later authorized PR changes are append-only.
