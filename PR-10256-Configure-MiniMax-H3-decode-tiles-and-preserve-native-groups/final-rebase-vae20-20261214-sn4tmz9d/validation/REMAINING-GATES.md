# Remaining external CI gates

Tested PR head: `ad3db26b3126ab39a12d513bfe148711a87a70ae`.

The three local CI equivalents passed with unchanged source/tests/docs, and their independent verification is in `independent-ci-verification/CI-VERIFICATION.md`.

1. A maintainer with repository write permission must approve and run the final-head GitHub Actions: [pre-commit](https://github.com/vllm-project/vllm-omni/actions/runs/49246472556), [Build Wheel](https://github.com/vllm-project/vllm-omni/actions/runs/49246472610), and [CodeQL](https://github.com/vllm-project/vllm-omni/actions/runs/49246472622). The authenticated contributor account has pull-only permission. The user is arranging approval; no duplicate permission request is needed.
2. A maintainer must trigger the new-head [NPU Buildkite branch](https://buildkite.com/vllm/vllm-omni-npu-ci/builds?branch=feature%2Fh3-video-vae-cross-chunk-tiling), including the original real A3 H3-Image/PDD job with its real Image model release. The previously observed build #14283 belongs to `db33bae7`, so it does not certify this head. Original local Ref2VA/FL2VA workloads and a B4 tensor/simulated A3 dispatch check are supplementary.

No additional approval is needed for the already-authorized experiment, immutable evidence publication, fixed README navigation update or append-only PR body update. The remaining gates concern CI execution authority and real A3 infrastructure. Full acceptance cannot be declared until applicable final-head upstream jobs complete successfully and their source identity, workload counts and logs are checked.

Latest review suggestion: move the shared A3 Eagle fallback into a separate PR. The approved plan explicitly absorbs the existing CI fix into the two-commit PR. This execution retains the frozen source, documents that scope tradeoff, and does not silently implement the review's different branch structure.
