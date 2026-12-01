import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import package_skill_plugin  # noqa: E402


class SkillPluginPackageTests(unittest.TestCase):
    def test_package_contains_only_canonical_skill_and_provenance(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "distribution"
            result = package_skill_plugin.build(ROOT, output)

            self.assertEqual(result["git_commit"], package_skill_plugin.subprocess.run(
                ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                check=True, capture_output=True, text=True,
            ).stdout.strip())
            manifest = json.loads((output / "maef/plugin.json").read_text())
            provenance = json.loads((output / "provenance.json").read_text())
            self.assertEqual(manifest["version"], provenance["plugin_version"])
            self.assertIn(provenance["git_commit"], manifest["version"])
            self.assertIn(provenance["sync_json_sha256"], manifest["version"])

            with zipfile.ZipFile(output / "maef-plugin.zip") as bundle:
                names = set(bundle.namelist())
                self.assertIn("plugin.json", names)
                self.assertIn("skills/maef-native-development/SKILL.md", names)
                self.assertIn("skills/maef-native-development/MAEF_VERSION.json", names)
                self.assertFalse(any(name.startswith("src/") for name in names))
                self.assertFalse(any("UIM" in name for name in names))

            with zipfile.ZipFile(output / "maef-skill.zip") as bundle:
                self.assertIn("maef-native-development/SKILL.md", bundle.namelist())
                self.assertIn("maef-native-development/MAEF_VERSION.json", bundle.namelist())

    def test_package_refuses_to_overwrite_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "distribution"
            output.mkdir()
            sentinel = output / "keep.txt"
            sentinel.write_text("local change")
            with self.assertRaisesRegex(ValueError, "already exists"):
                package_skill_plugin.build(ROOT, output)
            self.assertEqual(sentinel.read_text(), "local change")


if __name__ == "__main__":
    unittest.main()
