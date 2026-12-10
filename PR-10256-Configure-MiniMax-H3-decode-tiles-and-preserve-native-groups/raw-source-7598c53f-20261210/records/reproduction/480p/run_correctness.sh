#!/usr/bin/env bash
set -euo pipefail
experiment=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
for arm in main-default native-default default-k4 native-overlap json-k2 json-k4 native-k1 unstacked-native unstacked-k1 unstacked-k4; do
 /bin/bash "$experiment/launch.sh" correctness "$arm"
done
python3 "$experiment/analyze.py" --results "$NPUQ_PHASE_DIR"
