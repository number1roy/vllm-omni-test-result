#!/usr/bin/env bash
set -euo pipefail
experiment=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
python3 "$experiment/analyze_timing.py" "$experiment/timing-receipt.json" "$experiment/timing-analysis.json"
python3 "$experiment/analyze_media.py" geometry "$experiment/timing-receipt.json" "$experiment/geometry-media"
python3 "$experiment/analyze_media.py" t2va "$experiment/t2va-receipt.json" "$experiment/t2va-media"
python3 "$experiment/analyze_topologies.py" --receipt "$experiment/topologies-receipt.json" --output "$experiment/topology-media"
