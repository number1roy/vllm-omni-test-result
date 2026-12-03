# PR #11587: MiniMax-H3 MP4 output evidence v1

[Draft PR](https://github.com/vllm-project/vllm-omni/pull/11587): tune MiniMax-H3 chunked MP4 queues, optionally avoid the single-pending concatenation copy, and allow MP4 finishing to continue during decoder weight offload. Both optimization booleans default to false.

Reviewed base: `c82879c8d712ff97d26faee80fc2b1001ae18eb9`. Reviewed and published head: `9beb201c44714fbc2175d4307e00b1c346c85cf2`. Independent advisory source/evidence/body score: 93/100; code-only: 90/100. This is not official GitHub bot or merge approval.

- [Versioned experimental report](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/REPORT-v2.md)
- [Full raw evidence, commands, source and tensors](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/h3-mp4-output-20261202-9beb201-evidence-v2.zip)
- [Final advisory review](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/FINAL-REVIEW-v1.md)
- [Native baseline MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/native-baseline-v1.mp4) and [native candidate MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/native-candidate-v1.mp4)
- [CPU consumer baseline MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/cpu-consumer-baseline-v1.mp4) and [CPU consumer candidate MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/h3-mp4-output-20261202-9beb201-v2/cpu-consumer-single-v1.mp4)

The quiet recorded-frame CPU video-only consumer has 2.98% lower time in its A/B/A window. The one-card native Video/Audio VAE-to-MP4 comparison falls within the noise floor; no stable NPU or full-generation speedup is claimed, and peak allocation is unchanged. All 91 native outputs and all 30 CPU outputs are byte-identical within their respective populations. Native precision captures and an independent NumPy reference are retained.

Related local validation: 411 passed, two inherited skips, two deselected; 26 new cases and applicable pre-commit hooks pass. Existing tests were unchanged. CUDA, multi-rank and full-generation runtime combinations remain unverified.

The actual Draft PR page, exact remote head/body and all required evidence links were verified after publication. All four public MP4s were played in a separate anonymous browser HTML5 player; GitHub inline playback is not claimed. Remote CI was queued/pending at initial publication, with DCO successful. Earlier reports, measurements and assets remain preserved.

Raw ZIP: 279,361,717 bytes; SHA256 `98f209c617bbd7fb82168f17b3520b21b8cb5b5466b46adab26bf812e6670d6d`.
