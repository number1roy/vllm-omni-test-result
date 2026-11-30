"""Measure per-request peak HBM for the frozen T2VA arms on physical cards 8-15."""

import argparse
import fcntl
import hashlib
import json
import os
import re
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = "/opt/tiger/models/minimax-h3-whole/FL2VA"
INPUTS = ROOT / "inputs"


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def occupancy(cards, path):
    text = subprocess.check_output(["/usr/local/sbin/npu-smi", "info"], text=True, timeout=20)
    path.write_text(text)
    free = set(map(int, re.findall(r"No running processes found in NPU (\d+)", text)))
    return cards <= free


def ticks(pid):
    return Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()[19]


def stop_owned(proc, born):
    if proc.poll() is None and ticks(proc.pid) == born and os.getpgid(proc.pid) == proc.pid:
        proc.terminate()
        try:
            proc.wait(timeout=55)
        except subprocess.TimeoutExpired:
            if ticks(proc.pid) == born and os.getpgid(proc.pid) == proc.pid:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=35)


def wait_ready(proc, address, name, out):
    until = time.monotonic() + 270
    while time.monotonic() < until:
        if (rc := proc.poll()) is not None:
            raise RuntimeError(f"server exited before readiness: {rc}")
        try:
            with urllib.request.urlopen(address + "/v1/models", timeout=3) as handle:
                models = json.load(handle)
            if name in {row["id"] for row in models["data"]}:
                write_json(out / "models.json", models)
                return
        except OSError:
            pass
        time.sleep(3)
    raise TimeoutError("T2VA server never became ready")


def parse_hbm(text):
    usage = {}
    for block in re.split(r"\+={20,}\+", text):
        if "910B4" not in block:
            continue
        lines = [line for line in block.splitlines() if line.strip().startswith("|")]
        if len(lines) < 2:
            continue
        card = re.match(r"\|\s*(\d+)\s+", lines[0])
        pairs = re.findall(r"(\d+)\s*/\s*(\d+)", lines[1])
        if card and pairs:
            usage[int(card.group(1))] = int(pairs[-1][0])
    return usage


class MemorySampler:
    def __init__(self, interval=0.5):
        self.interval = interval
        self.samples = []
        self.errors = []
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=5)

    def _run(self):
        while not self._stop.is_set():
            started = time.monotonic()
            try:
                text = subprocess.check_output(["/usr/local/sbin/npu-smi", "info"], text=True, timeout=10)
                self.samples.append({"t": started, "wall": time.time(), "hbm_mb": parse_hbm(text)})
            except Exception as error:  # noqa: BLE001 - record sampler failures, keep serving
                self.errors.append({"t": started, "error": repr(error)})
            self._stop.wait(max(0.0, self.interval - (time.monotonic() - started)))

    @staticmethod
    def _peak(window, cards):
        selected = [sample["hbm_mb"] for sample in window if cards <= set(sample["hbm_mb"])]
        if not selected:
            return None
        return {
            "per_card_mb": {str(card): max(sample[card] for sample in selected) for card in sorted(cards)},
            "max_card_mb": max(sample[card] for sample in selected for card in cards),
            "sum_cards_mb": max(sum(sample[card] for card in cards) for sample in selected),
        }

    def peak_between(self, start, end, cards):
        return self._peak([sample for sample in self.samples if start <= sample["t"] <= end], cards)

    def whole_peak(self, cards):
        return self._peak(self.samples, cards)


def collect(address, out, req, index, sampler, cards):
    name = f"request-{index:02d}"
    dest = out / (name + ".mp4")
    hdrs = out / (name + ".headers")
    cmd = ["/usr/bin/curl", "-sS", "--max-time", "1800", "-o", str(dest), "-D", str(hdrs),
           "-w", "%{http_code} %{time_total} %{size_download}"]
    for key, value in req.items():
        cmd.extend(["--form-string", f"{key}={value}"])
    media_env = {k: v for k, v in os.environ.items() if k != "LD_LIBRARY_PATH"}
    started = time.monotonic()
    raw = subprocess.run([*cmd, address + "/v1/videos/sync"], env=media_env, text=True, capture_output=True)
    ended = time.monotonic()
    status, seconds, count = raw.stdout.strip().split()
    row = {"index": index, "kind": "warmup" if index == 0 else "formal", "status": int(status),
           "wall_s": float(seconds), "bytes": int(count), "curl_rc": raw.returncode, "stderr": raw.stderr,
           "memory": sampler.peak_between(started, ended, cards)}
    if dest.exists():
        with dest.open("rb") as handle:
            row["sha256"] = hashlib.file_digest(handle, "sha256").hexdigest()
    write_json(out / (name + ".json"), row)
    print(out.name, row, flush=True)
    if raw.returncode or status != "200" or dest.stat().st_size != int(count) or int(count) < 4096:
        raise RuntimeError(f"incomplete response: {dest}")
    probe = subprocess.check_output(["/usr/bin/ffprobe", "-v", "error", "-show_streams", "-show_format",
                                     "-of", "json", str(dest)], env=media_env)
    info = json.loads(probe)
    write_json(out / (name + ".ffprobe.json"), info)
    video = next(stream for stream in info["streams"] if stream["codec_type"] == "video")
    audio = next(stream for stream in info["streams"] if stream["codec_type"] == "audio")
    assert (video["width"], video["height"], video["r_frame_rate"], int(video["nb_frames"])) == (736, 1280, "24/1", 294), video
    assert audio["channels"] == 2 and audio["sample_rate"] == "32000", audio


def run(args):
    out = ROOT / "service" / args.arm
    out.mkdir(parents=True, exist_ok=False)
    cards = set(map(int, os.environ["ASCEND_RT_VISIBLE_DEVICES"].split(",")))
    assert len(cards) == 8
    assert occupancy(cards, out / "npu-before.log"), "requested cards are busy"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    address = "http://127.0.0.1:" + port
    name = "pr9413-t2va-" + args.arm
    quant = {"transformer": {"method": "int8"}}
    if args.int8:
        quant["video_vae"] = {"method": "int8"}
    cmd = [sys.executable, "-m", "vllm_omni.entrypoints.cli.main", "serve", MODEL, "--omni",
           "--host", "127.0.0.1", "--port", port, "--served-model-name", name,
           "--trust-remote-code", "--task-type", "t2va", "--num-gpus", "8", "--usp", "8", "--ring", "1",
           "--text-encoder-tp-size", "8", "--vae-parallel-mode", "tile", "--vae-use-tiling",
           "--vae-patch-parallel-size", "8", "--enable-layerwise-offload", "--enforce-eager",
           "--enable-diffusion-pipeline-profiler", "--diffusion-attention-backend", "TORCH_SDPA",
           "--diffusion-quantization-config", json.dumps(quant), "--stage-init-timeout", "240"]
    env = dict(os.environ, VLLM_OMNI_VIDEO_SYNC_TIMEOUT="1800", ASCEND_CACHE_PATH=str(ROOT / "ascend-cache"))
    prompt = (INPUTS / "prompt").read_text().strip()
    req = {"model": name, "prompt": prompt, "width": 736, "height": 1280, "fps": 24, "num_inference_steps": 20,
           "flow_shift": 12.0, "seed": 42,
           "extra_params": json.dumps({"task": "t2va", "duration": 12.25, "aspect_ratio": "9:16",
                                       "audio_flow_shift": 3.0, "preencode_mp4": False,
                                       "video_codec_options": {"preset": "ultrafast", "threads": "4"}})}
    write_json(out / "request.json", req)
    write_json(out / "launch.json", {"command": cmd, "visible": env["ASCEND_RT_VISIBLE_DEVICES"],
                                     "editable_source": env["PR9413_SOURCE"], "int8": args.int8})
    if args.capture:
        env["PR9413_T2VA_CAPTURE"] = str(out / "fixed-latents.pt")
    sampler = MemorySampler()
    with (out / "server.log").open("wb", buffering=0) as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env, cwd=out, start_new_session=True)
        born = ticks(proc.pid)
        write_json(out / "owner.json", {"pid": proc.pid, "start_ticks": born, "port": port})
        sampler.start()
        try:
            wait_ready(proc, address, name, out)
            for index in range(2):
                collect(address, out, req, index, sampler, cards)
        finally:
            sampler.stop()
            write_json(out / "memory-samples.json", {"samples": sampler.samples, "errors": sampler.errors})
            write_json(out / "memory-peak.json", {"whole_service": sampler.whole_peak(cards)})
            stop_owned(proc, born)
            write_json(out / "server-exit.json", {"returncode": proc.poll()})
            for _ in range(8):
                if occupancy(cards, out / "npu-after.log"):
                    break
                time.sleep(2)
            else:
                raise RuntimeError("owned run did not release the selected cards")


def interrupt(_sig, _frame):
    raise KeyboardInterrupt


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupt)
    cards = set(map(int, os.environ["ASCEND_RT_VISIBLE_DEVICES"].split(",")))
    print(time.strftime("%Y-%m-%d %H:%M:%S"), "waiting for physical cards", sorted(cards), flush=True)
    locks = [open(f"/tmp/h3-opt-device-{card}.lock", "a") for card in sorted(cards)]
    for lock in locks:
        fcntl.flock(lock, fcntl.LOCK_EX)
    print(time.strftime("%Y-%m-%d %H:%M:%S"), "all eight locks acquired", flush=True)
    for arm in ("main-a1", "pr-off", "pr-on"):
        source = "main" if arm.startswith("main") else "candidate"
        parent = "/tmp/pr9413-native.s201el" if source == "main" else "/tmp/pr9413-comment.RmYTHN"
        os.environ["PR9413_SOURCE"] = f"{parent}/{source}"
        os.environ["PR9413_EDITABLE_SITE"] = f"{parent}/installed-{source}"
        print(time.strftime("%Y-%m-%d %H:%M:%S"), arm, "START", flush=True)
        run(argparse.Namespace(arm=arm, int8=arm == "pr-on", capture=False))
        print(time.strftime("%Y-%m-%d %H:%M:%S"), arm, "COMPLETE", flush=True)
    occupancy(cards, ROOT / "final-cards.log")
