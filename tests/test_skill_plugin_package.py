import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import tomllib
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import package_skill_plugin  # noqa: E402


class SkillPluginPackageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "repo"
        subprocess.run(
            ["git", "clone", "--shared", "--no-checkout", str(ROOT), str(self.root)],
            check=True, capture_output=True,
        )
        commit = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        subprocess.run(
            ["git", "-C", str(self.root), "checkout", "--detach", commit],
            check=True, capture_output=True,
        )
        subprocess.run(["git", "-C", str(self.root), "config", "user.name", "MAEF test"], check=True)
        subprocess.run(["git", "-C", str(self.root), "config", "user.email", "maef-test@example.invalid"], check=True)

    def test_only_committed_manifest_files_are_packaged(self):
        skill = self.root / "skills/maef-native-development"
        (skill / "untracked-extra.md").write_text("not a deliverable")
        cache = skill / "__pycache__"
        cache.mkdir()
        (cache / "untracked.json").write_text("not a deliverable")
        (skill / ".DS_Store").write_text("ignored local file")
        (skill / "untracked.pyc").write_bytes(b"cache")
        (skill / "scratch.tmp").write_text("temporary file")
        self.assertTrue(subprocess.run(
            ["git", "-C", str(self.root), "check-ignore", "-q", str(skill / ".DS_Store")],
            check=False,
        ).returncode == 0)

        output = Path(self.temporary.name) / "distribution"
        result = package_skill_plugin.build(self.root, output)
        manifest = json.loads((self.root / "skills/maef-native-development/sync.json").read_text())
        expected = {PurePosixPath(name).relative_to("skills/maef-native-development").as_posix()
                    for name in manifest["skill_files"]}
        expected.add("sync.json")

        with zipfile.ZipFile(result["plugin_archive"]) as bundle:
            names = set(bundle.namelist())
            skill_names = {name.removeprefix("skills/maef-native-development/")
                           for name in names if name.startswith("skills/maef-native-development/")}
            self.assertEqual(skill_names, expected | {"MAEF_VERSION.json"})
            self.assertFalse(any("untracked-extra" in name or "untracked.json" in name or ".DS_Store" in name
                                 for name in names))
            self.assertFalse(any("untracked.pyc" in name or "scratch.tmp" in name for name in names))
            self.assertFalse(any(name.startswith("src/") for name in names))
            committed_skill = subprocess.run(
                ["git", "-C", str(self.root), "show", "HEAD:skills/maef-native-development/SKILL.md"],
                check=True, capture_output=True,
            ).stdout
            self.assertEqual(
                bundle.read("skills/maef-native-development/SKILL.md"), committed_skill
            )

        provenance = json.loads(Path(result["marketplace_root"], "provenance.json").read_text())
        plugin_manifest = json.loads(Path(result["package_root"], "plugin.json").read_text())
        project_version = tomllib.loads((self.root / "pyproject.toml").read_text())["project"]["version"]
        self.assertEqual(provenance["git_commit"], result["git_commit"])
        self.assertEqual(provenance["maef_version"], manifest["framework_version"])
        self.assertEqual(manifest["framework_version"], project_version)
        self.assertEqual(plugin_manifest["version"], provenance["plugin_version"])
        self.assertEqual(
            provenance["plugin_version"],
            f"{manifest['framework_version']}+g{provenance['git_commit']}.s{provenance['sync_json_sha256']}",
        )
        with zipfile.ZipFile(result["skill_archive"]) as bundle:
            skill_names = set(bundle.namelist())
            self.assertIn("maef-native-development/SKILL.md", skill_names)
            self.assertIn("maef-native-development/sync.json", skill_names)
            self.assertIn("maef-native-development/MAEF_VERSION.json", skill_names)
            self.assertFalse(any("untracked" in name or "scratch.tmp" in name for name in skill_names))
        worktree_archive = Path(result["skill_archives"]["maef-worktree"])
        with zipfile.ZipFile(worktree_archive) as bundle:
            names = set(bundle.namelist())
            self.assertIn("maef-worktree/SKILL.md", names)
            self.assertIn("maef-worktree/sync.json", names)
            self.assertIn("maef-worktree/MAEF_VERSION.json", names)
            self.assertIn("maef-worktree/references/00-selection-workflow.md", names)

    def test_tracked_skill_modification_is_rejected(self):
        target = self.root / "skills/maef-native-development/SKILL.md"
        target.write_text(target.read_text() + "\nlocal modification\n")
        with self.assertRaisesRegex(ValueError, "Tracked Skill or version inputs differ"):
            package_skill_plugin.build(self.root, Path(self.temporary.name) / "distribution")

    def test_version_source_mismatch_in_committed_snapshot_is_rejected(self):
        pyproject = self.root / "pyproject.toml"
        import re
        pyproject.write_text(re.sub(r'version = "[^"]+"', 'version = "99.99.99"',
                                    pyproject.read_text(), count=1))
        subprocess.run(["git", "-C", str(self.root), "add", "pyproject.toml"], check=True)
        subprocess.run(["git", "-C", str(self.root), "commit", "-m", "mismatched version fixture"],
                       check=True, capture_output=True)

        with self.assertRaisesRegex(ValueError, "synchronization check failed"):
            package_skill_plugin.build(self.root, Path(self.temporary.name) / "distribution")

    def test_package_refuses_to_overwrite_output(self):
        output = Path(self.temporary.name) / "distribution"
        output.mkdir()
        sentinel = output / "keep.txt"
        sentinel.write_text("local change")
        with self.assertRaisesRegex(ValueError, "already exists"):
            package_skill_plugin.build(self.root, output)
        self.assertEqual(sentinel.read_text(), "local change")


if __name__ == "__main__":
    unittest.main()
