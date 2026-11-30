# #9413 20步 T2VA：峰值显存补证（2026-11-30）

结论：在相同 20 步 T2VA 配置下，PR ON 的请求窗口 HBM 峰值约为 main/OFF 的 52.4%。main/OFF 每卡峰值 25,522 MB、8 卡合计 201,846 MB；PR ON 每卡 13,370 MB、8 卡合计 106,823 MB。该补证只补 `perf-verification.md` 要求的 peak memory artifact，不改变上一轮 VAE decode 计时结论；INT8 仍是有损优化。

## 冻结配置

- main `dda822f4a7e1839b34abc09a2cbb4dbee07ee7eb`；PR head `f775673cc5969c4beb6606cd994d9d37dff0c019`（在 `10bd61c` 上只删除 7 行测试注释，生产源码不变）。运行的冻结树为 `532fdb46867e11ae5479a52623f27c3ad148cc55` 加既有补丁，生产源码与发布树一致；完整 diff 见 `candidate-full.diff`，源码身份见 `source-manifest.json`。
- 输入 `Two red balloons float up past a brick building at dawn.`，FL2VA checkpoint，seed 42，DiT 20 steps，24fps / 294 帧 / 12.25s；原生 736×1280。
- 8×Ascend 910B4-1（物理 8–15；运行期间 0–7 被另一 vLLM-Omni 服务占用，本实验未触碰），CANN 9.3.0、vLLM 0.34.0、torch_npu 2.10.0.post7；USP8、ring1、text TP8、VAE tile8、eager、layerwise offload、TORCH_SDPA。所有臂 DiT INT8，仅 PR ON 开 Video VAE INT8。
- 臂：`main-a1` → `pr-off` → `pr-on`；每臂 1 次预热 + 1 次正式请求，串行执行，整轮持有同一组卡锁；臂间只释放本实验服务。

## 采样方法

- 服务启动前用 `npu-smi info` 记录同卡基线；请求期间每 0.5s 采样一次，解析 8 个可见 rank 的 `HBM-Usage(MB)`。
- 请求峰值取 curl 请求窗口内的逐卡最大值；VAE 窗口峰值取 `MiniMaxH3Pipeline.video_vae.decode_latent` 日志窗口内的逐卡最大值。
- `attributed = peak - baseline`，用于扣除驱动/空闲占用；绝对值与归因值都保留。
- 采样在进程外执行，未使用 torch/msprof kernel profiler，不影响计时口径。

## 请求窗口峰值

| Arm | 基线 max (MB) | 整服务峰值 max (MB) | 归因整服务 max (MB) | 正式请求峰值 max (MB) | 归因正式峰值 max (MB) | 正式 8 卡合计 (MB) | 归因 8 卡合计 (MB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| main-a1 | 3,512 | 25,522 | 22,016 | 25,522 | 22,016 | 201,846 | 173,809 |
| pr-off | 3,512 | 25,522 | 22,016 | 25,522 | 22,016 | 201,846 | 173,806 |
| pr-on | 3,513 | 13,481 | 9,978 | 13,370 | 9,858 | 106,823 | 78,781 |

## VAE decode 窗口峰值

| Arm | VAE 窗口 (s) | VAE 窗口峰值 max (MB) | 归因峰值 max (MB) | VAE 窗口 8 卡合计 (MB) | 归因 8 卡合计 (MB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| main-a1 | 7.470 | 25,521 | 22,016 | 201,846 | 173,808 |
| pr-off | 7.422 | 25,522 | 22,016 | 201,846 | 173,806 |
| pr-on | 7.028 | 13,370 | 9,858 | 106,823 | 78,781 |

## 逐卡峰值（正式请求，MB）

| Rank | main-a1 | pr-off | pr-on |
| ---: | ---: | ---: | ---: |
| 8 | 24,948 | 24,948 | 13,370 |
| 9 | 24,939 | 24,939 | 13,361 |
| 10 | 24,941 | 24,941 | 13,363 |
| 11 | 24,940 | 24,940 | 13,362 |
| 12 | 25,522 | 25,522 | 13,344 |
| 13 | 25,519 | 25,519 | 13,341 |
| 14 | 25,519 | 25,519 | 13,341 |
| 15 | 25,519 | 25,519 | 13,341 |

## 解释

- main 与 PR OFF 的正式请求峰值完全一致（25,522 MB / 201,846 MB），OFF 控制有效。
- PR ON 每卡峰值下降 12,152 MB（47.6%），8 卡合计下降 95,023 MB（47.1%）；归因峰值下降 12,158 MB（55.2%），归因合计下降 95,028 MB（54.7%）。
- 整服务峰值与正式请求峰值一致，且 VAE 窗口峰值与请求峰值一致，说明峰值发生在 Video VAE decode 窗口，与 PR 改动的 decoder 路径对应。
- 本轮 VAE 窗口时间为 main 7.470s、OFF 7.422s、ON 7.028s（ON vs main −5.92%），与上一轮 20 步计时实验的 5.01%/3.77% 同量级；这里只作一致性旁证，不替代上一轮的预注册计时结论。
- 该内存收益只绑定本配置（8×910B4-1、T2VA、20 steps、736×1280、294 帧、layerwise offload、VAE tile8）；不外推到其他分辨率、帧数、卡组或 offload 组合。
- INT8 为有损优化；同配置 PSNR 39.101931 dB、SSIM 0.961883，详见上一轮 20 步报告。

## 文件

- `memory-summary.json`：三臂的基线、整服务、正式请求、VAE 窗口峰值与归因值。
- `memory-summary.md`、`memory-summary-vae.md`：上表的机器生成版本。
- `service/<arm>/memory-samples.json`：每 0.5s 的 16 卡 HBM 原始采样（分析只用 8–15）。
- `service/<arm>/memory-peak.json`：整服务峰值。
- `service/<arm>/request-00.json`、`request-01.json`：预热/正式请求的 HTTP 结果与请求窗口峰值。
- `service/<arm>/npu-before.log`、`npu-after.log`：服务前后卡状态。
- `service/<arm>/launch.json`、`request.json`、`owner.json`、`server-exit.json`：启动命令、请求、PID/start-ticks 与退出码。
- `run_mem.py`、`summarize_mem.py`、`run_mem.sh`、`env.sh`：采样、汇总与启动脚本。
- `source-manifest.json`、`checkpoint-manifest.json`、`candidate-full.diff`：源码与模型身份。
