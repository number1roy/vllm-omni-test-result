#!/usr/bin/env bash
set -eo pipefail

experiment=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
mode=${1:?timing, correctness or t2va}
arm=${2:?decode arm}
phase=${3:-formal}
: "${ASCEND_RT_VISIBLE_DEVICES:?missing npuq devices}"
: "${MASTER_PORT:?missing scheduler rendezvous port}"

source /usr/local/Ascend/ascend-toolkit/set_env.sh
source /usr/local/Ascend/nnal/atb/set_env.sh --cxx_abi=1
set -u

checkout=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["checkout"])' \
  "$experiment/$(case "$arm:$mode" in
    main-default:*) echo timing-freeze-main.json ;;
    main:t2va) echo timing-freeze-main.json ;;
    pr:t2va|native:t2va) echo timing-freeze.json ;;
    *:timing) echo timing-freeze.json ;;
    *) echo freeze.json ;;
  esac)")
export PYTHONPATH="$checkout:$experiment"
export VLLM_TARGET_DEVICE=npu VLLM_OMNI_TARGET_DEVICE=npu TORCH_DEVICE_BACKEND_AUTOLOAD=1
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export HF_HOME="$experiment/hf" HF_MODULES_CACHE="$experiment/hf/modules"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export ASCEND_CACHE_PATH="$experiment/ascend-cache/$arm"
export ASCEND_PROCESS_LOG_PATH="$experiment/ascend-process-logs/$arm"
export PYTORCH_NPU_ALLOC_CONF=expandable_segments:True HCCL_CONNECT_TIMEOUT=120 HCCL_DETERMINISTIC=true
unset VLLM_PLUGINS HCCL_NPU_SOCKET_PORT_RANGE H3_VIDEO_DECODER_FUSED_INFER_ATTENTION MINIMAX_H3_VAE_USE_OMNI_OPS H3_COMPONENT_CACHE_REUSE

python=/opt/tiger/lijia/venv-vllm034/bin/python
launcher=(-m torch.distributed.run --nproc-per-node 8 --master-addr 127.0.0.1 --master-port "$MASTER_PORT")
if [[ $mode == t2va ]]; then
  exec "$python" "$experiment/t2va_window.py" --arm "$arm" --phase "$phase"
fi
if [[ $mode == timing ]]; then
  exec "$python" "${launcher[@]}" "$experiment/decode_timing.py" --arm "$arm" --phase "$phase"
fi
exec "$python" "${launcher[@]}" "$experiment/decode_bench_v2.py" --root "$experiment" --arm "$arm" --label "${NPUQ_PHASE_DIR:?missing scheduler phase directory}/$arm"
