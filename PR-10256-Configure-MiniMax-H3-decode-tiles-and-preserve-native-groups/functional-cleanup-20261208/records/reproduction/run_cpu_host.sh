#!/usr/bin/env bash
set -eo pipefail
: "${ASCEND_RT_VISIBLE_DEVICES:?managed host device required}"
source /usr/local/Ascend/ascend-toolkit/set_env.sh
source /usr/local/Ascend/nnal/atb/set_env.sh --cxx_abi=1
export VLLM_TARGET_DEVICE=npu VLLM_OMNI_TARGET_DEVICE=npu TORCH_DEVICE_BACKEND_AUTOLOAD=1
export PYTHONPATH="/opt/tiger/liangbowen/session/2026-12-08-pr10256-rebase-closure/vllm-omni:/opt/tiger/liangbowen/session/2026-12-08-pr10256-functional-cleanup/cpu-support"
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
unset VLLM_PLUGINS
cd /opt/tiger/liangbowen/session/2026-12-08-pr10256-rebase-closure/vllm-omni
exec /opt/tiger/lijia/venv-vllm034/bin/python -m pytest -q -p pytest_mock.plugin -p pytest_asyncio.plugin -p xdist.plugin tests/diffusion/models/minimax_h3/test_minimax_h3_vae*.py tests/diffusion/models/minimax_h3/test_minimax_h3_offload.py tests/config/test_environment_variables.py
