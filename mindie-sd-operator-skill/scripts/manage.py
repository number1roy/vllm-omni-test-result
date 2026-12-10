#!/usr/bin/env python3
"""Install or remove this package's single skill without changing other skills."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import uuid


PACKAGE = "ascend-op-test-layer"
SKILL = "ascend-op-testing"
MARKER = ".ascend-op-test-layer.json"
SCHEMA = 1


class PackageError(Exception):
    """A package or installation cannot be safely managed."""


def is_link(path):
    if path.is_symlink():
        return True
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    # Reject Windows junctions and other reparse points, including before Python 3.12.
    return bool(getattr(info, "st_file_attributes", 0) & 0x400)


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise PackageError(f"Cannot read {path}: {exc}") from exc


def inventory(folder, exclude_marker=False):
    """Hash files and record directories; refuse links and special files."""
    if is_link(folder) or not folder.is_dir():
        raise PackageError(f"Expected a regular directory: {folder}")
    files = {}
    directories = []
    for current, dirs, names in os.walk(folder, followlinks=False):
        for name in sorted(dirs + names):
            path = Path(current) / name
            relative = path.relative_to(folder).as_posix()
            if is_link(path):
                raise PackageError(f"Refusing a symbolic link or junction: {path}")
            if path.is_dir():
                directories.append(relative)
            elif path.is_file():
                if exclude_marker and relative == MARKER:
                    continue
                digest = hashlib.sha256()
                with path.open("rb") as stream:
                    for block in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(block)
                files[relative] = digest.hexdigest()
            else:
                raise PackageError(f"Refusing a non-regular file: {path}")
    return {"files": dict(sorted(files.items())), "directories": sorted(directories)}


def package_data(package_root):
    manifest = read_json(package_root / "manifest.json")
    if not isinstance(manifest, dict) or manifest.get("name") != PACKAGE or manifest.get("skill") != SKILL:
        raise PackageError("manifest.json does not identify this package and skill")
    version = manifest.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?", version):
        raise PackageError("manifest.json must contain a semantic version")
    source = package_root / "skills" / SKILL
    content = inventory(source)
    if "SKILL.md" not in content["files"] or MARKER in content["files"]:
        raise PackageError("Skill source needs SKILL.md and must not contain an installation marker")
    return source, {"schema": SCHEMA, "package": PACKAGE, "skill": SKILL, "version": version, **content}


def safe_child(root, target):
    """Check the resolved direct child immediately before rename or deletion."""
    root = root.resolve()
    if target.parent.resolve() != root or target.resolve().parent != root or is_link(target):
        raise PackageError(f"Refusing a path outside the selected skills directory: {target}")
    if target == root or target.name in {"", ".", ".."}:
        raise PackageError(f"Refusing unsafe target: {target}")


def installed_data(root, target):
    safe_child(root, target)
    if not target.is_dir():
        raise PackageError(f"Installation path is not a regular directory: {target}")
    marker = target / MARKER
    if is_link(marker) or not marker.is_file():
        raise PackageError(f"No owned installation marker; leaving untouched: {target}")
    data = read_json(marker)
    if not isinstance(data, dict) or any(data.get(key) != value for key, value in {
        "schema": SCHEMA, "package": PACKAGE, "skill": SKILL,
    }.items()):
        raise PackageError(f"Installation belongs to another package or format: {target}")
    if not isinstance(data.get("files"), dict) or not isinstance(data.get("directories"), list):
        raise PackageError(f"Invalid installation inventory: {marker}")
    if not isinstance(data.get("version"), str):
        raise PackageError(f"Invalid installation version: {marker}")
    for name in list(data["files"]) + data["directories"]:
        if not isinstance(name, str):
            raise PackageError(f"Invalid path in installation marker: {marker}")
        relative = PurePosixPath(name)
        if relative.is_absolute() or ".." in relative.parts or "\\" in name or ":" in name:
            raise PackageError(f"Unsafe path in installation marker: {name}")
    actual = inventory(target, exclude_marker=True)
    old_files, new_files = data["files"], actual["files"]
    changes = []
    for name in sorted(set(old_files) | set(new_files)):
        if name not in old_files:
            changes.append(f"untracked: {name}")
        elif name not in new_files:
            changes.append(f"missing: {name}")
        elif old_files[name] != new_files[name]:
            changes.append(f"modified: {name}")
    for name in sorted(set(data["directories"]) ^ set(actual["directories"])):
        changes.append(f"directory changed: {name}")
    if changes:
        raise PackageError("Installation has local changes; leaving untouched:\n  " + "\n  ".join(changes))
    return data


def remove_owned(root, target):
    installed_data(root, target)
    safe_child(root, target)
    shutil.rmtree(target)


def install(package_root, root, target, upgrade):
    source, desired = package_data(package_root)
    if target.exists() or is_link(target):
        current = installed_data(root, target)
        if current == desired:
            print(f"Already installed: {SKILL} {desired['version']} at {target}")
            return
        if not upgrade:
            raise PackageError("A different version/content is installed. Use install --upgrade after reviewing the new package.")
    else:
        current = None
    staging = root / f".{SKILL}.install-{uuid.uuid4().hex}"
    backup = root / f".{SKILL}.previous-{uuid.uuid4().hex}"
    safe_child(root, staging)
    try:
        shutil.copytree(source, staging, symlinks=True)
        copied = inventory(staging)
        if copied != {key: desired[key] for key in ("files", "directories")}:
            raise PackageError(f"Package changed while copying; staging left at {staging}")
        (staging / MARKER).write_text(json.dumps(desired, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        installed_data(root, staging)
        safe_child(root, target)
        try:
            if current is not None:
                installed_data(root, target)
                safe_child(root, backup)
                target.rename(backup)
            elif target.exists() or is_link(target):
                raise PackageError(f"Installation target appeared during installation: {target}")
            staging.rename(target)
        except BaseException:
            if backup.exists() and not target.exists():
                safe_child(root, backup)
                safe_child(root, target)
                backup.rename(target)
            raise
        if backup.exists():
            remove_owned(root, backup)
        print(f"Installed: {SKILL} {desired['version']} at {target}")
    finally:
        if staging.exists() and (staging / MARKER).is_file():
            remove_owned(root, staging)


def run(args, package_root):
    selected_root = Path(args.skills_dir).expanduser().absolute()
    if is_link(selected_root):
        raise PackageError(f"Skills directory must not be a link or junction: {selected_root}")
    root = selected_root.resolve()
    target = root / SKILL
    safe_child(root, target)
    present = target.exists() or is_link(target)
    if args.command in {"status", "verify"}:
        if not present:
            print(f"Not installed: {target}")
            return 1 if args.command == "verify" else 0
        current = installed_data(root, target)
        if args.command == "verify":
            _, desired = package_data(package_root)
            if current != desired:
                raise PackageError("Installed content is intact but differs from this package version/content")
            print(f"Verified: {SKILL} {current['version']} at {target}")
        else:
            print(f"Installed and intact: {SKILL} {current['version']} at {target}")
        return 0
    if args.command == "uninstall" and not present:
        print(f"Already absent: {target}")
        return 0
    root.mkdir(parents=True, exist_ok=True)
    lock = root / f".{SKILL}.lock"
    try:
        handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise PackageError(f"Another operation or stale lock exists: {lock}; check for a running manager before removing it") from exc
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(f"pid={os.getpid()}\n")
        if args.command == "install":
            install(package_root, root, target, args.upgrade)
        else:
            remove_owned(root, target)
            print(f"Uninstalled: {SKILL} from {target}")
    finally:
        lock.unlink()
    return 0


def main(argv=None):
    codex_root = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("install", "uninstall", "status", "verify"))
    parser.add_argument("--skills-dir", default=str(codex_root / "skills"), help="Skill root (default: CODEX_HOME/skills or ~/.codex/skills)")
    parser.add_argument("--upgrade", action="store_true", help="Explicitly replace an intact installation of this package")
    args = parser.parse_args(argv)
    if args.upgrade and args.command != "install":
        parser.error("--upgrade is only valid for install")
    try:
        return run(args, Path(__file__).resolve().parents[1])
    except (OSError, PackageError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
