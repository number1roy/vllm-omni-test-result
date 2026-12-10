# MindIE-SD 算子开发与测试专项包

版本：0.2.0。Python 3.10+，安装管理脚本只使用标准库，无网络依赖。

一个顶层 skill `ascend-op-testing` 包含精度、稳定性、性能、设备接入和批次运行参考资料。**仅用于 MindIE-SD 算子开发**，在此范围内优先于通用代码修改协议。保留既有包名和 skill 标识用于统一升级、卸载，名称中的 Ascend 不代表通用适用范围。本包是对固定上游版本的兼容适配，不是原文镜像，差异见 [来源与兼容约定](skills/ascend-op-testing/references/source-and-compatibility.md)。

| 工作 | 使用规则 |
| --- | --- |
| MindIE-SD 算子及直接配套测试开发 | 本专项层主导；按需读取 `operator-dev` 实现参考 |
| vLLM-Omni 等推理框架、MindIE-SD 非算子代码及通用代码开发 | `code-change-protocol-v2`、适用的 `code-change-protocol` 和框架技能 |
| 非 MindIE-SD 项目的算子开发 | 不使用本层，遵循目标项目与代码开发技能 |
| 纯文档和其他非代码内容修改 | 不自动要求本层或代码修改协议 |
| 算子与框架混合修改 | 按实际改动分别路由，并验证双方接口 |

仅在框架里调用 MindIE-SD 算子仍属于框架开发。按实际影响识别可执行逻辑、构建及运行行为变更，不以扩展名判断。用户要求和适用仓库约定继续遵守。

## 从此仓库获取

只检出本专项包，避免下载仓库中其他实验产物：

```text
git clone --depth 1 --filter=blob:none --sparse https://github.com/number1roy/vllm-omni-test-result.git
cd vllm-omni-test-result
git sparse-checkout set mindie-sd-operator-skill
cd mindie-sd-operator-skill
```

目录包含可独立管理的完整包。技能实际入口为 `skills/ascend-op-testing/SKILL.md`；请使用下列管理脚本安装，以保留完整性校验及统一升级、卸载能力。

## 安装与管理

下载或检出本目录后，在本目录运行（Windows 也可用 `py -3` 替换 `python`）：

```text
python scripts/manage.py install
python scripts/manage.py status
python scripts/manage.py verify
python scripts/manage.py uninstall
```

默认安装到 `CODEX_HOME/skills/ascend-op-testing`；未设置 CODEX_HOME 时使用 `~/.codex/skills/ascend-op-testing`。自定义 skills 根目录：

```text
python scripts/manage.py install --skills-dir "D:/my-codex/skills"
python scripts/manage.py uninstall --skills-dir "D:/my-codex/skills"
```

升级时从新版本包运行：

```text
python scripts/manage.py install --upgrade
```

管理器只操作自己的单个 skill 目录，并记录安装文件摘要。同内容重复安装不会重复创建；非本包目录、安装后修改的文件、额外文件或链接会阻止覆盖/卸载。遇到拒绝时先保留并核对用户改动，不通过强制删除跳过保护。使用相同的 skills 根目录执行后续管理。

安装并被宿主发现后，可明确调用：`使用 $ascend-op-testing 开发 MindIE-SD 的 XXX 算子并完成适用验收`。若当前会话未发现它，在新会话中确认技能列表。自动发现也必须先满足 MindIE-SD 算子开发范围；对范围外任务显式提及该名称也不把本层扩展为通用规则。该包未注册为应用插件，使用上述脚本整包管理；不要同时复制另一份同名 skill。

## 范围

以下能力只应用于 MindIE-SD 算子开发：

- 小shape CPU golden、大shape NPU对照、逐输出混合容差与固定输入稳定性压测。
- msprof op采集、架构/长度分档预热、原始样本与最佳kernel耗时汇总。
- 选卡先于初始化、A3逻辑设备映射、真实算子输入边界和MindIE-SD套件适配。
- 完整套件需要时的进度、部分汇总、显式续跑及按场景多设备调度。

它不会安装CANN、TorchNPU、编译算子或自动运行NPU测试；这些是执行具体测试时的环境前提。原有skills、AGENTS.md、配置与用户项目不随安装卸载变更。卸载不会删除此前生成的测试代码和实验产物。

## 包结构

```text
manifest.json
scripts/manage.py
skills/ascend-op-testing/
  SKILL.md
  agents/openai.yaml
  references/
tests/test_manage.py
```

测试入口：`python -m unittest discover -s tests -v`。打包验收结果见随包提供的 VALIDATION.md。
