"""Freeze the supplemental input and evaluate the checkpoint's exact tile grid."""

import ast
import hashlib
import json
import math
import subprocess
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parent
PREVIOUS = Path("/opt/tiger/liangbowen/benchmark/pr11259-final-encode-v4-20261210-8c8cbaf6-vawtmqa8")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    config = json.loads((ROOT / "config.json").read_text())
    inputs = ROOT / "inputs"
    inputs.mkdir(exist_ok=True)
    target = inputs / "768p294.rgb"
    command = [
        "/usr/bin/ffmpeg", "-v", "error", "-nostdin", "-n", "-threads", "2",
        "-i", config["reference"], "-an", "-vf", "scale=768:1376:flags=bilinear",
        "-frames:v", "294", "-pix_fmt", "rgb24", "-f", "rawvideo", str(target),
    ]
    if not target.exists():
        with (ROOT / "prepare-input.log").open("w") as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
    assert target.stat().st_size == 294 * 1376 * 768 * 3
    for case in config["cases"]:
        assert digest(Path(case["file"])) == case["sha256"]
    case = {"name": "768p294", "shape": [294, 1376, 768, 3],
            "file": str(target), "sha256": digest(target)}
    config["cases"] = [config["cases"][0], case]
    config["scope"] = "Encoder-only same-head geometry comparison on 480x864 and true768x1376; fixed batch1, eight ranks, no DiT/decode."
    (ROOT / "config.json").write_text(json.dumps(config, indent=2) + "\n")

    checkpoint = PREVIOUS / "hf/pr-geometry/transformers_modules/video_vae/e7edf8d93de46b79/klvae.py"
    tree = ast.parse(checkpoint.read_text())
    method = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "split_tiles")
    namespace = {"math": math}
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(checkpoint), "exec"), namespace)
    grids = []
    for name, height, width in (("480p22", 864, 480), ("original294-720p", 1280, 704), ("768p294", 1376, 768)):
        for size, overlap in ((256, 64), (256, 16), (288, 16)):
            instance = SimpleNamespace(tile_size=size, tile_overlap_min=overlap, vae_ratio=16)
            rows, row_lengths, row_overlaps = namespace["split_tiles"](instance, height, False)
            columns, column_lengths, column_overlaps = namespace["split_tiles"](instance, width, False)
            grids.append({"case": name, "height": height, "width": width, "tile_size": size,
                          "minimum_overlap": overlap, "rows": len(rows), "columns": len(columns),
                          "tile_count": len(rows) * len(columns), "row_starts": rows,
                          "column_starts": columns, "row_lengths": row_lengths,
                          "column_lengths": column_lengths, "row_overlaps": row_overlaps,
                          "column_overlaps": column_overlaps,
                          "max_spatial_tiles_per_rank": math.ceil(len(rows) * len(columns) / 8)})
    (ROOT / "expected-tile-grids.json").write_text(json.dumps({
        "checkpoint_method": str(checkpoint), "checkpoint_sha256": digest(checkpoint),
        "method": "Exact checkpoint split_tiles extracted with AST; counts are static expectations, not timing evidence",
        "grids": grids,
    }, indent=2) + "\n")
    (ROOT / "input-manifest.json").write_text(json.dumps({
        "reference": config["reference"], "reference_sha256": digest(Path(config["reference"])),
        "new_input_command": command, "new_input_interpretation": "All294 decoded reference frames resized to W768/H1376, matching the previously documented768P shape; fixed resulting RGB bytes for every arm",
        "cases": config["cases"], "reused720p_config": str(PREVIOUS / "config.json"),
        "reused720p_summary_sha256": digest(PREVIOUS / "summary.json"),
    }, indent=2) + "\n")
    print(json.dumps({"cases": config["cases"], "tile_counts": [
        {key: grid[key] for key in ("case", "tile_size", "minimum_overlap", "tile_count")}
        for grid in grids]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
