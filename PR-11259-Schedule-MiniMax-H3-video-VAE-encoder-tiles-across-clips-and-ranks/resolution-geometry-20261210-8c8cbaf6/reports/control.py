"""Start, request, validate and stop the owned resident worker within one lease."""

import argparse
import json
import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def identity(pid):
    p = Path(f"/proc/{pid}")
    if not p.exists():
        return None
    fields = p.joinpath("stat").read_text().rsplit(") ", 1)[1].split()
    if fields[0] in {"Z", "X"}:
        return None
    return {"pid": pid, "start_ticks": fields[19], "uid": p.stat().st_uid}


def write(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2) + "\n")
    tmp.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=("start", "request", "validate", "stop"))
    parser.add_argument("arm")
    args = parser.parse_args()
    folder = ROOT / "io" / args.arm
    folder.mkdir(parents=True, exist_ok=True)
    if args.operation == "start":
        assert not (folder / "owner.json").exists()
        with (folder / "worker.log").open("w") as f:
            proc = subprocess.Popen(["/bin/bash", str(ROOT / "launch_worker.sh"), args.arm],
                                    stdout=f, stderr=subprocess.STDOUT)
        owner = identity(proc.pid)
        write(folder / "owner.json", owner)
        until = time.monotonic() + 600
        while not (folder / "ready.json").exists():
            assert proc.poll() is None, (folder / "worker.log").read_text()[-3000:]
            assert time.monotonic() < until, "VAE worker readiness timed out"
            time.sleep(0.1)
        return
    if args.operation == "validate":
        result = json.loads(Path(os.environ["NPUQ_PHASE_DIR"]).joinpath("result.json").read_text())
        assert result["arm"] == args.arm and len(result["cases"]) == len(json.loads((ROOT / "config.json").read_text())["cases"])
        for case in result["cases"]:
            assert all(row["finite"] for row in case["ranks"])
            if ".formal" in result["request"]["phase"]:
                assert all(row["repeat_bitwise"] for row in case["ranks"])
        print("validated", result["request"]["phase"], flush=True)
        return
    owner = json.loads((folder / "owner.json").read_text())
    if identity(owner["pid"]) != owner:
        if args.operation == "stop":
            return
        raise RuntimeError("Owned VAE worker exited")
    request_id = uuid.uuid4().hex
    request = {"id": request_id, "operation": args.operation,
               "phase": os.environ["NPUQ_PHASE"], "capture": "warmup2" in os.environ["NPUQ_PHASE"]}
    write(folder / "request.json", request)
    until = time.monotonic() + (120 if args.operation == "stop" else 600)
    if args.operation == "stop":
        while identity(owner["pid"]) == owner:
            assert time.monotonic() < until, "Owned VAE worker stop timed out"
            time.sleep(0.1)
        return
    result_path = folder / (request_id + ".json")
    while not result_path.exists():
        assert identity(owner["pid"]) == owner, "Owned VAE worker stopped before returning results"
        assert time.monotonic() < until, "VAE encode request timed out"
        time.sleep(0.05)
    target = Path(os.environ["NPUQ_PHASE_DIR"]) / "result.json"
    shutil.copy2(result_path, target)
    print(args.arm, request["phase"], flush=True)


if __name__ == "__main__":
    main()
