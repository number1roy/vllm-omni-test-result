"""Analyze retained T2VA timings, fixed-latent bytes and complete A/V outputs."""

import argparse
import hashlib
import json
import math
import re
import statistics
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "experiment.json").read_text())


def read(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def summary(values):
    return {
        "values": values,
        "mean": statistics.mean(values),
        "stdev": statistics.stdev(values),
        "min": min(values),
        "max": max(values),
        "range": max(values) - min(values),
    }


def collect(folder):
    case = folder.name
    rows = []
    for label in ("formal1", "formal2", "formal3"):
        output = folder / "requests" / label
        row = read(output / "result.json")
        assert row["sha256"] == digest(output / "video.mp4")
        records = [read(output / f"memory-rank-{rank}.json") for rank in range(8)]
        keys = [
            name
            for name in records[0]["stages"]
            if name.endswith("video_vae.decode_latent")
        ]
        assert len(keys) == 1, records[0]
        row["video_vae_s"] = max(record["stages"][keys[0]] for record in records)
        row["peak_allocated_mib"] = (
            max(record["peak_allocated_bytes"] for record in records) / 2**20
        )
        row["peak_reserved_mib"] = (
            max(record["peak_reserved_bytes"] for record in records) / 2**20
        )
        row["rank_stages"] = records
        headers = {
            key.lower(): value.strip()
            for line in (output / "headers.txt").read_text().splitlines()
            if len(parts := line.split(":", 1)) == 2
            for key, value in [parts]
        }
        if "x-inference-time-s" in headers:
            row["server_inference_s"] = float(headers["x-inference-time-s"])
        row["probe"] = read(output / "ffprobe.json")
        row["artifact"] = str((output / "video.mp4").relative_to(ROOT))
        rows.append(row)
    capture_dir = folder / "requests/warmup2"
    capture = read(capture_dir / "capture.json")
    for name, field in [
        ("video-native.raw", "native_sha256"),
        ("video-float.raw", "float_sha256"),
    ]:
        assert capture[field] == digest(capture_dir / name)
    fields = ["http_s", "video_vae_s", "peak_allocated_mib", "peak_reserved_mib"]
    if all("server_inference_s" in row for row in rows):
        fields.append("server_inference_s")
    return {
        "case": case,
        "head": rows[0]["head"],
        "config": CONFIG["cases"][case],
        "formal": rows,
        "summary": {field: summary([row[field] for row in rows]) for field in fields},
        "capture": capture,
        "capture_dir": str(capture_dir),
        "schedule": [read(capture_dir / f"vae-rank-{rank}.json") for rank in range(8)],
    }


def raw_parity(left, right, filename, dtype):
    a, b = Path(left["capture_dir"]) / filename, Path(right["capture_dir"]) / filename
    assert a.stat().st_size == b.stat().st_size
    same = digest(a) == digest(b)
    result = {
        "bit_exact": same,
        "bytes": a.stat().st_size,
        "different_bytes": 0,
        "different_values": 0,
        "max_abs": 0.0,
        "rmse": 0.0,
    }
    if same:
        return result
    av = np.memmap(a, dtype=dtype, mode="r")
    bv = np.memmap(b, dtype=dtype, mode="r")
    energy = 0.0
    for start in range(0, av.size, 2_000_000):
        x, y = av[start : start + 2_000_000], bv[start : start + 2_000_000]
        result["different_bytes"] += int(
            np.count_nonzero(x.view(np.uint8) != y.view(np.uint8))
        )
        result["different_values"] += int(np.count_nonzero(x != y))
        delta = y.astype(np.float64) - x.astype(np.float64)
        assert np.isfinite(delta).all()
        result["max_abs"] = max(result["max_abs"], float(np.abs(delta).max()))
        energy += float(np.square(delta).sum())
    result["rmse"] = math.sqrt(energy / av.size)
    return result


def quality(left, right, destination, canvas=None):
    values = {}
    for metric, pattern in [
        ("psnr", r"average:(inf|[\d.]+)"),
        ("ssim", r"All:([\d.]+)"),
    ]:
        frames = destination.with_name(destination.name + f"-{metric}-frames.log")
        inputs = []
        for path in (left, right):
            if canvas is not None:
                inputs.extend(
                    [
                        "-f",
                        "rawvideo",
                        "-pixel_format",
                        "rgb24",
                        "-video_size",
                        f"{canvas[0]}x{canvas[1]}",
                        "-framerate",
                        "24",
                    ]
                )
            inputs.extend(["-i", str(path)])
        command = [
            "/usr/bin/ffmpeg",
            "-hide_banner",
            "-nostdin",
            "-threads",
            "2",
            *inputs,
            "-filter_complex_threads",
            "2",
            "-filter_complex",
            f"[0:v]format=gbrp[a];[1:v]format=gbrp[b];[a][b]{metric}=stats_file={frames}",
            "-an",
            "-f",
            "null",
            "-",
        ]
        output = subprocess.check_output(command, stderr=subprocess.STDOUT, text=True)
        destination.with_name(destination.name + f"-{metric}.log").write_text(output)
        assert len(frames.read_text().splitlines()) == 294
        value = re.findall(pattern, output)[-1]
        values[metric] = "inf" if value == "inf" else float(value)
    return values


def fixed_video(record, destination):
    capture = record["capture"]
    shape = tuple(capture["shape"])
    array = np.memmap(
        Path(record["capture_dir"]) / "video-native.raw",
        dtype=capture["native_dtype"],
        mode="r",
        shape=shape,
    )
    raw = destination.with_suffix(".rgb")
    with raw.open("wb") as stream:
        for start in range(0, shape[2], 16):
            block = array[0, :, start : start + 16].transpose(1, 2, 3, 0)
            if block.dtype != np.uint8:
                block = np.rint(np.clip(block, 0, 1) * 255).astype(np.uint8)
            np.ascontiguousarray(block).tofile(stream)
    subprocess.run(
        [
            "/usr/bin/ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            f"{shape[-1]}x{shape[-2]}",
            "-framerate",
            "24",
            "-i",
            str(raw),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-b:v",
            "4M",
            "-maxrate",
            "4M",
            "-bufsize",
            "8M",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-threads",
            "2",
            str(destination),
        ],
        check=True,
    )
    assert destination.stat().st_size < 10_000_000
    return destination


def audio_parity(left, right, destination):
    decoded = []
    for path in (left, right):
        target = destination.parent / (digest(path) + ".f32le")
        if not target.exists():
            subprocess.run(
                [
                    "/usr/bin/ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-y",
                    "-i",
                    str(path),
                    "-map",
                    "0:a:0",
                    "-c:a",
                    "pcm_f32le",
                    "-f",
                    "f32le",
                    str(target),
                ],
                check=True,
            )
        decoded.append(target)
    a, b = (np.fromfile(path, dtype="<f4") for path in decoded)
    assert a.shape == b.shape and a.size > 0
    assert np.isfinite(a).all() and np.isfinite(b).all()
    delta = b.astype(np.float64) - a.astype(np.float64)
    return {
        "bit_exact": digest(decoded[0]) == digest(decoded[1]),
        "sha256": [digest(path) for path in decoded],
        "bytes": decoded[0].stat().st_size,
        "samples_per_channel": a.size // 2,
        "different_values": int(np.count_nonzero(a != b)),
        "max_abs": float(np.abs(delta).max()),
        "rmse": float(np.sqrt(np.square(delta).mean())),
    }


def compare(left, right, metrics):
    result = {"reference": left["case"], "candidate": right["case"], "timings": {}}
    for field in ["video_vae_s", "server_inference_s", "http_s"]:
        if field not in left["summary"] or field not in right["summary"]:
            continue
        a, b = left["summary"][field], right["summary"][field]
        gain = a["mean"] - b["mean"]
        threshold = 3 * max(a["range"], b["range"])
        result["timings"][field] = {
            "speedup": a["mean"] / b["mean"],
            "reduction_pct": 100 * gain / a["mean"],
            "gain_s": gain,
            "noise_threshold_s": threshold,
            "stable_speedup": gain > threshold and a["min"] > b["max"],
        }
    result["fixed_latent_identical"] = (
        left["capture"]["fixed_latent_value_sha256"]
        == right["capture"]["fixed_latent_value_sha256"]
    )
    assert result["fixed_latent_identical"]
    result["fp32_stream"] = raw_parity(left, right, "video-float.raw", "float32")
    result["native_output"] = raw_parity(
        left, right, "video-native.raw", left["capture"]["native_dtype"]
    )
    previews = ROOT / "analysis/fixed-latent-previews"
    previews.mkdir(exist_ok=True)
    a_preview = previews / (left["case"] + ".mp4")
    b_preview = previews / (right["case"] + ".mp4")
    for record, path in ((left, a_preview), (right, b_preview)):
        if not path.exists():
            fixed_video(record, path)
    shape = left["capture"]["shape"]
    result["fixed_latent_precodec_quality"] = quality(
        a_preview.with_suffix(".rgb"),
        b_preview.with_suffix(".rgb"),
        metrics / f"{left['case']}-vs-{right['case']}-precodec",
        canvas=(shape[-1], shape[-2]),
    )
    result["delivered_video"] = []
    for index in range(3):
        a, b = (
            ROOT / left["formal"][index]["artifact"],
            ROOT / right["formal"][index]["artifact"],
        )
        result["delivered_video"].append(
            {
                "pair": index + 1,
                "file_bit_exact": digest(a) == digest(b),
                **quality(
                    a, b, metrics / f"{left['case']}-vs-{right['case']}-pair{index + 1}"
                ),
                "audio_pcm": audio_parity(a, b, metrics / "audio-pcm"),
            }
        )
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", nargs="+", required=True)
    args = parser.parse_args()
    output = ROOT / "analysis"
    output.mkdir(exist_ok=True)
    metrics = output / "metrics"
    metrics.mkdir(exist_ok=True)
    records = {}
    for job in args.jobs:
        for folder in sorted((ROOT / "runs" / job).iterdir()):
            if folder.name in CONFIG["cases"]:
                records[folder.name] = collect(folder)
    pairs = [
        ("p480-main-before", "p480-native-default"),
        ("p480-main-before", "p480-overlap-k4"),
        ("p480-native-default", "p480-default-k4"),
        ("p480-native-default", "p480-overlap-native"),
        ("p480-native-default", "p480-tile192-native"),
        *[
            ("p480-overlap-native", "p480-overlap-" + suffix)
            for suffix in ["k1", "k2", "k4"]
        ],
        *[
            ("p480-unstacked-native", "p480-unstacked-" + suffix)
            for suffix in ["k1", "k4"]
        ],
        ("p480-overlap-native", "p480-unstacked-native"),
        ("p480-main-before", "p480-main-after"),
        ("p768-main-before", "p768-288-native"),
        ("p768-288-native", "p768-288-k4"),
        ("p768-main-before", "p768-288-k4"),
        ("p768-main-before", "p768-main-after"),
    ]
    comparisons = [
        compare(records[a], records[b], metrics)
        for a, b in pairs
        if a in records and b in records
    ]
    (output / "RESULTS.json").write_text(
        json.dumps(
            {
                "source": CONFIG["sources"],
                "runtime": CONFIG["runtime"],
                "records": records,
                "comparisons": comparisons,
            },
            indent=2,
        )
    )
    print(f"Analyzed {len(records)} arms and {len(comparisons)} comparisons")


if __name__ == "__main__":
    main()
