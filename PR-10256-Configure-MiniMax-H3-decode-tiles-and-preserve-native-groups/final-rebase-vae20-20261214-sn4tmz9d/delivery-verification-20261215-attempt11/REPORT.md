# Complete public delivery verification

Verified at 2026-12-15 00:45:21 Asia/Shanghai for frozen source `ad3db26b3126ab39a12d513bfe148711a87a70ae` and
baseline `e4e622cce2afa3e0821f7b794f62ee14575198f1`.

| Public verification | Coverage | Result |
| --- | ---: | --- |
| Full public asset downloads, size and SHA256 | 22 files; 10,459,987,150 bytes | PASS |
| Metadata ZIP CRC | 2,517 entries | PASS |
| Metadata manifest size and SHA256 | 2,516 members | PASS |
| Complete ordered gzip decompression and hashes | 10 streams; 14,590,679,040 bytes | PASS |
| Raw output path mapping | 48 original paths | PASS |
| Original returned MP4 integrity and full decode | Five unique files covering all 80 requests | PASS |

Every gzip stream reached EOF without unused data and matched both compressed
and decompressed SHA256, as well as the complete raw byte count. Complete public
files were used; no missing bytes were filled from local canonical artifacts.
All failed transfers, exact byte ranges and controlled non-overlapping retries
remain preserved. The final downloader exited with code 0.

[Machine-readable verification](PUBLIC-REDOWNLOAD-VERIFICATION.json), SHA256
`4dce64aff2c8546cee6becbbb7a81154e34877c642e33eea6bed1caf4508ea4d`, contains every asset and raw-stream hash. See the
[full independent report](independent-package-verification/PUBLIC-REDOWNLOAD-CLOSEOUT-20261215-ATTEMPT11.md)
and [final reconciliation](independent-package-verification/PUBLIC-REDOWNLOAD-FINAL-RECONCILIATION.json).

The [immutable release](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10256-final-rebase-vae20-20261214-sn4tmz9d), its 22 existing
assets, source H/B, original experiment data and previous reports remain unchanged.
The earlier pending-delivery text is retained as history; this report closes that
public verification item. It does not claim that upstream CI is complete.

At publication, DCO and ReadTheDocs passed at H; pre-commit, Build Wheel and
CodeQL Actions still require maintainer approval. Real final-head A3 H3-Image/PDD
Buildkite and the shared-QKV scope-thread disposition remain separate acceptance
items. No source/test modification or CPU/NPU experiment rerun was required for
this delivery verification.
