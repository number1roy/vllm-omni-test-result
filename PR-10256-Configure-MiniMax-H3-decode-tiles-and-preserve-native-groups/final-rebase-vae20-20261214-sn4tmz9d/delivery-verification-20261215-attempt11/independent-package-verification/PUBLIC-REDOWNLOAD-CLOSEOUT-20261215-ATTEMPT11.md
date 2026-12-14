# Final public re-download verification

Verified at 2026-12-15T00:45:21+08:00. All 22 release assets were fully downloaded from their public URLs and matched their expected sizes and SHA256 hashes. This closes the public package verification gate for frozen head `ad3db26b3126ab39a12d513bfe148711a87a70ae`.

| Check | Verified coverage | Result |
| --- | ---: | --- |
| Complete release asset size and SHA256 | 22 files; 10,459,987,150 bytes | PASS |
| Metadata ZIP CRC | 2,517 entries | PASS |
| Metadata manifest member size and SHA256 | 2,516 members | PASS |
| Full raw gzip decompression and hashes | 10 streams; 14,590,679,040 decompressed bytes | PASS |
| Original MP4 full decoding | Five prior verified public files; complete hashes rechecked | PASS |

Numbered gzip parts were read in order as a single compressed byte stream. Every stream reached gzip EOF with no unused data and matched the expected compressed stream SHA256, decompressed byte count, and raw SHA256. The resulting streams account for all 48 original path references in the payload manifest.

| Raw SHA256 prefix | Decompressed bytes | Compressed parts |
| --- | ---: | ---: |
| `093e23101e1f094b` | 3,641,573,376 | 2 |
| `0d2ed0ff833a08f4` | 1,463,132,160 | 1 |
| `36fc12209c3caf45` | 3,641,573,376 | 2 |
| `44aca1a8b0855759` | 365,783,040 | 1 |
| `497af9377e3a470e` | 1,463,132,160 | 1 |
| `a9877bd0231efa14` | 1,463,132,160 | 1 |
| `bc53d92b8b1987ca` | 910,393,344 | 1 |
| `ca38db74b5f34da2` | 365,783,040 | 1 |
| `caab6d81ff7cc243` | 910,393,344 | 1 |
| `f3269420a2d33165` | 365,783,040 | 1 |

[Full machine-readable verification](../PUBLIC-REDOWNLOAD-VERIFICATION.json) contains every complete asset and raw stream hash.
Its SHA256 is `4dce64aff2c8546cee6becbbb7a81154e34877c642e33eea6bed1caf4508ea4d`.

[Final reconciliation](PUBLIC-REDOWNLOAD-FINAL-RECONCILIATION.json) binds the results to the asset and payload manifests and confirms the final downloader exited. The final process was PID 3174098, UID 1000, Linux start ticks 88859626, and exited with code 0.

Earlier stalled transfers and the failed raw-497 attempt remain in the attempt logs. Each controlled retry records the exact process identity, old-process exit before the next launch, and saved public file lengths before and after; all saved bytes were retained. No missing bytes were filled from the local canonical asset directory. Public-prefix proofs, attempt logs, control receipts, preserved helpers, and the observer identity correction remain in the operation directory.

The final helper applies the existing MSS setting before the CDN TCP handshake and sets its receive buffer explicitly. Public hostname and TLS verification, exact HTTP 206 Content-Range checks, full file SHA256 checks, ZIP checks, and raw stream checks remain enabled.

The candidate remains `ad3db26b3126ab39a12d513bfe148711a87a70ae`, tree `dcb5654fc229dc6d49bece625e31fca980a03bd0`. The frozen baseline remains `e4e622cce2afa3e0821f7b794f62ee14575198f1`, tree `941e79756f43847277886de0a05671d80ed39b51`. Candidate tracked-file diff is empty. Changes in this verification task are limited to operation scripts, audit reports, and downloaded public evidence. NPU/CPU regression experiments were not rerun, and PR text was not edited.

The parent task can append this delivery verification while preserving the earlier pending history. Repository CI and review acceptance remain tracked in the parent closeout.
