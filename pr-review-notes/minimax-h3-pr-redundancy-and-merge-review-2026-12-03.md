# MiniMax-H3 的 11 个 PR 冗余检查与合并顺序

检视日期为 2026-12-03。以下结论针对各节标出的 vLLM-Omni 提交。最值得优先处理的是 #11563 融合回退时重复执行 QKV 投影、#10256 打包解码时重复处理整份视频 latent，以及 #10252 中一条会让纯 CPU 测试失败的设备断言。

## #10252 与 #10253 可以任意顺序合并

在上游 `main@67cf3b9a` 分别试合 #10252（`70cd19d5`，视频 FIA）和 #10253（`943f6054`，音频 VAE）得到以下结果。

| 合并顺序 | 第一项 | 第二项 |
| --- | --- | --- |
| #10252 → #10253 | 干净合入 | 仅 NPU 指南末尾冲突 |
| #10253 → #10252 | 干净合入 | 同一处文档冲突 |

两项都在 `recipes/MiniMaxAI/MiniMax-H3-NPU.md` 的原文件末尾追加章节。化解冲突时，保留视频 FIA 的使用方法与消融实验，以及音频 VAE 的优化说明。三个共同修改的生产文件 `pipeline_minimax_h3.py`、`pipeline_minimax_h3_decoder.py`、`vae.py` 均自动合并。按相同顺序保留两个章节后，两次试合并得到完全相同的 Git tree，均为 `0d55c547f7a14154ccb8555782d209235e3da70b`。[视频章节](https://github.com/vllm-project/vllm-omni/blob/70cd19d5259c938dca49d4450f9a3246c25b31db/recipes/MiniMaxAI/MiniMax-H3-NPU.md#L696-L749) · [音频章节](https://github.com/vllm-project/vllm-omni/blob/943f6054309f88fed843175335769065c30432a5/recipes/MiniMaxAI/MiniMax-H3-NPU.md#L696-L710)

两套安装器修改不同的对象。#10252 包装视频 attention 的 `perform_attention`，#10253 修改音频 FIR 和 BigVGAN 上采样模块。同一进程的小模型分别按两种顺序安装，每次均命中视频 FIA 1 次、音频 FIR 2 次、多相卷积 1 次，FIA 回退 0 次。四路输出在两种顺序下逐张量相等。音频运行了真实 CPU 卷积，视频 FIA 内核使用 CPU SDPA 替身。两个 PR 修改的测试中未找到同时开启两项的用例，组合后的 NPU 服务精度与端到端时延仍待实测。[视频安装器](https://github.com/vllm-project/vllm-omni/blob/70cd19d5259c938dca49d4450f9a3246c25b31db/vllm_omni/diffusion/models/minimax_h3/vae_npu_fia.py#L136-L146) · [音频安装器](https://github.com/vllm-project/vllm-omni/blob/943f6054309f88fed843175335769065c30432a5/vllm_omni/diffusion/models/minimax_h3/vae.py#L1467-L1488)

## 影响解码计算或内存的重复工作

### #11563 · QKV 回退会重复投影，第二级回退也无法命中

在 `a8c4d620`，包装器先执行 `to_qkv`，融合拒绝输入后再调用原生 `forward`，后者对同一输入重新投影。已验证的回退路径会执行两次投影。可将能提前判断的条件移到投影前，并让余下回退路径复用已有结果。另一处深融合与仅 Q/K 融合使用同一内核、同一输入判定。首次因输入不支持而返回 `None` 时，第二次同样失败。首次若抛出算子异常，也到不了第二次。建议移除这次重试，或为仅 Q/K 模式定义能由真实实现触发的独立条件。[投影与回退](https://github.com/vllm-project/vllm-omni/blob/a8c4d620b6a1db1f7b9459af9c99c3cd291023e9/vllm_omni/diffusion/models/minimax_h3/ops/vae/__init__.py#L76-L98) · [两种融合的派发](https://github.com/vllm-project/vllm-omni/blob/a8c4d620b6a1db1f7b9459af9c99c3cd291023e9/vllm_omni/diffusion/models/minimax_h3/ops/vae/qkv_norm_rope_npu.py#L93-L130) · [已有讨论](https://github.com/vllm-project/vllm-omni/pull/11563#discussion_r4784038256)

### #10256 · 打包解码时对整份 latent 反归一化两次

在 `bcfb578d`，原生解码入口已经处理完整 latent，第一个 packed tile 又通过 `_TilePool.latent` 从原始输入计算一次。延迟求值使原生回退避免这次计算。实际启用打包时，两份结果仍会同时存活。可让调度器共享原生路径已计算的结果，保留时间维补齐，并对普通和流式入口分别断言一次完整反归一化。[原生入口](https://github.com/vllm-project/vllm-omni/blob/bcfb578da8e447818569ebce4ec0b63d9bb34e32/vllm_omni/diffusion/models/minimax_h3/vae.py#L1323) · [首次取 tile](https://github.com/vllm-project/vllm-omni/blob/bcfb578da8e447818569ebce4ec0b63d9bb34e32/vllm_omni/diffusion/models/minimax_h3/vae_reshape.py#L273-L287) · [已有讨论](https://github.com/vllm-project/vllm-omni/pull/10256#discussion_r4782296421)

### #10253 · 上采样层注册了一份从不读取的 FIR 缓冲

在 `943f6054`，`UpSample1d` 使用相位滤波器，却也注册了供 `LowPassFilter1d` 读取的 `_h3_dense_fir`。CPU 对照中，删除上采样层的 dense 缓冲后，相同输入得到逐位一致的输出。每层多占 `16 × 16 × 12 × 4 = 12,288` 字节，127 层约 **1.49 MiB**。可按模块类型注册滤波器，并用已保存的原始 `forward` 判断是否安装过。另有一处基准校验只判断 `bool(fir_calls)`，固定样例预期 254 次调用时，命中 1 次也能通过。这个固定样例与前面用于检查安装顺序的小模型不同。[缓冲读取](https://github.com/vllm-project/vllm-omni/blob/943f6054309f88fed843175335769065c30432a5/vllm_omni/diffusion/models/minimax_h3/vae_audio_fir_channel_pack.py#L56-L74) · [注册与幂等标记](https://github.com/vllm-project/vllm-omni/blob/943f6054309f88fed843175335769065c30432a5/vllm_omni/diffusion/models/minimax_h3/vae_audio_fir_channel_pack.py#L96-L114) · [基准断言](https://github.com/vllm-project/vllm-omni/blob/943f6054309f88fed843175335769065c30432a5/benchmarks/diffusion/minimax_h3_audio_vae.py#L93)

### #9414 · Q/K 重复准备同一份 RoPE 系数

在 `13f0d7b0`，同一投影拆出的 Q/K 分别用相同的 cos/sin 做形状与设备检查、dtype 转换和旋转。FP16 Q/K 配 FP32 系数的 CPU 对照中，复用转换结果将 `aten._to_copy` 从 **4 次减至 2 次**，两路输出逐元素相等。系数本来就是 FP16 时，两种实现均无这类拷贝。可共用系数准备，保留 Q/K 各自的旋转。该对照尚未量化 NPU 时延。[系数处理](https://github.com/vllm-project/vllm-omni/blob/13f0d7b0e54f0bc29af1c33334eb2c4ee82a656e/vllm_omni/diffusion/models/minimax_h3/vae_ops.py#L119-L157) · [Q/K 调用](https://github.com/vllm-project/vllm-omni/blob/13f0d7b0e54f0bc29af1c33334eb2c4ee82a656e/vllm_omni/diffusion/models/minimax_h3/vae_ops.py#L188-L195)

## 冗余注册与不能检出回归的校验

### #10252 · 常量设备断言导致 CPU 用例失败，共享 attention 会被包装两次

在 `70cd19d5`，测试已验证全局 rank 为 8、本地 rank 为 0，随后手工构造 `torch.device("npu", 0)` 再检查索引。该断言没有调用生产选卡逻辑。在 PyTorch 2.9.1+cpu 上单跑此测试文件，结果为 **9 过、1 失败**，唯一失败即此行。可删除该断言，或让测试观察实际传入 `set_device` 的参数。此版本已修复早期基准的零正式轮、用全局 rank 选卡、启用 FIA 却零命中也能通过三项问题。[CPU 断言](https://github.com/vllm-project/vllm-omni/blob/70cd19d5259c938dca49d4450f9a3246c25b31db/tests/diffusion/models/minimax_h3/test_minimax_h3_vae_decode_benchmark.py#L40-L46) · [新版基准校验](https://github.com/vllm-project/vllm-omni/blob/70cd19d5259c938dca49d4450f9a3246c25b31db/benchmarks/diffusion/minimax_h3_vae_decode_cli.py#L1)

FIA 安装器还会逐 block 重绑 `perform_attention`。若两个 block 共享同一 attention 对象，一次原生调用会把回退计数加二。可在一次安装中按对象身份去重。官方每个 block 独立持有 attention 时不会触发。#11563 的 FIA 安装器继承同一实现。[安装循环](https://github.com/vllm-project/vllm-omni/blob/70cd19d5259c938dca49d4450f9a3246c25b31db/vllm_omni/diffusion/models/minimax_h3/vae_npu_fia.py#L136-L146)

### #10265 · 卸载测试无法识别实际迁移被删除

在 `69ae9c82`，测试对象在 CPU 创建，最后断言参数仍在 CPU。把 `.to()` 替换为空操作后，三个组件、两档缓存配置的 **6/6 组原有断言仍通过**。可检查每个组件是否实际收到 `.to("cpu")`，同时保留缓存调用次数、参数身份和数值断言。生产代码还可把四处仅切换布尔值的分支收成 `release_cache=not self._component_cache_reuse`，保留各组件的卸载调用。[测试夹具与断言](https://github.com/vllm-project/vllm-omni/blob/69ae9c82bf9ed24e619bc1fdc8d16476c8fa69df/tests/diffusion/models/minimax_h3/test_minimax_h3_component_cache_policy.py#L39-L63) · [视频卸载](https://github.com/vllm-project/vllm-omni/blob/69ae9c82bf9ed24e619bc1fdc8d16476c8fa69df/vllm_omni/diffusion/models/minimax_h3/vae.py#L598-L612) · [音频卸载](https://github.com/vllm-project/vllm-omni/blob/69ae9c82bf9ed24e619bc1fdc8d16476c8fa69df/vllm_omni/diffusion/models/minimax_h3/vae.py#L1493-L1499)

### #11259 · 进程组重复检查，每轮张量校验却漏掉非首项

在 `172c6fa5`，生产上下文建立时已经验证通信组 backend 和有序 rank 列表，随后每次 gather 又对同一组重复核对。可在该上下文内复用结果，独立传入进程组时仍执行检查。每轮 collective 前的输出检查则需要加强。目前只看本地 moments、CLS 列表各自的首项。模拟第二个 tile 形状不同时，校验通过，本 rank 随后在 `torch.stack` 失败。应在所有 rank 进入 gather 前核对每个本地结果。其他 rank 的真机等待行为未在此次模拟中测量。[上下文入口](https://github.com/vllm-project/vllm-omni/blob/172c6fa52030d9fb9a7746265b3e78262fd33ca0/vllm_omni/diffusion/models/minimax_h3/vae_encode_tiling.py#L26-L34) · [每轮校验](https://github.com/vllm-project/vllm-omni/blob/172c6fa52030d9fb9a7746265b3e78262fd33ca0/vllm_omni/diffusion/models/minimax_h3/vae_encode_tiling.py#L119-L138) · [已有讨论](https://github.com/vllm-project/vllm-omni/pull/11259#discussion_r4784040224)

### #9416 · 两个常驻配置的专门回读绕过排除规则

在 `7577d895`，通用循环已处理 `stage_<id>_*`，随后又针对 VAE 和文本编码器常驻参数分别回读。实测显式排除 `stage_1_dlo_vae_resident` 后，该值仍被专门分支写回。直接删掉旧分支的回读又会让全局值在部分输入顺序下覆盖阶段值。rebase 时可复用当前 main 的通用实现，先收集合法阶段值、最后统一覆盖全局值，兼顾排除规则和显式 `False` 的优先级。[PR 的重复处理](https://github.com/vllm-project/vllm-omni/blob/7577d8952591236d541052f9b00f3f1398418d3d/vllm_omni/config/stage_config.py#L127-L149) · [main 的通用实现](https://github.com/vllm-project/vllm-omni/blob/67cf3b9a494d7d40ab424b36f79b09d168dcc235/vllm_omni/config/stage_config.py#L153-L179)

### #9413 · scale 占位注册与外层报告副本可去除

在 `6f2f742f`，`weight_scale` 先注册为 `None`，post-load 再创建实际参数。去掉占位并把 bias 注册后移后，CPU 对照的参数键顺序和逐张量数值均相同。这项清理省一次 Python 注册操作，当前实现没有分配两份 scale。外层 VAE 还把安装报告存成 `_int8_report`，仓内仅一条测试断言读取。decoder 上已有同一报告供幂等重入使用。可移除外层私有字段及相应断言。[scale 注册](https://github.com/vllm-project/vllm-omni/blob/6f2f742f2dabed47bfc1aef954935a61ccdd8e12/vllm_omni/diffusion/models/minimax_h3/vae_int8.py#L213-L225) · [外层报告](https://github.com/vllm-project/vllm-omni/blob/6f2f742f2dabed47bfc1aef954935a61ccdd8e12/vllm_omni/diffusion/models/minimax_h3/vae.py#L462) · [重入时读取的报告](https://github.com/vllm-project/vllm-omni/blob/6f2f742f2dabed47bfc1aef954935a61ccdd8e12/vllm_omni/diffusion/models/minimax_h3/vae_int8.py#L312-L316)

## 可局部精简的启动与收尾代码

- **#11587（`9beb201c`）** 的 session 的 `begin_finish()` 和 `finish()` 各有一份相同的 `_flush()` 与传输 lease 排空循环。开启 overlap 后两段先后执行，正常情况下第二次队列已空。可提取公共排空逻辑。关闭编码器输入和等待线程退出必须保留为两个阶段，才能与 VAE 卸载重叠。[两阶段收尾](https://github.com/vllm-project/vllm-omni/blob/9beb201c44714fbc2175d4307e00b1c346c85cf2/vllm_omni/diffusion/utils/chunked_video.py#L444-L457)
- **#11409（`8e3adeed`）** 的安装器两遍读取所有 block 的 `ff`，可以收集一次并用于检查安装状态和结构。全模型预检、权重 `clone()` 与 NZ 格式检查应保留，驻留切换后的权重需要重新打包，已有设备回归用例覆盖此路径。[重复遍历](https://github.com/vllm-project/vllm-omni/blob/8e3adeed08d4c76c12c2c55da14ee8b18d48af0d/vllm_omni/diffusion/models/minimax_h3/vae_w8a8_swiglu.py#L40-L55) · [格式恢复](https://github.com/vllm-project/vllm-omni/blob/8e3adeed08d4c76c12c2c55da14ee8b18d48af0d/vllm_omni/diffusion/models/minimax_h3/vae_w8a8_swiglu.py#L25-L31) · [驻留回归](https://github.com/vllm-project/vllm-omni/blob/8e3adeed08d4c76c12c2c55da14ee8b18d48af0d/tests/diffusion/models/minimax_h3/test_minimax_h3_vae_w8a8_swiglu_npu.py#L25-L40)
