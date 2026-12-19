# Source notes and applicability

These links identify the material behind the checks. The skill works offline.
Consult a source selectively when resolving a specific question within the
host's access policy. Pin a target-specific API, implementation, test or
adopted project rule before turning guidance into a finding. No automatic
downloads, updates or external skill installation are needed.

- [Ascend operator safety topics](https://gitcode.com/Ascend/agent-skills/tree/25ff511dc01e4db903e5ffdfd178425671881086/community/Op/ascendc-operator-code-review/references)
  cover arithmetic, overflow, pointers, resources, input validation,
  concurrency, interfaces and compatibility. Use concrete evidence and
  disproof. Do not combine overlapping signals into a confidence score.
- [AscendC and Triton playbooks](https://gitcode.com/Ascend/mindie-agent/tree/eb3a65c66b3cdd7eb2b141c09468d83491f82255/corpora/nodes/operators/skill-playbooks)
  and the [synchronization audit](https://gitcode.com/Ascend/mindie-agent/blob/eb3a65c66b3cdd7eb2b141c09468d83491f82255/corpora/nodes/operators/ascendc/sync/unit-ascendc-sync-audit-and-pipe-hazard-elimination-sop.md)
  provide investigation paths. Recheck hardware constants, compiler rules,
  queue abstractions and mixed-core synchronization against the active build.
- [General operator guidance](https://gitcode.com/yjy_ac/AscendC-ops-handbook/blob/97fa08da5ffea82bc008891412207b943002976e/05-开发常用约束/通用约束.md),
  [910B](https://gitcode.com/yjy_ac/AscendC-ops-handbook/tree/97fa08da5ffea82bc008891412207b943002976e/05-开发常用约束/arch910B)
  and [950](https://gitcode.com/yjy_ac/AscendC-ops-handbook/tree/97fa08da5ffea82bc008891412207b943002976e/05-开发常用约束/arch950)
  give examples for dispatch, transfer, arithmetic, memory, layouts and VF.
  In particular, the [950 checklist](https://gitcode.com/yjy_ac/AscendC-ops-handbook/blob/97fa08da5ffea82bc008891412207b943002976e/05-开发常用约束/arch950/950AscendC算子开发核心限制.md#L408)
  and [CrossCore discussion](https://gitcode.com/yjy_ac/AscendC-ops-handbook/blob/97fa08da5ffea82bc008891412207b943002976e/05-开发常用约束/arch950/核内HardEvent与核间CrossCore.md#L137)
  conflict on PIPE equality. Resolve it for the selected API or leave a gap.
- [Operator and layer test guidance](https://gitcode.com/yjy_ac/AscendC-ops-handbook/tree/97fa08da5ffea82bc008891412207b943002976e/06-开发工具/精度和性能测试)
  describes measurement boundaries and reference choices. The project's
  actual test contract decides what is required.
