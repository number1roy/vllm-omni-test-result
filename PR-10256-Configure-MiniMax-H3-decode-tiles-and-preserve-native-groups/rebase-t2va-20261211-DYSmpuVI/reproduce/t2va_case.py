"""Own one resident T2VA service across setup, warmups, formal runs and teardown."""

import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "experiment.json").read_text())


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def read(path):
    return json.loads(path.read_text())


def service_dir(case):
    return ROOT / "runs" / os.environ["NPUQ_JOB_ID"] / case


def proc_stat(pid):
    return Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()


def check_owner(owner):
    pid = owner["pid"]
    assert Path(f"/proc/{pid}").stat().st_uid == os.getuid()
    assert proc_stat(pid)[19] == owner["start_ticks"]
    assert os.getpgid(pid) == pid
    command = Path(f"/proc/{pid}/cmdline").read_bytes()
    assert b"vllm_omni.entrypoints.cli.main" in command and b"arnold" not in command.lower()


def stop(case):
    folder = service_dir(case)
    state = folder / "owner.json"
    if not state.exists():
        return
    owner = read(state)
    pid = owner["pid"]
    if not Path(f"/proc/{pid}").exists() or proc_stat(pid)[0] == "Z":
        dump(folder / "server-exit.json", {"stopped": True, "pid": pid})
        return
    check_owner(owner)
    os.kill(pid, signal.SIGTERM)
    deadline = time.monotonic() + 75
    while time.monotonic() < deadline:
        if not Path(f"/proc/{pid}").exists() or proc_stat(pid)[0] == "Z":
            dump(folder / "server-exit.json", {"stopped": True, "pid": pid})
            return
        time.sleep(1)
    check_owner(owner)
    os.killpg(pid, signal.SIGTERM)
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        if not Path(f"/proc/{pid}").exists() or proc_stat(pid)[0] == "Z":
            dump(folder / "server-exit.json", {"stopped": True, "pid": pid})
            return
        time.sleep(1)
    raise TimeoutError(f"owned service did not stop: {pid}")


def setup(case):
    arm = CONFIG["cases"][case]
    manifest = read(ROOT / "MODEL-MANIFEST.json")
    for relative, identity in manifest["files"].items():
        if relative.endswith(".pyc"):
            continue
        path = Path(CONFIG["model"]) / relative
        stat = path.stat()
        assert str(path.resolve()) == identity["real_path"]
        assert stat.st_size == identity["size"] and stat.st_mtime_ns == identity["mtime_ns"]
    folder = service_dir(case)
    folder.mkdir(parents=True)
    source = Path(CONFIG["sources"][arm["source"]]["path"])
    head = CONFIG["sources"][arm["source"]]["head"]
    observed = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
    assert observed == head and not subprocess.check_output(["git", "status", "--porcelain"], cwd=source)
    name = f"pr10256-{head[:8]}-{case}"
    port = os.environ["MINDIE_SERVICE_PORT"]
    command = [
        sys.executable,
        "-m",
        "vllm_omni.entrypoints.cli.main",
        "serve",
        CONFIG["model"],
        "--omni",
        "--host",
        "127.0.0.1",
        "--port",
        port,
        "--served-model-name",
        name,
        "--trust-remote-code",
        "--task-type",
        "t2va",
        "--num-gpus",
        "8",
        "--usp",
        "8",
        "--ring",
        "1",
        "--text-encoder-tp-size",
        "8",
        "--vae-parallel-mode",
        "tile",
        "--vae-use-tiling",
        "--vae-patch-parallel-size",
        "8",
        "--enable-layerwise-offload",
        "--enforce-eager",
        "--enable-diffusion-pipeline-profiler",
        "--diffusion-attention-backend",
        "TORCH_SDPA",
        "--stage-init-timeout",
        "480",
        "--shutdown-timeout",
        "45",
    ]
    if arm["decode"]:
        command.extend(["--additional-config", json.dumps({"video_vae_decode": arm["decode"]})])
    if not arm.get("stack", True):
        command.append("--no-vae-stack-tiles")
    env = dict(os.environ)
    toolkit = Path(env["ASCEND_HOME_PATH"])
    fla = Path(CONFIG["fla_site"])
    env["PYTHONPATH"] = os.pathsep.join(
        map(
            str,
            (
                ROOT,
                source,
                *CONFIG["runtime_paths"],
                fla,
                toolkit / "python/site-packages",
                toolkit / "opp/built-in/op_impl/ai_core/tbe",
            ),
        )
    )
    ops = str(fla / "fla_npu/opp/vendors/fla_npu_transformer")
    env["ASCEND_CUSTOM_OPP_PATH"] = (
        os.pathsep.join((ops, env["ASCEND_CUSTOM_OPP_PATH"])) if env.get("ASCEND_CUSTOM_OPP_PATH") else ops
    )
    env.update(
        PR10256_CAPTURE_HOOKS="1",
        PR10256_REQUEST_MARKER=str(folder / "current.json"),
        VLLM_OMNI_VIDEO_SYNC_TIMEOUT="900",
    )
    initial = folder / "initial"
    initial.mkdir()
    dump(
        folder / "current.json",
        {"output": str(initial), "capture": False, "height": arm["height"], "width": arm["width"], "head": head},
    )
    dump(
        folder / "launch.json",
        {
            "command": command,
            "head": head,
            "source": str(source),
            "model_name": name,
            "address": "http://127.0.0.1:" + port,
            "devices": env["ASCEND_RT_VISIBLE_DEVICES"],
            "case": arm,
            "capture_scope": "Only warmup2 runs extra fixed-latent decoder passes",
        },
    )
    with (folder / "server.log").open("wb", buffering=0) as log:
        process = subprocess.Popen(
            command, stdout=log, stderr=subprocess.STDOUT, cwd=folder, env=env, start_new_session=True
        )
    dump(folder / "owner.json", {"pid": process.pid, "start_ticks": proc_stat(process.pid)[19]})
    deadline = time.monotonic() + 600
    try:
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"service exited {process.returncode}: {folder / 'server.log'}")
            try:
                with urllib.request.urlopen("http://127.0.0.1:" + port + "/v1/models", timeout=3) as handle:
                    models = json.load(handle)
                if name in {row["id"] for row in models["data"]}:
                    dump(folder / "models.json", models)
                    print(case, "ready", head, flush=True)
                    return
            except OSError:
                pass
            time.sleep(3)
        raise TimeoutError(f"service readiness timed out: {folder}")
    except BaseException:
        stop(case)
        raise


def request(case):
    arm = CONFIG["cases"][case]
    folder = service_dir(case)
    launch = read(folder / "launch.json")
    check_owner(read(folder / "owner.json"))
    label = os.environ["NPUQ_PHASE"].rsplit(".", 1)[-1]
    output = folder / "requests" / label
    output.mkdir(parents=True)
    reference = service_dir(arm["reference"]) / "requests/warmup2/video-latent.pt"
    dump(
        folder / "current.json",
        {
            "output": str(output),
            "capture": label == "warmup2",
            "head": launch["head"],
            "width": arm["width"],
            "height": arm["height"],
            "reference_latent": str(reference),
            "is_reference": case == arm["reference"],
        },
    )
    prompt_file = ROOT / "inputs/prompt"
    assert hashlib.sha256(prompt_file.read_bytes()).hexdigest() == CONFIG["prompt_sha256"]
    req = {
        "model": launch["model_name"],
        "prompt": prompt_file.read_text().strip(),
        "width": arm["width"],
        "height": arm["height"],
        "fps": 24,
        "num_inference_steps": 20,
        "flow_shift": 12.0,
        "seed": 1101,
        "extra_params": json.dumps(
            {
                "task": "t2va",
                "duration": 12.25,
                "aspect_ratio": "16:9",
                "audio_flow_shift": 3.0,
                "preencode_mp4": False,
                "video_codec_options": {"preset": "ultrafast", "threads": "4"},
            }
        ),
    }
    dump(output / "request.json", req)
    command = [
        "/usr/bin/curl",
        "-sS",
        "--max-time",
        "900",
        "-o",
        str(output / "video.mp4"),
        "-D",
        str(output / "headers.txt"),
        "-w",
        "%{http_code} %{time_total} %{size_download}",
    ]
    for key, value in req.items():
        command.extend(["--form-string", f"{key}={value}"])
    environment = {k: v for k, v in os.environ.items() if k != "LD_LIBRARY_PATH"}
    received = subprocess.run(
        [*command, launch["address"] + "/v1/videos/sync"], env=environment, text=True, capture_output=True
    )
    status, seconds, size = received.stdout.strip().split()
    row = {
        "case": case,
        "label": label,
        "head": launch["head"],
        "status": int(status),
        "http_s": float(seconds),
        "bytes": int(size),
        "curl_rc": received.returncode,
        "stderr": received.stderr,
        "model": launch["model_name"],
    }
    dump(output / "result.json", row)
    assert received.returncode == 0 and int(status) == 200, row
    assert (output / "video.mp4").stat().st_size == int(size) and int(size) > 4096
    with (output / "video.mp4").open("rb") as stream:
        row["sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
    probe = json.loads(
        subprocess.check_output(
            [
                "/usr/bin/ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(output / "video.mp4"),
            ],
            env=environment,
        )
    )
    dump(output / "ffprobe.json", probe)
    dump(output / "result.json", row)
    validate(case)
    print(case, label, row["http_s"], "seconds", row["sha256"], flush=True)


def validate(case):
    arm = CONFIG["cases"][case]
    folder = service_dir(case)
    label = os.environ["NPUQ_PHASE"].rsplit(".", 1)[-1]
    output = folder / "requests" / label
    row, probe = read(output / "result.json"), read(output / "ffprobe.json")
    assert row["status"] == 200 and row["curl_rc"] == 0
    streams = {stream["codec_type"]: stream for stream in probe["streams"]}
    video, audio = streams["video"], streams["audio"]
    assert (video["width"], video["height"], video["r_frame_rate"], int(video["nb_frames"])) == (
        arm["width"],
        arm["height"],
        "24/1",
        294,
    )
    assert abs(float(video["duration"]) - 12.25) < 0.001
    assert (audio["channels"], audio["sample_rate"]) == (2, "32000")
    assert abs(float(video["duration"]) - float(audio["duration"])) <= 0.1
    assert abs(float(video.get("start_time", 0)) - float(audio.get("start_time", 0))) <= 0.1
    deadline = time.monotonic() + 30
    while len(list(output.glob("memory-rank-*.json"))) < 8 and time.monotonic() < deadline:
        time.sleep(0.1)
    assert len(list(output.glob("memory-rank-*.json"))) == 8
    assert len(list(output.glob("vae-rank-*.json"))) == 8
    if label == "warmup2":
        capture = read(output / "capture.json")
        assert capture["shape"] == [1, 3, 294, arm["height"], arm["width"]]
        assert (output / "video-float.raw").stat().st_size == 1 * 3 * 294 * arm["height"] * arm["width"] * 4
    environment = {k: v for k, v in os.environ.items() if k != "LD_LIBRARY_PATH"}
    subprocess.run(
        [
            "/usr/bin/ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-threads",
            "2",
            "-i",
            str(output / "video.mp4"),
            "-map",
            "0:v:0",
            "-map",
            "0:a:0",
            "-f",
            "null",
            "-",
        ],
        env=environment,
        check=True,
    )
    print(case, label, "complete video and audio validated", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("setup", "request", "validate", "stop"))
    parser.add_argument("case")
    args = parser.parse_args()
    {"setup": setup, "request": request, "validate": validate, "stop": stop}[args.action](args.case)
