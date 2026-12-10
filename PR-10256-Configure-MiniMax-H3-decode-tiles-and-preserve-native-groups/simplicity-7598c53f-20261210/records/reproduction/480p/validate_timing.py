"""Fail the scheduler phase unless all expected business outputs were produced."""

import json
import math
import os
from pathlib import Path

root = Path(__file__).resolve().parent
destination = Path(os.environ["NPUQ_PHASE_DIR"])
arm, phase = os.environ["NPUQ_PHASE"].split(".")
freeze = json.loads((root / ("timing-freeze-main.json" if arm == "main-default" else "timing-freeze.json")).read_text())
config = json.loads((root / "timing-configurations.json").read_text())[arm]
kinds = ["warmup", "warmup", "formal", "formal", "formal"] if phase.startswith("formal") else ["warmup"]
for rank in range(8):
    row = json.loads((destination / f"rank-{rank}.json").read_text())
    assert (row["rank"], row["world"], row["status"], row["arm"]) == (rank, 8, "complete", arm)
    assert row["source_head"] == freeze["source_head"]
    assert row["input_sha256"] == freeze["latent_file_sha256"]
    assert row["config"] == config
    assert [sample["kind"] for sample in row["samples"]] == kinds
    for sample in row["samples"]:
        assert math.isfinite(sample["seconds"]) and sample["seconds"] > 0
        assert sample["schedule"].get("active", False) is config["active"]
        if rank == 0:
            output = sample["output"]
            assert output["shape"] == freeze["expected_output_shape"]
            assert output["rgb_bytes"] == math.prod(output["shape"])
            assert output["bytes"] > 0 and len(output["rgb_sha256"]) == len(output["sha256"]) == 64
print(f"{arm} {phase}: verified all eight ranks, complete shape and output identities", flush=True)
