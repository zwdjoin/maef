"""Keep original integrity checks while allowing maintained-core development."""
import hashlib
import importlib.util
from pathlib import Path
import shutil
import json
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('history_verify', ROOT/'scripts/history/verify.py')
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


class ArchivedEvidenceTests(unittest.TestCase):
    def test_original_g7_manifest_and_files(self):
        base = ROOT / 'historical/g7'
        evidence = base / 'G7_CODEX_RAW_EVIDENCE'
        manifest = evidence / 'SHA256SUMS'
        records = manifest.read_text().splitlines()
        self.assertEqual(len(records), 23)
        for record in records:
            digest, path = record.split(maxsplit=1)
            artifact = base / path
            self.assertEqual(artifact.parent, evidence)
            self.assertEqual(hashlib.sha256(artifact.read_bytes()).hexdigest(), digest, path)


class HistoryVerifierTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='maef history verifier ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        shutil.copytree(ROOT/'historical', self.root/'historical')
        for name in ('pyproject.toml', 'pytest.ini'):
            shutil.copy2(ROOT/name, self.root/name)
        shutil.copytree(ROOT/'src', self.root/'src', ignore=shutil.ignore_patterns('__pycache__'))

    def test_maintained_core_can_change_default_but_batch1_still_detects(self):
        with (self.root/'src/maef/cli.py').open('a') as f:
            f.write('\n# maintained change\n')
        self.assertFalse(verifier.verify(self.root)['batch1_core_baseline_checked'])
        with self.assertRaises(AssertionError):
            verifier.verify(self.root, batch1_core_baseline=True)

    def test_batch1_frozen_snapshot_still_passes(self):
        baseline = json.loads((self.root/'historical/provenance/core-baseline.json').read_text())
        for path in baseline['files']:
            (self.root/path).write_bytes(subprocess.check_output(
                ['git', 'show', baseline['commit'] + ':' + path], cwd=ROOT))
        self.assertTrue(verifier.verify(self.root, batch1_core_baseline=True)['batch1_core_baseline_checked'])

    def test_original_tamper_is_rejected(self):
        p = next((self.root/'historical/originals').rglob('*.py'))
        p.write_bytes(p.read_bytes()+b'\n')
        with self.assertRaises(AssertionError): verifier.verify(self.root)

    def test_install_boundary_is_checked(self):
        (self.root/'pyproject.toml').write_text('where = ["."]')
        with self.assertRaises(AssertionError): verifier.verify(self.root)

    def test_discovery_boundary_is_checked(self):
        (self.root/'pytest.ini').write_text('[pytest]\ntestpaths = .\n')
        with self.assertRaises(AssertionError): verifier.verify(self.root)

    def test_source_alias_mapping_is_checked(self):
        import json
        p = self.root/'historical/manifest.json'
        m = json.loads(p.read_text())
        m['members'].pop()
        p.write_text(json.dumps(m))
        with self.assertRaises(AssertionError): verifier.verify(self.root)
