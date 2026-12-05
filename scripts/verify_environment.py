"""Isolated smoke verification; never writes to an existing consumer project."""
import json
from importlib.metadata import version as installed_version
from pathlib import Path
import subprocess
import tempfile
import tomllib

from maef import __version__, projects, knowledge, feedback
from maef.storage import Store


def main():
    repo = Path(__file__).resolve().parents[1]
    metadata = tomllib.loads((repo / 'pyproject.toml').read_text())
    assert metadata['project']['requires-python'] == '>=3.11'
    assert metadata['project']['version'] == __version__ == installed_version('maef-core')
    with tempfile.TemporaryDirectory(prefix='maef-verify-') as temp:
        root = Path(temp) / 'consumer'
        root.mkdir()
        subprocess.run(['git', 'init', '-q', str(root)], check=True)
        projects.initialize(str(root), 'smoke', 'strict')
        projects.integrate(str(root), str(repo), True)
        cfg = json.loads((root / '.maef/project.json').read_text())
        integration = json.loads((root / '.maef/integration.json').read_text())
        adapter = json.loads((root / '.maef/adapter.json').read_text())
        assert cfg['schema_version'] == adapter['schema_version'] == 1
        assert integration['approved'] is False and integration['status'] == 'CANDIDATE_UNVERIFIED'
        assert integration['commit'] == subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
        store = Store(root)
        try:
            item = knowledge.capture(store, root, 'Synthetic session smoke evidence', category='session', source='codex', source_ref='isolated-smoke')
            assert (root / item['path']).is_file()
            assert knowledge.reconcile(store, root)['ok']
            assert store.con.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
            assert not store.con.execute('PRAGMA foreign_key_check').fetchall()
        finally:
            store.close()
        target = Path(temp) / 'framework'
        target.mkdir()
        subprocess.run(['git', 'init', '-q', str(target)], check=True)
        item = feedback.capture(str(root), 'compatibility', 'Synthetic smoke feedback', 'isolated-smoke')
        feedback.import_feedback(str(root), str(target), item['id'])
        assert (target / f"management/feedback/{item['id']}.json").is_file()
    print('PASS: TOML, generic project integration record, session capture, SQLite integrity, feedback import')
    print('LIMIT: no formal JSON Schema validator exists in the current MAEF release; no consumer-project or real Runner validation')


if __name__ == '__main__':
    main()
