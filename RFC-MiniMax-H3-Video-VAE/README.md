# MiniMax-H3 Video VAE 分块与合批优化 RFC

**状态 (Status)** Draft  
**作者 (Authors)** 待署名  
**创建日期 (Created)** 2026-12-14  
**更新日期 (Updated)** 2026-12-15  
**相关 Issue/PR** [Decoder #10256](https://github.com/vllm-project/vllm-omni/pull/10256) · [Encoder #11259](https://github.com/vllm-project/vllm-omni/pull/11259)

---

# 1. 概述

## 1.1 简介

两项优化分别作用于 MiniMax-H3 Video VAE 的解码和参考视频编码。**固定 tile 几何时，合批改变的是每次 forward 执行哪些已有任务。调整 tile size 或最小 overlap 时，改变的是每个像素或 latent 位置由哪些 tile 计算、以及重叠区如何融合。** 两条路径独立配置和验收，只有固定几何的合批路径在 PR 的实测范围内有逐位一致证据。

- **Decoder #10256** 将完整的原生 tile 组跨时间 chunk 装入同一次 decoder forward。对关键投影按原生组恢复 GEMM 的输入形状，算完按原始 chunk、tile、sample 顺序回填，再由原生代码做空间和时间拼接。
- **Encoder #11259** 将同一个参考视频的完整时间 clip 与空间 tile 组合成任务，在 rank 间分配并在 rank 内合批。通信后恢复每个空间 tile 的样本与 clip 布局，复用原生融合、时间拼接及后验采样流程。

## 1.2 动机

逐 chunk 或逐 clip 执行时，每个时间窗口内的 tile 数随分辨率和几何变化。有些 rank 只分到少量任务，整次 forward 的算子调度和同步开销难以摊薄。与此同时，较大的空间重叠会重复计算边缘内容。前者需要调度优化和精度对拍，后者需要分辨率相关的性能与画质权衡。

## 1.3 目标

目标是在保留 checkpoint 默认配置的前提下提供两阶段独立开关，解释切块、合批、通信和恢复顺序，并给出可复验的精度与性能口径。讨论范围覆盖 MiniMax-H3 原生 Video VAE 与参考 conditioning 的接口。Audio VAE、DiT、替代 decoder 及其他模型的 kernel 优化沿用各自设计。

# 2. 用例分析

| 用例 | 调优入口 | 验收口径 |
| --- | --- | --- |
| T2VA、Ref2VA 等生成路径的原生视频解码 | 固定像素几何，调 `video_vae_decode.tile_batch_size` | 相同 latent 下逐 chunk 对比预编码 FP32 和 uint8 字节，记录 VAE 时延与各 rank 峰值显存 |
| Ref2VA 参考视频编码 | 固定参考像素与 256/64 几何，调 `video_vae_encode.tile_batch_size` | 对比完整 moments、采样 latent、conditioning，分别覆盖 rank 内批处理和多 rank 恢复 |
| 已验证分辨率的几何调优 | 独立调两个配置对象的 `tile_size` 和 `tile_min_overlap` | 记录预处理后画布、tile 网格、实际 overlap、VAE 时延和峰值显存。解码比较预编码 RGB，编码补做 downstream 成片质量对比 |
| 资源受限或请求形态变化 | 保留 checkpoint 几何和原生调度作为基线 | 覆盖短视频、尾 clip、tile 少于 rank 和流式回调。校验输出尺寸、帧序、输出数量和异常恢复 |

# 3. 方案设计

## 3.1 总体方案

```mermaid
flowchart LR
    V["参考视频帧"] --> E1["原生对齐、时间切 clip、空间切 tile"]
    E1 --> E2["#11259 · 参考 clip × tile 合批与 rank 分配"]
    E2 --> E3["还原 tile / sample / clip → 原生融合与后验采样"]
    E3 --> G["参考 conditioning → 生成模型"]
    P["纯文本等输入"] --> G
    G --> D1["去归一化 latent、原生时间窗口和空间切块"]
    D1 --> D2["#10256 · 跨 chunk 装入完整原生组"]
    D2 --> D3["按组投影 → 拆批 → 原生空间 / 时间拼接"]
    D3 --> R["RGB 视频或按序发布的帧块"]
    classDef change fill:#163e68,color:#fff,stroke:#163e68
    class E2,D2 change
```

把 864×480 像素画布作为例子。原生 256/64 会切成 3 行 × 5 列；固定 tile size 为 256、把最小 overlap 降到 16 后，会切成 2 行 × 4 列。后续固定在 256/16 比较 native 和 K4 时，两者仍用同样的 8 个空间 tile、同样的时间窗口和实际 overlap。K4 可以把多个窗口的原生组放进一次 forward。Encoder 对同样大小的**已对齐参考输入**也用这套空间切块规则，时间任务来自参考 clip，执行对象是像素 tile。

## 3.2 技术选型

下表给出方案层面的取舍。

| 设计 | 优点 | 约束与选择 |
| --- | --- | --- |
| 只调 tile 几何 | 可能明显减小重复计算，也可能减小单 tile 的注意力序列 | 有损，收益受画布和 rank 数影响。作为显式参数保留 |
| Decoder 直接以更大的 batch 做所有线性投影 | 调用次数少 | 敏感 GEMM 的行数会变，可能选择不同 kernel 或累加路径。采用整组装箱并按原生组执行敏感投影 |
| 把 chunk 在时间轴接成一个长序列再 forward | 表面上能减少调用次数 | 改变输入窗口、时间位置和注意力边界。采用 batch 轴合并，保留每个 tile 的原始时间窗口 |
| Encoder 仅在单 clip 内合并 tile | 调度简单 | tile 较少时，每 rank 仍可能只有很少的工作。完整 clip 可扩展为 `clip × tile` 任务，尾 clip 及特殊帧走独立路径 |

## 3.3 功能与性能设计

### 3.3.1 空间切块与 overlap

![同一 864×480 画布在三组参数下的空间 tile 边界及横向实际 overlap](tile-geometry.svg)

图 1 使用 checkpoint 的分块规则绘制。每个矩形是一块独立送入 VAE 的 tile，叠色表示同一位置被多个 tile 覆盖。列起点和实际 overlap 可在下方横向剖面逐个对照。三种设置的最终画布均为 864×480。

| 参数 S / O（px） | 行 × 列 | 横向 tile 起点（px） | 横向实际 overlap（px） | 纵向实际 overlap（px） | Decoder 单 tile latent 网格 |
| --- | --- | --- | --- | --- | --- |
| 256 / 64 | 3 × 5 = 15 | 0, 144, 288, 448, 608 | 112, 112, 96, 96 | 144, 144 | 16 × 16 |
| 256 / 16 | 2 × 4 = 8 | 0, 192, 400, 608 | 64, 48, 48 | 32 | 16 × 16 |
| 192 / 64 | 4 × 7 = 28 | 0, 112, 224, 336, 448, 560, 672 | 80 × 6 | 96 × 3 | 12 × 12 |

**计算过程。** 对每个轴独立计算。设已对齐轴长为 `L`，tile size 为 `S`，最小 overlap 为 `O`，VAE 空间倍率为 `r`（示例为 16）。`L ≤ S` 时只有一块，长度为 `L`。否则 checkpoint 从 `ceil(L/S)` 个 tile 开始试，找到首个满足 `n·S − (n−1)·O ≥ L` 的 `n`。令余量 `R = n·S − (n−1)·O − L`，将 `R/r` 个对齐单位从第一条边起轮流加到各对 overlap 上。对已按 `r` 对齐的轴，`x₀=0`、`xᵢ₊₁=xᵢ+S−oᵢ`，最后一块的右边恰好停在 `L`。例如 864、256/16 先得到 4 列与 112 px 余量，7 个 16 px 单位按 3、2、2 分给三条边，实际 overlap 成为 64、48、48 px。 [checkpoint 切块实现](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/FL2VA/video_vae/klvae.py#L192)

**切片和融合单位。** Encode 按已对齐的输入像素切片，融合 moments 时把 overlap 除以 `r` 转为 latent 网格。Decode 将 latent 空间尺寸乘 `r` 求像素网格，切 latent 时将起点与长度除以 `r`，解出像素后按像素 overlap 融合。两者都按行列放回 tile，依次处理上方与左方邻居，沿 overlap 以 `1−p/o` 和 `p/o` 对相邻输出线性加权，裁掉将由后续 tile 覆盖的右边和下边，再横向、纵向拼接。时间 overlap 是独立的原生窗口规则。 [原生 blend 与 encode](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/FL2VA/video_vae/klvae.py#L220) · [原生 tiled decode](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/FL2VA/video_vae/klvae.py#L365)

**性能含义。** 256/16 的块数从 15 降到 8，单块 latent 网格相同。192/64 的块数升至 28，但单块的空间位置从 256 降到 144。在固定时间长度下，`Σ(h·w)` 的空间位置代理量依次为 3840、2048、4032，`Σ(h·w)²` 的注意力位置对代理量为 983040、524288、580608。这里省略时间 mask、后缀 token、通信、kernel 和 blend 成本。几何变化还会改变 tile 边界上下文和融合权重，实测收益和画质需分别验证。 [Decoder ViT token 化](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/FL2VA/video_vae/vae_vit.py#L293)

### 3.3.2 Encoder · 从 clip 到参考 conditioning（#11259）

![14 帧的参考视频切成三个完整 clip 同组处理，尾段只复制最后一帧并独立编码](encode-clip-tail.svg)

图 2 展示同长的完整 clip 可以一起送进 Encoder，最后不足一段的 clip 按原生规则补齐后独立处理。虚框中的两帧都是 `f13` 的复制，padding 只在尾段分配。尾段仍可在空间上合批。

1. **准备帧与分 clip。** `encode_video(..., reference=True)` 对参考帧应用参考专用几何和 batch scope，准备归一化像素。设原始输入为 `[B,3,F,H,W]`，原生时间段长为 `F_c`。仅在 `Kₑ>1`、已启用 encoder tiling、`encoder_parallel=False` 且没有孤立关键帧时，才按 `floor(Kₑ/B)` 计算完整 clip 的组内预算。循环至少取 1 段，`q>1` 时将 `[B,3,q·F_c,H,W]` 变为 `[B·q,3,F_c,H,W]`，前导轴索引为 `b·q+c`。最后不足段单独复制末帧补齐。孤立关键帧与原生首尾帧处理沿用各自分支。 [时间 clip 实现](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/vllm_omni/diffusion/models/minimax_h3/vae_temporal.py#L47-L128)
2. **切空间 tile 并执行 encoder。** 先按原生网格得到每个空间位置的 `[B·q,3,F_c,h,w]`。没有多 clip 分布式路径时，rank 内每次最多堆入 `max(1, floor(Kₑ/tile.shape[0]))` 个完整 tile。多 rank 且 `q>1` 时，本次 encode 暂停原生 spatial-only 分发，由新调度唯一负责分发。任务 `u=c·N+t` 按 `u mod P` 分给 rank，对应 tile 从 `[B,q,…]` 选出 clip `c`，得到 `[B,3,F_c,h,w]`。checkpoint 的 encoder 和 `quant_conv` 产生每任务 moments `[B,C_m,T_e,h/r,w/r]`，其中 `C_m` 为后验参数通道数，`T_e` 为每 clip 的编码时间长度。可选 CLS 同步记录。 [Encoder 调度](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/vllm_omni/diffusion/models/minimax_h3/vae_encode_tiling.py#L125-L175) · [checkpoint encoder 与 quant_conv](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/FL2VA/video_vae/klvae.py#L1199)
3. **恢复布局与采样。** 通信后对固定 tile `t`，按 `u=t,t+N,…` 取回各 clip。将 `q` 个 `[B,…]` 沿 dim 1 stack 为 `[B,q,…]`，flatten 前两轴恢复 `[B·q,…]`。先交还原生空间 blend，再将结果 `[B·q,C_m,T_e,H_l,W_l]` 还原为 `[B,C_m,q·T_e,H_l,W_l]`。时间段顺序拼接后按原生规则裁剪；批处理路径把 CLS 状态还原为最后一段。原生后验按固定 seed 采样，adapter 归一化和 patchify 后返回 packed latent rows 及 `(T_l,H_l,W_l)`。 [Gather 与布局恢复](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/vllm_omni/diffusion/models/minimax_h3/vae_encode_tiling.py#L76-L122) · [参考视频入口与输出](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/vllm_omni/diffusion/models/minimax_h3/vae.py#L1185-L1251)

![两个样本、两个 clip 与三个空间 tile 在两张卡上执行。图中追踪 t1 的两个任务，收集后恢复样本优先布局](encode-rank-restore.svg)

图 3 展示从任务的 **clip 优先编号** 回到 tensor 的 **样本优先布局**。固定空间 tile `t1`，clip 0 的任务 `u1` 在 rank 1、slot 0，clip 1 的任务 `u4` 在 rank 0、slot 2。两项结果各含 `[b0,b1]`，沿 clip 轴 stack 后才能还原为 `[b0c0,b0c1,b1c0,b1c1]`。原生空间融合因此能在每个 tile 的同一前导轴位置读取同一个样本和 clip。若空间 tile 数已经少于并行 rank，adapter 会先切到 rank-local。 [收集与反向索引](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/vllm_omni/diffusion/models/minimax_h3/vae_encode_tiling.py#L76-L122) · [Encoder 参考 scope](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/vllm_omni/diffusion/models/minimax_h3/vae.py#L1160-L1227)

**Encoder 通信。** 对同一组有序的 `P` 个 rank，先在 Gloo host group 广播 rank 0 的 moments / CLS shape 与 dtype，再 all-reduce MIN 汇总任务数和布局校验结果。所有 rank 校验通过后，才在 device group 对每类结果做 `all_gather_into_tensor`（已测 Ascend 使用 HCCL）。若 `A=ceil(q·N/P)`、`S_e` 为单任务输出 shape，则每 rank 发送 `[A,*S_e]`（空位补零），接收后视为 `[P,A,*S_e]`，通过 `[u mod P, floor(u/P)]` 取回有效任务。元数据和 device tensor 使用相同 rank 顺序。这样 gather 后每 rank 都能按相同次序执行融合与后续 conditioning。 [通信契约](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/vllm_omni/diffusion/models/minimax_h3/vae_encode_tiling.py#L46-L122)

### 3.3.3 Decoder · 跨 chunk 合批怎样保持原始布局（#10256）

![两张卡在 K=1 时分四轮，在 K=4 时把八个彩色 tile 合成两个大 batch。追踪换卡的 ID 1，展示两条路径怎样恢复同一布局](decode-native-layout.svg)

图 4 使用同一份输入对照 **`tile_batch_size=1` 和 `tile_batch_size=4`**。粗外框代表一次 decoder forward 的 batch，内格代表一个 tile，颜色标记其所在 chunk。示例有两个 rank、四个时间 chunk、每段两个空间 tile、样本数 `B=1`。每个 tile 的全局 ID 为 `u = chunk × 2 + tile`，在打包、换卡与回填期间始终沿用。

| 路径 | Rank 0 forward 的 tile ID | Rank 1 forward 的 tile ID | 交给原生空间融合的顺序 |
| --- | --- | --- | --- |
| `K=1`，每个 chunk 一轮 | 四轮 `[0]`、`[2]`、`[4]`、`[6]` | 四轮 `[1]`、`[3]`、`[5]`、`[7]` | `[0,1]` → `[2,3]` → `[4,5]` → `[6,7]` |
| `K=4`，四个 chunk 同一轮 | 一次 `[0,1,2,3]` | 一次 `[4,5,6,7]` | `[0,1]` → `[2,3]` → `[4,5]` → `[6,7]` |

**追踪图中的 ID 1。** `K=1` 时，它在第 1 轮由 rank 1 执行，位于该 rank 的 slot 0。设为 `K=4` 后，它移到 rank 0 的 slot 1，成为本地大 batch 的第 2 个 tile。敏感投影从大 batch 取出它所属的原生组单独计算。跨卡收集后，从 `gathered[rank=0, slot=1]` 读回此 tile，通过执行计划确认 ID 为 1，写入 `pending[1]`。原生 merge 处理 chunk 0 时依次取 `pending[0]`、`pending[1]`，ID 1 仍回到这个 chunk 的空间 tile 1。这个例子中变了执行 rank、slot 和 wave 数，保留下来的是投影分组和融合入口的布局。

图中 `K=1` 时每卡的原生组恰有一个 tile。一般情况下，stacked 路径在 `K=1` 时回到原生调度，原生组可以包含多个 tile。大 `K` 按完整原生组装箱，敏感投影也按这些组切分。若某个原生组超过 `K`，则沿用原生调度。 [原生 tile 分发](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/FL2VA/video_vae/klvae.py#L275) · [整组装箱与回退](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L316-L407)

**① 保留输入窗口与组内顺序。** Adapter 去归一化完整 latent `[B,24,T_l,H_l,W_l]`。原生时间步长 `s=tokens_chunk_size`，时间 overlap `o_t=token_overlap`。本路径用 chunk `c` 的 `[c·s,c·s+s+o_t)` 切片，保留原生末 token 复制后的 latent，由原生 frame plan 暴露给调度器。若需要 padding 但拿不到原生准备结果，则回退。每个 tile 的输入为 `[B,24,s+o_t,h,w]`，其中 `h,w` 为该 tile 的 latent 尺寸。空间按行优先编号 `t`，全局 ID 为 `u=c·N+t`。stacked 路径先用原生 `_local_tile_indices` 还原每个 chunk、每个原生 rank 的有序组，再以整组为单位装箱。组可以换执行 rank，组内 tile 顺序与成员不变。 [时间窗口与 tile ID](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L195-L241) · [原生组装箱](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L316-L418) · [原生 padding 捕获](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L510-L532)

**② 沿 dim 0 合批，保留敏感投影的 GEMM 形状。** 批内第 `j` 个 tile 占连续的 `B` 行。rank 的多个有序组包含 `g₀,g₁,…` 个 tile，令 `m=Σgᵢ`。checkpoint runner 沿 batch 轴 cat 为 `[B·m,24,s+o_t,h,w]`。经 `post_quant_conv` 与 ViT token 化，patch token 数为 `(s+o_t)·h·w`，按阶段附加 register 与 CLS，记投影处实际序列长度为 `L`、通道数为 `D`。batch 轴始终保留每个 tile 的样本位置，因此每条序列的时空位置和注意力边界与原生调用对应。关键投影将 `[B·m,L,D]` 映射为 `[B·m,L,D′]`，其中 `D′` 为该投影的输出通道数。

- stacked 路径为 `ff.w1`、`attn.to_out` 和 decoder `proj_out` 挂接临时包装。按 `[B·g₀,B·g₁,…]` 在 dim 0 切分；每个组的 GEMM 输入行数为 `B·gᵢ·L`。`w1/to_out` 快路径按有效 autocast dtype 做逐组 `addmm`，直接写入同一个输出 tensor 的对应切片，条件不符时按组调用原投影。最终 `proj_out` 保持按组调用原投影。这样保留了容易随 batch 变化的投影矩阵形状和输出行布局。
- 原生 unstacked 路径没有多 tile 原生组，参考批量为 `B`。其包装为 `w1`、`w2`、`to_qkv`、`to_out` 和 `proj_out`，需要时按原始样本批 `B` 分片调用。该分支的覆盖与性能单独报告。

以上机制约束已识别的沿 batch 维敏感的算子。逐位一致还取决于算子实现、设备、dtype 和实际配置，以固定几何的逐字节对拍为准。 [投影包装源码](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L21-L192) · [checkpoint tile runner](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/FL2VA/video_vae/klvae.py#L275)

![大小为 2、1、1 的原生 tile 组换卡后拼成一次 forward。敏感投影按 4、2、2 样本行切开](decode-native-projections.svg)

图 5 补充了**原生组大小不相等**的情况。三个 chunk 每段三个 tile，原生分配给 rank 0 两块、rank 1 一块。启用 `K=4` 后，首轮执行 rank 1 同时处理 `[6,8]`、`[1]` 和 `[4]`。每个 tile 有 2 个样本，所以大 forward 的投影输入为 `[8,L,D]`。敏感投影仍看到 `4L`、`2L`、`2L` 行，与三个组分别按原生执行时相同。图中每组的切分尺寸按样本计，调度器的 `K` 按 tile 计。 [整组计划](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L342-L446) · [投影切分与回写](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L83-L192)

**③ 拆回 tile，按 ID 回填，再跑原生 merge。** Decoder 将 token 输出还原成 tile 帧。runner 将输出第一维从 `B·m` 反拆为 `[m,B,…]` 后取回独立 tile。按执行计划将各 tile 写到请求内 `pending[u]`。原生 decode 请求 chunk `c` 时，按需运行后续 wave 直至该 chunk 的 tile 齐全，再依次取出 `c·N,…,(c+1)·N−1`。临时关闭该次 merge 的原生并行 tile 执行，把排好序的 tile 结果交给原生 `tiled_decode`。原生逻辑执行空间 blend 和裁剪，随后按原生时间规则融合、去 padding 和写回帧。流式调用中 rank 0 按时序发布，其他 rank 参与计算和 collective。 [回填与原生 merge](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L289-L313) · [stacked wave](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L420-L446) · [流式发布](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/chunked_decode.py#L14-L59)

**Decoder 通信。** `K=1` 的原生路径按每个 chunk 收集 tile。`K>1` 的 stacked wave 在各 rank 完成本地 forward 后进入 VAE tile group barrier，首个 wave 广播单 tile 的 shape 与 dtype。设该 wave 的最大 rank 负载为 `m_max`，单 tile 输出 shape 为 `S_d=[B,C_rgb,F_tile,H_tile,W_tile]`，每 rank 将本地结果填到 `[m_max,*S_d]`，all-gather 后逻辑布局为 `[P,m_max,*S_d]`。源码把 gather 结果按 slot 优先、rank 次之展开，因此 `(rank, slot)` 对应一维位置 `rank + slot·P`。用 `plan[rank][slot]` 取得全局 ID `u`，执行 `pending[u] = gathered[rank + slot·P]`。只遍历计划里的有效 slot，填充数据不进入原生融合。单 rank 执行直接用本地输出回填。 [gather 与展开顺序](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L264-L287) · [按计划回填](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L420-L446)

**逐位一致证据。** 图中双卡序列用于解释索引。冻结实验在 8 张 Ascend 910B4 上固定 864×480、256/16 几何和同一组 canonical latent。报告中的 `p480-overlap-k1` 与 `p480-overlap-k4` 各自对同一个 `p480-overlap-native` 做字节比较，完整 uint8 视频和全部 FP32 chunk 均一致，因此该实测配置下 K1 与 K4 的这两种输出也逐字节相同。该结果适用于这次实验的输入、checkpoint、dtype 和拓扑。 [冻结精度报告](https://github.com/number1roy/vllm-omni-test-result/blob/14af4f31476bd3377da7199ffcedad30003bef64/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/final-rebase-vae20-20261214-sn4tmz9d/REPORT.md#L86-L105)

### 3.3.4 Decoder · 调度启用条件与输出时序

![先选择空间执行方式，再依次判断合批支持、计划收益和原生时间输入，橙色分支显示原生回退的位置](decode-schedule-gates.svg)

图 6 区分 **切到 rank-local** 和 **沿用原生调度**。空间 tile 数少于并行 rank 时，前者先关闭跨 rank 空间分发，后续仍按当前 scope 检查合批条件。Stacked 路径只有在 wave 数减少或各轮最忙 rank 的 tile 数总和减少时才保留新调度。图中的指标衡量调度负载，实际时延仍以对拍为准。Unstacked 的 K1 另有判断，允许有收益时重新排 wave，每 rank 每次仍执行一个 tile。 [rank-local 的入口](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae.py#L1252-L1272) · [装箱与回退条件](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L342-L418) · [两种 runner 的启用检查](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L449-L555)

![C0 触发首轮，C0 到 C3 依次移出自己的两个 tile，C4 再触发下一轮。时间循环按帧序发布](decode-pending-stream.svg)

图 7 将 **wave 产出 tile**、**chunk 消费 tile** 和 **流式发布帧** 对在一条时间线上。首轮算出 ID 0–7，原生循环处理 C0 后，`pending` 还留着 2–7，直至 C3 处理完清空。C4 才触发下一轮。空间融合完成后，时间循环还会按原生 split 保留或混合 overlap，并按最终帧数裁剪。处理一个 chunk 时可能发布多个帧块，图中每行表示一次 chunk 消费。 [按需执行与回填](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L289-L313) · [帧块提交](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/temporal_chunks.py#L42-L120)

多卡需全组同意是否提供 callback，由 rank 0 负责发布。若 callback 抛出异常，rank 0 记录异常并停止后续发布，各 rank 继续完成解码和 collective，随后广播失败。rank 0 重新抛出原异常，其余 rank 报告发布失败。 [流式 callback 协议](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/chunked_decode.py#L14-L61)

### 3.3.5 固定版本的验证证据

以下为 PR 作者发布的结果。基线、输入与测量边界不同的行应分别解读。

| PR 与变量 | 测量条件 | VAE 时延 | 精度与代价 |
| --- | --- | --- | --- |
| #10256 固定 480P 256/16，native → K4 | 8× Ascend 910B4，864×480，294 帧，T2VA 20 steps | 2.324645 → 2.003575 s，1.1602× | 同几何全量预编码 uint8 和 FP32 chunk 字节一致。该组 HTTP −1.821% 收益，低于稳定性门槛 |
| #10256 固定 768P 288/16，native → K4 | 同一活动，1344×768，294 帧 | 4.568239 → 4.359372 s，1.0479× | 同几何字节一致。峰值 allocated 13816.90 → 17476.32 MiB |
| #10256 480P 默认 → 256/16 K4；768P 默认 → 288/16 K4 | 同一活动，几何与调度同时变化 | 3.977328 → 2.003575 s；7.555387 → 4.359372 s | 预编码 PSNR / SSIM 依次为 47.188001 dB / 0.993749、41.823097 dB / 0.980546 |
| #11259 参考 256/64，batch 1 → 4 | 8-rank Ref2VA R3，原始 prepared reference | 15.367 → 12.820 s，1.199× | 共五个输入的 moments、采样 latent、conditioning 逐位一致。该主比较峰值 allocated 7.206 → 17.262 GiB |
| #11259 参考几何 288/16 | R3 几何消融与配对成片 | 320×320 与 512×512 输入有几何性能回退记录 | 原始参考的首组 20-step 配对输出 PSNR 38.917 dB、SSIM 0.990861。完整生成的重复输出未证实逐位一致 |

Encoder R3 完整 Ref2VA 请求均值为 1261.563 / 1262.289 s（main / batch4）。Decoder 的组件收益与 HTTP 收益也需独立计算。测量结果对应各自冻结的代码与实验环境。 [#10256 冻结报告](https://github.com/number1roy/vllm-omni-test-result/blob/14af4f31476bd3377da7199ffcedad30003bef64/PR-10256-Configure-MiniMax-H3-decode-tiles-and-preserve-native-groups/final-rebase-vae20-20261214-sn4tmz9d/REPORT.md) · [#11259 R3 报告](https://github.com/number1roy/vllm-omni-test-result/releases/download/pr11259-ref2va20-20261212-r3/REPORT.md)

## 3.4 安全隐私与 DFX 设计

- **兼容性。** 默认沿用 checkpoint geometry。Encoder 参考参数在调用 scope 内生效，timeline guide、edit video 以 `reference=False` 保持 checkpoint 行为。拆分部署的 conditioning 仍是完整 payload；#11259 同时处理 encoder 输出数量和传输契约，相关部署保持 prefix caching 和 chunked prefill 关闭。
- **回退。** Decoder 遇到非均匀网格、不支持的原生边界或投影替换、组大于 K、装箱无收益等情况走原生路径。空间 tile 少于并行 rank 时，原生分发无法安全处理空 rank，adapter 切到 rank-local tiling。Encoder 对这种网格同样回到 rank-local tiling，设备内合批仍按实际 scope 和模型能力决定。
- **生命周期。** Decoder 请求内的临时方法绑定在退出时恢复。活动统计记录 wave、local batch、原生组大小和状态，完成时检查全部 chunk 和 tile 已消费且 `pending` 为空。Encoder scope 退出时恢复几何、`parallel_tiling`、ContextVar 和入口 dtype。新批处理逻辑沿用现有组件调用隔离，相关临时模型属性需要在同一实例的调用生命周期中受控。
- **数据边界。** 两项调度在现有 VAE 调用和已配置的进程组内传递中间 tensor，部署 transport 继续沿用既有 conditioning 流程。验收材料应使用获准保存的输入与产物。

![拆分部署中 stage 0 生成完整 conditioning，经 connector 交给 stage 1，并保留显式的零参考音频长度](encode-conditioning-transport.svg)

图 8 展示 #11259 的拆分部署契约。Stage 0 的组件 leader 为可发布的请求组装媒体张量与布局元数据，由下游把完整 payload 还原为 conditioning。该 PR 在 Encoder 部署配置关闭 prefix caching 和 chunked prefill，并为由 transfer manager 初始化的 SharedMemoryConnector 传入接收端的 `stage_id`。反序列化时保留非 `image` 参考块的 `ref_audio_t=0`，使 packed 布局显式记录零个参考音频位置。 [Encoder 输出组装](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/vllm_omni/model_executor/models/minimax_h3/encoder.py#L166-L239) · [部署配置](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/vllm_omni/deploy/minimax_h3_disaggregated.yaml#L11-L15) · [Connector 初始化](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/vllm_omni/distributed/omni_connectors/kv_transfer_manager.py#L536-L543) · [零音频长度的布局回归测试](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/tests/model_executor/models/test_reference_conditioning_wire_zero_audio.py#L14-L49)

## 3.5 编程与调用设计

### 3.5.1 编程模型基本设计

部署层在 `additional_config` 设置阶段参数。#10256 的 full 与 decoder-only pipeline 把 `video_vae_decode` 传给原生 Video VAE。几何覆盖在 adapter 初始化时校验，跨 chunk 调度只在 NPU 安装。#11259 的 full 与独立 encoder 读 `video_vae_encode`，在参考编码 scope 应用。多 rank clip × tile 路径要求匹配的 CPU 与 device group。 [Decoder-only 接线](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/pipeline_minimax_h3_decoder.py#L103-L114) · [独立 Encoder 接线](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/vllm_omni/model_executor/models/minimax_h3/encoder.py#L106-L124)

验收用固定帧或 latent 做三组 A/B。原生调度与合批比较时锁定几何和 dtype；几何单变量比较时锁定调度，记录实际 tile 边界；最后在完整生成上记录组件时延、HTTP、峰值显存、帧数、画幅、音视频同步和成片质量。Decoder 正确性测试覆盖 unequal native groups、padding、流式与整段出口。Encoder 覆盖任务数或布局不一致、尾 clip、参考和 guide 边界以及失败后重试。

### 3.5.2 接口定义与设计

| 配置字段 | 类型与约束 | 默认值与语义 |
| --- | --- | --- |
| `video_vae_decode.tile_batch_size` | 正整数，单位是每 rank 每 wave 的打包 tile 数 | 缺省沿用原生。Stacked 路径显式 `1` 时回到原生调度，原生组可能大于 1。Unstacked 路径按其 K1 收益条件决定调度 |
| `video_vae_encode.tile_batch_size` | 正整数，单位是 forward 的 tile 样本预算，同时限定完整 clip 合批数 | 缺省为 1。每次至少运行一个完整 tile，输入本身的样本 batch 可能大于预算 |
| 两个对象各自的 `tile_size`、`tile_min_overlap` | 正整数像素，`0 < overlap < size`，两者都须被该 VAE 的空间倍率整除 | 缺省取 checkpoint 值。Decoder 以输出像素定义，Encoder 以参考输入像素定义。仅设置其中一项时，另一项用 checkpoint 值参与校验 |

#### 3.5.2.1 Decoder

`decode_latent(latent)` 返回整段视频，`decode_with_chunks(latent, on_chunk=...)` 通过 callback 发布帧块。不合法的配置对象、未知字段和非法参数会在创建组件时触发 `ValueError`。替代 decoder 路径拒绝非空的 decoder tile 配置。 [Decoder 参数校验](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L48-L78)

```bash
--additional-config '{"video_vae_decode":{"tile_batch_size":4}}'
```

上例固定 checkpoint 几何验证合批。480P 独立验证 overlap 时使用 `{"video_vae_decode":{"tile_min_overlap":16}}`，缺省 batch 沿用 native 调度。

#### 3.5.2.2 参考 Encoder

`encode_video(frames, *, reference=True)` 返回 `(rows, (T_l,H_l,W_l))`，供参考 conditioning 使用。不合法的配置对象或参数会在创建组件时触发 `ValueError`。 [Encoder 参数校验](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/vllm_omni/diffusion/models/minimax_h3/vae_encode_tiling.py#L178-L204)

```bash
--additional-config '{"video_vae_encode":{"tile_batch_size":4}}'
```

上例固定 checkpoint 几何验证合批。单独验证 288/16 几何时使用 `{"video_vae_encode":{"tile_size":288,"tile_min_overlap":16,"tile_batch_size":1}}`。

### 3.5.3 编程手册设计

在 MiniMax-H3 NPU recipe 中按阶段维护配置样例，附上原生默认值、分辨率和 rank 条件、geometry 与 batch 单变量对照，以及相应证据版本。通用 VAE 并行设计文档记录分组、gather 和 fallback 语义。 [Decoder NPU recipe](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/recipes/MiniMaxAI/MiniMax-H3-NPU.md) · [Encoder NPU recipe](https://github.com/vllm-project/vllm-omni/blob/980d3d480a4f195dccd90180930fce469d66161e/recipes/MiniMaxAI/MiniMax-H3-NPU.md) · [VAE 并行设计](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/docs/design/feature/vae_parallel.md#L444)

# 4. 缺点和风险

| 风险 | 影响与应对 |
| --- | --- |
| 几何变化使 seams、局部注意力上下文或参考 latent 改变 | 以分辨率和输入类别为维度记录全帧质量，保留 checkpoint 参数用于回切 |
| K 增加导致峰值显存、暂存输出和 gather 张量增大 | 压测目标并发与分辨率，用逐级 batch 对照选择可承载设置。统计最大 rank 的负载和峰值 |
| 投影或环境变化使固定几何的数值路径漂移 | 记录 checkpoint、dtype、设备和拓扑，重新做原始 tensor 字节对拍，并覆盖包装回退 |
| 混入空 rank、错误的通信顺序或 callback 异常 | 同组统一决定分支；Encoder 在 device gather 前做 host 共识，Decoder 流式路径统一检查 callback 状态 |
| 单卡与多卡收益方向不同 | 组件基线和完整请求分别 report，保留无收益与回退结果 |

# 5. 现有技术

原生 MiniMax-H3 VAE 已提供空间 tiling、rank 轮转、tile stacking 和线性 blend；两个 PR 延续该实现，分别增加时间维度上的任务来源和调度。vLLM-Omni 通用 VAE patch parallel 将空间工作拆为 tile task 并定义执行与合并算子。这里针对 H3 原生 checkpoint 的任务 runner 接入，以复用 H3 的空间和时间合并。 [H3 原生 VAE](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/FL2VA/video_vae/klvae.py#L275) · [vLLM-Omni VAE Patch Parallelism](https://github.com/vllm-project/vllm-omni/blob/ad3db26b3126ab39a12d513bfe148711a87a70ae/docs/design/feature/vae_parallel.md)

# 6. 未解决问题

1. 各分辨率、clip 长度和显存预算下，哪些 batch 或 geometry 可成为推荐值，仍需代表性业务数据验证。Encoder 几何还需结合参考保真和下游成片明确验收阈值。
2. 两项 PR 分别给出了冻结版本的证据。若作为同一构建联合上线，需要在共同版本补测组合配置、分阶段精度和端到端收益。
3. Decoder 的异构设备和替代投影、Encoder 的更多拓扑与精度组合，仍需各自覆盖后才能扩大逐位一致结论。

---

## 附录

### 参考资料与版本

- Decoder 设计固定到 PR head `ad3db26b3126ab39a12d513bfe148711a87a70ae`。性能活动的 frozen main 为 `e4e622cce2afa3e0821f7b794f62ee14575198f1`。 [PR #10256](https://github.com/vllm-project/vllm-omni/pull/10256)
- Encoder 设计固定到 PR head `980d3d480a4f195dccd90180930fce469d66161e`。R3 活动的 frozen base 为 `486ea32b732b278f2d1e0784021185932c34f2e3`。 [PR #11259](https://github.com/vllm-project/vllm-omni/pull/11259)
- 原生切块、runner 和 ViT 实现固定到公开 checkpoint 代码 `12253298adb81e36757eabebb81d2ba1c0cc70cc`。图 1 根据 checkpoint 切块代码绘制，图 2 至图 8 使用固定 PR 代码中的分支、顺序和索引构造教学例子。 [MiniMax-H3 Video VAE 配置](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/FL2VA/video_vae/config.json)

### 术语表

| 术语 | 含义 |
| --- | --- |
| Tile | 一个独立运行 VAE 的空间块，含自己的时间窗口与样本轴 |
| Chunk / clip | Chunk 指 decoder 的原生 latent 时间窗口，clip 指 encoder 的参考视频时间段 |
| 原生组 | Decoder 原生 stacking 下，同一个 chunk 原分配给某个 rank 的有序 tile 列表 |
| Wave | 一次跨 rank 调度，各 rank 执行本轮本地任务并交换结果 |
| Moments / CLS | 后验分布的参数 tensor / 可选的编码器汇总 token |

### 文档更新计划

PR 合入或 rebased 后重锁源码链接，补入最终联合验证及推荐参数。保留早期实验的版本与测量边界。
