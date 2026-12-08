#!/usr/bin/env bash
set -eo pipefail
experiment=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
arm=${1:?decode arm}
: "${ASCEND_RT_VISIBLE_DEVICES:?missing scheduler devices}"
: "${MASTER_PORT:?missing scheduler port}"
source /usr/local/Ascend/ascend-toolkit/set_env.sh
source /usr/local/Ascend/nnal/atb/set_env.sh --cxx_abi=1
set -u
freeze="$experiment/freeze.json"
if [[ $arm == main-default ]]; then freeze="$experiment/freeze-main.json"; fi
checkout=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["checkout"])' "$freeze")
export PYTHONPATH="$checkout:$experiment"
export VLLM_TARGET_DEVICE=npu VLLM_OMNI_TARGET_DEVICE=npu TORCH_DEVICE_BACKEND_AUTOLOAD=1
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export HF_HOME="$experiment/hf" HF_MODULES_CACHE="$experiment/hf/modules" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export ASCEND_CACHE_PATH="$experiment/ascend-cache/$arm" ASCEND_PROCESS_LOG_PATH="$experiment/ascend-process-logs/$arm"
export PYTORCH_NPU_ALLOC_CONF=expandable_segments:True HCCL_CONNECT_TIMEOUT=120 HCCL_DETERMINISTIC=true
unset VLLM_PLUGINS HCCL_NPU_SOCKET_PORT_RANGE H3_VIDEO_DECODER_FUSED_INFER_ATTENTION MINIMAX_H3_VAE_USE_OMNI_OPS H3_COMPONENT_CACHE_REUSE
IFS=, read -r -a allocated_cards <<< "$ASCEND_RT_VISIBLE_DEVICES"
card_count=${#allocated_cards[@]}
exec /opt/tiger/lijia/venv-vllm034/bin/python -m torch.distributed.run --nproc-per-node "$card_count" --master-addr 127.0.0.1 --master-port "$MASTER_PORT" "$experiment/decode_bench_v2.py" --root "$experiment" --arm "$arm" --label "${NPUQ_PHASE_DIR:?missing scheduler phase}/p$card_count/$arm"
