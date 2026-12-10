"""Bind all timed arms to one lease and compare geometry against bracketed native P8."""

import argparse
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_phase(job_directory, label, freeze, expected_devices):
    """Verify the eight process records from a single scheduler phase."""
    directory = job_directory / label
    ranks = [json.loads((directory / f"rank-{rank}.json").read_text()) for rank in range(8)]
    for rank, row in enumerate(ranks):
        assert (row["rank"], row["world"], row["status"]) == (rank, 8, "complete")
        assert row["source_head"] == freeze["source_head"]
        assert row["input_sha256"] == freeze["latent_file_sha256"]
        assert row["visible_devices"] == expected_devices
    return ranks


def summarize(phases):
    """Reduce each hot iteration by the slowest device and check output determinism."""
    start, repeat, formal = phases
    all_outputs = [sample["output"] for group in phases for sample in group[0]["samples"]]
    assert all(output == all_outputs[0] for output in all_outputs)
    assert len(start[0]["samples"]) == len(repeat[0]["samples"]) == 1
    assert [sample["kind"] for sample in formal[0]["samples"]] == ["warmup", "warmup", "formal", "formal", "formal"]
    seconds = [max(rank["samples"][i]["seconds"] for rank in formal) for i in range(2, 5)]
    assert all(math.isfinite(value) and value > 0 for value in seconds)
    schedule = formal[0]["samples"][2]["schedule"]
    return {
        "config": formal[0]["config"],
        "formal_max_rank_s": seconds,
        "mean_s": statistics.mean(seconds),
        "sample_sd_s": statistics.stdev(seconds),
        "output": all_outputs[0],
        "schedule": schedule,
        "peak_allocated_bytes": max(sample["peak_allocated_bytes"] for row in formal for sample in row["samples"][2:]),
        "peak_reserved_bytes": max(sample["peak_reserved_bytes"] for row in formal for sample in row["samples"][2:]),
    }


def compare(native, candidate):
    """Require formal sample separation and gains above three times measured variation."""
    baseline = statistics.mean(native)
    trial = statistics.mean(candidate)
    noise_floor = max(max(native) - min(native), max(candidate) - min(candidate))
    gain = baseline - trial
    return {
        "reference_mean_s": baseline,
        "latency_delta_s": trial - baseline,
        "reduction_pct": 100 * gain / baseline,
        "speedup": baseline / trial,
        "noise_floor_s": noise_floor,
        "minimum_gain_s": 3 * noise_floor,
        "separation": max(candidate) < min(native),
        "faster_in_window": max(candidate) < min(native) and gain > 3 * noise_floor,
    }


def main():
    """Require one successful sixteen-card lease with all stages and validators."""
    parser = argparse.ArgumentParser()
    parser.add_argument("scheduler_receipt", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    receipt = json.loads(args.scheduler_receipt.read_text())
    assert receipt["result"]["success"] and len(receipt["devices"]) == 16
    devices = ",".join(map(str, receipt["devices"][:8]))
    freeze = json.loads((ROOT / "timing-freeze.json").read_text())
    main_freeze = json.loads((ROOT / "timing-freeze-main.json").read_text())
    configs = json.loads((ROOT / "timing-configurations.json").read_text())
    consumed = {phase["phase"]: phase for phase in receipt["result"]["phases"]}
    arms = {}
    for label in configs:
        names = [f"{label}.{kind}" for kind in ("warmup1", "warmup2", "formal1")]
        records = []
        for name in names:
            assert consumed[name]["command_exit"] == consumed[name]["validation_exit"] == 0
            records.append(read_phase(Path(receipt["directory"]), name, main_freeze if label == "main-default" else freeze, devices))
        arms[label] = summarize(records)
        assert arms[label]["config"] == configs[label]
    before, after = arms["native-default-before"], arms["native-default-after"]
    assert before["output"] == after["output"]
    assert arms["main-default"]["output"] == before["output"], "head defaults changed the video output"
    baseline = before["formal_max_rank_s"] + after["formal_max_rank_s"]
    native_overlap = arms["native-overlap"]
    for label in ("packed-k2", "packed-k4"):
        assert arms[label]["output"] == native_overlap["output"]
    report = {
        "source_head": freeze["source_head"],
        "source_base": freeze["source_base"],
        "input_sha256": freeze["latent_file_sha256"],
        "lease_id": receipt["id"],
        "lease_devices": receipt["devices"],
        "decode_devices": list(map(int, devices.split(","))),
        "stage_order": list(arms),
        "rank_records": len(arms) * 3 * 8,
        "formal_calls": len(arms) * 3,
        "scope": "resident Video VAE decode",
        "arms": arms,
        "native_baseline_drift_s": after["mean_s"] - before["mean_s"],
        "main_vs_head_default": compare(arms["main-default"]["formal_max_rank_s"], baseline),
        "geometry": {label: compare(baseline, arms[label]["formal_max_rank_s"]) for label in ("native-overlap", "native-tile-size")},
        "packing_descriptive": {
            label: compare(native_overlap["formal_max_rank_s"], arms[label]["formal_max_rank_s"])
            for label in ("packed-k2", "packed-k4")
        },
    }
    args.destination.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"head": report["source_head"], "geometry": report["geometry"]}, indent=2))


if __name__ == "__main__":
    main()
