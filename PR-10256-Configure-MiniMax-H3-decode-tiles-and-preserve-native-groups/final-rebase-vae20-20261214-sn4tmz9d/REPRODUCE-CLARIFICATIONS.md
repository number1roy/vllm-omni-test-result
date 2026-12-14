# Reproduction path and Git identity clarifications

Tested source: `ad3db26b3126ab39a12d513bfe148711a87a70ae`. Frozen baseline: `e4e622cce2afa3e0821f7b794f62ee14575198f1`.

The original immutable metadata ZIP and all experiment data remain unchanged. Its
scripts are preserved under `reproduce/`, while configuration and restored payloads
belong at the packet root. The original analysis script resolves `ROOT` from its own
file directory. Before running the archived analysis, copy the exact preserved
scripts to the extracted packet root:

```bash
cp reproduce/*.py .
cp reproduce/*.sh .
python3 analyze.py --jobs npuq-ba58b7d621474bc78d5b81703337fb1f npuq-6d5c059d63c24b2785aa4d214b80a218
```

Download the assets from the [immutable release](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10256-final-rebase-vae20-20261214-sn4tmz9d).
Use `PAYLOAD-MANIFEST.json` to concatenate numbered gzip parts in ascending order,
verify compressed/raw hashes, decompress, and restore every listed `runs/...` path.
All 80 MP4 paths must be restored from the five original returned-media assets;
all 48 raw paths must be restored from the ten exact raw streams. Canonical latent
inputs, configuration, requests, rank records and retained failures are in the ZIP.
Run reproduction in a fresh directory so the original evidence remains intact.
The copied analysis import resolves its original configuration and all 16 cases;
no source byte, parameter, repeat count, quality method or noise gate was changed.

The NPU setup also requires an exact, clean Git checkout. A `git archive` source
tarball alone has no `.git` directory. The supplemental `source-git-metadata.tar.gz`
contains objects, the original shallow boundaries, the frozen index, a detached
HEAD and generated core/user configuration. Original Git configuration, hooks and
logs are excluded. Restore it alongside the candidate source archive, then create
the baseline from the retained Git objects:

```bash
mkdir source
tar -xzf candidate-source.tar.gz -C source
tar -xzf source-git-metadata.tar.gz -C source
git -C source rev-parse HEAD
git -C source status --porcelain
git -C source worktree add --detach ../baseline-source e4e622cce2afa3e0821f7b794f62ee14575198f1
git -C baseline-source rev-parse HEAD
git -C baseline-source status --porcelain
```

The candidate HEAD must be `ad3db26b3126ab39a12d513bfe148711a87a70ae`, its tree must be
`dcb5654fc229dc6d49bece625e31fca980a03bd0`, the baseline HEAD must be `e4e622cce2afa3e0821f7b794f62ee14575198f1`, and
both status commands must produce no output. Fresh archive restoration passed
these checks and confirmed exactly two candidate commits above the baseline.
Keep the original setup's `git HEAD` and clean-tree checks enabled.

For NPU replay, adapt only absolute source/model/runtime/output locations to the
equivalent restored files and dependencies. Model weights and paired Torch/vLLM,
Ascend/CANN dependencies remain external and must match the recorded manifests.
Retain the original prompt, seed, 20 steps, shapes, geometry/packing matrix,
parallel settings, two complete warmups, three formal samples and noise gates.
Use the current scheduler-assigned agent identity and new task IDs; do not reuse
historical leases. Existing supplementary CI workloads keep their original settings.

This clarification supersedes the packet README's `reproduce/analyze.py` invocation
and its assumption that a source archive alone supplies Git identity. It changes
the reproduction instructions, and does not change or re-label the frozen source,
tested code, raw measurements or original output media.
