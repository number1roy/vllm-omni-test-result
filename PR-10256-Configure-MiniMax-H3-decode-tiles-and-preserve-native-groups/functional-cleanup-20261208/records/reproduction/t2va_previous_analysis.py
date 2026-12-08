"""Verify timed outputs and compare all aligned decoded RGB frames without resampling."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FFMPEG = ("/usr/bin/ffmpeg", "-hide_banner", "-nostdin")
STAGE_NAME = "MiniMaxH3Pipeline.video_vae.decode_latent"
EXPECTED_FRAMES = 294


def read(path):
    return json.loads(path.read_text())


def sha(path, algorithm):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def ffmpeg(*args):
    return subprocess.check_output([*FFMPEG, *map(str, args)], stderr=subprocess.STDOUT, text=True)


def parse_stages(path):
    pending = defaultdict(dict)
    samples = []
    for lineno, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        match = re.search(r"DiffusionWorker_SP(\d+).*\[DiffusionPipelineProfiler\] (\S+) took ([0-9.]+)s", line)
        if match:
            rank, stage, seconds = match.groups()
            pending[stage][int(rank)] = (float(seconds), lineno)
        if '"POST /v1/videos/sync HTTP/1.1" 200' in line:
            samples.append({"stages": dict(pending), "http_log_line": lineno})
            pending = defaultdict(dict)
    return samples


def parse_headers(path):
    return {pair[0].lower(): pair[1].strip() for line in path.read_text().splitlines() if len(pair := line.split(":", 1)) == 2}


def collect_arm(label, arm):
    folder = ROOT / "service" / f"{label}-{arm}"
    stages = parse_stages(folder / "server.log")
    assert len(stages) == 2, (folder, len(stages))
    geom = read(folder / "warmup-latents.json")
    assert (geom["decoder_tile_size"], geom["decoder_tile_min_overlap"]) == (256, 64 if arm == "main" else 16), geom
    assert geom["vae_parallel_size"] == 8 and not geom["cross_chunk_enabled"]
    outputs = {}
    for index, name in enumerate(("warmup", "formal")):
        row, artifact = read(folder / f"{name}.json"), folder / f"{name}.mp4"
        assert row["status"] == 200 and row["bytes"] == artifact.stat().st_size
        assert row["sha256"] == sha(artifact, "sha256") and row["md5"] == sha(artifact, "md5")
        info = read(folder / f"{name}.ffprobe.json")
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        assert (video["width"], video["height"], video["r_frame_rate"], int(video["nb_frames"])) == (864, 480, "24/1", EXPECTED_FRAMES)
        assert abs(float(video["duration"]) - 12.25) < 1e-6
        headers = parse_headers(folder / f"{name}.headers")
        vae = stages[index]["stages"].get(STAGE_NAME)
        assert vae and set(vae) == set(range(8)), (arm, name, vae, list(stages[index]["stages"]))
        row.update(stages=stages[index], video_vae_s=max(seconds for seconds, _ in vae.values()),
                   response_headers=headers, artifact=str(artifact.relative_to(ROOT)))
        outputs[name] = row
    return folder, {"geometry": geom, "requests": outputs}


def compare(left, right, tag):
    values = {}
    for metric, pattern in (("psnr", r"average:(inf|[\d.]+)"), ("ssim", r"All:([\d.]+)")):
        table = ROOT / "metrics" / f"{tag}-{metric}-frames.log"
        report = ffmpeg("-threads", 2, "-i", left, "-i", right, "-filter_complex_threads", 2,
                        "-filter_complex", f"[0:v]format=gbrp[a];[1:v]format=gbrp[b];[a][b]{metric}=stats_file={table}",
                        "-an", "-f", "null", "-")
        (ROOT / "metrics" / f"{tag}-{metric}.log").write_text(report)
        lines = table.read_text().splitlines()
        assert len(lines) == EXPECTED_FRAMES
        score = re.findall(pattern, report)[-1]
        values[metric] = float(score) if score != "inf" else "inf"
        if metric == "ssim":
            frame_scores = [float(re.search(r"\bAll:([\d.]+)", line)[1]) for line in lines]
            values["min_ssim"] = min(frame_scores)
            values["min_ssim_frame_zero_indexed"] = frame_scores.index(min(frame_scores))
    return values


def montage(left, right, dest):
    samples = "+".join(f"eq(n\\,{i})" for i in (0, 73, 147, 220, 293))
    ffmpeg("-loglevel", "error", "-y", "-i", left, "-i", right, "-filter_complex_threads", 1,
           "-filter_complex", f"[0:v]select={samples},scale=432:240,tile=1x5[a];[1:v]select={samples},scale=432:240,tile=1x5[b];[a][b]hstack",
           "-frames:v", 1, "-threads", 1, dest)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--label", default="window")
    args = p.parse_args()
    main_dir, main_result = collect_arm(args.label, "main")
    pr_dir, pr_result = collect_arm(args.label, "pr")
    request = lambda f: {k: v for k, v in read(f / "request.json").items() if k != "model"}
    assert request(main_dir) == request(pr_dir), "AB requests differ"
    a, b = (x["requests"]["formal"] for x in (main_result, pr_result))
    seconds = {field: {"main_s": a[field], "pr_s": b[field], "speedup": a[field] / b[field],
                       "reduction_pct": 100 * (a[field] - b[field]) / a[field]}
               for field in ("video_vae_s", "wall_s")}
    header = "x-inference-time-s"
    if all(header in x["response_headers"] for x in (a, b)):
        left, right = (float(x["response_headers"][header]) for x in (a, b))
        seconds["server_inference_s"] = {"main_s": left, "pr_s": right, "speedup": left / right,
                                         "reduction_pct": 100 * (left - right) / left}
    left, right = main_dir / "formal.mp4", pr_dir / "formal.mp4"
    result = {"main": main_result, "pr": pr_result, "timing": seconds,
              "quality": compare(left, right, "main-vs-pr-formal"),
              "repeat_quality": {"main": compare(main_dir / "warmup.mp4", left, "main-repeat"),
                                 "pr": compare(pr_dir / "warmup.mp4", right, "pr-repeat")}}
    shutil.copy2(left, ROOT / "deliverable/main-default-864x480.mp4")
    shutil.copy2(right, ROOT / "deliverable/pr-overlap16-864x480.mp4")
    montage(left, right, ROOT / "deliverable/main-vs-pr-montage.png")
    (ROOT / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in ("timing", "quality", "repeat_quality")}, indent=2))


if __name__ == "__main__":
    main()
