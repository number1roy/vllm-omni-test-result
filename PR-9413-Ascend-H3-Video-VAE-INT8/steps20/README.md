# #9413 20步 T2VA：仅 Video VAE decode 阶段消融

结论：在每臂固定2次预热、5次正式请求的热态条件下，两个预注册窗口均通过稳定 VAE decode 加速门槛。

本结论仅覆盖本报告20步 T2VA、Video VAE INT8、该卡组及该软件/权重配置。INT8 为有损优化；不声称端到端、DiT 或音频加速。

## 冻结配置

- main `dda822f4a7e1839b34abc09a2cbb4dbee07ee7eb`；PR 发布提交 `10bd61c809487e8fc4269ee0cb6467c2241ced8b`。运行的冻结树为 `532fdb46867e11ae5479a52623f27c3ad148cc55` 加既有补丁，其生产源码与发布树一致，完整 diff SHA-256 `e32eb647b9162d4273edffe8042120e1f264be55ed9219837659b4c595167ca2`；绑定证据见 `publication-binding.json`。本轮替代历史少步实验作为当前视频证据，历史文件保留。
- 输入 `Two red balloons float up past a brick building at dawn.`，FL2VA checkpoint，seed 42，DiT 20 steps，24fps / 294帧 / 12.25s；原生 736×1280，视频交付从两侧各裁8像素至 720×1280，裁剪和编码不计时。
- 8×Ascend 910B4-1（物理0–7），CANN 9.3.0、vLLM 0.34.0、torch_npu 2.10.0.post7；USP8、ring1、text TP8、VAE tile8、eager、layerwise offload、TORCH_SDPA。所有臂 DiT INT8，仅 PR ON 开 Video VAE INT8。
- W1 main-A1 → PR OFF → PR ON → main-A2；W2 main-A1 → PR ON → PR OFF → main-A2。各臂前2次请求排除，保留5次正式请求，共56次 HTTP 200 / 40次正式样本。所有臂串行，整个测量保留同一组锁；臂间只释放本实验服务。

## VAE decode 计时

唯一收益口径是 `MiniMaxH3Pipeline.video_vae.decode_latent` 的同步墙钟，每请求取8 rank最大值。包含该边界内的latent反归一化、原生视频解码、分块/集合通信及帧归一化/返回处理；排除外层decoder入卡/卸载、stage cache释放、最终高度宽度裁剪、加载、预热、DiT、audio_vae.decode、MP4编码/交付。日志含开始/结束设备同步；未在正式请求使用 torch/msprof kernel profiler。

| 窗口 | 臂 | VAE decode 均值 ± SD (s) | P50 / max (s) | 5次正式样本 (s) |
| --- | --- | ---: | ---: | --- |
| W1 | main-a1 | 7.327034 ± 0.033028 | 7.312242 / 7.376290 | 7.344809, 7.296560, 7.312242, 7.305267, 7.376290 |
| W1 | pr-off | 7.275338 ± 0.034857 | 7.256427 / 7.322708 | 7.256427, 7.248526, 7.246781, 7.322708, 7.302248 |
| W1 | pr-on | 6.960422 ± 0.010614 | 6.960096 / 6.973991 | 6.973991, 6.952561, 6.947982, 6.967482, 6.960096 |
| W1 | main-a2 | 7.327454 ± 0.039998 | 7.337868 / 7.375995 | 7.375995, 7.302784, 7.273309, 7.347315, 7.337868 |
| W2 | main-a1 | 7.211926 ± 0.012746 | 7.215038 / 7.225205 | 7.225205, 7.218433, 7.191551, 7.209404, 7.215038 |
| W2 | pr-off | 7.231718 ± 0.026975 | 7.239386 / 7.261782 | 7.201316, 7.250380, 7.261782, 7.205728, 7.239386 |
| W2 | pr-on | 6.944014 ± 0.020392 | 6.935254 / 6.966548 | 6.964951, 6.922303, 6.935254, 6.966548, 6.931012 |
| W2 | main-a2 | 7.220263 ± 0.015400 | 7.223126 / 7.236486 | 7.205190, 7.236486, 7.233123, 7.203392, 7.223126 |

| 窗口 | bracketed main (s) | PR ON (s) | 节省 (s / %) | VAE 加速比 | floor / 3×floor (s) | 稳健正收益 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| W1 | 7.327244 | 6.960422 | 0.366822 / 5.01% | 1.0527× | 0.073272 / 0.219817 | 通过 |
| W2 | 7.216095 | 6.944014 | 0.272081 / 3.77% | 1.0392× | 0.072161 / 0.216483 | 通过 |

控制为两个main臂均值的平均。每窗噪声地板=max(控制均值1%、两main臂均值漂移、该窗最大臂内SD)，净节省须 >3×地板；两个窗口都要独立通过且OFF未出现可检测回归，才称稳定加速。预先阈值和所有样本未变更。

| 窗口 | main-A1 / main-A2 (s) | 未校正main-A1→ON差值 (s) | PR OFF→ON节省 (s / %) | OFF无可检测回归 |
| --- | ---: | ---: | ---: | --- |
| W1 | 7.327034 / 7.327454 | 0.366611 | 0.314916 / 4.33% | 是 |
| W2 | 7.211926 / 7.220263 | 0.267913 | 0.287705 / 3.98% | 是 |

## 有损精度与生效证据

| 同配置main与PR ON | 全294帧 RGB PSNR (dB) | 平均RGB SSIM |
| --- | ---: | ---: |
| w1-main-vs-pr-on-2 | 39.101931 | 0.961883 |
| w1-main-vs-off | inf | 1.000000 |
| w1-main-repeat | inf | 1.000000 |
| w2-main-vs-pr-on-2 | 39.101931 | 0.961883 |
| w2-main-vs-off | inf | 1.000000 |
| w2-main-repeat | inf | 1.000000 |

精度变化：相同main重复/OFF的SSIM为1，ON降至0.961883，绝对下降0.038117；最低逐帧SSIM为0.953666，发生在零基帧120。有限PSNR和SSIM下降证明视频像素发生有损变化，不可宣称无损。该差异来自相同latent下的Video VAE INT8解码；音频与OFF控制用于归因。

main重复及PR OFF保持同档MP4字节一致，PR ON内部重复稳定；预热请求采集的VAE前视频/音频latent在所有臂逐字节一致，音频PCM一致。ON各rank安装144个decoder Linear，main/OFF未启用该路径。PSNR/SSIM以原始服务MP4解码后的相同720×1280 ROI计算，交付视频重编码不参与指标。数值只覆盖一个场景，不构成普适有损质量承诺。

- [main视频](deliverable/w1-main-a1-720x1280.mp4)、[PR ON视频](deliverable/w1-pr-on-720x1280.mp4)、[PR OFF视频](deliverable/w1-pr-off-720x1280.mp4)、[并排关键帧](deliverable/main-vs-pr-on-montage.png)。
- [逐请求、逐rank日志及判据](service-summary.json)、[画质/音频/latent/文件哈希](quality.json)、[原始VAE计时CSV](vae-samples.csv)、[预注册协议](acceptance.md)、[源码身份](source-manifest.json)、[冻结源码补丁](candidate-full.diff)、[模型元数据签名](checkpoint-manifest.json)。
- 精确服务命令、请求、响应、PID/start-ticks和完整日志在 `service/<arm>/`；实验脚本 `run_all.sh`、`run_t2va.py`、`summarize_vae.py`、`quality20.py`。原始HTTP墙钟仅作为成功响应旁证，未用于加速结论。
- 本轮未修改生产源码或已有测试。193项回归属于上一轮同源码验证，本轮仅更新NPU实验；代码评分和CI状态沿用原报告的明确限制。

## 20步交付文件

本目录是本轮新实验；前一轮目录保留为历史。ZIP不包含视频、raw RGB/YUV或模型权重，实验latent/conditioning在去重张量ZIP中。

| 文件 | 字节数 |
| --- | ---: |
| [deliverable/previews/main-a1-step20-preview.mp4](deliverable/previews/main-a1-step20-preview.mp4) | 4,355,334 |
| [deliverable/previews/pr-off-step20-preview.mp4](deliverable/previews/pr-off-step20-preview.mp4) | 4,355,490 |
| [deliverable/previews/pr-on-step20-preview.mp4](deliverable/previews/pr-on-step20-preview.mp4) | 4,361,771 |
| [deliverable/w1-main-a1-720x1280.mp4](deliverable/w1-main-a1-720x1280.mp4) | 19,363,478 |
| [deliverable/w1-pr-off-720x1280.mp4](deliverable/w1-pr-off-720x1280.mp4) | 19,363,478 |
| [deliverable/w1-pr-on-720x1280.mp4](deliverable/w1-pr-on-720x1280.mp4) | 19,596,054 |
| [originals/main-a1-step20-native.mp4](originals/main-a1-step20-native.mp4) | 29,613,418 |
| [originals/pr-off-step20-native.mp4](originals/pr-off-step20-native.mp4) | 29,613,418 |
| [originals/pr-on-step20-native.mp4](originals/pr-on-step20-native.mp4) | 29,741,849 |
| [pr9413-step20-evidence.zip](pr9413-step20-evidence.zip) | 6,565,012 |
| [pr9413-step20-tensors-01.zip](pr9413-step20-tensors-01.zip) | 28,278,447 |

预览是额外有损H.264编码，只供查看；PSNR/SSIM使用报告所列原始精度口径。

## 复现材料的恢复

下载并解压本目录全部证据ZIP到同一目录。元数据和脚本在 `experiment/`，去重后的实验张量在 `tensors/`；按 `experiment/tensor-index.json` 的每个逻辑路径，把对应 `canonical` 文件复制回 `experiment/<逻辑路径>`。再按报告的冻结源码、SDK、模型和启动命令复现。模型权重与运行时镜像属于外部依赖。原始RGB/YUV帧缓存未打入ZIP，精度计算以本报告列明的原始视频口径为准。
