"""Summarize validated geometry timings and preserve complete numerical evidence."""

import csv
import hashlib
import json
import shutil
import statistics
import sys
from pathlib import Path

import torch


ROOT = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    job = Path(sys.argv[1])
    engine = json.loads((job / "engine-result.json").read_text())
    assert engine["success"] and engine["drained"], engine
    config = json.loads((ROOT / "config.json").read_text())
    expected = json.loads((ROOT / "expected-tile-grids.json").read_text())["grids"]
    export = ROOT / "scheduler"
    export.mkdir(exist_ok=True)
    for filename in ("completion.json", "engine-result.json", "phases.json", "job.log"):
        shutil.copy2(job / filename, export / filename)
    formal, captured = {}, {}
    for phase in engine["phases"]:
        if ".formal" not in phase["phase"] and ".warmup" not in phase["phase"]:
            continue
        assert phase["command_exit"] == phase["validation_exit"] == 0, phase
        directory = Path(phase["directory"])
        shutil.copytree(directory, export / phase["phase"], dirs_exist_ok=True)
        result = json.loads((directory / "result.json").read_text())
        assert len(result["cases"]) == len(config["cases"])
        for row in result["cases"]:
            assert len(row["ranks"]) == config["world"]
            assert all(rank["finite"] for rank in row["ranks"])
            if ".formal" in phase["phase"]:
                assert all(rank["repeat_bitwise"] for rank in row["ranks"])
                formal.setdefault((result["arm"], row["case"]), []).append(row)
            if ".warmup2" in phase["phase"]:
                layouts = [rank["tile_layout"] for rank in row["ranks"]]
                assert all(layout == layouts[0] for layout in layouts)
                captured[result["arm"], row["case"]] = layouts[0]
    rows, csv_rows = [], []
    for case in config["cases"]:
        assert digest(Path(case["file"])) == case["sha256"]
        name = case["name"]
        arms = {}
        baseline_raw = torch.load(ROOT / "io/native-before" / (name + "-raw.pt"), weights_only=True, map_location="cpu")
        comparisons = {}
        for arm, options in config["arms"].items():
            trials = formal[arm, name]
            assert len(trials) == 3
            samples = [trial["rank_max_seconds"] for trial in trials]
            layout = captured[arm, name]
            grid = next(grid for grid in expected if grid["case"] == name and
                        (grid["tile_size"], grid["minimum_overlap"]) == tuple(options["geometry"]))
            assert all(layout[key] == grid[key] for key in ("height", "width", "rows", "columns", "tile_count", "row_starts", "column_starts", "row_overlaps", "column_overlaps"))
            arms[arm] = {"seconds": samples, "mean_seconds": statistics.mean(samples),
                         "range_seconds": [min(samples), max(samples)], "tile_layout": layout,
                         "max_peak_allocated_bytes": max(rank["peak_allocated_bytes"] for trial in trials for rank in trial["ranks"])}
            other = torch.load(ROOT / "io" / arm / (name + "-raw.pt"), weights_only=True, map_location="cpu")
            comparisons[arm] = {}
            for key, reference in baseline_raw.items():
                assert reference.shape == other[key].shape
                difference = reference.float() - other[key].float()
                comparisons[arm][key] = {"bitwise": torch.equal(reference, other[key]),
                                         "max_abs_diff": float(difference.abs().max()),
                                         "rmse": float(difference.square().mean().sqrt())}
        assert all(value["bitwise"] for value in comparisons["native-after"].values()), (name, comparisons)
        native_samples = arms["native-before"]["seconds"] + arms["native-after"]["seconds"]
        native_mean = statistics.mean(native_samples)
        noise = (max(native_samples) - min(native_samples)) / native_mean
        speedups = {}
        for arm in ("tile256-16", "tile288-16"):
            latency = arms[arm]["mean_seconds"]
            speedups[arm] = {"native_speedup": native_mean / latency,
                             "latency_reduction_fraction": 1 - latency / native_mean,
                             "beyond_native_range": max(arms[arm]["seconds"]) < min(native_samples),
                             "reduction_exceeds_native_range_fraction": 1 - latency / native_mean > noise}
        row = {"case": name, "shape": case["shape"], "input_sha256": case["sha256"], "arms": arms,
               "native_pooled_seconds": native_mean, "native_noise_range_fraction": noise,
               "native_drift_fraction": arms["native-after"]["mean_seconds"] / arms["native-before"]["mean_seconds"] - 1,
               "geometry_speedups": speedups, "raw_comparisons": comparisons,
               "tile256_vs_tile288_ratio": arms["tile288-16"]["mean_seconds"] / arms["tile256-16"]["mean_seconds"]}
        rows.append(row)
        for arm in config["arms"]:
            values = arms[arm]
            csv_rows.append({"case": name, "frames": case["shape"][0], "height": case["shape"][1], "width": case["shape"][2],
                             "arm": arm, "tile_size": config["arms"][arm]["geometry"][0], "minimum_overlap": config["arms"][arm]["geometry"][1],
                             "rows": values["tile_layout"]["rows"], "columns": values["tile_layout"]["columns"], "tiles": values["tile_layout"]["tile_count"],
                             "mean_seconds": values["mean_seconds"], "min_seconds": values["range_seconds"][0], "max_seconds": values["range_seconds"][1],
                             "native_pooled_seconds": native_mean, "native_ratio": native_mean / values["mean_seconds"],
                             "peak_allocated_bytes": values["max_peak_allocated_bytes"]})
    reused = json.loads((ROOT / "reused720p.json").read_text())
    result = {"head": config["head"], "frozen_base": config["main"], "world": config["world"],
              "scope": config["scope"], "formal_runs_per_arm": 3, "validated_warmups_per_arm": 2,
              "noise_definition": "Range of six native-before/native-after formal rank-max latencies divided by their mean; descriptive within-window variation only",
              "cases": rows, "reused720p": reused,
              "scheduler_job_directory": str(job), "scheduler_engine_sha256": digest(job / "engine-result.json")}
    (ROOT / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    with (ROOT / "timings.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(csv_rows[0]))
        writer.writeheader()
        writer.writerows(csv_rows)
    for row in rows:
        print(row["case"], json.dumps(row["geometry_speedups"]), flush=True)


if __name__ == "__main__":
    main()
