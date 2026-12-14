# Frozen-head local CI validation

Source head: `ad3db26b3126ab39a12d513bfe148711a87a70ae`.
Frozen main/comparison: `e4e622cce2afa3e0821f7b794f62ee14575198f1`.

| Check | Result | Evidence |
| --- | --- | --- |
| Original applicable CPU suite | 2480 passed; 156 legitimate marker deselections; 18 warnings | `../CPU-FINAL-RECEIPT.json` |
| Full original pre-commit config | All applicable hooks passed, exit 0; no-file skips retained | `PRECOMMIT-FINAL-RECEIPT.json` |
| Python 3.11 wheel | VCS and archive builds, installed package-data check passed; 210 runtime resources | benchmark `local-ci/wheel311/RECEIPT.json` |
| Python 3.12 wheel | VCS and archive builds, installed package-data check passed; 210 runtime resources | benchmark `local-ci/wheel312/RECEIPT.json` |
| Official CodeQL 2.27.6 | Actions, JavaScript/TypeScript and Python extraction and default analysis completed, all exits 0 | `CODEQL-FINAL-RECEIPT.json` |
| NPU Buildkite schema | Original repository script passed all NPU pipeline YAMLs, exit 0 | `../BUILDKITE-NPU-SCHEMA.json` |

CodeQL scanned 4 Actions files, 22 JavaScript/TypeScript files and 5843 Python files. It reported one Actions and 43 Python findings outside the PR's changed files; these remain in the complete SARIF. The analysis result does not claim the whole repository is alert-free.

The full pre-commit uses the original config, stages and version pins. GitHub Git transport timed out, so local dependency mirrors were reconstructed from official GitHub source with the exact official commit and tree SHA checked, preserving upstream author and committer metadata. No lint rule or test was weakened. A first read-only attempt exposed that the original EOF hook always opens a writable handle; its exact algorithm was checked in memory and required zero edits for all 19 changed files before the full run. Both the original frozen source and the isolated CI copy remain unchanged.

All failed setup/CPU/pre-commit attempts and complete outputs are retained. The performance campaign keeps its separately recorded MindIE runtime and frozen source.

Upstream pre-commit, Build Wheel and CodeQL remain `action_required` pending maintainer approval. These local results do not change upstream check status. A real new-head A3 H3-Image/PDD Buildkite regression is still required; the local machine is B4. The 80-request NPU campaign continues. No PR body or evidence navigation was updated by these checks.
