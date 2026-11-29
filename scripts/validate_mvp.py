"""Run the file-collaboration MVP in a disposable Git project; no model or network calls."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ENV = dict(os.environ, PYTHONPATH=str(ROOT / 'src'), PYTHONDONTWRITEBYTECODE='1',
           GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
REPORT = ROOT / 'quality/reports/MVP-VALIDATION-001'
REPORT.mkdir(parents=True, exist_ok=True)
records = []
project = Path(tempfile.mkdtemp(prefix='maef-mvp-'))


def run(args, expected=0, cwd=project):
    p = subprocess.run(args, cwd=cwd, env=ENV, text=True, capture_output=True, timeout=90)
    records.append(dict(command=args, cwd=str(cwd), expected_exit=expected,
                        exit_code=p.returncode, stdout=p.stdout, stderr=p.stderr))
    assert p.returncode == expected, (args, p.returncode, p.stdout, p.stderr)
    return p.stdout


def cli(*args, expected=0):
    return run([sys.executable, '-m', 'maef', 'project', *args], expected)


def write(rel, content):
    p = project / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)


def commit(message):
    run(['git', 'add', '.'])
    run(['git', '-c', 'user.name=MVP fixture', '-c', 'user.email=fixture@example.invalid',
         '-c', 'commit.gpgsign=false', 'commit', '-m', message])
    return run(['git', 'rev-parse', 'HEAD']).strip()


result = {'framework_commit': run(['git', 'rev-parse', 'HEAD'], cwd=ROOT).strip(),
          'project': str(project), 'scope': 'Real CLI against synthetic disposable project; current Codex initiates commands; no independent reviewer/agent-loading proof.',
          'auto_merge': False, 'database_created': False}
try:
    run(['git', 'init', '-b', 'main'])
    write('AGENTS.md', 'Sample project rules: preserve this file.\n')
    write('.codex/config.toml', '# existing project configuration\n')
    write('tasks/approved/TASK-001.json', json.dumps(dict(
        id='TASK-001', status='approved', category='implementation',
        allowed_paths=['src/*', 'tests/*'],
        acceptance_criteria=['Trim and collapse whitespace; empty input gives empty output.'],
        notice='Synthetic scope-audit fixture, not authenticated project approval.'), indent=2))
    write('src/name.py', 'def normalize_name(value):\n    return value.strip()\n')
    write('tests/test_name.py', '''import importlib.util
from pathlib import Path
import unittest
spec = importlib.util.spec_from_file_location('name', Path(__file__).parents[1]/'src/name.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
class NormalizeTests(unittest.TestCase):
    def test_spaces(self): self.assertEqual(module.normalize_name('  Ada   Lovelace  '), 'Ada Lovelace')
    def test_empty(self): self.assertEqual(module.normalize_name('   '), '')
''')
    base = commit('Synthetic task and initial failing example')
    protected = {p: (project/p).read_bytes() for p in ['AGENTS.md', '.codex/config.toml']}
    plan = cli('deploy', '--path', str(project), '--profile', 'project-sidecar')
    planfile = project.parent / (project.name + '-plan.json')
    planfile.write_text(plan)
    cli('deploy', '--path', str(project), '--profile', 'project-sidecar', '--apply', '--plan-file', str(planfile))
    assert json.loads(cli('deployment-audit', '--path', str(project)))['status'] == 'CLEAN'
    run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], expected=1)
    # The validation fixture exercises a real failing test and actual fix, not an LLM scheduler.
    write('src/name.py', 'def normalize_name(value):\n    return " ".join(value.split())\n')
    # Stage only task code; deployed sidecar stays outside the scope-audit commit.
    run(['git', 'add', 'src/name.py'])
    run(['git', '-c', 'user.name=MVP fixture', '-c', 'user.email=fixture@example.invalid',
         '-c', 'commit.gpgsign=false', 'commit', '-m', 'Fix whitespace normalization in synthetic task'])
    head = run(['git', 'rev-parse', 'HEAD']).strip()
    run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'])
    good = json.loads(cli('scope-audit', '--path', str(project), '--base', base, '--head', head, '--task-id', 'TASK-001'))
    assert good['status'] == 'PASS'
    write('outside.txt', 'Intentional scope violation in test fixture\n')
    run(['git', 'add', 'outside.txt'])
    run(['git', '-c', 'user.name=MVP fixture', '-c', 'user.email=fixture@example.invalid',
         '-c', 'commit.gpgsign=false', 'commit', '-m', 'Negative fixture: out-of-scope change'])
    bad = run(['git', 'rev-parse', 'HEAD']).strip()
    assert json.loads(cli('scope-audit', '--path', str(project), '--base', base, '--head', bad,
                          '--task-id', 'TASK-001', expected=1))['status'] == 'BLOCK'
    cli('handover', '--path', str(project), '--create', '--progress', 'Fixture fix tested and scope checked',
        '--evidence', f'implementation={head}; unittest=2 passed; scope=PASS; later negative commit BLOCK',
        '--next', 'Independent review and real project approval remain required')
    recovered = json.loads(cli('handover', '--path', str(project), '--recover'))
    assert recovered['status'] == 'RECOVERED' and head in recovered['handover']
    assert all((project/p).read_bytes() == data for p, data in protected.items())
    assert json.loads(cli('deployment-audit', '--path', str(project)))['status'] == 'CLEAN'
    missing = project / '.maef/templates/TASK.md'
    missing.unlink()
    before = {str(p.relative_to(project)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in (project/'.maef').rglob('*') if p.is_file()}
    missing_plan = cli('upgrade', '--path', str(project))
    assert any(e['action'] == 'MISSING_MANAGED' for e in json.loads(missing_plan)['entries'])
    planfile.write_text(missing_plan)
    cli('upgrade', '--path', str(project), '--apply', '--plan-file', str(planfile), expected=2)
    after = {str(p.relative_to(project)): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in (project/'.maef').rglob('*') if p.is_file()}
    assert before == after and not missing.exists()
    assert not list(project.rglob('*.sqlite*')) and not list(project.rglob('*.db'))
    result.update(status='PASS', base_sha=base, implementation_sha=head, negative_sha=bad,
                  scenarios=['sidecar preservation', 'real test failure then fix', 'in-scope PASS',
                             'out-of-scope BLOCK', 'separate-process handover recovery', 'missing-managed apply rejection'])
except Exception as exc:
    result.update(status='FAIL', error=repr(exc))
finally:
    result['commands'] = records
    (REPORT/'smoke.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k != 'commands'}, ensure_ascii=False, indent=2))
sys.exit(0 if result['status'] == 'PASS' else 1)
