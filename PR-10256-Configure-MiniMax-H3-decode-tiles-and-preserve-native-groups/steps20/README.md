# #10256 新20步 T2VA 与固定latent Video VAE decode消融

> Current parameter claims and produced-media precision evidence: [complete T2VA20 report](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/report.md). The historical content below retains its original revision/window; current full-input reruns and replacement status are in the [replacement index](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/history-replacement-index.json). Older partial/cropped/two-step material is superseded for current media claims.

本轮重新生成20步输入与视频，历史实验保留。视频几何、prompt、seed和原解码计时口径保持一致。

main原生256/64，PR256/16；864×480，294帧，24fps，12.25s，seed1101，TORCH_SDPA，USP8，无量化。
输入：`Two red balloons float up past a brick building at dawn.`。

PR发布提交 `a9b8738a6f80f33faf135cc25b1e2ea4e757cfe7`，隔离实验基础与运行模块绑定见 `publication-binding.json`。
性能计时来自新main20步预热latent的驻留原生decoder；每臂排除1次预热，3次正式调用，必要时main-A2夹测。
唯一正式收益口径为同步、8-rank最大Video VAE decode；不包含权重装载、DiT、audio或视频交付。

| 口径 | main均值(s) | PR均值(s) | 加速比 | 节省 | 噪声地板(s) | 稳定门 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 固定新20步latent解码 | 3.650498 | 2.065810 | 1.767102× | 43.410% | 0.001800 | 通过 |

main正式样本(s)：`[3.650899887084961, 3.6493961811065674, 3.6511964797973633]`；PR正式样本(s)：`[2.065882444381714, 2.065180778503418, 2.0663681030273438]`。
A/B/A扩展：`False`。判据为PR全部样本小于main全部样本且均值节省大于3×臂内最大极差，并检查参考GEMM与单调漂移。

降低最小重叠属于有损几何优化。以下两种精度口径分别登记；预览重编码不参与指标。

| 比较 | 精度口径 | 全294帧PSNR(dB) | SSIM |
| --- | --- | ---: | ---: |
| 同一新20步latent，main/PR decoder | 原生无损RGB master | 48.05387 | 0.995148 |
| 新20步T2VA服务main/PR | 服务MP4解码RGB | 42.160312 | 0.967409 |

驻留decoder输出同档重复raw/RGB哈希一致；无损master解码哈希与raw RGB完全一致。新服务各臂1次预热、1次正式请求，仅为[探索]服务完整性/视频证据，不把单样本HTTP时间写成稳定加速。
固定latent、各rank原始计时、参考GEMM、服务请求/响应/完整日志、源签名、逐帧精度日志与脚本均在证据ZIP。
质量数值只覆盖这个场景；未开展普适质量验收。生产源码与已有测试本轮未修改，历史代码检视限制仍有效。

## 20步交付文件

本目录是本轮新实验；前一轮目录保留为历史。ZIP不包含视频、raw RGB/YUV或模型权重，实验latent/conditioning在去重张量ZIP中。

| 文件 | 字节数 |
| --- | ---: |
| [deliverable/main-decoder-step20-lossless.mp4](deliverable/main-decoder-step20-lossless.mp4) | 97,067,325 |
| [deliverable/main-decoder-step20-preview.mp4](deliverable/main-decoder-step20-preview.mp4) | 4,533,895 |
| [deliverable/pr-decoder-step20-lossless.mp4](deliverable/pr-decoder-step20-lossless.mp4) | 97,088,046 |
| [deliverable/pr-decoder-step20-preview.mp4](deliverable/pr-decoder-step20-preview.mp4) | 4,534,803 |
| [originals/main-step20-t2va-service.mp4](originals/main-step20-t2va-service.mp4) | 4,279,107 |
| [originals/pr-step20-t2va-service.mp4](originals/pr-step20-t2va-service.mp4) | 4,294,141 |
| [pr10256-step20-evidence.zip](pr10256-step20-evidence.zip) | 2,199,651 |
| [pr10256-step20-tensors-01.zip](pr10256-step20-tensors-01.zip) | 12,442,480 |

预览是额外有损H.264编码，只供查看；PSNR/SSIM使用报告所列原始精度口径。

## 复现材料的恢复

下载并解压本目录全部证据ZIP到同一目录。元数据和脚本在 `experiment/`，去重后的实验张量在 `tensors/`；按 `experiment/tensor-index.json` 的每个逻辑路径，把对应 `canonical` 文件复制回 `experiment/<逻辑路径>`。再按报告的冻结源码、SDK、模型和启动命令复现。模型权重与运行时镜像属于外部依赖。原始RGB/YUV帧缓存未打入ZIP，精度计算以本报告列明的原始视频口径为准。

无损RGB master可还原为raw RGB，并对照 `decoder-quality20.json` 的哈希。
