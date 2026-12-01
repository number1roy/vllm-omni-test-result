# PR #10256：T2VA 20 步参数声明补测

本次补测支持两项限定声明：在已测模型、形状、dtype、P8 拓扑及 K=2/4 下，保持 tile 几何不变而调整 `video_vae_decode.tile_batch_size`，完整 FP32 与 RGB 输出逐位一致；调整 `tile_size` 或 `tile_min_overlap` 会改变输出，属于有损几何优化。质量指标描述本次实际损失，不代表普遍画质可接受。当前任务仅涉及 PR #10256。

## 固定输入与源码

解码源码固定为 `b5cc9852776b8019988f0bf9ef672698ff18c1b7`，基于 main `8656334235dcd1c034dc61443fbcf6e3c4550ce3`。模型为原始 FL2VA，FP16 decoder autocast，native stacking。模型、源码、实验载体与输入指纹均在运行结束后再次核验。后续文档提交不改变数值 Python 或已有测试；本次结果不代表重新验证了后续所有 main 更新。

复用历史已执行 T2VA、DiT 20 步、seed 1101 的完整冻结 latent，提示词与 `/opt/tiger/liangbowen/benchmark/PR#10265-t2va/prompt` 核对一致：

> Two red balloons float up past a brick building at dawn.

视频 latent 为 `[1,24,87,30,54]` FP32，未截取时间前缀、未裁剪空间；每次输出完整 294 帧、864×480、24 fps。复用生成阶段的原始 source/window 身份，本次参数对拍的解码结果来自新的 NPU 执行，不将历史媒体或指标冒充当前源码结果。

输入文件 SHA256：`ad2c2a9b3d78c4e7acbeb2738c9c348f2ec5d9dc11fc3490021b0fff7289c549`。

视频 latent 张量原始字节 SHA256：`d0393005b059bbaabbe90b07226e9f8574f0550099a07cc38b2b732dbe550fdf`。

## 当前五配置结果

| 配置 | tile / overlap / K | Packing | 平均 decode (s) | 样本 SD (s) | Peak allocated (GiB) | Peak reserved (GiB) |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| native-default | 256 / 64 / 4 | OFF | 3.656545 | 0.000216 | 14.799431 | 15.478516 |
| native-overlap | 256 / 16 / 4 | OFF | 2.072179 | 0.002448 | 14.587301 | 15.009766 |
| native-tile-size | 192 / 64 / 4 | OFF | 3.315529 | 0.003474 | 14.914787 | 15.773438 |
| batch-2 | 256 / 16 / 2 | ON | 1.857106 | 0.000651 | 14.812027 | 15.324219 |
| batch-4 | 256 / 16 / 4 | ON | 1.869997 | 0.000692 | 15.550309 | 16.066406 |

同一五配置窗口使用物理 0–7 的八张 Ascend 910B4-1，源码、输入、模型、dtype、拓扑相同。每个配置一轮完整形状预热排除、三次 clean hot 调用；计时前后同步 NPU，取每次最慢 rank。只计驻留 Video VAE decode，模型加载、DiT、audio、CPU 拷贝、哈希、诊断、原始捕获及媒体编码均不计入。整体推理与 HTTP 计时不用于当前加速结论。

运行栈为 vLLM 0.34.0、torch 2.10.0+cpu、torch_npu 2.10.0.post7、CANN 9.3、driver 25.5。已安装 Omni distribution 的版本 metadata 较旧，但实际执行类和完整源码树已绑定到上述 Git／文件指纹；本次 resident-model 验证不构成任意软件组合兼容性证明。

## Batch 参数的逐位证明

K2、K4 均实际启用 packing，effective limit 分别为 2 和 4。实际本地 batch 为 `[2,2,2,2,2,2,2,2,1]` 与 `[4,4,4,4,1]`；waves 为 `[16,16,16,16,16,16,16,16,8]` 与 `[32,32,32,32,8]`。因此比较确实覆盖了不同打包配置。

两者均与相同几何 256/16 的 native-overlap 参考在完整 canonical FP32 原始字节、全部 18 个 chunk、RGB、全部 136 个 tile 输入／输出身份上相同。每个配置另有两次独立精度捕获，包含 signed-zero 字节核验；完整 FP32 保留并可下载。无损声明限定本模型、dtype、shape、拓扑与已测 K 值，不能泛化到任意正整数、其他后端或 latent 样本 batch 变化。

`tile_batch_size` 是 tile 打包上限，与 latent 样本 B／HTTP 请求 batch 不同。更大 K 不保证更快；本轮 K4 耗时略高于 K2。按用户要求，**不声明 cross-chunk 稳定加速**。

## 独立几何消融与有损结果

| 对照 | 时延降低 | Speedup | PSNR (dB) | SSIM | 最低帧 SSIM | 最低帧索引 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| overlap 64→16，tile 256 | 43.329597% | 1.764590× | 48.053801 | 0.995137 | 0.993438 | 78 |
| tile 256→192，overlap 64 | 9.326176% | 1.102854× | 39.897588 | 0.976664 | 0.959889 | 0 |

两项分别只改变 overlap 或 tile size，packing 均 OFF；RGB 与 FP32 都改变。指标覆盖完整 294 帧 raw RGB、显式 RGB/gbrp 通道，无裁剪、缩放或预览重编码。

三个候选热态均低于三个参考热态，平均节省超过两组最大极差的 3 倍；reference GEMM 与单调漂移检查均未触发预先约定的条件性 A/B/A。该门只支持冻结工作负载与当前窗口，不证明长期或跨 shape 稳定性。已查看第 0／147／293 帧配对图，小 tile 在气球亮度及纹理上存在局部变化，应用需要自行决定画质取舍。

## 精度机制与公式修复

保持原生 tile 分组及成员顺序，敏感投影保留原始 GEMM shape／有效 autocast operand，temporal merge 沿用 native 计算。实数线性关系为：

```math
L(\operatorname{cat}_b(X_1,\ldots,X_K))=\operatorname{cat}_b(L(X_1),\ldots,L(X_K)).
```

该等式本身不能保证浮点逐位一致，声明依据是原始 shape 保护和实际字节对拍。GitHub `math` fence 已通过 Markdown API 的 display-math 渲染检查；公式含义未改变。

## 历史材料替换

符合指定 prompt／T2VA／20 步的历史生成及完整输入优先复用，保留原 source/window 身份。旧一／二卡 39 帧 crop 的参数精度／媒体对照已使用同一完整输入重跑 default、equivalent JSON、batch JSON、geometry JSON，共八配置：

| 拓扑 | Default / equivalent JSON / batch JSON | Geometry 288/16 对 256/64 | 帧数 |
| --- | --- | --- | ---: |
| P1 | 同拓扑完整 FP32／RGB 逐位一致；各两次精度捕获 | PSNR 45.087607 dB／SSIM 0.990669；输出改变 | 294 |
| P2 | 同拓扑完整 FP32／RGB 逐位一致；各两次精度捕获 | PSNR 45.087579 dB／SSIM 0.990669；输出改变 | 294 |

P1／P2 的 equivalent／batch 配置保留原生 fallback，不能算 active packing 成功，也不能证明不同拓扑逐位一致；真正的 packing 变化由 P8 K2／K4 实验提供。

旧两步服务、107 帧前缀及 crop 媒体退出当前产物级精度／视频证据引用。旧 30 配置 fixture campaign 使用 periodic extension／crop／sample offset，其精确矩阵未逐项重跑；保留为工程审计，不包装为新 T2VA20 结果。当前产物级声明使用本次 13 个完整输入配置。PR #10256 的专项检索未发现萨摩耶材料；其他 PR 的材料保持其原任务范围。

## 证据、验证与修改意见

- [Current report](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/report.md).
- [Evidence ZIP, without video files](https://github.com/number1roy/vllm-omni-test-result/raw/refs/heads/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/pr10256-parameter-claims-evidence.zip); [reproduction instructions](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/REPRODUCTION.md).
- [Complete FP32 tensors and lossless masters](https://github.com/number1roy/vllm-omni-test-result/releases/tag/pr10256-t2va20-parameter-claims-20261201); [tensor mapping](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/tensor-index.json); [media mapping](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/media-index.json).
- [Historical replacement index](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/history-replacement-index.json); [download checksums](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/SHA256SUMS).

| Viewing copy | Full preview (<10 MB) | Lossless master |
| --- | --- | --- |
| P8 native 256/64 | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/refs/heads/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-default-preview.mp4) (979,962 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/native-default-lossless.mp4) |
| P8 native 256/16 / K2 / K4 | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/refs/heads/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-overlap-preview.mp4) (993,456 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/native-overlap-lossless.mp4) |
| P8 native 192/64 | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/refs/heads/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-tile-size-preview.mp4) (1,381,254 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/native-tile-size-lossless.mp4) |
| P1 default / equivalent / batch | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/refs/heads/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/historical-p1-default-preview.mp4) (983,550 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/historical-p1-default-lossless.mp4) |
| P1 geometry 288/16 | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/refs/heads/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/historical-p1-geometry-json-preview.mp4) (1,040,107 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/historical-p1-geometry-json-lossless.mp4) |
| P2 default / equivalent / batch | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/refs/heads/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/historical-p2-default-preview.mp4) (984,871 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/historical-p2-default-lossless.mp4) |
| P2 geometry 288/16 | [MP4](https://github.com/number1roy/vllm-omni-test-result/raw/refs/heads/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/historical-p2-geometry-json-preview.mp4) (1,041,213 bytes) | [RGB MP4](https://github.com/number1roy/vllm-omni-test-result/releases/download/untagged-0bc9c4469ef55aeb4efa/historical-p2-geometry-json-lossless.mp4) |

[Overlap paired frames](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-overlap-paired-frames.png) · [Tile-size paired frames](https://github.com/number1roy/vllm-omni-test-result/blob/main/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/parameter-claims-20261201/native-tile-size-paired-frames.png).

七份独有完整 FP32 ZIP 对应十三个逻辑输出，重复张量按实际原始字节哈希复用；七份 lossless MP4 解码后的 RGB 哈希与实测 raw RGB 相同。七份预览均为完整 294 帧、864×480、24 fps，每份约 0.98–1.38 MB，小于 10 MB；它们是有损观看副本，不用于精度指标。

metadata ZIP 含完整冻结 latent 一份、所有 rank 日志／精度／诊断记录、全帧质量日志、实验代码、源码／模型指纹和复现说明，去掉视频、raw RGB 与 decoded FP32 输出。权重及软件运行环境是外部依赖。大文件已核验 GitHub 服务器 SHA256 与尺寸。

10 个 CPU 载体／测量／捕获测试通过，包括 signed-zero 和缺尾块负控。已有两个实验测试文件字节未改，产品已有测试未改。InferMatrixCopilot Direct：主实验代码初评 90、历史载体初评 90、最终代码 95、代码加证据 97；范围为实验载体及证据，不能写成整个 PR 重新得分。13 个自有 NPU launcher 均 exit 0，设备及租约已释放。

建议保持以下声明边界：

1. batch 无损声明写清模型、dtype、shape、拓扑和已测 K=2/4，同时说明须保持几何相同。
2. tile size／overlap 作为有损参数，分别列出消融时延和 PSNR／SSIM、完整视频，不把总体变化归因于 packing。
3. 保持默认行为与 opt-in 开关；不写任意 K 无损、更大 K 必然更快或 cross-chunk 稳定加速。
4. 未来若扩大无损 envelope，再按新 shape／K／topology 补测；当前不作超出本次证据的承诺。

本轮功能 Python 不需要修改，仓库改动仅为 benchmark 报告及 NPU recipe Markdown 的当前证据与公式。现有产品功能回归记录保留其原来源；本次不把历史测试或远端 CI 冒充新执行。 文档发布提交为 `56e4440ee4e16b67e2031b4e48936a28e50e6ea4`，本地与远端一致，适用的 pre-commit 文档检查通过。
