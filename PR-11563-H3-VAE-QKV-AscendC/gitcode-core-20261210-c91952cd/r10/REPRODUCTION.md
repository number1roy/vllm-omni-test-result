# Independent main baseline and memory controls

Frozen main ea294163 and candidate a4079938 are imported in separate eight-rank processes under one16-card lease. Both reuse the same model, input, software and native decoder configuration; candidate disables bothFIA/QKV through its actual constructor flags. Each process validates two complete internal warmups before samples. The ordered comparison is baseA1/disabledB1/disabledB2/baseA2, with4 measured samples per arm-process. The complete ABBA plan itself has two business-validated warmups before formal.

The separate current-head memory stage measures native/FIA/QKV on the same decoder, records every rank's maximum allocated/reserved memory and host time, and validates actual path counts and complete output hashes. It adds no new PR source changes. Full outputs from main and candidate-disabled are retained in the formalABBA phase and compared with canonical native precision arrays.

Memory interpretation: allocated values are per-arm high-water marks after reset. The current-stack reserved values reflect a sequential warmed allocator process (native→FIA→QKV), since cache is retained; they are not isolated reserved-memory deltas. Base/disabled use distinct processes and separate allocator states.
