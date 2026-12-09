# Independent main control and current-head peak memory

Omni base `ea2941630adf462f69211c8e1f440ef07421057f` and candidate `a407993833e5237794235edcbe4717b440e092f0` were imported in separate eight-rank processes. Both used the fixed original latent, the official checkpoint, Ascend 910B4-1, CANN 9.0.1, torch 2.10.0, torch-npu 2.10.0.post7 and vLLM 0.34.0. The enclosing plan held one 16-card exclusive lease, with eight active ranks. Every stage completed two validated full warmups before formal measurement; each arm also retained two internal full warmups.

One independent ABBA group ran base A1 / candidate-disabled B1 / candidate-disabled B2 / base A2, with four formal observations per process. Each observation is the maximum synchronized host time across eight ranks. Main mean: 3.592617510 s; candidate with both FIA and QKV disabled: 3.595742667 s; observed candidate-minus-main: 3.125157 ms (0.086988%). The four paired positions share these four processes. They are not four independent ABBA groups, and this run neither establishes nor excludes a statistical regression. No previous window's A/A floor is reused.

All four processes have identical allocated peaks (15890767872 bytes) and reserved peaks (16619929600 bytes). All eight complete FP32/RGB storages were read back, hashed and compared in 16 MiB byte blocks. They match the canonical native SDPA outputs and each other bitwise, covering 7,315,660,800 raw bytes. RGB capture is channel-last `[1,294,864,480,3]`; FP32 capture is `[1,3,294,864,480]`.

The separate current-head memory stage runs native, FIA-only and FIA+AscendC QKV sequentially on one decoder. These results cover per-arm allocated high-water marks after resetting peak counters. Reserved values are the footprint of the sequential warmed allocator, since cache is retained; they do not measure isolated reserved-memory deltas. Sequential timing observations are retained in RESULTS.json without a new paired speedup claim.

| Current-head arm | Peak allocated (GiB) | Sequential peak reserved (GiB) |
| --- | ---: | ---: |
| native | 14.799431 | 15.478516 |
| fia | 14.799431 | 15.478516 |
| qkv | 14.799431 | 15.478516 |

All 672 rank records validate source identity, full output hashes, memory fields and actual forward/FIA/QKV counts. Each QKV decode executes 612 deep fusions per rank with zero fallbacks; each native decode executes zero fusions. The complete-output receipt and raw rank logs accompany this report.

The current Python wheel overlays the current MindIE-SD Python sources on unchanged native build inputs. The device object remains `0cc112d5d466b7947691ac80e92aec0c6b461de7179f9102ff9ed36411759db2`; this run does not claim a fresh CANN compilation. R5's paired FIA/QKV and r8 comparisons, earlier failed timing gates and the historical December 5 results retain their original source attribution. R10 closes independent-main parity and peak-memory evidence only.

The first CPU readback verifier incorrectly expected channel-first RGB. It failed on the RGB layout assertion before comparison; the corrected verifier uses quantize_chunk's channel-last layout. Both versions and logs remain retained. The source and NPU experiment were unchanged.
