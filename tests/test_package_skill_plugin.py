"""Tests for multi-Skill source packaging contracts."""
import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/package_skill_plugin.py"
spec = importlib.util.spec_from_file_location("package_skill_plugin", SCRIPT)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class SkillPackageBuilderTests(unittest.TestCase):
    def test_all_skill_payloads_use_their_own_sync_manifests(self):
        files = {
            "skills/maef-native-development/SKILL.md": b"native",
            "skills/maef-native-development/sync.json": (
                b'{"skill_files":{"skills/maef-native-development/SKILL.md":"unused"}}'
            ),
            "skills/develop-cloud-environment/SKILL.md": b"cloud",
            "skills/develop-cloud-environment/references/guide.md": b"guide",
            "skills/develop-cloud-environment/sync.json": (
                b'{"skill_files":{"SKILL.md":"unused","references/guide.md":"unused"}}'
            ),
            "skills/maef-worktree/SKILL.md": b"worktree",
            "skills/maef-worktree/references/guide.md": b"workflow",
            "skills/maef-worktree/sync.json": (
                b'{"skill_files":{"SKILL.md":"unused","references/guide.md":"unused"}}'
            ),
        }
        native = builder._skill_payload(files, builder.SKILL_PATH)
        cloud = builder._skill_payload(files, builder.CLOUD_SKILL_PATH)
        worktree = builder._skill_payload(files, builder.WORKTREE_SKILL_PATH)
        self.assertEqual(set(native), {
            "skills/maef-native-development/SKILL.md",
            "skills/maef-native-development/sync.json",
        })
        self.assertEqual(set(cloud), {
            "skills/develop-cloud-environment/SKILL.md",
            "skills/develop-cloud-environment/references/guide.md",
            "skills/develop-cloud-environment/sync.json",
        })
        self.assertEqual(set(worktree), {
            "skills/maef-worktree/SKILL.md",
            "skills/maef-worktree/references/guide.md",
            "skills/maef-worktree/sync.json",
        })

    def test_cloud_skill_package_rejects_unlisted_files(self):
        files = {
            "skills/develop-cloud-environment/SKILL.md": b"cloud",
            "skills/develop-cloud-environment/sync.json": b'{"skill_files":{"SKILL.md":"unused"}}',
            "skills/develop-cloud-environment/references/unlisted.md": b"not in manifest",
        }
        with self.assertRaisesRegex(ValueError, "differs from sync.json"):
            builder._skill_payload(files, builder.CLOUD_SKILL_PATH)


if __name__ == "__main__":
    unittest.main()
