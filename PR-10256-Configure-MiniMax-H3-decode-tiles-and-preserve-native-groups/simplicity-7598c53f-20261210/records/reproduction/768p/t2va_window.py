"""Run a single validated HTTP T2VA phase within the scheduler's lease."""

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
MODEL = "/opt/tiger/models/minimax-h3-fl2va-pr10256-20261208/FL2VA"
FLA_SITE = "/opt/tiger/h3-vdn-restored/runtime-g3/fla-site"
PARAMS = {"video_vae_decode": {"tile_min_overlap": 16, "tile_batch_size": 4, "tile_size": 288}}


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def start_ticks(pid):
    return Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()[19]


def stop_owned(proc, born):
    if proc.poll() is not None:
        return
    assert Path(f"/proc/{proc.pid}").stat().st_uid == os.getuid()
    assert start_ticks(proc.pid) == born and os.getpgid(proc.pid) == proc.pid
    cmdline = Path(f"/proc/{proc.pid}/cmdline").read_bytes()
    assert b"vllm_omni.entrypoints.cli.main" in cmdline and b"arnold" not in cmdline.lower()
    proc.terminate()
    try:
        proc.wait(timeout=75)
    except subprocess.TimeoutExpired:
        if start_ticks(proc.pid) == born and os.getpgid(proc.pid) == proc.pid:
            os.killpg(proc.pid, signal.SIGTERM)
            proc.wait(timeout=45)


def wait_ready(proc, address, name, out):
    until = time.monotonic() + 500
    while time.monotonic() < until:
        if (rc := proc.poll()) is not None:
            raise RuntimeError(f"server exited before readiness: {rc}; see {out / 'server.log'}")
        try:
            with urllib.request.urlopen(address + "/v1/models", timeout=3) as handle:
                models = json.load(handle)
            if name in {row["id"] for row in models["data"]}:
                dump(out / "models.json", models)
                print(out.name, "ready", flush=True)
                return
        except OSError:
            pass
        time.sleep(3)
    raise TimeoutError(f"server never became ready; see {out / 'server.log'}")


def collect(address, out, req, label):
    dest = out / f"{label}.mp4"
    hdrs = out / f"{label}.headers"
    cmd = ["/usr/bin/curl", "-sS", "--max-time", "900", "-o", str(dest), "-D", str(hdrs),
           "-w", "%{http_code} %{time_total} %{size_download}"]
    for key, value in req.items():
        cmd.extend(["--form-string", f"{key}={value}"])
    host_env = {k: v for k, v in os.environ.items() if k != "LD_LIBRARY_PATH"}
    raw = subprocess.run([*cmd, address + "/v1/videos/sync"], env=host_env, text=True, capture_output=True)
    status, wall, got = raw.stdout.strip().split()
    row = {"kind": label, "status": int(status), "wall_s": float(wall), "bytes": int(got),
           "curl_rc": raw.returncode, "stderr": raw.stderr}
    if dest.exists():
        with dest.open("rb") as handle:
            row["sha256"] = hashlib.file_digest(handle, "sha256").hexdigest()
        with dest.open("rb") as handle:
            row["md5"] = hashlib.file_digest(handle, "md5").hexdigest()
    dump(out / f"{label}.json", row)
    print(out.name, row, flush=True)
    if raw.returncode or status != "200" or dest.stat().st_size != int(got) or int(got) < 4096:
        raise RuntimeError(f"incomplete response: {dest}")
    probe = json.loads(subprocess.check_output(
        ["/usr/bin/ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(dest)], env=host_env
    ))
    dump(out / f"{label}.ffprobe.json", probe)
    v = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    assert (v["width"], v["height"], v["r_frame_rate"], int(v["nb_frames"])) == (1344, 768, "24/1", 294), v
    assert abs(float(v["duration"]) - 12.25) < 0.001, v
    assert (a["channels"], a["sample_rate"]) == (2, "32000"), a


def run_one(arm, phase):
    out = Path(os.environ["NPUQ_PHASE_DIR"])
    port = os.environ["MINDIE_SERVICE_PORT"]
    address = "http://127.0.0.1:" + port
    name = "pr10256-t2va-768p-" + arm
    freeze_path = ROOT / ("timing-freeze-main.json" if arm == "main" else "timing-freeze.json")
    freeze = json.loads(freeze_path.read_text())
    source = Path(freeze["checkout"])
    observed_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
    assert observed_head == freeze["source_head"], (observed_head, freeze["source_head"])
    cmd = [sys.executable, "-m", "vllm_omni.entrypoints.cli.main", "serve", MODEL, "--omni",
           "--host", "127.0.0.1", "--port", port, "--served-model-name", name,
           "--trust-remote-code", "--task-type", "t2va", "--num-gpus", "8", "--usp", "8", "--ring", "1",
           "--text-encoder-tp-size", "8", "--vae-parallel-mode", "tile", "--vae-use-tiling",
           "--vae-patch-parallel-size", "8", "--enable-layerwise-offload", "--enforce-eager",
           "--enable-diffusion-pipeline-profiler", "--diffusion-attention-backend", "TORCH_SDPA",
           "--stage-init-timeout", "480", "--shutdown-timeout", "45"]
    options = {} if arm == "main" else {"video_vae_decode": dict(PARAMS["video_vae_decode"])}
    if arm == "native":
        options["video_vae_decode"].pop("tile_batch_size")
    if options:
        cmd.extend(["--additional-config", json.dumps(options, separators=(",", ":"))])
    env = dict(os.environ, VLLM_OMNI_VIDEO_SYNC_TIMEOUT="900", PYTHONUNBUFFERED="1")
    toolkit = Path(env["ASCEND_HOME_PATH"])
    toolkit_python = (toolkit / "python/site-packages", toolkit / "opp/built-in/op_impl/ai_core/tbe")
    env["PYTHONPATH"] = os.pathsep.join(map(str, (source, FLA_SITE, *toolkit_python)))
    fla_ops = str(Path(FLA_SITE) / "fla_npu/opp/vendors/fla_npu_transformer")
    existing_ops = env.get("ASCEND_CUSTOM_OPP_PATH")
    env["ASCEND_CUSTOM_OPP_PATH"] = os.pathsep.join((fla_ops, existing_ops)) if existing_ops else fla_ops
    prompt = (ROOT / "inputs/prompt").read_text().strip()
    req = {"model": name, "prompt": prompt, "width": 1344, "height": 768, "fps": 24, "num_inference_steps": 20,
           "flow_shift": 12.0, "seed": 1101,
           "extra_params": json.dumps({"task": "t2va", "duration": 12.25, "aspect_ratio": "16:9",
                                       "audio_flow_shift": 3.0, "preencode_mp4": False,
                                       "video_codec_options": {"preset": "ultrafast", "threads": "4"}})}
    dump(out / "request.json", req)
    labels = ["warmup-1", "warmup-2", "formal-1", "formal-2", "formal-3"] if phase == "formal" else ["warmup"]
    dump(out / "launch.json", {"command": cmd, "visible": env["ASCEND_RT_VISIBLE_DEVICES"], "source": str(source),
                               "head": observed_head, "labels": labels, "fla_site": FLA_SITE,
                               "cann_python_paths": [str(path) for path in toolkit_python],
                               "decode_options": options})
    with (out / "server.log").open("wb", buffering=0) as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env, cwd=out, start_new_session=True)
        born = start_ticks(proc.pid)
        dump(out / "owner.json", {"pid": proc.pid, "start_ticks": born, "port": port})
        try:
            wait_ready(proc, address, name, out)
            for label in labels:
                collect(address, out, req, label)
        finally:
            stop_owned(proc, born)
            dump(out / "server-exit.json", {"returncode": proc.poll()})


def interrupt(_sig, _frame):
    raise KeyboardInterrupt


def main():
    signal.signal(signal.SIGTERM, interrupt)
    p = argparse.ArgumentParser()
    p.add_argument("--arm", required=True, choices=("main", "native", "pr"))
    p.add_argument("--phase", required=True, choices=("warmup", "formal"))
    args = p.parse_args()
    assert os.environ["NPUQ_JOB_ID"] and len(os.environ["ASCEND_RT_VISIBLE_DEVICES"].split(",")) == 8
    run_one(args.arm, args.phase)


if __name__ == "__main__":
    main()
