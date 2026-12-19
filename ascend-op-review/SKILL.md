---
name: ascend-op-review
description: Review actual compute operator changes, especially AscendC and Triton-Ascend kernels, their host code, registration and emitted artifacts. Use for a confirmed operator diff or explicit operator source review. Skip callers of existing ops, tests, benchmarks, docs and framework-only edits.
---

# Operator review

Identify the changed operator and prove what happens for a supported input.
Use this as one scoped part of a host review or as a standalone source review.

## Scope before analysis

Require an addition, edit or deletion in an operator implementation or its
own contract. Include device code in any language or path, shared kernel
helpers, launchers, tiling, shape inference, workspace, schemas, real or
Meta registrations, and code generation or build selections that alter a
specific operator. A deliberate refactor of operator logic counts even if
the author intends identical behavior. Inspect deleted paths on the old side.

Trace ambiguous wrappers to their owner. An adapter implementing the operator's
schema or lowering counts. A model calling, enabling, composing or selecting
existing operators does not. A test-only change, including a golden, tolerance
or profiling edit, stays with the host unless it also changes shipped operator
logic. Ignore names, pure moves, formatting and comments as triggers. Apply
the same rule to an inline kernel in a model or generated source in a config.

With no matching change, return control silently. If explicitly asked for
this skill alone, explain the boundary briefly. For an explicit audit of a
particular implementation without a diff, restrict the audit to that source
and avoid claims about regressions. If the evidence is inconclusive, identify
the missing definition or build selection. Do not widen the review.

## One evidence set

* Under a host, use its pinned revision, base, effective diff, safety rules,
  available evidence, first status update and remaining budget. Never start a
  second Direct review, trace, learning flow, score or publication. Keep
  unrelated changes in the host. Treat unchanged code as evidence only.
* Standalone, bind the requested diff or source and target before inspecting
  it. Apply repository instructions and only authorized verification. Do
  not execute untrusted PR code on the host, schedule hardware, install
  dependencies, send private code or post feedback as part of this skill.
* For each affected operator, compare old and new supported calls. Trace
  arguments through dispatch, host decisions, generated artifact and device
  consumption to observable results. Identify the exact path the evidence
  covers. Reuse checks across shared causes without losing separate triggers.

## Load only relevant checks

Start with [operator contracts](references/contracts.md) for the applicable
boundary and safety checks. Follow only paths affected by the change.

| Changed behavior | Additional evidence to inspect |
| --- | --- |
| AscendC, Catlass or other Ascend device execution | [Target architecture and memory](references/ascend-targets.md) for the compiled target |
| Queues, overlap, buffer reuse, cross-core communication or mixed Cube and Vector | [Synchronization](references/synchronization.md) |
| Triton, TileLang, PyPTO or generated kernels | [DSL and lowering](references/dsl.md), plus target or synchronization checks when affected |
| Numeric path, coverage, validation, optimization or performance claims | [Testing and measurement](references/evidence.md) for the changed operator |
| Disputed or version-specific guidance | [Pinned sources and limits](references/sources.md) |

Check evidence for each changed path even when tests are untouched. Only
use backend-neutral checks for other platforms unless their own applicable
specification supplies a rule. Never transfer chip limits across targets.

## Challenge and report

Classify the basis of each candidate before assigning severity.

1. **Demonstrated violation.** Cite a governing contract, reproducible failure
   or source proof with a concrete reachable input, interleaving or capacity
   calculation. For conditional rules, first establish the target, API,
   version, dtype and active branch that make them binding.
2. **Evidence gap.** Identify the smallest missing check when the target,
   reachability or consequence is uncertain or sources disagree. A missing
   required deliverable can independently violate an explicit project rule.
3. **Optimization hypothesis.** Require evidence of material cost and a safe
   remedy before claiming a regression. Keep unmeasured tuning ideas out of
   findings, deductions and blockers. Offer experiments only when requested.

Try to disprove the problem using upstream guards, actual dispatch, reuse,
implicit synchronization and the baseline. Check whether the smallest fix
would break other supported paths. Drop disproved, historical or unnecessary
changes. A proven defect with an uncertain fix can specify the required
outcome and a differentiating test. No confidence arithmetic.

Return each surviving issue once with changed path and line, trigger, evidence,
impact, smallest safe remedy and a regression check. Separate material gaps
and skipped verification. The host owns consolidation, severity, feedback
and scoring. Standalone, order by impact using the project's scale and state
the reviewed scope even if no findings survive.
