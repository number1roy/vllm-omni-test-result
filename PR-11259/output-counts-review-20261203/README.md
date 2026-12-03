# PR #11259: review-note follow-up and output-count validation

Reviewed note: [PR-11259.md at d43f84ee085c2c4c5b043890d77c2ed4c677e91c](https://github.com/number1roy/vllm-omni-test-result/blob/d43f84ee085c2c4c5b043890d77c2ed4c677e91c/pr-review-notes/PR-11259.md). Baseline source: `6160f04039247b1e1ece7631eabf74569024456e`. Fix: `172c6fa52030d9fb9a7746265b3e78262fd33ca0`.

The note correctly reports no demonstrated regression on the official checkpoint's normal batch-only path. Its fourth item identifies a malformed-producer boundary: a working rank that omits a required result can have zeros substituted during tensor gathering. The follow-up preserves this distinction; the failure injection does not establish that the official checkpoint produces partial outputs.

| Review item | Verification and disposition |
| --- | --- |
| P1: device metadata / source-rank selection | Already repaired at the baseline. Matching Gloo metadata and group-local-to-global source mapping retained. Existing real subgroup regression passed. |
| P2: padded-tail / singleton recipe | Already repaired at the baseline. Temporal clips are not merged with their neighbors; spatial tiles within these windows can still be batched. |
| P3: CLS leading-dimension restoration | The reported trigger is unsupported. Native tile aggregation preserves sample-batch × clip-count. The official encoder does not emit the optional CLS field. |
| Output-count boundary | Confirmed by real three-rank Gloo fault injection and repaired in the existing all-rank validity handshake. Missing/extra moments or CLS and unexpected CLS on an idle rank now cause every participant to raise before tensor gathering. |

## Minimal implementation

The expected local count comes from the same round-robin task assignment: `len(range(group_rank, tile_count * clip_count, group_size))`. Moments must have that count. CLS must have that count when the shared header advertises CLS, and zero otherwise. These predicates join the existing Gloo MIN reduction; there is no new collective, configuration, tensor computation or decoder change. Legitimately idle ranks still participate with empty outputs.

The production diff is seven lines: five additions and two replacements. One separate regression module was added. Existing tests and the deferred local recipe changes were not edited or committed with this fix.

## Validation

- New real three-rank Gloo regression: failed on the baseline because the expected ValueError was not raised; passed after the fix.
- Existing tiling/boundary tests plus the new test: **13 passed** with `-m 'core_model and cpu' --run-level core_model`. This includes nonzero global subgroup source, idle ranks, layout disagreement, and exception restoration.
- Pinned Ruff 0.14.10, format, repository mypy-3.10 hook (mypy 1.11.1), test marks, SPDX, forbidden-import and device-API gates passed. The mypy hook excludes diffusion model trees by existing repository policy and checks the new test file.
- Real four-card Ascend 910B4, HCCL tensor group and matching Gloo CPU group, real Ref2VA encoder weights, batch 4 and 256/64 geometry: **normal52** (52×512×512 input) and **small52_idle** (52×256×256 input) have byte-identical FP32 moments, sampled latents and conditioning before/after the guard. All four ranks and two repeats per arm agree after one warmup. The same original helper is compiled against the live module's shared ContextVars for the baseline; only the changed helper is swapped.
- Real HCCL/Gloo fault calls with missing moments or CLS are rejected on all four ranks. All experiment-owned processes and card leases were released.
- The previous four raw tensor pairs, including original294, were also rechecked against their frozen hashes; all match. These are provenance checks of previous outputs, not new generation runs.

No DiT, decode or new E2E/stable-performance experiment is claimed. The new NPU run is bound to the exact helper SHA256 `e1e2bdcc8fccfe89d5f0f86e61453657cd6b3c5e5374302f2d4c05d91da45c8b`, which matches the fix commit. Existing generation and quality evidence retains its original revisions and scope.

Direct review completed without actionable findings. Host advisory scores using the Direct workflow were **90/100 for code** and **93/100 including evidence**; wider hardware/topology and new full-stage generation remain outside this bounded validation. The original reviewer note and its 72/100 reference score are preserved unchanged.

## Reproduce

Use a compatible Linux repository test environment with PyTorch, vLLM, pytest and pytest-asyncio. Run from the source checkout:

```bash
python -m pytest -q tests/diffusion/models/minimax_h3/test_reference_encode_output_counts.py
python -m pytest -q -m 'core_model and cpu' --run-level core_model tests/diffusion/models/minimax_h3/test_vae_encode_tiling.py tests/diffusion/models/minimax_h3/test_reference_video_tile_boundaries.py tests/diffusion/models/minimax_h3/test_reference_encode_output_counts.py
```

The [video-free evidence ZIP](evidence.zip) contains the original note, source bindings, failure/pass logs, static-gate logs, Direct receipts, numerical raw pairs, NPU per-rank results and scripts. It contains no weights or videos. For NPU replay, obtain the fix checkout as `npu/source/`, provide the recorded real checkpoint and frozen pixel file, then run `bash npu/run.sh`. The baseline helper, launch environment and configuration are included. The original pixel file can be reproduced from the [unchanged reference and original preprocessing records](https://github.com/number1roy/vllm-omni-test-result/tree/baa14eaea9af3d41e6edb19406cff4f8f7bc46d7/PR-11259/batch-only-20261201).
