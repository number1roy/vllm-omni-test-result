"""Validate all scheduled HTTP responses and full media metadata."""

import hashlib
import json
import os
from pathlib import Path


root = Path(os.environ["NPUQ_PHASE_DIR"])
phase = os.environ["NPUQ_PHASE"]
launch = json.loads((root / "launch.json").read_text())
count = 5 if ".formal" in phase else 1
assert len(launch["labels"]) == count
for label in launch["labels"]:
    row = json.loads((root / f"{label}.json").read_text())
    media = root / f"{label}.mp4"
    assert row["status"] == 200 and row["curl_rc"] == 0 and row["bytes"] == media.stat().st_size
    with media.open("rb") as handle:
        assert hashlib.file_digest(handle, "sha256").hexdigest() == row["sha256"]
    info = json.loads((root / f"{label}.ffprobe.json").read_text())
    streams = {stream["codec_type"]: stream for stream in info["streams"]}
    video, audio = streams["video"], streams["audio"]
    assert (video["width"], video["height"], video["r_frame_rate"], int(video["nb_frames"])) == (1344, 768, "24/1", 294)
    assert abs(float(video["duration"]) - 12.25) < 0.001
    assert (audio["channels"], int(audio["sample_rate"])) == (2, 32_000)
assert json.loads((root / "server-exit.json").read_text())["returncode"] == 0
print(f"{phase}: verified {count} complete T2VA files", flush=True)
