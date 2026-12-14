# Model manifest restoration

The immutable `MODEL-MANIFEST.json` records both content SHA256 and the original
resolved file path, byte size and nanosecond modification time. The original NPU
setup verifies real_path, size and mtime_ns before serving, and retains its clean
Git HEAD/tree gate. A byte-identical model copied to another machine may have a
different resolved path or modification time.

For a new reproduction directory, first preserve the original archived manifest
as `MODEL-MANIFEST.original.json`. Obtain the exact model files externally. For
every original relative model filename, resolve its new file and verify its full
SHA256 against the original record; the size must also match. Only after all
content hashes match, either restore the original path/mtime signatures or write
new real_path and mtime_ns fields into the new reproduction copy's manifest.
Keep all original SHA256 values and retain a separate original-to-restored
signature receipt. Update the new experiment's absolute model path to the same
verified file set, including shared components reached through symlinks.

Do not edit the immutable published manifest, change weights, disable any setup
assertion, or substitute a different model to bypass a signature mismatch. The
candidate and baseline must use the same verified model files. This is metadata
rebinding for a new machine, not a code, model or benchmark-parameter change.
The original same-machine matrix already passed its recorded signatures.

Use this note alongside [script/Git reconstruction clarifications](REPRODUCE-CLARIFICATIONS.md).
The original 20-step performance matrix, prompt, seed, frame count, geometry,
packing, parallel settings, warmup/formal counts and acceptance gates remain fixed.
Supplementary CI workloads retain their original parameters.
