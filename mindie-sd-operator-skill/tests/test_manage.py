"""Exercise ownership and preservation guarantees in isolated skill roots."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "manage.py"
SPEC = importlib.util.spec_from_file_location("layer_manager", SCRIPT)
manager = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(manager)


class ManagerTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="manage-test-", dir=Path(__file__).parent)
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.package = self.base / "package"
        self.source = self.package / "skills" / manager.SKILL
        self.source.mkdir(parents=True)
        (self.source / "SKILL.md").write_text("---\nname: ascend-op-testing\ndescription: Testing\n---\n", encoding="utf-8")
        (self.source / "references").mkdir()
        (self.source / "references" / "accuracy.md").write_text("original guidance\n", encoding="utf-8")
        self.manifest = {"name": manager.PACKAGE, "version": "0.1.0", "skill": manager.SKILL}
        self.write_manifest()
        self.root = self.base / "skills"
        self.target = self.root / manager.SKILL

    def write_manifest(self):
        (self.package / "manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")

    def run_manager(self, command, upgrade=False):
        args = argparse.Namespace(command=command, skills_dir=str(self.root), upgrade=upgrade)
        return manager.run(args, self.package)

    def test_round_trip_and_idempotency_preserve_other_skills(self):
        self.root.mkdir()
        other = self.root / "other-skill"
        other.mkdir()
        (other / "SKILL.md").write_text("leave untouched", encoding="utf-8")
        self.assertEqual(self.run_manager("install"), 0)
        before = manager.inventory(self.target)
        self.assertEqual(self.run_manager("install"), 0)
        self.assertEqual(before, manager.inventory(self.target))
        self.assertEqual(self.run_manager("verify"), 0)
        self.assertEqual(self.run_manager("status"), 0)
        self.assertEqual(self.run_manager("uninstall"), 0)
        self.assertEqual(self.run_manager("uninstall"), 0)
        self.assertEqual(self.run_manager("status"), 0)
        self.assertEqual(self.run_manager("verify"), 1)
        self.assertEqual((other / "SKILL.md").read_text(encoding="utf-8"), "leave untouched")
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["other-skill"])

    def test_unmanaged_target_is_never_overwritten_or_deleted(self):
        self.target.mkdir(parents=True)
        user_file = self.target / "private.txt"
        user_file.write_text("user content", encoding="utf-8")
        for command in ("install", "uninstall", "verify"):
            with self.subTest(command=command), self.assertRaises(manager.PackageError):
                self.run_manager(command, upgrade=(command == "install"))
            self.assertEqual(user_file.read_text(encoding="utf-8"), "user content")

    def test_modified_file_blocks_upgrade_uninstall_and_verify(self):
        self.run_manager("install")
        file = self.target / "references" / "accuracy.md"
        file.write_text("user correction", encoding="utf-8")
        for command in ("install", "uninstall", "verify"):
            with self.subTest(command=command), self.assertRaisesRegex(manager.PackageError, "modified:"):
                self.run_manager(command, upgrade=(command == "install"))
            self.assertEqual(file.read_text(encoding="utf-8"), "user correction")

    def test_untracked_file_and_empty_directory_block_uninstall(self):
        self.run_manager("install")
        extra = self.target / "notes.txt"
        extra.write_text("keep me", encoding="utf-8")
        with self.assertRaisesRegex(manager.PackageError, "untracked:"):
            self.run_manager("uninstall")
        extra.unlink()
        (self.target / "user-folder").mkdir()
        with self.assertRaisesRegex(manager.PackageError, "directory changed:"):
            self.run_manager("uninstall")
        self.assertTrue((self.target / "user-folder").is_dir())

    def test_missing_file_blocks_removal(self):
        self.run_manager("install")
        (self.target / "SKILL.md").unlink()
        with self.assertRaisesRegex(manager.PackageError, "missing:"):
            self.run_manager("uninstall")
        self.assertTrue(self.target.exists())

    def test_explicit_upgrade_replaces_only_intact_owned_installation(self):
        self.run_manager("install")
        self.manifest["version"] = "0.2.0"
        self.write_manifest()
        (self.source / "references" / "accuracy.md").unlink()
        (self.source / "references" / "performance.md").write_text("new guidance", encoding="utf-8")
        with self.assertRaisesRegex(manager.PackageError, "--upgrade"):
            self.run_manager("install")
        self.assertTrue((self.target / "references" / "accuracy.md").exists())
        self.assertEqual(self.run_manager("install", upgrade=True), 0)
        self.assertEqual(self.run_manager("verify"), 0)
        self.assertFalse((self.target / "references" / "accuracy.md").exists())
        self.assertEqual((self.target / "references" / "performance.md").read_text(encoding="utf-8"), "new guidance")
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), [manager.SKILL])

    def test_foreign_marker_is_rejected(self):
        self.run_manager("install")
        marker = self.target / manager.MARKER
        data = json.loads(marker.read_text(encoding="utf-8"))
        data["package"] = "someone-else"
        marker.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(manager.PackageError, "another package"):
            self.run_manager("uninstall")
        self.assertTrue(self.target.exists())

    def test_failed_upgrade_restores_previous_installation(self):
        self.run_manager("install")
        original = manager.inventory(self.target)
        self.manifest["version"] = "0.2.0"
        self.write_manifest()
        real_rename = Path.rename

        def fail_final_rename(path, target):
            if path.name.startswith(f".{manager.SKILL}.install-"):
                raise OSError("simulated final rename failure")
            return real_rename(path, target)

        with mock.patch.object(Path, "rename", fail_final_rename):
            with self.assertRaisesRegex(OSError, "simulated"):
                self.run_manager("install", upgrade=True)
        self.assertEqual(manager.inventory(self.target), original)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), [manager.SKILL])

    def test_linked_installation_is_not_followed(self):
        outside = self.base / "outside"
        outside.mkdir()
        self.root.mkdir()
        try:
            self.target.symlink_to(outside, target_is_directory=True)
        except OSError as exc:
            if os.name != "nt":
                self.skipTest(f"Creating directory symlinks unavailable: {exc}")
            result = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(self.target), str(outside)],
                capture_output=True,
            )
            if result.returncode:
                self.skipTest("Creating directory symlinks and junctions unavailable")
        with self.assertRaises(manager.PackageError):
            self.run_manager("install")
        with self.assertRaises(manager.PackageError):
            self.run_manager("uninstall")
        self.assertTrue(outside.is_dir())

    def test_deletion_guard_rejects_paths_outside_root(self):
        with self.assertRaises(manager.PackageError):
            manager.safe_child(self.root, self.base / "outside")
        with self.assertRaises(manager.PackageError):
            manager.safe_child(self.root, self.root)


if __name__ == "__main__":
    unittest.main()
