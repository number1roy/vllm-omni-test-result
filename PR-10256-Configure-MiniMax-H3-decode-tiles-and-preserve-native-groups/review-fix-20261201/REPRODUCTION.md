# Reproduction

This package reuses the original PR #10256 parameter-claims environment and frozen input. From the experiment root:

```bash
source /opt/tiger/liangbowen/benchmark/pr6-main-refresh-inference-86563342-20261130/nightly_env.sh "$PWD/runtime/source"
export PYTHONPATH="$PWD:$PYTHONPATH" PYTHONDONTWRITEBYTECODE=1
python run_window.py
```

The five arms are defined in `run_window.py`; each arm runs one warmup and three hot calls, then two precision repeats. The raw tensors and videos are intentionally excluded from this package. `freeze.json` records the exact source, input and model signatures.
