#!/usr/bin/env bash
set -eo pipefail
source /usr/local/Ascend/ascend-toolkit/set_env.sh
source /usr/local/Ascend/nnal/atb/set_env.sh --cxx_abi=1
experiment=/opt/tiger/liangbowen/benchmark/pr10256-rebase-t2va-20261211-DYSmpuVI
export VLLM_TARGET_DEVICE=npu VLLM_OMNI_TARGET_DEVICE=npu
export VLLM_ASCEND_ENABLE_CUSTOM_OP=0 VLLM_USE_V1=1
export PR10256_API_COMPAT=1
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export HF_HOME="$experiment/hf" HF_MODULES_CACHE="$experiment/hf/modules"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export ASCEND_CACHE_PATH="$experiment/ascend-cache" ASCEND_PROCESS_LOG_PATH="$experiment/ascend-process-logs"
mkdir -p "$ASCEND_CACHE_PATH" "$ASCEND_PROCESS_LOG_PATH" "$HF_MODULES_CACHE"
export PYTORCH_NPU_ALLOC_CONF=expandable_segments:True HCCL_CONNECT_TIMEOUT=120 HCCL_DETERMINISTIC=true
unset VLLM_PLUGINS HCCL_NPU_SOCKET_PORT_RANGE H3_VIDEO_DECODER_FUSED_INFER_ATTENTION MINIMAX_H3_VAE_USE_OMNI_OPS H3_COMPONENT_CACHE_REUSE
exec /opt/tiger/lijia/venv-vllm034/bin/python "$experiment/t2va_case.py" "$@"
