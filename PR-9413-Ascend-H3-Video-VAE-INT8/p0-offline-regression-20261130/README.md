# PR #9413: offline CPU regression repair

Published source: `0ac9694fe2a40bdf2472d5bccc97302409b65fe2`, based on `f775673cc5969c4beb6606cd994d9d37dff0c019`.

The repair adds the pytest `tmp_path` fixture and uses `model=str(tmp_path)` in `test_decoder_constructor_routes_vae_quantization_and_legacy_residency`. It preserves the original four parameter combinations and every assertion, mock and production source file.

| Environment | Decoder model-path cases | Model-path config cases | Passed | Failed / skipped |
| --- | ---: | ---: | ---: | ---: |
| HF_HUB_OFFLINE=0, TRANSFORMERS_OFFLINE=0 | 12 | 5 | 17 | 0 / 0 |
| HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1 | 12 | 5 | 17 | 0 / 0 |

These are 17 distinct CPU/mock cases executed under each environment. The same test IDs are present in both JUnit XML files. Validation uses Python 3.12.13, torch 2.10.0+cpu and the pinned vLLM 0.34.0 source from the nightly validation bundle.

`invariance.json` binds the tested source and diff hashes to the published commit. AST comparison of the complete test module confirms that only the approved fixture and input change. Ruff lint/format and diff checks passed. No new NPU experiment or inference performance/quality claim is made. Existing 20-step evidence retains its original source pins.

The InferMatrixCopilot Direct completion gate returned complete with no new findings. The advisory score for this two-line repair is 100/100 over 70 applicable weight points; it is not a new score for the full historical PR.

Files: `regression-0.log`, `regression-1.log`, matching `.xml` files, `regression-summary.json` and `invariance.json`.
