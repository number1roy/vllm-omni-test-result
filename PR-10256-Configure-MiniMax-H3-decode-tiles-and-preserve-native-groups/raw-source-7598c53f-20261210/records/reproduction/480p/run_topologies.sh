#!/usr/bin/env bash
set -euo pipefail
experiment=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
for cards in 1 2; do
  for arm in main-default native-default equivalent-json batch-json geometry-json; do
    /usr/local/python3.12.13/bin/python3 "$experiment/stage_subset.py" "$cards" /bin/bash "$experiment/topology-p$cards/launch.sh" "$arm"
  done
done
python3 "$experiment/validate_topologies.py"
