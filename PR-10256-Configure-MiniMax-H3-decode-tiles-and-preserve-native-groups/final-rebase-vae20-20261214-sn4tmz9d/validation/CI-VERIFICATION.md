# Independent local CI evidence verification

**The supplied local CI results are substantiated for frozen H `ad3db26b3126ab39a12d513bfe148711a87a70ae`, against B `e4e622cce2afa3e0821f7b794f62ee14575198f1`. No evidence mismatch or failed applicable local check was established.** This is an evidence audit, not a new source review or final full-rubric score. The 80-request NPU campaign and new-head upstream A3 Image/PDD validation remain pending.

The auditor read the final receipts, actual completion logs, original workflows/config, official mirror objects, artifact payloads and complete SARIF. No test, hook, build, extraction or analysis was rerun. Only local verification materials were written in this directory. A scheduler status query was read-only and leased no devices.

| Check | Independently verified result and binding |
| --- | --- |
| CPU selection | `pytest.log:65` reports **2480 passed, 156 deselected, 18 warnings, 565.49 s**. Its SHA256 matches the final receipt. The exact original selection is `-m cpu` over the full MiniMax-H3 test directory, environment-variable tests and fused-QK/RoPE tests; this is not every CPU test in the whole repository. |
| CPU execution exit | Read-only `npuq status npuq-7aa3ba4bc14849db8f21ccdcfb984f4e` independently returns `state=succeeded`, `result.phases[0].command_exit=0`, and `drained/engine_drained/guardian_drained=true`, with the frozen source directory and H recorded. |
| Applicable PR pre-commit | The final original hook log contains every applicable pass and explicit no-file skips; the final receipt records exit **0** and its log hash matches. The scope matches the original PR workflow's `--from-ref B --to-ref H` stage. Manual/commit-message stages and no-file hooks are not silently counted as executed passes. |
| Original configuration and dependency pins | Main and isolated-copy `.pre-commit-config.yaml` bytes are identical, hash `cd69e4f232af4338aa884a7cb54cf7b3f6d49c586a413e1c97bd759cf500f1bf`. The actual five mirror Git HEAD/tree objects match the recorded official commits/trees: pre-commit-hooks v6.0.0, Ruff v0.14.10, typos v1.49.0, actionlint v1.7.7, markdownlint-cli2 v0.23.2. |
| EOF hook | The unmodified official hook opens files with `rb+` at line 61 even for clean input. The recorded exact in-memory preflight covers all 19 changed files; all hashes independently match H. The isolated full hook execution passed, and both source trees remain unchanged. No EOF rule replacement or weakened file policy is credited. |
| Python 3.11 wheel | Original VCS build, archive build, installation and runtime package-data check complete; `package-data.log` ends with **210 validated runtime resources**, H and Python **3.11.18**. The receipt reports success. Both wheel hashes/sizes and archive hash/size match. |
| Python 3.12 wheel | Same original command scope and **210 resources**, H and Python **3.12.13**; all recorded artifact hashes/sizes match. |
| Wheel/source payload identity | Both source tar archives carry the exact H in their Git-archive PAX comment and all 19 changed files match H byte-for-byte. Every one of the four wheels contains all six changed runtime Python modules with exact H bytes. |
| Official CodeQL | The bundle checksum receipt and actual SARIF drivers identify **CodeQL 2.27.6**. Original workflow languages match Actions, JavaScript/TypeScript and Python. Actual extraction ends with successful database creation, all three default analyses export SARIF, and final per-language analysis exits are **0**. |
| CodeQL coverage and alerts | Logs show **4/4 Actions**, **22/22 JavaScript/TypeScript**, **5843/5843 Python** files. Complete SARIF independently contains **1 Actions, 0 JS/TS, 43 Python alerts**, with no alert artifact locations in the 19 PR-changed files, including related/code-flow artifact locations examined. All three SARIF hashes match receipts. Python extraction `src.zip` contains all 17 changed Python files with exact H bytes. |
| NPU Buildkite schema | Separate original-script receipt binds H, exit **0**, and all five listed NPU pipeline YAML files. The changed-file pre-commit's no-file Buildkite skip is not misreported as this separate schema execution. |

The Git-transport timeout recovery did not change hook versions: the official mirror commit hashes bind commit metadata, and matching tree hashes bind their file payloads. This audit verified the local recovered objects against the supplied official provenance; it did not fetch the official repos again.

The original pre-commit PR workflow differs from its `workflow_dispatch` full-tree/manual scan. This evidence supports the appropriate PR changed-file run and its applicable stages. It does not assert that every manual or unrelated hook ran over the whole repository. In particular, shell/Actions/YAML/Buildkite no-file skips remain explicit, and mypy-3.11/3.12/3.13 manual stages are outside this PR-stage result.

Source integrity is substantiated independently: the main source and `source-precommit` copy still have HEAD=H and empty tracked diffs against H. Configuration bytes, archived source bytes, CodeQL extracted changed-file bytes and wheel runtime modules also match H. The auditor made no changes to source, tests, documentation, branches, PRs or other parallel task files. Build-generated ignored artifacts are not represented as changes to tracked source.

## Bounded recording gaps

The CPU final receipt did not separately record its numeric process exit, but the original scheduler job result independently closes that gap with `command_exit=0`. The supplied wheel receipts record `success=true` plus the final version/H-bound completion sentinel; they do not preserve a standalone numeric exit for each build/install/check subprocess. The CodeQL receipt preserves per-language **analysis** exit 0, while extraction success is substantiated by successful database creation, the resulting source archives and complete later analyses; a separate numeric **extraction** exit is not in that receipt. These are recording details, not observed failures, and do not invalidate the completed local checks. Add the original numeric stage exits if a publication claim enumerates them individually.

## Remaining upstream and experimental boundary

The parent's current remote/browser observations report three upstream Actions still `action_required` (pre-commit, Build Wheel, CodeQL), fork Actions disabled, and only the older `db33` Buildkite branch build **14283** present. This local audit did not refresh those external pages. Local passes do not update those upstream statuses or prove a new-head remote run.

A maintainer-triggered **H-bound actual A3 H3-Image/PDD** regression remains necessary. Local B4 tests, old Buildkite builds, mock/identity simulations and CodeQL/package checks cannot establish that result. The 80-request NPU campaign is still running at this audit's scope boundary; no old `d249` measurements are treated as new-head data, and no final full-rubric score is issued.

The highest-priority remaining CI evidence is the executed new-head upstream Actions and actual A3 Image/PDD job, including source/merge identity, case execution counts, exit status and raw logs. CodeQL's 44 retained repository alerts must be reported accurately; this audit supports query execution success and zero alert locations in the PR diff, not a claim of zero repository alerts.

Detailed independent hash/object/payload checks are saved in `ARTIFACT-VERIFICATION.json` and `PAYLOAD-VERIFICATION.json`; operation packets and the exact CPU scheduler result are retained alongside this report. Actual experimental outputs remain in the existing benchmark directories.

