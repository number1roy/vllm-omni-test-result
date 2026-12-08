# Environment cleanup scope

User explicitly authorized removing all three H3_VIDEO_DECODER_* controls and their corresponding old JSON entry, with no old-PR compatibility requirement. The same-name uppercase JSON keys are provided by environment_variable_inventory._MODEL_PROMOTE and are removed. Structured video_vae_decode remains the single --additional-config entry. A clarification is pending whether its cross_chunk boolean also disappears; activation must follow the selected rule.

Default packing limit remains4, default scheduling remains off until explicitly requested. tile_batch_size=1 disables batched forwards; geometry remains independent and lossy.

Corresponding existing tests to migrate (authorized related change):
- test_minimax_h3_vae_cross_chunk_tiling.py: install/no-op/idempotence/active/native-boundary tests use explicit install arguments instead of environment setup; keep output and cleanup assertions.
- test_minimax_h3_vae_native_groups.py: explicit packing limits on adapters replace environment setup; keep the240-case matrix and native group/capacity/gather/projection coverage. Public K1 disabled batching is asserted as fallback; tail-capacity behavior remains covered by active-limit matrices.
- test_minimax_h3_vae_review_regressions.py: explicit install arguments and per-adapter limits for keyword/one-conversion/storage/fallback/factory/synchronized-cost cases.
- test_minimax_h3_vae_review_v2.py: replace environment precedence constructor matrix with JSON enable/default/native-decoder gate; collapse obsolete legacy-one/batching-off duplicates into the supported JSON K1 case, retain positive-gain/idle-rank boundaries.
- test_minimax_h3_vae_decode_tile_config.py: replace legacy-precedence test with explicit/default limit and native-cap behavior; use explicit enablement for nonuniform/device gates.
- test_minimax_h3_vae_native_storage.py: explicit enablement for the real temporal-loop cases; all4 parameter cases preserved.

No weakened output/precision assertions, thresholds, skips or golden changes. Update NPU recipe, VAE design and final experiment configurations to the selected unified JSON contract. Preliminary evidence remains archived at its original source and configuration; final evidence will be regenerated after final history.
