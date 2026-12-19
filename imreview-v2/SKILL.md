---
name: imreview-v2
description: Use imreview-v2 for a two-pass review of a PR, pending commit, push or local edits. Verify each proposed fix against the actual change with InferMatrixCopilot Direct or a permitted local review.
---

Run one review with two internal passes. The host verifies evidence and owns
the verdict. Use this version when the user selects `imreview-v2`. A request
to explain or edit the skill does not start a code review.

## Pin the target

Resolve the actual repository, target and operation. For the current PR or
supplied PR, freeze base/head refs and SHAs, effective diff, title, body and
changed paths. For local work distinguish the index, unstaged changes and new
files. Pin the exact commit, worktree or push candidate the user intends.
Within 60 seconds, as soon as metadata returns, report the pinned head SHA,
CI status, mergeability and preliminary findings in the host conversation
before knowledge reads, source searches or tests. Mark unknowns and continue.
Do not wait for CI. No early public comment.

Apply [snapshot and safety](references/snapshot-and-safety.md) before sending
context or executing anything from the target. Keep private data within the
authorized boundary. Use static reads and existing CI when untrusted code
cannot run in isolation. Verify applicable project instructions and required
references once. Review proposed policy changes against the governing rules.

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

Follow the [Direct protocol](references/direct-protocol.md). When permitted,
call `review` once with the real `target`, `mode="direct"`, selected `repo`,
task identity and frozen context. Apply the returned checklist and navigation
policy. Open required incomplete routes. Verify knowledge against source.
For a returned trace follow [knowledge trace](references/knowledge-trace.md)
from the first traced read. If MCP is unavailable or disallowed, perform the
same two passes locally and state the lost coverage.

Both passes share one evidence packet and the hard `execution_budget`. Reserve
room for challenges and finalization. Only a stated unresolved P1 or high-risk
contract permits the one-time extension. For a separately authorized durable
allowance check [continuation](references/continuation.md). Stop at the limit
with supported findings and explicit gaps.

## Pass 1 — Inspect changed behavior

Use [semantic coverage](references/semantic-coverage.md) to reconcile the
entire in-scope diff with the returned routes. Follow changed values from
supported callers to actual consumers, including enabled, default, fallback,
error and cleanup paths. Classify documentation by behavior. Check ignored
inputs, shared state, no-op hooks, failure propagation and resource ownership.

After the update and safety checks, run independent source and validation work
concurrently when possible. Use pinned reads. Inspect CI failures overlapping
the diff or blocking the verdict. Check import and version compatibility before
pytest. When compatible run focused tests and low-cost static checks against
the same content. On failure continue source review and report skipped tests.
Check syntax policies with safe lint or AST inspection. For restrictions on
nested functions or `nonlocal`, inspect function ancestry, declarations and
equivalent lambda/default captures, including tests unless exempt.

For performance, quality, model support or observable behavior verify
[claim evidence](references/claim-evidence.md) even without scoring.
Separate contributor evidence from reviewer observations and skipped checks.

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
what can be verified locally and disclose the missing checks. Include all
specialist candidates in Pass 2 before consolidation and scoring.

### Simplicity checks

For a new or expanded helper, class, fallback, compatibility branch or public
behavior, read the required simplification guide and test deletion, inlining
or reuse. Check every applicable change, including test-only and comment-only edits,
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

## Pass 2 — Challenge the findings

Before reading PR discussion, apply [finding verification](references/finding-verification.md)
to **every** candidate. Check facts, attribution, reachability, counterevidence,
necessity, fix safety and severity. What happens if nothing changes? What
legitimate behavior could the proposed fix break? Keep a proven problem even
if its remedy needs revision. Remove unsupported changes and report material
uncertainties as gaps. Merge shared causes only when one remedy addresses them.

Recheck required coverage even with no candidates. A bounded specialist may
resolve a specific high-risk unknown within the same budget. Neither a second
generic review nor a second Direct plan is needed. Keep interim candidates
internal unless requested. Never publish a draft.

## Finalize and report

1. Freeze verified findings. Apply [PR feedback](references/pr-feedback.md)
   for the target. Preserve still-valid duplicates in the verdict and score.
2. Recheck the target, evidence, required paths and policy checks. Record
   actual authorized trace usage before closure. Unfinished required source,
   rule, challenge or minimality checks mean partial review. Explain runtime
   gaps separately.
3. Follow the Direct completion gate and trace procedure. Validate before
   claiming Direct completion or publishing. Tool success cannot clear
   incomplete work, a stale snapshot or a failed acceptance requirement.
4. Report **findings first**, by severity. Give the changed path and exact
   line or hunk, trigger or maintenance cost, evidence, impact and smallest
   safe fix. If none remain, state that within the reviewed scope. Then give
   verification, material gaps and the recommendation. Show audit rows only
   on request. Only explicit publication authorization permits one consolidated
   review with eligible comments. Recheck freshness immediately before reporting
   or taking an authorized action. Limit stale conclusions to the old snapshot.
5. When requested, including a standing vLLM-Omni pre-submission scoring
   instruction, append the [advisory score](references/review-score.md).
   Decide acceptance independently. After authorized fixes review the final
   revision and reassess affected evidence and scores.

Before the final response, where authorized and available, first check
`knowledge_agreement(action="status")` for completion learning. Follow the
[completion boundaries](references/snapshot-and-safety.md#completion-and-data-boundaries).
Skip disallowed or unavailable learning and finish the requested review.
