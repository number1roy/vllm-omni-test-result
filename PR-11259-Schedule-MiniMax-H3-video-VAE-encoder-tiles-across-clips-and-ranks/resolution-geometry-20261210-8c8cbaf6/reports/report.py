"""Build evidence-bound tables and a local PR appendix after completed analysis."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def grid_text(layout):
    return f'{layout["rows"]} x {layout["columns"]} ({layout["tile_count"]})'


def main():
    summary = json.loads((ROOT / "summary.json").read_text())
    by_name = {row["case"]: row for row in summary["cases"]}
    cases = []
    for name, label in (("480p22", "480P"), ("768p294", "768P")):
        row = by_name[name]
        native = row["arms"]["native-before"]["tile_layout"]
        for arm in ("tile256-16", "tile288-16"):
            value = row["arms"][arm]
            geometry = value["tile_layout"]
            speedup = row["geometry_speedups"][arm]
            cases.append({"label": label, "frames": row["shape"][0], "width": row["shape"][2], "height": row["shape"][1],
                          "geometry": f'{geometry["tile_size"]}/{geometry["minimum_overlap"]}',
                          "native_grid": native, "tuned_grid": geometry,
                          "native_seconds": row["native_pooled_seconds"], "tuned_seconds": value["mean_seconds"],
                          "ratio": speedup["native_speedup"], "reduction": speedup["latency_reduction_fraction"],
                          "peak_gib": value["max_peak_allocated_bytes"] / 2**30,
                          "noise": row["native_noise_range_fraction"], "provenance": "new"})
    old = summary["reused720p"]["case"]
    old_grids = summary["reused720p"]["tile_grids"]
    native = next(grid for grid in old_grids if grid["tile_size"] == 256)
    tuned = next(grid for grid in old_grids if grid["tile_size"] == 288)
    cases.insert(2, {"label": "720P reference (aligned)", "frames": old["shape"][0], "height": old["shape"][1], "width": old["shape"][2],
                    "geometry": "288/16", "native_grid": native, "tuned_grid": tuned,
                    "native_seconds": old["arms"]["pr-batch1"]["mean_seconds"], "tuned_seconds": old["arms"]["pr-geometry"]["mean_seconds"],
                    "ratio": old["geometry_only_speedup"], "reduction": 1 - old["arms"]["pr-geometry"]["mean_seconds"] / old["arms"]["pr-batch1"]["mean_seconds"],
                    "peak_gib": old["arms"]["pr-geometry"]["max_peak_allocated_bytes"] / 2**30,
                    "noise": old["baseline_noise_floor_fraction"], "provenance": "reused"})
    lines = [
        "<!-- pr11259-resolution-geometry-supplement-20261210-8c8cbaf6 -->",
        "## Resolution-dependent encoder geometry",
        "",
        "Encoder geometry speedup depends on the actual aligned reference-input resolution, tile footprint and spatial utilization across VAE ranks. Tune tile size and minimum overlap against the model's dominant reference inputs and intended rank count; the generated output resolution does not determine the encoder grid.",
        "",
        "This supplement uses unchanged candidate `8c8cbaf63ee446a4aea88c3359789b2040136076` and the frozen vLLM 0.34 environment above. Batch size is fixed at 1. The native control is 256/64. New 480P and 768P measurements share one eight-rank lease with native-before, 256/16, 288/16 and native-after arms; every arm completed two output-validated warmups and three formal calls. Latency is synchronized `encode_video`, using the maximum across ranks; DiT, decoding and startup are excluded. New native controls pool six bracketed samples. The original 720P-reference row reuses the preceding same-head three-call PR batch1/geometry comparison without mixing measurement windows.",
        "",
        "The managed lease used physical devices 1-8. Another eight-card job overlapped on disjoint devices during part of the window; host CPU and memory bandwidth were shared. Resource snapshots, per-rank samples and the bracketed native controls are retained in the evidence.",
        "",
        "| Reference class; frames; aligned W x H | Geometry | Native grid (tiles) | Tuned grid (tiles) | Tile reduction | Native encode (s) | Tuned encode (s) | Component speedup | Latency reduction | Tuned peak allocated (GiB) | Evidence |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in cases:
        tile_reduction = 1 - row["tuned_grid"]["tile_count"] / row["native_grid"]["tile_count"]
        lines.append(f'| {row["label"]}; {row["frames"]}; {row["width"]} x {row["height"]} | {row["geometry"]} | {grid_text(row["native_grid"])} | {grid_text(row["tuned_grid"])} | {tile_reduction:.2%} | {row["native_seconds"]:.6f} | {row["tuned_seconds"]:.6f} | {row["ratio"]:.3f}x | {row["reduction"]:.2%} | {row["peak_gib"]:.3f} | {row["provenance"]} |')
    lines.extend([
        "",
        "Grids count spatial tiles per temporal clip, not all encoder calls for the full video. The exact checkpoint `split_tiles` method and warmup2 captures agree for the new cases. Configured overlap is a minimum; physical overlaps can be larger. The 720x1280 source video is represented by an actual 704x1280 aligned encoder input. The separate true 768P case contains all 294 source frames resized with bilinear scaling to 768x1376; its pixels are frozen across the four arms.",
        "",
        f'Native within-window ranges are {by_name["480p22"]["native_noise_range_fraction"]:.2%} for 480P and {by_name["768p294"]["native_noise_range_fraction"]:.2%} for 768P. These ranges describe six samples in one window and are not confidence intervals or cross-run stability evidence.',
        "",
    ])
    for name, label, preferred in (("480p22", "480P", "tile256-16"), ("768p294", "768P", "tile288-16")):
        row = by_name[name]
        other = "tile288-16" if preferred == "tile256-16" else "tile256-16"
        selected = row["arms"][preferred]
        alternative = row["arms"][other]
        geometry = selected["tile_layout"]
        preferred_text = f'{geometry["tile_size"]}/{geometry["minimum_overlap"]}'
        if row["geometry_speedups"][preferred]["beyond_native_range"] and max(selected["seconds"]) < min(alternative["seconds"]):
            recommendation = f'For the tested {label} input, **{preferred_text} is the recommended experimental starting point**: it is faster than both the native control and the other tested geometry in this measurement window.'
        elif row["geometry_speedups"][preferred]["native_speedup"] > 1 and selected["mean_seconds"] <= alternative["mean_seconds"]:
            recommendation = f'For the tested {label} input, **{preferred_text} is a provisional experimental starting point** based on its lower mean latency; the recorded ranges do not establish a stable advantage over the alternative.'
        else:
            recommendation = f'The requested {label} starting point **{preferred_text} is not validated as the preferred geometry by this measurement**. The measured comparison and any regression remain visible; do not treat this recommendation as established.'
        lines.extend([recommendation, ""])
        advantage = 1 - selected["mean_seconds"] / alternative["mean_seconds"]
        lines.extend([f'The selected {preferred_text} latency is {advantage:.2%} lower than the other tested geometry on this {label} input.', ""])
    lines.extend([
        "For 480x864, 256/16 and 288/16 both reduce the native 15-tile grid to eight tiles, so eight ranks each have one spatial tile. The smaller 256 tile has 21.0% less pixel area than a 288 tile; equal tile counts alone do not imply equal latency. For aligned 704x1280, 288/16 reduces 28 tiles to 15 and the maximum spatial tiles per rank from four to two. For 768x1376, 256/16 has 24 tiles and 288/16 has 15, so their rank workloads differ even though both remain distributed across eight ranks.",
        "",
        "The earlier negative cases remain relevant: 320x320 has four spatial tiles under both geometries, enters the rank-local path, and pays more per-tile work at 288/16; 512x512 changes from nine tiles to four and falls below the eight-rank spatial threshold, losing distributed spatial encoding. These cases explain why resolution and rank utilization must guide geometry tuning and why a single global override is not supported.",
        "",
        "These are optional **lossy geometry** starting points for the measured shapes and clip lengths; the checkpoint default remains 256/64. Changed moments, sampled latents and conditioning are retained in the numerical evidence. This supplement does not establish generated-video quality acceptance, generated-output losslessness, stable acceleration across workloads or end-to-end speedup. The separate batch-only bitwise statement remains confined to the previously measured native-geometry encoder outputs. Existing original-reference PSNR/SSIM and paired videos remain input-specific; representative production schedules still need paired quality validation. Decoder settings remain unchanged.",
        "",
        "For both new inputs, native-before and native-after are bitwise equal in moments, sampled latents and conditioning. Both 256/16 and 288/16 differ from native in all three captured outputs. Maximum absolute errors and RMSE are archived; they are encoder tensor comparisons, with no generated-RGB PSNR/SSIM or quality-acceptance threshold inferred from them.",
        "",
        "The supplemental numerical archive includes exact grids, all rank timings, raw output comparisons, frozen inputs, source binding and reproduction commands. Publication of the new supplement is pending; this update is local only.",
        "<!-- /pr11259-resolution-geometry-supplement-20261210-8c8cbaf6 -->",
        "",
    ])
    text = "\n".join(lines)
    (ROOT / "PR_APPENDIX.md").write_text(text)
    (ROOT / "REPORT.md").write_text(text + f'\nLocal experiment: `{ROOT}`\n')
    (ROOT / "table-data.json").write_text(json.dumps(cases, indent=2) + "\n")
    print(text, flush=True)


if __name__ == "__main__":
    main()
