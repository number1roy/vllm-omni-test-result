# PR #10256 复评分、补测结果与修改意见

**当前完整 PR 综合分 82/100；代码单独评分 74/100。四组补测已完成，代码验收门尚未通过。**

目标：[PR #10256](https://github.com/vllm-project/vllm-omni/pull/10256)，`[Model] Configure MiniMax-H3 decode tiles and preserve native groups`。head固定为 `a9b8738a6f80f33faf135cc25b1e2ea4e757cfe7`，merge-base为 `3f1d928f0fca2466fcf45ebe234fcb526787d21b`；审查完整13文件差异。当前六项CI成功，`mergeable=true`、`mergeable_state=blocked`，评分不替代维护者合并决定。

使用 `code-change-protocol`、InferMatrixCopilot `imreview` Direct、仓库 `review-pr`、`perf-gate`、`accuracy-gate`。Direct负责知识路由和结构门禁，数值由宿主按仓库规则和实际证据计算，不是另一个模型独立给分。

## 评分更正与最终评分

上一轮72/74漏用了仓库硬规则：`.claude/skills/review-pr/references/checks/review-score.md`明确规定，diff新增/改写任何解释性代码注释，Simplicity必须为0/3，源码、测试、脚本、配置均适用；SPDX、shebang、工具指令、docstring豁免。当前完整diff有23行此类注释。因此旧初评分作废，按相同证据重新计算应为**65/100、代码64/100**。补测完成后为**82/100、代码74/100**。此前参数增量90/93和实验载体代码90均不是完整PR评分。

| 维度 | 权重 | 修正初评 | 终评（0–3） | 依据 |
| --- | ---: | ---: | ---: | --- |
| 范围与意图 | 15 | 3 | 3 | decoder-local配置、两处构造入口、encode/audio/DiT边界清楚。 |
| 正确性与安全 | 25 | 2 | 2 | 本固定输入下同几何完整FP32/tile/RGB一致；继承的rank-local异常及完整服务清理仍有边界。 |
| 验证 | 20 | 2 | 3 | 已有332 CPU回归和六项CI；本轮7 CPU用例、32个NPU rank结果完成，四臂同head。 |
| 主张证据 | 30 | 2 | 3 | 同head四臂、独立网络诊断、峰值内存、重复原始FP32与可访问实际RGB/视频证据齐全；声明收窄到该工作负载。 |
| 简洁性 | 10 | 0 | 0 | 23行新增/改写解释性代码注释，按仓库硬规则计0。 |

终评 `round_half_up(100×245/300)=82`；代码评分排除Claim evidence，为 `round_half_up(100×155/210)=74`。综合分超过80，但代码分未超过80，且注释规范意见未修复，故**完整PR不满足 code-change-protocol 的全部验收门**。本轮只补实验，不更改产品源码或已有测试。

## 本轮补测结果

窗口2026-11-28 **22:41:02–22:48:45 Asia/Shanghai**，8×910B4-1物理卡0–7/HCCS；FL2VA原权重、FP16decoder autocast、native P8 stacking；完整冻结latent `[1,24,87,30,54]` FP32，每次输出294帧、864×480。四臂均同A9源码、tile_size256、tile_batch_size4；所有参数位于 `video_vae_decode`。

| 臂 | overlap | cross-chunk | 热态平均(s) | Sample SD(s) | peak allocated(GiB) | peak reserved(GiB) |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| native-default | 64 | OFF | 3.647139 | 0.000546 | 15.041740 | 15.728516 |
| cross-default | 64 | ON | 3.458281 | 0.000820 | 16.120745 | 16.669922 |
| native-geometry | 16 | OFF | 2.064045 | 0.000886 | 14.829610 | 15.259766 |
| cross-geometry | 16 | ON | 1.869598 | 0.000603 | 15.792618 | 16.298828 |

仅计完整驻留 Video VAE `decode_latent`，前后同步NPU、每次取max rank；一轮预热排除，三次热态入均值。网络计数/计时、原始精度捕获与FP32重跑是另外的调用，不进均值。不使用整体推理/HTTP计时。

- 原生geometry独立对照：**1.766986× /43.406447%**，节省1.583093s；`max(B)<min(A)`、节省`>3F`通过，F=0.001669168s。GEMM漂移0.706%/0.746%，无>1%单调漂移，未触发A/B/A。该稳定结论限定此冻结工作负载。
- Scheduler独立观测：默认geometry时延降低**5.178250%**，overlap16降低**9.420679%**；peak allocated增加**1.079005/0.963008GiB**。只记录本窗口消融，**不声明cross-chunk稳定加速**。
- Geometry把全局tile样本255→136，减少46.667%；独立网络forward同步跨度约占诊断阶段94.4%–95.5%。该跨度包含host dispatch与设备完成等待，不是纯kernel时间，不能继续推断某个单算子或把余量当host开销。
- 默认scheduler把rank负载[34,34,34,34,34,34,34,17]均衡至[32,32,32,32,32,32,32,31]，forward17→8；overlap16样本量不变，forward17→5。全部实际`w1`输入为3D，两个调度臂active/complete，无projection fallback。

## 精度与实际输出

每臂18个FP32 chunks（17×17帧+5帧）两次独立重跑，逐块shape/dtype/原始字节身份与有序stream hash一致。相同geometry的调度OFF/ON，完整FP32 chunks/stream、普通uint8及RGB相同；跨rank以输入内容身份对齐的全部tile输出multiset相同：默认255样本、overlap16为136样本。保留重复项，不把set相同当完整对拍。

按chunk顺序的stream hash不是规范连续BCTHW Tensor hash；相同分区的逐块字节身份相同支持对应完整视频相同。每份RGB365,783,040字节，完整FP32流1,463,132,160字节。

两个geometry的RGB不同，属于有损选项。新输出分别与此前无损RGB原片完整hash一致，故复用原全294帧质量结果：**PSNR48.053870dB /SSIM0.995148**，最低帧SSIM0.993584、第81帧。第0/147/293帧配对图已检查，未见明显结构错位；这只是抽查，不声称通用质量合格。观看预览为<10MB H.264有损编码，不作为质量指标输入。

## 修改意见与闭环

### 必须整改：删除diff新增的解释性代码注释

当前23行分布如下；完整文本与行号见 `comment-policy-findings.json`。最小方向是删除这些新增注释，把必要不变量放入已有docstring/文档或用清晰命名、类型、断言表达，保留许可证与工具指令。

| 文件 | 行号（head A9） | 数量 |
| --- | --- | ---: |
| `benchmarks/diffusion/minimax_h3_vae_precision.py` | 23 | 1 |
| `tests/diffusion/models/minimax_h3/test_minimax_h3_vae_cross_chunk_tiling.py` | 198 | 1 |
| `tests/diffusion/models/minimax_h3/test_minimax_h3_vae_native_groups.py` | 26, 27 | 2 |
| `vllm_omni/config/environment_variable_inventory.py` | 249 | 1 |
| `vllm_omni/diffusion/models/minimax_h3/vae_reshape.py` | 72, 73, 157, 158, 159, 230, 231, 280, 289, 290, 345, 346, 414, 415, 575, 576, 680, 681 | 18 |

这项源码/测试整改不在本轮实验范围；没有执行。已有测试属于冻结资产，不能静默删注释或修改断言。若后续明确授权修改这些测试文件，必须单独说明文件/位置/改动并保护测试行为，再做代码复评；当前不通过代码门。

### 其他建议和已补意见

| 意见 | 处理 | 状态 |
| --- | --- | --- |
| 瓶颈、用户价值、逐项同head消融 | 完成四臂、网络工作量与同步跨度、时延/内存表；收益分别报告。 | 本轮证据已闭环 |
| 原始浮点一致性、2D旁路 | 全量FP32两次重跑与同geometry对拍、全部tile输出身份、真实w1维数。 | 对该冻结输入闭环 |
| shared-model single-flight | production worker RPC同步执行；已有恢复用例，本轮诊断后再次正常FP32 decode。 | 当前路径有支持；未来并发需重审 |
| rank-local异常后peer timeout | CPU Gloo探针两路径均约3s，原生已有；无真实NPU OOM/HTTP故障证据。 | 继承风险记录；通用故障协议另立范围 |
| `vae_reshape.py:682`重复denormalization | 实际重复物化存在；建议后续先独立量化成本，再在adapter现有边界复用tensor，覆盖普通/streaming、回退及callback失败。 | 后续优化；本轮未修改 |
| wave/gather重复 | 不直接删除，native groups、成员顺序、padding、collective次序与replay仍有独立约束。 | 保留必要机制，局部简化另行验证 |

代码规范问题不能靠增加实验抵消，也不把继承的model层超时当本PR独有回归。

## 验证与交付

- 已发布332 CPU回归/六项CI与本轮7个CPU载体用例通过；本轮没有改产品或已有测试，因此未重复执行全部332用例。
- 四个launcher退出0、32个rank报告complete；每臂退出后卡0–7空闲，自有PID/start-time已结束。随后卡组占用来自其他任务，未操作它们或Arnold。
- 运行后6802个源码、18个模型/配置、固定latent和8个载体文件hash全部匹配。原输入不变。
- 本轮测量是自验证，精度结论限定同模型/形状/dtype/拓扑；真实NPU OOM、完整服务故障清理、CUDA和其他shape不由此补测证明。

[完整实验报告](pr10256-same-head-report.md)、[四臂分析](pr10256-same-head-analysis.json)、[原始rank记录](pr10256-same-head-evidence.zip)、[资源释放](pr10256-same-head-evidence.zip)、[评分JSON](pr10256-same-head-review-score.json)。

公开ZIP和<10MB预览将追加到现有PR10256结果目录；历史文件保留，ZIP排除视频/RGB/YUV与原始float/tile输出样本。原PR正文只追加本窗口证据链接，代码head不变。发布回执另行记录。
