#!/usr/bin/env bash
set -eo pipefail
experiment=$(cd "$(dirname "$0")" && pwd)
arm=${1:?arm required}
source /usr/local/Ascend/ascend-toolkit/set_env.sh
source /usr/local/Ascend/nnal/atb/set_env.sh --cxx_abi=1
set -u
case "$arm" in main-before|main-after) variant=main ;; *) variant=pr ;; esac
export PYTHONPATH="$experiment/sources/$variant:$experiment"
export VLLM_TARGET_DEVICE=npu VLLM_OMNI_TARGET_DEVICE=npu TORCH_DEVICE_BACKEND_AUTOLOAD=1
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_MODULES_CACHE="$experiment/hf/$arm"
export HCCL_NPU_SOCKET_PORT_RANGE=51000-51999
unset VLLM_PLUGINS
cd "$experiment/sources/$variant"
exec /opt/tiger/lijia/venv-vllm034/bin/python -m torch.distributed.run --nproc-per-node 8 --master-addr 127.0.0.1 --master-port "$MASTER_PORT" "$experiment/resident_worker.py" --arm "$arm"
