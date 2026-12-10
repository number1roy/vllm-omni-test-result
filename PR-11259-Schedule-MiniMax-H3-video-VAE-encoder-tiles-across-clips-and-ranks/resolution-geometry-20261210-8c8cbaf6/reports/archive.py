"""Archive the supplemental numerical evidence, frozen inputs and source separately."""

import hashlib
import json
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VIDEO_SUFFIXES = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(target, files):
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True) as archive:
        for path, name in files:
            assert path.suffix.lower() not in VIDEO_SUFFIXES
            archive.write(path, name)
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None
        members = archive.namelist()
        assert not any(Path(name).suffix.lower() in VIDEO_SUFFIXES for name in members)
    return {"path": str(target), "bytes": target.stat().st_size, "sha256": digest(target),
            "member_count": len(members), "crc_validation": "passed", "video_files": 0}


def main():
    assert (ROOT / "summary.json").exists() and (ROOT / "REPORT.md").exists()
    config = json.loads((ROOT / "config.json").read_text())
    reused = json.loads((ROOT / "reused720p.json").read_text())
    source = ROOT / "sources/pr"
    source_files = [(path, "source/" + str(path.relative_to(source))) for path in sorted(source.rglob("*"))
                    if path.is_file() and not path.is_symlink() and path.suffix.lower() not in VIDEO_SUFFIXES and ".git" not in path.parts]
    evidence_files = [(path, str(path.relative_to(ROOT))) for path in sorted(ROOT.rglob("*"))
                      if path.is_file() and not path.is_symlink() and path.suffix.lower() not in VIDEO_SUFFIXES
                      and path.relative_to(ROOT).parts[0] not in {"sources", "inputs", "archives", "__pycache__"}]
    previous_config = json.loads((Path(reused["original_run"]) / "config.json").read_text())
    original = next(case for case in previous_config["cases"] if case["name"] == "original294")
    input_cases = config["cases"] + [{**original, "name": "reused720p-original294"}]
    input_files = []
    for case in input_cases:
        path = Path(case["file"])
        assert digest(path) == case["sha256"]
        input_files.append((path, "inputs/" + case["name"] + ".rgb"))
    input_files.append((ROOT / "input-manifest.json", "input-manifest.json"))
    folder = ROOT / "archives"
    folder.mkdir(exist_ok=True)
    records = []
    for name, files in (("numerical-evidence", evidence_files), ("frozen-rgb-inputs", input_files), ("frozen-source", source_files)):
        target = folder / ("pr11259-resolution-geometry-20261210-8c8cbaf6-" + name + ".zip")
        records.append(build(target, files))
        print(name, records[-1]["bytes"], records[-1]["sha256"], flush=True)
    manifest = {"head": config["head"], "base": config["main"], "scope": config["scope"],
                "archives": records, "inputs": input_cases, "reused720p_run": reused["original_run"],
                "historical_evidence_preserved": True, "remote_upload_performed": False}
    (folder / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
