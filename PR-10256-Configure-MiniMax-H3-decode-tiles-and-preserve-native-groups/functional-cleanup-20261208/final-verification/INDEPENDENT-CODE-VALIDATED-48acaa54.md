# Independent validated code review at 48acaa54

**No actionable source, identity or test-policy finding remains. Current code-only advisory score: 100/100 within the reviewed CPU and eight-rank NPU correctness scope. Full PR scoring remains pending.**

- Candidate: `48acaa5413c7d721dded3fb2c74daca04be8c20e`
- Target/base/merge-base: `33e717a65fca182645ba992587ee393cb7fea4ec`
- Tree: `7eb677ccbd07b205409fd6f8e33d2c85c2826f04`
- Repository: `/opt/tiger/liangbowen/session/2026-12-08-pr10256-rebase-closure/vllm-omni`
- Snapshot: supplied HEAD/base verified; tracked/index/worktree status clean before and after checks.
- Review rules: the unchanged target-pinned review-pr skill and `33e717a6:.claude/skills/review-pr/references/checks/review-score.md`.

This bounded follow-up independently audits commit identity/source equality, the newly rerun CPU/NPU records and test markers. It retains the earlier source-analysis conclusions because whole-tree equality was verified. It does not transfer old runtime results to the new commit.

Only this new report was written. No source/tests or NPU jobs were changed, no NPU workload was launched by the reviewer, and nothing was posted to GitHub. All prior reports remain preserved.

## Sole-user identity and source equality

The three functional commits are:

| Commit | Author | Committer | Signed-off-by | Coauthors |
| --- | --- | --- | --- | --- |
| 29e8623bbc5700487eccae2fef1202309b917b89 | liangbowen | liangbowen | liangbowen | None |
| 99b6763ace70a63ea1937de83c951e4ba31e8cd9 | liangbowen | liangbowen | liangbowen | None |
| 48acaa5413c7d721dded3fb2c74daca04be8c20e | liangbowen | liangbowen | liangbowen | None |

The email in every identity/sign-off is `liangbowen.roy@gmail.com`. Full commit-body inspection found no Co-authored-by trailer or other additional identity.

The complete tree hash equals f283’s tree hash, and `git diff --quiet f2839791 48acaa54` passes. The metadata rewrite changes no code, tests, docs, configuration or reviewed policy file. The previously closed docstring/type finding, 34-definition production census, native-group/storage/cleanup review and public-interface conclusions therefore remain applicable to this exact source.

Independent `git diff --check` passes against the pinned base. No new source blocker is found.

## New current-head CPU evidence

Inspected log:

`/opt/tiger/liangbowen/session/2026-12-08-pr10256-functional-cleanup/cpu-final-48acaa54.log`

Result: **677 passed, 17 platform skips, 16 warnings in 67.77 seconds**.

Inspected receipt:

`/opt/tiger/liangbowen/benchmark/pr10256-functional-cleanup-20261208/final-48acaa54/cpu-receipt.json`

It identifies `npuq-2c541c7c457f47be9e49ef0b929c53f8`, one card, medium priority, succeeded, command exit zero, no simulation, and success/drained/engine_drained/guardian_drained true.

The inspected current run_cpu_host.sh uses the native Ascend/ATB environment with scheduler device mapping, CPU tensors/native streams and the explicit VAE/offload/configuration test selection. The pure-CPU preflight that disabled torch_npu remains a separate historical step.

## New current-head NPU correctness evidence

Inspected receipt:

`/opt/tiger/liangbowen/benchmark/pr10256-functional-cleanup-20261208/final-48acaa54/correctness-receipt.json`

It identifies **npuq-dc532af09f964c318f5f7ee46ceb5421**, eight cards, medium priority, succeeded, command exit zero, no simulation, and success/drained/engine_drained/guardian_drained true.

The current analysis is:

`/home/tiger/.local/state/npu-scheduler/jobs/jobs/npuq-dc532af09f964c318f5f7ee46ceb5421/command/analysis.json`

It pins 48acaa54 and reports 80 rank records across ten modes with verdict pass. I independently parsed every raw record and reproduced the relevant checks:

- All arm/rank/world/status values, expected current source SHA, JSON configuration, installation flag and FP16 decoder dtype match.
- The main-default arm pins the current base 33e717a6; the other nine modes pin 48acaa54.
- Every record has the common unchanged input identity `d0393005b059bbaabbe90b07226e9f8574f0550099a07cc38b2b732dbe550fdf`.
- Each output-owning rank has two equal complete uint8 captures and two equal FP32 stream captures: 20 repeated full captures and 20 repeated streaming captures across ten modes.
- Complete output shape is [1, 3, 294, 480, 864]. All FP32 streams preserve the 18 chunk boundaries and total 294 frames.
- Active scheduling and the documented K1 fallback statuses match the expected configurations.

Independent same-geometry comparison results:

| Geometry / stacking | Modes | Complete uint8 bytes | Complete FP32 bytes and chunk boundaries |
| --- | --- | --- | --- |
| 256 / 64, stacked | main-default, native-default, default-k4 | Equal | Equal |
| 256 / 16, stacked | native-overlap, json-k2, json-k4, native-k1 | Equal | Equal |
| 256 / 16, unstacked | unstacked-native, unstacked-k1, unstacked-k4 | Equal | Equal |

The other 70 rank records establish participation/configuration/input identity/completion; separate numerical output captures belong to the ten output-owning records. The review does not describe 80 numerical output captures.

The active default-K4, JSON-K2/K4 and unstacked-K4 paths genuinely complete scheduling. K1 retains its documented native-group/native-unstacked fallback behavior. Matching-geometry byte parity does not assert that changing geometry preserves decoded pixels.

These checks use the new 48acaa54 job and records. Identical checksum values across historical campaigns do not make those earlier campaigns current.

## Static and test-marker gates

Inspected artifact:

`/opt/tiger/liangbowen/session/2026-12-08-pr10256-functional-cleanup/static-final-48acaa54.json`

It pins the current head/base and records exit zero for Ruff, format, mypy, SPDX, forbidden imports, torch.cuda policy and Markdown, listing 13 Python files and two Markdown files.

I independently ran the actual repository check_test_marks.py hook against all **eight changed test modules**, with bytecode writes disabled. Result: **exit 0**. The command was:

`PYTHONDONTWRITEBYTECODE=1 python tools/pre_commit/check_test_marks.py <all eight changed tests/*.py paths>`

The checker selects the current base-to-head changed-test list. No test source was changed and the worktree remained clean. The existing CI directory sweep still selects their core_model/cpu markers. This closes the additional marker-revalidation item.

## Current code-only advisory score

The pinned rubric’s four code-review dimensions total 70 weight points. Claim evidence remains applicable but unscored.

| Dimension | Scoped weight | Rating / 3 | Evidence |
| --- | ---: | ---: | --- |
| Scope and intent | 15 | 3 | Identical source tree, sole-user identity and the previously reviewed model-local public/configuration scope. |
| Correctness and safety | 25 | 3 | Prior bounded source/ownership/cleanup analysis plus new active/fallback same-geometry hardware parity. |
| Validation | 20 | 3 | New exact-head 677/17 CPU result, independently audited 80-rank NPU correctness, inspected current zero-exit static gates and independently rerun test-mark hook. |
| Simplicity | 10 | 3 | The bounded documentation/type finding remains closed; no new abstraction/state/change or explanatory-comment hard-zero is introduced by the identity rewrite. |

`100 × (15×3 + 25×3 + 20×3 + 10×3) / (3×70) = 100`

**Current code-only advisory score: 100/100.** This is not the full PR score, universal topology qualification, performance result, approval or merge-readiness verdict.

The highest-priority remaining action is review of the new matching-head topology, resident/full-request latency/memory, geometry quality and produced media/public-asset packet. Pending P1/P2 and performance jobs are not treated as passed. The final packet must include actual playable outputs and accessible provenance; hashes alone do not close the rubric’s required output-artifact dimension.

The related public RFC #5948 remains an OPEN, RFC-labeled runtime design discussion. No accepted status or full implementation of its wider proposals is claimed.

**Full numerical PR score remains withheld.** All prior f283/cf9/EF scores and runtime records remain historical artifacts under their original revisions.
