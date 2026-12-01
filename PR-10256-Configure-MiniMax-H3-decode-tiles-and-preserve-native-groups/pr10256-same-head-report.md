# PR #10256 同 head 四臂补测报告

> Current parameter claims and produced-media precision evidence: [complete T2VA20 report](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/report.md). The historical content below retains its original revision/window; current full-input reruns and replacement status are in the [replacement index](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/history-replacement-index.json). Older partial/cropped/two-step material is superseded for current media claims.

固定 head：`a9b8738a6f80f33faf135cc25b1e2ea4e757cfe7`；merge-base：`3f1d928f0fca2466fcf45ebe234fcb526787d21b`。本轮验证已发布完整 PR 的 decoder geometry 与 opt-in cross-chunk 调度，产品源码未更改。

## 实验口径

窗口 **22:41:02–22:48:45 Asia/Shanghai，2026-11-28**。8×Ascend 910B4-1、物理卡 0–7、HCCS；原始 FL2VA 权重，FP16 decoder autocast，native tile parallel P8 与 stacking。Nightly：vLLM 0.34.0、torch 2.10.0、torch_npu 2.10.0.post7、CANN 9.3.0、driver 25.5.0。完整冻结 latent `[1,24,87,30,54]` FP32，输出 294 帧、864×480。四臂均为 tile_size=256、tile_batch_size=4；参数位于 `video_vae_decode`。输入 tensor SHA-256：`d0393005b059bbaabbe90b07226e9f8574f0550099a07cc38b2b732dbe550fdf`。

性能只计真实驻留 `video_vae.decode_latent`，每次前后同步 NPU，取 max rank；含网络 forward、空间合并与通信，排除模型装载、输入搬运、CPU 拷贝、哈希和媒体编码。每臂 1 次完整同形预热 +3 次热态。随后独立 timing/count 诊断、per-tile/FP32 流诊断及 hooks 恢复后的第二次 FP32 流；这些诊断调用均不进均值。

## 四臂时延与显存

| 臂 | overlap / scheduler | Hot1 (s) | Hot2 (s) | Hot3 (s) | Mean (s) | Sample SD (s) | peak allocated (GiB) | peak reserved (GiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| native-default | 64 / OFF | 3.646522 | 3.647334 | 3.647560 | 3.647139 | 0.000546 | 15.041740 | 15.728516 |
| cross-default | 64 / ON | 3.459153 | 3.457527 | 3.458163 | 3.458281 | 0.000820 | 16.120745 | 16.669922 |
| native-geometry | 16 / OFF | 2.064389 | 2.063039 | 2.064708 | 2.064045 | 0.000886 | 14.829610 | 15.259766 |
| cross-geometry | 16 / ON | 1.868945 | 1.870132 | 1.869718 | 1.869598 | 0.000603 | 15.792618 | 16.298828 |

peak 为全部正式样本、全部 rank 的最大值，包含已驻留模型与 decode 临时分配，不等于纯 activation 内存。每次 decode 已独立 reset peak；正式样本之后的少量标量 rank 汇集也包含在峰值读数中。

## 每项独立消融

| 对照 | 节省 (s) | speedup | 时延降低 | 解释范围 |
| --- | ---: | ---: | ---: | --- |
| native-default → cross-default | 0.188858 | 1.054610× | 5.178250% | 本窗口 scheduler 观测；不作稳定声明 |
| native-geometry → cross-geometry | 0.194447 | 1.104005× | 9.420679% | 本窗口 scheduler 观测；不作稳定声明 |
| native-default → native-geometry | 1.583093 | 1.766986× | 43.406447% | 原生 geometry 重复验收 |
| cross-default → cross-geometry | 1.588682 | 1.849745× | 45.938505% | scheduler ON 时的 geometry 观测 |

**原生 geometry 通过事前重复门槛**：`max(B)=2.064708 < min(A)=3.646522`；`F=0.001669168 s`、`3F=0.005007505 s`，节省 `1.583093325 s >3F`。两臂 reference GEMM 最大漂移 0.706% / 0.746%，均低于 5%；均未触发 >1% 单调漂移，未追加 A/B/A。所得 **1.766986× / 43.406447%** 仅支持本冻结配置和测量窗口。极差门是操作门槛，不是统计置信区间或跨工作负载保证。

cross-chunk 默认几何观测为 5.178250%，几何16观测为9.420679%；继续不声明 cross-chunk 稳定加速。其 peak allocated 分别增加 **1.079005 GiB / 0.963008 GiB**，reserved 分别增加 **0.941406 GiB / 1.039062 GiB**。这是时延与额外内存的取舍，不是显存优化。两个收益不能相加，所有对照采用各自同窗分母。

## 瓶颈与工作量

| 臂 | 每 rank forward 次数 | 每 rank tile samples | 全局 tile samples | max rank 网络跨度 / 诊断阶段 |
| --- | --- | --- | ---: | --- |
| native-default | [17, 17, 17, 17, 17, 17, 17, 17] | [34, 34, 34, 34, 34, 34, 34, 17] | 255 | 3.481015 / 3.655557 s (95.225%) |
| cross-default | [8, 8, 8, 8, 8, 8, 8, 8] | [32, 32, 32, 32, 32, 32, 32, 31] | 255 | 3.305034 / 3.460778 s (95.500%) |
| native-geometry | [17, 17, 17, 17, 17, 17, 17, 17] | [17, 17, 17, 17, 17, 17, 17, 17] | 136 | 1.952847 / 2.068738 s (94.398%) |
| cross-geometry | [5, 5, 5, 5, 5, 5, 5, 5] | [17, 17, 17, 17, 17, 17, 17, 17] | 136 | 1.773624 / 1.871600 s (94.765%) |

当前瓶颈在 native `model.decode` 的网络 forward 区间：各臂 max rank 网络跨度约占独立诊断阶段的 **94.4%–95.5%**。此跨度包括 host dispatch、hook 开销与设备完成等待，不能解读为纯 NPU kernel 时间；阶段减网络跨度的余量不能直接解读为 host 时间。没有采集 kernel profiler，不能继续定位到某个单算子。

geometry 将网格 3×5 改成 2×4，完整 tile 工作量 255→136，减少46.667%；原生最重 rank 由34→17个样本，网络跨度3.481015→1.952847 s。scheduler 保持同几何 tile 工作量和 native group 成员：默认几何由[34,34,34,34,34,34,34,17]均衡为[32,32,32,32,32,32,32,31]，每 rank forward 17→8；overlap16 每 rank样本仍17，forward17→5。默认 waves=[32,32,32,32,32,32,32,31]，几何16 waves=[32,32,32,32,8]，两臂 active=true、status=complete、projection fallback_calls=0。

已发布 decoder 的 `ff.w1` 所有实际输入均为3D：四臂计数分别4896、2304、4896、1440；本输入下没有进入非3D旁路。该证据只覆盖此发布模型，不证明未来 decoder 变体的维数。同步 worker RPC loop 为 single-flight 提供源码支持，包装方法与 hooks 的恢复另有 CPU 用例。

## 精度与产物

每臂重复 FP32 流均由18个chunks组成（17×17帧+5帧），shape/dtype/逐块SHA以及完整有序流hash两次相同。所有正常 uint8 输出重复身份相同，诊断 RGB 与普通 decode RGB 相同。

| 同几何对照 | 完整 FP32 chunks/stream | 每 tile 原始输入/输出 multiset | 普通 uint8 / RGB |
| --- | --- | --- | --- |
| native-default / cross-default | 字节身份一致 | 255样本，含输入/输出shape、dtype、SHA全部一致 | 一致 |
| native-geometry / cross-geometry | 字节身份一致 | 136样本，含输入/输出shape、dtype、SHA全部一致 | 一致 |

FP32完整流的字节长度为1,463,132,160；每份RGB为365,783,040字节。原始uint8 hash采用BCTHW布局，RGB采用BTHWC布局，二者不应互相比较。按chunk顺序的FP32流hash不是规范连续BCTHW Tensor hash，但相同chunk分区的逐块字节身份相同支持该完整视频一致。原始每tile输出通过输入内容身份跨rank重排对齐，保留重复项，不用只比较集合。

| geometry | FP32 stream SHA-256 | RGB SHA-256 |
| --- | --- | --- |
| native-default（同几何 cross 相同） | `1ead4ab3ab0954646e7858bc1dd5202bdcd8cd5fa23a27439fe86e3b1882066c` | `fc01e1cf49cb1cf3893904d6513296bfe6f682e8ea52561f9d478a6a46199aed` |
| native-geometry（同几何 cross 相同） | `f79dadce18cb642c93ac864d1dcfa712d67da6458daa0d8d9f40b9d4b3ee0cee` | `6ed4bbdb9dfa2db19aab7c8018730b82d7ffb74c59612548af9e4678d3e39112` |

geometry之间RGB不同，属于有损选择。两个原生几何的完整RGB与上午已冻结的无损RGB原片逐字节身份一致，因此复用原质量计算：**PSNR 48.053870 dB / SSIM 0.995148**，最低帧SSIM0.993584、零基第81帧，全294帧无裁剪/缩放。新窗口没有重新生成不同内容，也没有用有损预览计算质量。

本轮精度是自验证，有固定输入、原始tile/float样本dump与全量身份记录；它不外推跨形状、不同dtype/模型或其他平台。历史30配置正/负矩阵仍按其原冻结版本解释。

## 异常路径与验证边界

两rank CPU Gloo控制流探针分别使用原生真实 `tiled_decode` 方法与当前 balanced wave，网络用数值夹具。rank1局部错误，rank0均约3s barrier timeout。此行为在原生已存在，属于继承风险；不是本PR新引入回归。该探针不证明真实NPU OOM、完整HTTP服务的终端错误或服务 teardown。通用异常协议不在本轮代码修改范围。

7个CPU实验载体验证通过；已发布head的332个CPU回归和六项CI成功作为原有证据，本轮产品源码和已有测试都未更改，因此没有重复运行全部332用例。出库完整PR重新评分与单独代码得分见配套复审报告；实验载体初代码90与整个PR评分分开。

四臂launcher全部exit0，32个rank结果均complete，运行前/后卡快照与PID/start-time表明本轮自有资源已释放。较晚的卡组占用属于随后任务，没有操作这些进程或Arnold。运行后核验6802个源码文件、18个模型/配置文件、冻结latent与8个载体文件的SHA全部一致。

## 原始证据与复现

- [四臂分析](pr10256-same-head-analysis.json)、[原始重复计时](pr10256-same-head-evidence.zip)、[逐rank记录](pr10256-same-head-evidence.zip)、[运行日志与身份](pr10256-same-head-evidence.zip)。
- [源与模型冻结](pr10256-same-head-evidence.zip)、[完整性复核](pr10256-same-head-evidence.zip)、[资源释放](pr10256-same-head-evidence.zip)、[质量复用证明](pr10256-same-head-evidence.zip)。
- [CPU异常对照](pr10256-same-head-evidence.zip)、[测量脚本](pr10256-same-head-evidence.zip)、[诊断脚本](pr10256-same-head-evidence.zip)。

复现需从head A9完整源码开始，配置同一nightly运行时、完整FL2VA模型和冻结latent，保留native stacking。每次使用新目录，source/env路径按复现机器调整；先核对空闲卡与源码/权重签名，再运行四臂driver。公开ZIP携带精确脚本、输入、变更13文件、完整PR diff及原始rank记录；权重为外部依赖。公开包不含视频、RGB/YUV和原始float/tile视频样本；这些本地样本保留用于复核。

```bash
python3 -m pytest test_measurement.py test_diagnostics.py -q
python3 -u run_window.py > logs/window-driver.log 2>&1
```

调度与几何取值仅适用于本模型，不能用其他窗口绝对秒数作为此窗口分母。使用host性能计时不能外推整个推理、吞吐、成本或服务稳定性。
