# PR #10256 approved test updates

The three approved existing tests now verify public decode, once-only normalization, native prepared storage, repeated tail bits and method restoration. **330 related tests pass** after rebase onto main `5e0062b4` (pre-repair head `aab0cbda`). Other existing test ASTs remain unchanged.

Required mypy has two remaining errors in the unchanged baseline counter fixture `test_native_fallback_does_not_denormalize`; the frozen baseline has five errors. A separate permission request proposes only its counter installation; final acceptance and scoring remain pending that required check.

- [Detailed validation report](report.md)
- [Current source/patch and all test/check records ZIP](approved-tests-evidence.zip)
- [Current artifact manifest](manifest.json)
- [Preserved full FP32, RGB and preview evidence](https://github.com/number1roy/vllm-omni-test-result/tree/a70dc0bf7e903d479ff86415d388a13787548d1c/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/review-repair-20261203-3df769d5) — measured production file hashes remain identical. New Docker MindIE-SD 3.3.3 has not been benchmarked.

Original PR code and body have not been pushed or changed. Earlier evidence versions are preserved.
