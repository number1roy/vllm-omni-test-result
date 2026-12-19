# Direct protocol

Use the connected tool schema and returned plan for this release. The names
below describe the standard Direct workflow. Keep one host-owned evidence
packet for both passes and distinct fields for review coverage, tool validation,
runtime verification and snapshot validity.

## Plan and budget

After the first host update and disclosure check, call `review` once with
nonempty `target` (the actual PR or local target), `mode="direct"`, adapter
`repo`, `title`, `body`, repository-relative `changed_files` and a globally
unique stable `task_id`. Supply available, permitted metadata honestly.
Set `expected_head_sha` to the observed full 40-hex commit when supported.
Pass the permitted frozen unified `diff` when available. Omit `include_score`
in Direct. Default to `post=false`. Never infer live head freshness from plan
acceptance. For uncommitted work use the real HEAD as the commit reference
and fingerprint the edits separately. If a required binding cannot be made,
report the gap and use permitted local evidence.

Use `first_review_checklist`, `navigation_policy`, `completion_gate` and
`execution_budget` together. Respect limits on reads, search results, output,
validation and total calls across both passes and any helper. Reserve capacity
for challenges, feedback, freshness and finalization. Use the one-time
extension only for a stated unresolved P1 or high-risk contract. For a separately
authorized durable extension follow [continuation](continuation.md) only if the
server advertises `direct-continuation/1` and all required operations.

## Read knowledge

* Use embedded `quick_map` and bounded `related_knowledge` first. Read
  `mandatory_review_guides` as directed, including `simplification-audit.md`
  when required. A route with `read_required=true`
  or `quick_map_status` other than `ok` requires opening its page. Otherwise
  expand only to resolve a concrete blocking ambiguity. For incomplete
  related excerpts use only `navigation_policy.related_document_read_paths`
  when needed. Respect the returned route cap and stop index navigation.
* For `doc_read(path=..., offset=...)` use a verified relative ID for that
  document from `relative_path`, a matching exposure's `document_id`, or
  a confirmed knowledge root and exact path. The ID is the value of `path`.
  Standard scopes are `general/` and the selected `repos/<repo>/`. Never pass
  an absolute path, guess the root or strip an arbitrary prefix. A fallback
  root `AGENTS.md` can remain outside scope even as a relative path.
* Reuse `repo` and `task_id` on reads. Forward the original `knowledge_usage`
  receipt unchanged on reads, searches and validation when issued. With
  a trace follow [knowledge trace](knowledge-trace.md) from the first read.
  Keep the document identity fixed and follow increasing `next_offset` values
  until exhausted or the required section is complete. A page can span calls.
  Respect the advertised accounting and count every operation against applicable
  limits. Stop on an error, repeated offset or exhaustion. Mark missing required
  text and its review impact. Never bypass containment.

## Before final validation

Reconcile surviving anchors with [PR feedback](pr-feedback.md), record actual
knowledge use, and check host coverage and freshness first. A known terminal
partial review must remain partial. If validation would prematurely close a
live trace, follow [trace finalization](knowledge-trace.md). Never synthesize
fields to force a pass or failure.

Before declaring Direct complete or publishing a final comment, call
`validate_direct_review` with the supported fields below.

| Field | Value |
| --- | --- |
| `repo`, `trace_id`, `knowledge_usage` | Selected repo, returned trace identity and original receipt where applicable. No invented IDs or extra host states. |
| `evidence_head_sha` | Full observed commit matching the evidence and any trace. Require a separate local fingerprint for uncommitted edits. Never substitute a tree, file hash, prefix or dummy SHA. |
| `existing_feedback_status`, `finding_dispositions` | Explicit status. Only `checked` carries dispositions. Reconcile with every verified candidate even if the tool accepts an empty list. |
| `subtraction_signal` | `triggered` for an added or expanded helper, class, fallback, compatibility branch or public behavior. Otherwise `none` and omit both evidence fields. |
| `subtraction` or `minimality_proof` | When triggered, supply actionable items or a concrete proof as below. |
| `final_comment_count` | `1` for one consolidated final review, regardless of finding count. This does not authorize posting. |

Each subtraction item needs a real `anchor` (path and diff line), `action`
beginning with `DELETE`, `DEFER`, `INLINE`, `MERGE` or `MOVE`, and concrete `risk`.
For a retained design explain `scope_ledger`, `abstraction_census` and
`why_no_safe_deletion` with source-specific facts. The current minimum of 12
trimmed characters per field cannot establish truth. Do not invent work to
satisfy it.

## Degrade honestly

If the service is unavailable, disallowed, unsupported or missing a required
capability, continue permitted local checks under the same evidence standards.
Use accessible project knowledge within its access rules. Retain existing
limits. Report which calls, guides or claims could not be checked. Keep
Direct unvalidated or partial when the required evidence cannot be represented
truthfully, including a missing usable commit. A structural `partial_review`
cannot count as complete. Resolve specific omissions from the same packet
within budget. Never restart planning for more calls, switch to Strict, or
infer approval from `complete` or `publish_ready`.
