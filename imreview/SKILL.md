---
name: imreview
description: Review a PR or local changes with InferMatrixCopilot Direct mode. Use when the user invokes imreview.
---

The host verifies the source and owns the verdict. Direct supplies a plan and knowledge.

## Pin the target

Use the supplied target or the current PR/worktree. Freeze the PR base, head, title,
body and changed files. For local edits, capture HEAD and the exact staged, unstaged
and relevant untracked content under review. Within 60 seconds, report the pinned
head SHA, current CI status, mergeability and preliminary findings in the host
conversation before reading knowledge, searching source or running tests. Report
unavailable fields as such and continue. Post to GitHub only on explicit request.

## Limit findings to the diff

Use the pinned PR diff (`git diff base...head` or the equivalent platform diff)
or the captured local edits. For each finding, identify the added, modified or
deleted lines and show what they introduce or worsen relative to the baseline.
For a deletion, cite the removed lines on the old side. If a changed caller
exposes a bug in an unchanged callee, anchor the new failure to the caller.

Read unchanged code, tests and docs for evidence only. Exclude pre-existing
issues even in a touched file, nearby context, a pure move or a rename. Never
relocate them to a changed line or include them as side notes, score deductions
or merge blockers. If attribution cannot be verified, omit the finding and
state only the relevant coverage limitation.

## Plan once

Load applicable project instructions and required references once. Check which rules
govern this change and their scope. A proposed policy change is itself reviewable.
Call `review` once with `mode="direct"`, the selected `repo`, title, body, changed
files, pinned `expected_head_sha` and the frozen diff when available. Use the
returned `quick_map` and bounded `related_knowledge`. Open a full route only to
resolve a concrete ambiguity. For incomplete excerpts, follow the budgeted
`navigation_policy.related_document_read_paths`. Verify knowledge against source.
Treat API hints as leads and `no_diff` as unknown coverage.

Retain the returned trace ID and forward the plan's containment receipt unchanged.
When a trace is returned, use the [knowledge trace procedure](references/knowledge-trace.md)
starting with the first traced read. Record actual usage before validation closes it.

## Inspect and verify

Run independent source/knowledge and validation work concurrently after the update.
Use one evidence packet for bounded searches, callers, tests and findings. Read PR
evidence at the pinned head SHA, fetching the PR head ref if needed. For worktree
reviews, bind observations to the captured edits. Inspect overlapping CI failures
or failures blocking the verdict.

* Trace each changed behavior through production callers, consumed inputs, failure
  paths and cleanup. For async work include initialization, error propagation,
  join/cancel and terminal output. For a new or expanded helper, class, fallback,
  compatibility branch or public behavior, read the required simplification guide.
  Test what breaks on deletion, inlining or reuse. Check ignored inputs, duplicated
  state, no-op hooks and ownership of mutable state.
* Verify repository syntax policies with lint or AST checks. For bans on nested
  functions or `nonlocal`, check function ancestry and declarations, including
  tests unless exempt. Check equivalent captures through lambdas or defaults.
* Before pytest, check import and version compatibility. Bind test results to the
  head SHA and environment fingerprint. Run focused tests and low-cost static
  checks when compatible. If the preflight fails, continue source review and
  report skipped tests. For docs-only changes check diff hygiene and the live contract.

### Operator changes in PRs

For PRs only, including local snapshots of a PR, decide from the pinned
added, modified and deleted hunks **before loading the specialist**. Check
both sides and follow definitions or build targets when ownership is unclear.
Only trigger for edits to a compute operator itself, including its kernel or
embedded DSL, operator-owned host validation, shape inference, tiling, launch,
workspace, schema, binding, registration, or a build or generator change
that directly changes the operator produced. Removal counts.

Skip for caller-only use or selection of existing ops, model or graph wiring,
test, golden, benchmark, docs, comment, formatting, generic CI or build
changes alone, and unchanged moves. Paths, PR wording, imports and routing
labels are insufficient. Review these normally. If unresolved, report a material scope
gap and do not invoke speculatively. With no match, skip silently.

On a match, invoke [ascend-op-review](../ascend-op-review/SKILL.md) once
for the matching hunks and their direct evidence. Keep the full diff in
the host review. Reuse its plan, budget and evidence. If unavailable, cover
what can be verified locally and disclose the missing checks. Verify and
merge the results before PR feedback, counting each issue only once.

### Simplicity checks

Check every applicable change, including test-only and comment-only edits,
even when no score is requested or `subtraction_signal` is `none`.

* **Validation** — Check whether every path already guarantees the same
  condition. Preserve independent checks at trust boundaries and direct entry
  points with distinct failure contracts.
* **Code** — Look for duplicated work, unused helpers, unnecessary wrappers
  and state that can be removed or reused.
* **Branches** — Check for unreachable paths, repeated predicates, identical
  outcomes and fallbacks that no supported input needs.
* **Tests** — Compare the scenario, execution path, assertions and regressions
  caught. Merge repeated setup or cases while preserving distinct boundaries,
  failure modes, devices and assertions.
* **Comments** — Only external interfaces need concise notes on key contracts.
  Internal functions and test functions need no explanatory comments or
  docstrings. Flag unnecessary ones and narration of self-explanatory code.
  Preserve required headers, tool directives and mandatory documentation.

For each proposed simplification, cite the changed lines, explain the cost
and show why the smallest removal or consolidation preserves behavior and
coverage. When a new test duplicates an existing one, target the new test.

### Evidence and budget

For a performance, quality, model-support or user-visible behavior claim, identify
the required evidence from the change and repository policy. Follow
[verify claim evidence](references/claim-evidence.md) even when no score was
requested. Distinguish what the contributor supplied from what you ran or inspected.

Treat `execution_budget` as a hard ceiling. Use its one-time allowance only for a
stated unresolved P1/high-risk contract. A separate durable allowance requires
explicit human authorization and a server advertising `direct-continuation/1`
with all continuation tools. Only then use [continuation](references/continuation.md).
Stop when required paths and checks have findings or supported no-issue conclusions.
Report unfinished policy, source or minimality checks as a partial review.

## Finalize

Freeze only verified findings that pass the diff boundary. Then use the
[PR feedback procedure](references/pr-feedback.md) to deduplicate them. Pass
`not_applicable` for local edits or `disabled` for explicit
`PR_CONTEXT_MODE=no_discussion`. Report unavailable feedback as a verification gap.

Call `validate_direct_review` with the pinned `evidence_head_sha`, feedback status
and dispositions, trace identity, and `subtraction_signal`. Use `triggered` with
source-specific subtraction evidence or minimality proof for the structural
additions above, otherwise use `none`. Keep the verdict partial when required
review work remains, even if structural validation succeeds. Report unavailable
runtime checks separately.

Give each actionable finding as a GitHub inline comment with the changed path
and exact diff line or hunk, trigger or concrete maintenance cost, impact and
smallest fix. With no in-scope findings, say so and name material verification
gaps. Show internal audit rows only on request.

Recheck the reviewed head or local snapshot before reporting. If it changed, name
the reviewed revision and limit the verdict to it. Only when the user requests a
numerical score, append the [advisory review score](references/review-score.md)
after the findings. Decide the verdict from the applicable acceptance requirements,
findings and verification gaps independently of the score.

## Task completion learning

Before your final task response, FIRST call `knowledge_agreement(action="status")`.
Only `status="accepted"` permits [task completion learning](../imlearn/references/task-completion.md)
to distill lessons, grade knowledge or upload feedback. Otherwise skip learning,
finish the requested task, and offer the actual agreement and human signing
command once without per-task reminders. Never sign for the user. Accepted
agreement and configured publication/write gates are both required; operator
configuration is not consent. This does not authorize publishing the task's code,
comments or RFC.
