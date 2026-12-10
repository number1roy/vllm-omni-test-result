import argparse
import hashlib
import json
import re
import statistics
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def run_ffmpeg(arguments):
    result = subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", *map(str, arguments)],
        capture_output=True, text=True, check=True,
    )
    return result.stderr


def stream_digest(video, options):
    command = ["ffmpeg", "-nostdin", "-v", "error", "-threads", "2", "-i", str(video), *options, "pipe:1"]
    sha = hashlib.sha256()
    count = 0
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        while data := proc.stdout.read(1024 * 1024):
            count += len(data)
            sha.update(data)
        error = proc.stderr.read()
        assert proc.wait() == 0, error.decode(errors="replace")
    return {"sha256": sha.hexdigest(), "bytes": count}


def stages(path):
    pending = {}
    result = []
    for line_number, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        match = re.search(r"DiffusionWorker_SP(\d+).*\[DiffusionPipelineProfiler\] (\S+) took ([0-9.]+)s", line)
        if match:
            rank, name, seconds = match.groups()
            pending.setdefault(name, {})[rank] = [float(seconds), line_number]
        if '"POST /v1/videos/sync HTTP/1.1" 200' in line:
            result.append(pending)
            pending = {}
    return result


def quality(left, right, name, output):
    result = {}
    for metric, pattern in (("psnr", r"average:(inf|[0-9.]+)"), ("ssim", r"All:([0-9.]+)")):
        frames = output / f"{name}-{metric}-frames.log"
        log = run_ffmpeg([
            "-threads", "2", "-i", left, "-threads", "2", "-i", right,
            "-filter_complex_threads", "2", "-filter_complex",
            f"[0:v]format=gbrp[a];[1:v]format=gbrp[b];[a][b]{metric}=stats_file={frames}",
            "-an", "-f", "null", "-",
        ])
        (output / f"{name}-{metric}.log").write_text(log)
        assert len(frames.read_text().splitlines()) == 294
        number = re.findall(pattern, log)[-1]
        result[metric] = "inf" if number == "inf" else float(number)
    return result


def comparison(reference, candidate, field):
    left = [sample[field] for sample in reference["formal_samples"]]
    right = [sample[field] for sample in candidate["formal_samples"]]
    gain = statistics.mean(left) - statistics.mean(right)
    noise = max(max(left) - min(left), max(right) - min(right))
    return {
        "reference_mean_s": statistics.mean(left), "candidate_mean_s": statistics.mean(right),
        "speedup": statistics.mean(left) / statistics.mean(right),
        "reduction_pct": 100 * gain / statistics.mean(left), "noise_floor_s": noise,
        "minimum_gain_s": 3 * noise,
        "stable_in_window": min(left) > max(right) and gain > 3 * noise,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("receipt", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    receipt = read(args.receipt)
    assert receipt["state"] == "succeeded" and receipt["result"]["drained"]
    plan = read(ROOT / "experiment-plan.json")
    args.output.mkdir(exist_ok=False)
    outcomes = {}
    requests = []
    for phase in receipt["result"]["phases"]:
        assert phase["command_exit"] == phase["validation_exit"] == 0, phase
        if not phase["phase"].endswith(".formal1"):
            continue
        arm = phase["phase"].removesuffix(".formal1")
        folder = Path(phase["directory"])
        launch = read(folder / "launch.json")
        assert launch["head"] == (plan["base"] if arm == "main" else plan["head"])
        assert launch["decode_options"] == plan["arms"][arm]
        request = read(folder / "request.json")
        requests.append({key: value for key, value in request.items() if key != "model"})
        measured = stages(folder / "server.log")
        assert len(measured) == len(launch["labels"]) == 5
        samples = []
        for label, parts in zip(launch["labels"], measured):
            if not label.startswith("formal"):
                continue
            response = read(folder / f"{label}.json")
            video = folder / f"{label}.mp4"
            assert response["sha256"] == digest(video)
            headers = {key.lower(): value.strip() for line in (folder / f"{label}.headers").read_text().splitlines()
                       if len(pair := line.split(":", 1)) == 2 for key, value in [pair]}
            vae = next(value for name, value in parts.items() if name.endswith("video_vae.decode_latent"))
            assert set(vae) == set(map(str, range(8)))
            streams = read(folder / f"{label}.ffprobe.json")["streams"]
            durations = {stream["codec_type"]: float(stream["duration"]) for stream in streams}
            starts = {stream["codec_type"]: float(stream["start_time"]) for stream in streams}
            samples.append({
                "label": label, "wall_s": response["wall_s"], "vae_s": max(value[0] for value in vae.values()),
                "server_inference_s": float(headers["x-inference-time-s"]),
                "server_peak_memory_mb": float(headers["x-peak-memory-mb"]),
                "stages": {name: {"max_s": max(v[0] for v in values.values()), "rank_samples": values}
                           for name, values in parts.items()},
                "headers": headers, "mp4": str(video), "mp4_sha256": response["sha256"],
                "media_stream_duration_s": durations, "media_stream_start_s": starts,
                "av_duration_difference_s": abs(durations["video"] - durations["audio"]),
                "delivered_rgb": stream_digest(video, ["-an", "-pix_fmt", "rgb24", "-f", "rawvideo"]),
                "decoded_pcm": stream_digest(video, ["-vn", "-acodec", "pcm_f32le", "-f", "f32le"]),
            })
        assert len(samples) == 3
        assert all(sample["delivered_rgb"]["bytes"] == 1344 * 768 * 294 * 3 for sample in samples)
        outcomes[arm] = {"source_head": launch["head"], "options": launch["decode_options"], "formal_samples": samples,
                         "server_peak_memory_mb": max(sample["server_peak_memory_mb"] for sample in samples)}
        source_video = Path(samples[0]["mp4"])
        preview = args.output / f"{arm}-preview.mp4"
        run_ffmpeg(["-v", "error", "-i", source_video, "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
                    "-threads", "3", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", preview])
        assert preview.stat().st_size < 10_000_000
        outcomes[arm]["preview"] = str(preview)
    assert len(requests) == 3 and all(request == requests[0] for request in requests)
    assert set(outcomes) == {"main", "native", "pr"}
    pairs = {}
    for reference, candidate in (("main", "native"), ("main", "pr"), ("native", "pr")):
        tag = f"{reference}-vs-{candidate}"
        samples = []
        for index, (left, right) in enumerate(zip(outcomes[reference]["formal_samples"], outcomes[candidate]["formal_samples"]), 1):
            samples.append({"pair": index, **quality(left["mp4"], right["mp4"], f"{tag}-{index}", args.output),
                            "delivered_rgb_identical": left["delivered_rgb"] == right["delivered_rgb"],
                            "decoded_pcm_identical": left["decoded_pcm"] == right["decoded_pcm"]})
        pairs[tag] = {"formal_pairs": samples,
                      "timing": {field: comparison(outcomes[reference], outcomes[candidate], field)
                                 for field in ("vae_s", "wall_s", "server_inference_s")}}
    report = {"source_head": plan["head"], "source_base": plan["base"], "source_job": receipt["id"],
              "workload": plan["workload"], "request": requests[0], "arms": outcomes, "comparisons": pairs,
              "quality_scope": "All 294 frames decoded from original HTTP MP4s; previews excluded from metrics. Native/K4 RGB parity covers delivered video, not pre-encoding FP32 tensors."}
    (args.output / "t2va-analysis.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"head": plan["head"], "comparisons": pairs}, indent=2))


if __name__ == "__main__":
    main()
