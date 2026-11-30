#!/usr/bin/env bash
set -euo pipefail
R=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source "$R/env.sh"
export ASCEND_RT_VISIBLE_DEVICES=8,9,10,11,12,13,14,15
cd "$R"
mkdir -p "$R/stdout"
"$PYTHON" -u "$R/run_mem.py" 2>&1 | tee "$R/stdout/memory-arms.log"
