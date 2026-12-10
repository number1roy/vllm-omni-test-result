# PR #10256 current-head decoder evidence

Source `7598c53ff0317f0d2311a8afd5af66bf57b6169d` against `ea2941630adf462f69211c8e1f440ef07421057f`. CPU: 678 passed / 17 platform skips; NPU: 80 correctness records, 15 P1/P2 records and 192 resident-timing records. These are fresh measurements after the temporary-binding refactor. Full raw FP32/RGB outputs are versioned release assets, with exact source/config/rank records in `records/`. The original campaign failed after all 24 decode phases because its T2VA prompt was missing; the original failed receipt is retained and only the completed decode phases are used.

[Raw output release](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10256-7598c53f-raw-20261210). 480P T2VA and 768P 288/16/K4 are separate ongoing jobs; this component archive does not claim their completion or final PR acceptance.
