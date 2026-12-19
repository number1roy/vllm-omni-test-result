# Cover changed behavior once

Use the pinned diff, applicable project rules, Direct checklist and verified
knowledge. Reuse the owner audit, ingress matrix and producer-to-consumer trace
in `general/review/guides/review-execution-contract.md` when available within
the navigation policy. Keep them internal. A short
evidence note is enough for a simple path unless a project requires a report.

## Compare routing with the diff

Compare every changed path and the behavior it touches with
`routing.scope_validation`, the owners actually in `knowledge_routes` and
any unmatched files. `ready` can accompany partial matches. Title/body can
select a single route for a change spanning multiple owners. Files absent
from the path map can still change behavior through tests, packaging or CI.
Owner hints are leads. Open only permitted, relevant pages within the budget.
Trace affected contracts in source even when a route is missing. Record which
required checks remain unsupported. A missing optional page alone does not
prove a missed defect.

## Follow each distinct change

1. Identify changed contracts and values, including deletions, defaults,
   aliases, public flags, serialized fields and newly reachable behavior.
   Enumerate applicable owner rules and triggered groups, including core.
2. Map supported ingress → dispatcher → transformations → actual consumer →
   externally observable result. For multiple input sources or stages, check
   precedence, conflicting inputs, propagation and per-stage defaults. Verify
   that each consumer uses the supplied value.
3. Check the ordinary, feature-on, unsupported, failure and fallback paths
   where reachable. Exercise the enabled contract independently. For runtime
   changes follow partial initialization, exception propagation, timeout,
   cancellation, join, cleanup, shutdown and final output. For resource changes
   follow reservation to actual consumption, warmup and low-resource behavior.
4. Inspect existing tests and guards at the pin. Verify the assertions bind to
   production behavior. Ask which regression survives if the changed operation
   is removed. Check bug fixes against the original failure. Compare CI selector,
   markers and workload with the claimed test plan. Check new dependency calls
   against the lowest supported version, including native API boundaries.
5. For new public API candidates inspect indirect coverage and triviality before
   reporting a real gap. With `no_diff` enumerate additions from the local diff.
   Apply applicable checklist limits and repository acceptance rules.

## Classify by behavior

A docs-only budget is a cost ceiling. Determine the checks from the content.
Changes to dependencies, build files, CI, executable examples or generators
can change behavior even under `docs/` or `recipes/` or in `*.txt`. Check the
affected behavior within the issued limits. For pure prose, check diff hygiene,
links and the referenced live contract. Skip irrelevant runtime setup.

## Stop condition

For each applicable rule use the contract's `PASS`, `FAIL`, `MISSING_EVIDENCE`
or `NOT_APPLICABLE` with evidence or a reason. Keep the appropriate schema
for each matrix. Do not substitute rule labels for path evidence. A path is
covered when it has a supported finding or a supported no-issue conclusion.
After a candidate is dropped or merged, revisit the affected path's disposition.
Missing required rules, ingress, consumers or minimality checks keep the review
partial. Stop adding searches once the required paths are resolved.

If a formal report is requested, follow its full schema. The report checker
checks structure. Reserve `--require-clean` for a requirement of no open issues.
An accurate review can contain confirmed defects.
