# Challenge each proposed finding

Use the pinned diff and the first pass's evidence. For each candidate, first
try to explain why the implementation could be correct. Check the strongest
plausible explanation against source. Spend new reads only on decisive unknowns.
Keep a short internal record of the anchor, evidence for and against, outcome
and any remaining gap. Use one line per candidate when that suffices.

## Seven decisions

1. **Fact.** Read the changed hunk and relevant surrounding implementation.
   Distinguish a reproducible observation, a consequence proved by source and
   a hypothesis. Check that the cited test actually exercises that code.
2. **Attribution.** Compare the same case against the baseline. Identify what
   changed in reachability, output, ownership, cost or obligation. A touched file
   alone cannot establish a regression. For a deletion use the old-side anchor.
3. **Trigger.** Trace a supported caller and input to the consequence. For a
   design, test or policy finding use the concrete affected maintenance task,
   lost regression coverage or applicable rule instead of inventing runtime input.
4. **Counterevidence.** Seek the strongest disproof. Check upstream guards,
   public entry points, types enforced at runtime, configuration constraints,
   fallback handling, baseline contracts and exemptions. A type hint alone
   need not constrain every caller. Test both sides of a feature flag.
5. **Necessity.** State what goes wrong if the diff stays as written. Require
   a specific failure, material cost, unmet acceptance requirement or applicable
   rule violation. Drop preferences, speculative future consumers and insurance
   checks with no demonstrated benefit.
6. **Fix.** Compare leaving the code alone with the smallest safe change.
   Check other callers, compatibility, failure semantics, ownership, overhead
   and distinct test coverage. Reject fixes that silently ignore a user request
   or add needless layers. If a defect is proven but the exact implementation
   is uncertain, state the required behavior and a discriminating test. Preserve
   the finding without prescribing an unverified patch. For a test fix,
   trace the proposed steps against the original failure. Check the order of
   setup, handoff, cleanup and assertions so the test fails on the broken path.
7. **Severity.** Use the project's scale. Calibrate with the supported trigger,
   impact, frequency where known, blast radius, recovery and available workarounds.
   A narrow trigger can still cause severe harm. Distinguish confidence from
   impact. Uncertainty about existence requires a gap. Lower severity cannot substitute for proof.

## Evidence by type

| Candidate | Check before retaining it |
| --- | --- |
| Runtime or API | Walk from ingress to visible failure. Compare the prior contract. For concurrency, give a feasible ordering and the missing guarantee. |
| Simplification | Establish equivalent behavior on every affected boundary. Look for registration, reflection, plugins, generated dispatch and external use. Preserve independent validation and compatibility consumers. Show the net reduction after coupling and migration costs. |
| Test | Name the mutation or original regression the test should catch. A fixture echo proves little. Treat two tests as duplicates only when inputs, paths, assertions, devices and failures truly overlap. |
| Policy | Cite the governing text, version, scope and exemption check. Apply a proposed new rule only when it actually governs this change. |
| Performance or quality | Compare like-for-like raw runs and outputs under [claim evidence](claim-evidence.md). Distinguish missing acceptance evidence from a demonstrated regression. |

## Decide and consolidate

* `KEEP` retains the supported claim, anchor, impact and safe remedy.
* `REVISE` narrows or corrects the claim, anchor or remedy. Recheck the revision.
* `RECLASSIFY` changes severity while retaining the verified evidence.
* `DROP` removes a disproved, out-of-scope or unnecessary recommendation.
* `GAP` records the material missing evidence and the narrow check that could
  resolve it. Keep it out of confirmed defect counts and defect deductions.
  An unmet evidence requirement may independently affect acceptance or scoring.

Example. A new call dereferences `device.name`. If every supported entry enforces
a non-null device, drop the redundant guard. If a new direct entry bypasses that
guarantee, cite that entry. If the caller explicitly requested acceleration,
check whether an unsupported device must raise before suggesting a silent skip.

Group only issues sharing both root cause and remedy. Keep distinct triggers,
anchors and PR thread mappings. Recheck any materially changed conclusion.
With zero candidates, still verify first-pass coverage. There is no quota
for findings, removals or severity changes.

For novel, contradictory or still-unresolved high-risk cases, a permitted
independent reviewer may check one bounded question using the same evidence,
permissions and remaining budget. Prefer this for consequential blockers,
lifetime races or destructive simplifications when the answer could change.
Supply the pinned case and contract without a desired outcome. Resolve disagreement
from evidence. Never start a second generic review, replenish the budget, or
claim independence if the host performed both passes.
