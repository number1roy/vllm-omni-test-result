#!/usr/bin/env bash
# Test-local Python and CANN from the verified nightly, with only the host driver.
R=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
T=$(cat "$R/scratch.path")
ROOTFS=/tmp/h3-omni-nightly.BDf1yq/bundle/rootfs
CANN="$ROOTFS/usr/local/Ascend/cann-9.3.0"
source /opt/tiger/liangbowen/benchmark/pr10252-fia-gate-20261127/harness/nightly_env.sh "$R/launcher" /opt/tiger/liangbowen/benchmark/pr10252-fia-config-034-20261127/test-plugins
export HF_HOME="$R/hf" HF_MODULES_CACHE="$R/hf/modules" ASCEND_CACHE_PATH="$R/ascend-cache"
mkdir -p "$HF_HOME" "$ASCEND_CACHE_PATH"
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=1
export VLLM_TARGET_DEVICE=npu VLLM_OMNI_TARGET_DEVICE=npu VLLM_WORKER_MULTIPROC_METHOD=spawn
export ASCEND_TOOLKIT_HOME="$CANN" ASCEND_TOOLKIT_LATEST_HOME="$CANN" ASCEND_AICPU_PATH="$CANN"
export PATH="$CANN/bin:$CANN/tools/ccec_compiler/bin:$PATH"
export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:/usr/local/Ascend/driver/lib64:$CANN/lib64/plugin/opskernel:$CANN/lib64/plugin/nnengine"
export TORCH_DEVICE_BACKEND_AUTOLOAD=1
export ASCEND_PROCESS_LOG_PATH="$R/ascend-process-logs"
unset VLLM_PLUGINS H3_VAE_OPERATOR_FIR_C16_INSTALL H3_VAE_OPERATOR_FIR_C16 H3_VIDEO_DECODER_CROSS_CHUNK H3_COMPONENT_CACHE_REUSE MINIMAX_H3_VAE_USE_OMNI_OPS

select_source() {
    export PR9413_EDITABLE_SITE="$T/installed-$1" PR9413_SOURCE="$T/$1"
}

check_cards() {
    /usr/local/sbin/npu-smi info > "$1"
    "$PYTHON" -S - "$1" "${ASCEND_RT_VISIBLE_DEVICES:?}" <<'PY'
import re
import sys
from pathlib import Path
free = set(map(int, re.findall(r"No running processes found in NPU (\d+)", Path(sys.argv[1]).read_text())))
expected = set(map(int, sys.argv[2].split(",")))
assert expected <= free, f"Card occupancy changed: requested {sorted(expected)}, free {sorted(free)}"
PY
}
