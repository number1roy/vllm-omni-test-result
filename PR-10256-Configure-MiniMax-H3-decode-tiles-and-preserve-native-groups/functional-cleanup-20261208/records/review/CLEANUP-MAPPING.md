# Cleanup evidence mapping

| Candidate | Replacement / proof | Current state |
|---|---|---|
| Unstacked callable reference_batch_size branch | All runtime/test callers pass integer batches; stacked output projection uses its own group callback helper | Removed |
| Intermediate native-stack pool | Sole subclass now owns setup, plan and native fallback; planner matrix and Gloo regression retained | Flattened |
| chunk_batch/max_chunks_per_wave | No consumer; balanced planner removed the diagnostic immediately | Removed |
| Scheduler-owned padding property | Public entry points capture the native padded tensor; 4 new real temporal-loop affine/padding/storage tests passed; missing-hook fallback retained | Removed after specific test approval |
| Two test-only padding cases | Real temporal-loop tests plus existing lifetime, keyword, fallback and recovery tests | Approved and removed |
| Bound-method identity assertions | Existing execution, complete output and schedule assertions retained | Approved and removed |
| Flattened tile-multiset equality | Exact complete-group membership and order equality already implies it | Approved and removed |
| Old decode benchmark and mock suite | New executable complete-latent native/K4 verification, config and per-rank records | Pending NPU pre-deletion verification |
| Historical native-group report | New report will carry final-head complete outputs, timing and videos; historical artifacts preserved | Pending replacement/conflict check |
| Precision comparator | Existing signed-zero test and recipe consume it | Retained |
| 240-case planner matrix, diagnostics and K1 boundaries | Distinct rank/capacity/no-gain contracts or experimental consumers | Retained |

CPU environment preflight initially lacked fixture plugins and then selected visible NPU hardware. The dedicated CPU runner disables the optional accelerator package for this process, retains strict repository checks and supports spawned Gloo children. Existing test fixtures and code are unchanged. All 358 focused pre-cleanup cases have successful evidence: 356 in the initial run and 2 distributed cases in the corrected launcher run.
