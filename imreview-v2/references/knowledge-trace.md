# Recording Direct review knowledge usage

Retain `knowledge_trace.trace_id` and use the same `repo`, `task_id` and a stable
`step_id` on `doc_read` and `doc_search`. Pass `trace_id` and `repo` to
`validate_direct_review`.
Forward the plan's `knowledge_usage` containment receipt unchanged where required.
When knowledge-usage tools exist, batch `record_knowledge_usage` for actual
exposures and explicitly checked rules once per meaningful step, before
completion closes the trace. Keep each batch within server limits (up to 100
events on 0.2.0). Use
`content_provided` with `source_exposure_id` and `boundary="host_context"`.
Record source/test evidence at the frozen head and actual validation environment,
then assessments with provided document/rule identity, applicability,
verification, rationale, check and evidence IDs. Use only references that
belong to the exposure. The following batch illustrates the event fields.

```json
[
  {"event_type":"content_provided","step_id":"review.source","exposure":{"source_exposure_id":"<returned exposure ID>","boundary":"host_context"}},
  {"event_type":"evidence_registered","step_id":"review.source","evidence":{"evidence_id":"source-check-1","kind":"source","path":"<repository-relative source path>","source_revision":"<pinned head SHA>","summary":"<actual observed behavior>"}},
  {"event_type":"assessment_recorded","step_id":"review.source","assessment":{"document_id":"<provided knowledge path>","rule_id":"<explicit rule ID>","exposure_ids":["<returned exposure ID>"],"applicability":"applicable","verification":"unresolved","rationale":"<why the rule applies>","check":"<check actually performed>","evidence_ids":["source-check-1"]}}
]
```

Omit `rule_id` when none is explicit. Submit with trace/repo and a step-unique
idempotency key. Reuse evidence. Do not read or assess extra knowledge for telemetry.
Missing evidence stays unresolved. Quick maps do not prove full rules were read,
and unassessed knowledge alone does not prove a source-review gap.

## Trace finalization

A successful Direct validation may close a trace immediately. A finished
status is immutable. Check the trace's `session_status`, or obtain
`get_knowledge_trace(trace_id=..., repo=...)` and inspect `session.status`.
The general trace health field can differ from the session state.

1. Record all authorized usage and recheck the pinned target, verified findings
   and required coverage before a call that could close the session.
2. If continuing the same review, leave a running trace open. If stopping with
   known incomplete review work, a stale target or an unrepresentable gate,
   keep Direct incomplete. On auto-closing servers skip the completion call
   in this case. For a terminal interruption, only on a confirmed running
   session call `finish_knowledge_trace(status="interrupted", trace_id=..., repo=...)`.
3. When ready for a full conclusion, validate with the real evidence. Check
   both the gate and the returned session state. If validation failed and the
   review is ending, interrupt only a still-running session. Do not close
   a finished trace again. If a session status is unknown, degraded or at
   odds with the outcome, report the trace limitation. Do not claim the
   trace certifies the verdict or rewrite a closed record after drift.

An unavailable runtime test alone need not prevent completion of a source
review. Decide whether an applicable acceptance requirement remains unresolved
and describe its effect separately.
