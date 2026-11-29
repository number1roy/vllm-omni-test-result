# #11259 新20步 Ref2VA：Video VAE encode消融与视频精度

本轮新20步A/B/A视频取代历史1步服务视频与40步质量视频作为当前证据，历史文件与PR正文保留。
reference输入保持原文件，prompt：`The camera remains still as the sky above a quiet city block slowly brightens.`。
seed1101，736×1280，294帧，24fps，12.25s；FLASH_ATTN，USP8，distributed layerwise offload；main256/64，PR288/16，batch1。

发布提交 `639e8f632fbc84f132d02e24ff8d50ed50959374`。本轮隔离快照的五个相关生产模块与发布版字节一致，包含当前嵌套配置接口；baseline及共享profiler仍按原实验冻结，详见 `publication-binding.json`。

各服务臂1次预热、3次正式请求；收益仅为同步的 `video_vae.encode_video` 8-rank最大计时。DiT、decode、装载和MP4交付不计入encode加速。

| 服务臂 | 3次正式encode(s) | 中位数(s) |
| --- | --- | ---: |
| main-a1 | [15.674395, 15.652359, 15.656019] | 15.656019 |
| pr-288 | [10.039363, 10.036755, 10.059157] | 10.039363 |
| main-a2 | [15.608175, 15.619657, 15.666873] | 15.619657 |

夹测main中位数均值=15.637838s，PR=10.039363s，加速比=1.557652×，节省=5.598475s。
本窗地板=max(1%控制、main漂移、臂内最大极差)=0.156378s，3×地板=0.469135s；本窗通过稳定正收益门槛。

| 重新实测encoder组件 | 加速比 | 节省(s) | 原协议3×噪声门 | 相同256/64配置逐位一致 |
| --- | ---: | ---: | --- | --- |
| original | 1.562118× | 5.515480 | 通过 | True |
| 480p-2s | 1.556856× | 0.456345 | 通过 | True |
| 768p-5s | 1.559815× | 2.143578 | 通过 | True |

组件案例不调用DiT；使用原始reference帧、480p/2s、768p/5s输入，各臂2次预热、3次正式encode，亦已重新运行。历史第二窗口读数只作来源核对，不作为本轮20步复现。

修改tile geometry属于有损设置；以下对比来自本轮新main和PR原始服务MP4，未使用预览重编码。

| 比较 | 精度口径 | 全294帧PSNR(dB) | SSIM |
| --- | --- | ---: | ---: |
| 新20步main/PR | 原生YUV | 41.192882 | 0.984547 |

main-A1/A2及各臂内部生成哈希一致。相同geometry下组件conditioning逐位一致；改变geometry后的质量仅登记本场景，不宣称普适无损或质量验收通过。
证据ZIP含逐请求/逐rank计时、源码/输入哈希、原配置及复现脚本，conditioning张量单独去重打包；视频单独发布。
除原始视频和各自预览外，另附左main/右PR的无声并排预览；并排图像缩至720×640仅供观看，保留全部294帧/24fps，不参与精度计算。
本轮未修改PR生产源码或已有测试；之前代码/CI限制仍保留在原PR正文。

## 20步交付文件

本目录是本轮新实验；前一轮目录保留为历史。ZIP不包含视频、raw RGB/YUV或模型权重，实验latent/conditioning在去重张量ZIP中。

| 文件 | 字节数 |
| --- | ---: |
| [deliverable/main-left-pr-right-step20-preview.mp4](deliverable/main-left-pr-right-step20-preview.mp4) | 4,680,850 |
| [deliverable/main-step20-preview.mp4](deliverable/main-step20-preview.mp4) | 4,900,997 |
| [deliverable/pr-step20-preview.mp4](deliverable/pr-step20-preview.mp4) | 4,899,962 |
| [originals/main-step20-ref2va.mp4](originals/main-step20-ref2va.mp4) | 14,406,595 |
| [originals/pr-288-16-step20-ref2va.mp4](originals/pr-288-16-step20-ref2va.mp4) | 14,503,338 |
| [pr11259-step20-evidence.zip](pr11259-step20-evidence.zip) | 1,142,686 |
| [pr11259-step20-tensors-01.zip](pr11259-step20-tensors-01.zip) | 52,031,828 |
| [pr11259-step20-tensors-02.zip](pr11259-step20-tensors-02.zip) | 26,158,136 |

预览是额外有损H.264编码，只供查看；PSNR/SSIM使用报告所列原始精度口径。

## 复现材料的恢复

下载并解压本目录全部证据ZIP到同一目录。元数据和脚本在 `experiment/`，去重后的实验张量在 `tensors/`；按 `experiment/tensor-index.json` 的每个逻辑路径，把对应 `canonical` 文件复制回 `experiment/<逻辑路径>`。再按报告的冻结源码、SDK、模型和启动命令复现。模型权重与运行时镜像属于外部依赖。原始RGB/YUV帧缓存未打入ZIP，精度计算以本报告列明的原始视频口径为准。
原reference输入：[reference-input.mp4](../inputs/reference-input.mp4)，未修改DiT输入视频；原始帧数组及额外组件输入的精确哈希在ZIP内。
