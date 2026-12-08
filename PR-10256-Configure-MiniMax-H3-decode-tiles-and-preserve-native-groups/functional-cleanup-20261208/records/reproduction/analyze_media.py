"""Compare all 294 RGB frames and timed HTTP requests for the exact-head run."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import statistics
import subprocess

from t2va_previous_analysis import parse_headers, parse_stages


ROOT = Path(__file__).resolve().parent
FRAME_COUNT = 294
RGB_BYTES = 864 * 480 * FRAME_COUNT * 3


def read(path):
    return json.loads(path.read_text())


def record(path, content):
    path.write_text(json.dumps(content, indent=2) + "\n")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def ffmpeg(*args):
    process = subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", *map(str, args)],
        capture_output=True, text=True, check=True,
    )
    return process.stderr


def rgb_input(path, raw):
    return ["-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "864x480", "-framerate", 24, "-i", path] if raw else ["-i", path]


def metrics(left, right, tag, raw, output):
    scores = {}
    for metric, pattern in (("psnr", r"average:(inf|[0-9.]+)"), ("ssim", r"All:([0-9.]+)")):
        frames = output / f"{tag}-{metric}-frames.log"
        report = ffmpeg(
            *rgb_input(left, raw), *rgb_input(right, raw),
            "-filter_complex_threads", 2, "-filter_complex",
            f"[0:v]format=gbrp[a];[1:v]format=gbrp[b];[a][b]{metric}=stats_file={frames}",
            "-an", "-f", "null", "-",
        )
        (output / f"{tag}-{metric}.log").write_text(report)
        assert len(frames.read_text().splitlines()) == FRAME_COUNT, tag
        number = re.findall(pattern, report)[-1]
        scores[metric] = "inf" if number == "inf" else float(number)
    return scores


def formal_dirs(receipt):
    assert receipt["state"] == "succeeded" and receipt["result"]["drained"]
    return {
        entry["phase"].removesuffix(".formal1"): Path(entry["directory"])
        for entry in receipt["result"]["phases"] if entry["phase"].endswith(".formal1")
    }


def preview(path, output):
    ffmpeg("-loglevel", "error", *rgb_input(path, True), "-an", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-crf", 23, "-threads", 3, "-movflags", "+faststart", output)
    ffmpeg("-v", "error", "-i", output, "-f", "null", "-")
    assert output.stat().st_size < 10_000_000


def geometry(receipt, output):
    output.mkdir(parents=True)
    timings = read(ROOT / "timing-analysis.json")
    paths = {}
    for name, folder in formal_dirs(receipt).items():
        if name not in timings["arms"]:
            continue
        path = folder / "frames.rgb"
        assert path.stat().st_size == RGB_BYTES
        assert digest(path) == timings["arms"][name]["output"]["rgb_sha256"], name
        paths[name] = path
    outcomes = {}
    for name in ("native-default-before", "native-overlap", "native-tile-size", "packed-k2", "packed-k4"):
        candidate = output / f"{name}.mp4"
        preview(paths[name], candidate)
        outcomes[name] = {"frames": str(paths[name]), "mp4": str(candidate), "raw_rgb_sha256": digest(paths[name])}
        if name in ("native-overlap", "native-tile-size"):
            outcomes[name].update(metrics(paths["native-default-before"], paths[name], name, True, output))
    record(output / "geometry-quality.json", outcomes)


def e2e(receipt, output):
    output.mkdir(parents=True)
    revisions = {arm: read(ROOT / filename)["source_head"] for arm, filename in (
        ("main", "timing-freeze-main.json"), ("pr", "timing-freeze.json"),
    )}
    results = {}
    for arm, folder in formal_dirs(receipt).items():
        if arm not in revisions:
            continue
        launch = read(folder / "launch.json")
        assert launch["head"] == revisions[arm], (arm, launch)
        stages = parse_stages(folder / "server.log")
        assert len(stages) == len(launch["labels"]), (arm, len(stages))
        samples = []
        for label, measured in zip(launch["labels"], stages):
            if not label.startswith("formal"):
                continue
            row = read(folder / f"{label}.json")
            video = folder / f"{label}.mp4"
            assert row["sha256"] == digest(video)
            headers = parse_headers(folder / f"{label}.headers")
            parts = {}
            for stage, ranks in measured["stages"].items():
                parts[stage] = {"max_s": max(x[0] for x in ranks.values()), "rank_samples": ranks}
            vae = next(value for name, value in parts.items() if name.endswith("video_vae.decode_latent"))
            assert len(vae["rank_samples"]) == 8, (arm, label, vae)
            streams = read(folder / f"{label}.ffprobe.json")["streams"]
            time_spans = {stream["codec_type"]: float(stream["duration"]) for stream in streams}
            start_times = {stream["codec_type"]: float(stream["start_time"]) for stream in streams}
            samples.append({
                "label": label, "wall_s": row["wall_s"], "vae_s": vae["max_s"],
                "server_inference_s": float(headers["x-inference-time-s"]),
                "server_peak_memory_mb": float(headers["x-peak-memory-mb"]),
                "stages": parts, "headers": headers, "mp4_sha256": row["sha256"], "mp4": str(video),
                "media_stream_duration_s": time_spans,
                "media_stream_start_s": start_times,
                "av_duration_difference_s": abs(time_spans["video"] - time_spans["audio"]),
            })
        assert len(samples) == 3
        reference = Path(samples[0]["mp4"])
        dest = output / f"{arm}-formal-1.mp4"
        shutil.copyfile(reference, dest)
        ffmpeg("-v", "error", "-i", dest, "-f", "null", "-")
        results[arm] = {
            "source_head": launch["head"],
            "formal_samples": samples,
            "video": str(dest),
            "wall_mean_s": statistics.mean(r["wall_s"] for r in samples),
            "wall_sd_s": statistics.stdev(r["wall_s"] for r in samples),
            "vae_mean_s": statistics.mean(r["vae_s"] for r in samples),
            "vae_sd_s": statistics.stdev(r["vae_s"] for r in samples),
            "server_inference_mean_s": statistics.mean(r["server_inference_s"] for r in samples),
            "server_peak_memory_mb": max(r["server_peak_memory_mb"] for r in samples),
        }
    quality = metrics(results["main"]["video"], results["pr"]["video"], "t2va", False, output)
    report = {"arms": results, "quality": quality}
    report["wall_speedup"] = results["main"]["wall_mean_s"] / results["pr"]["wall_mean_s"]
    report["vae_speedup"] = results["main"]["vae_mean_s"] / results["pr"]["vae_mean_s"]
    record(output / "t2va-analysis.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("geometry", "t2va"))
    parser.add_argument("receipt", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    {"geometry": geometry, "t2va": e2e}[args.mode](read(args.receipt), args.output)
