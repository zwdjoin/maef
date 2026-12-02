"""Regression checks for deterministic project-link review."""
import importlib.util
import json
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/check_traceability.py'
spec = importlib.util.spec_from_file_location('check_traceability', SCRIPT)
trace = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trace)


def write(root, name, data):
    path = root / name
    path.write_text(json.dumps(data), encoding='utf-8')
    return path


def test_uim_identity_messaging_scope_does_not_include_task_requirements(tmp_path):
    links = [(31, 'MSG'), *((number, 'TASK') for number in range(46, 51)), (55, 'SEC')]
    requirements = write(tmp_path, 'req.json', {'status': 'candidate', 'requirements': [
        dict(id=f'MVP-REQ-{number:03}', status='proposed', task_refs=[f'{scope}-{number}'], test_refs=[f'TC-{number}'])
        for number, scope in links
    ]})
    tasks = [write(tmp_path, f'{scope}-{number}.json',
                   dict(id=f'{scope}-{number}', requirement_refs=[f'MVP-REQ-{number:03}']))
             for number, scope in links]
    tests = write(tmp_path, 'test.json', {'test_cases': [
        dict(id=f'TC-{number}', requirement_refs=[f'MVP-REQ-{number:03}'], executable=False, expected=None)
        for number, _ in links
    ]})
    roadmap = tmp_path / 'roadmap.md'
    roadmap.write_text('| Identity and messaging | REQ031、046–050 |\n', encoding='utf-8')
    result = trace.check(requirements, tasks, tests, roadmap=roadmap,
                         scopes={1: ('MSG-', 'SEC-')}, requirement_prefix='MVP-REQ-')
    mismatches = [item['id'] for item in result['issues'] if item['kind'] == 'ROADMAP_SCOPE_MISMATCH']
    assert mismatches == [f'MVP-REQ-{number:03}' for number in range(46, 51)]
    assert result['counts']['TEST_WITHOUT_EXECUTABLE_ASSERTION'] == 7
    assert 'UNKNOWN_REQUIREMENT' not in result['counts']


def test_reports_missing_links_and_rejects_experiment_as_acceptance(tmp_path):
    reqs = write(tmp_path, 'requirements.json', {'status': 'candidate', 'requirements': [
        dict(id='REQ-001', status='proposed'),
        dict(id='REQ-002', status='approved'),
    ]})
    orphan = write(tmp_path, 'orphan.json', dict(id='TASK-1'))
    wrong = write(tmp_path, 'wrong.json', dict(id='TASK-2', requirement_refs=['REQ-999']))
    tests = write(tmp_path, 'tests.json', dict(test_cases=[]))
    goals = write(tmp_path, 'goals.json', {'Goal 1': ['REQ-001', 'REQ-999']})
    evidence = write(tmp_path, 'evidence.json', {'evidence': [
        dict(requirement_id='REQ-001', claim='formal_acceptance', kind='experiment', commit='a' * 40)
    ]})
    result = trace.check(reqs, [orphan, wrong], tests, goals=goals, evidence=evidence)
    assert result['counts'] == {
        'TASK_WITHOUT_REQUIREMENT_SOURCE': 1, 'UNKNOWN_REQUIREMENT': 2,
        'REQUIREMENT_WITHOUT_TASK': 2, 'REQUIREMENT_WITHOUT_TEST': 2,
        'CANDIDATE_REGISTRY_STATUS_CONFLICT': 1, 'CANDIDATE_CLAIMED_FORMAL': 1,
        'EXPERIMENT_OR_CI_CLAIMED_ACCEPTED': 1, 'FORMAL_EVIDENCE_INCOMPLETE': 1,
    }
    assert result['formal_acceptance'] == 'UNKNOWN_NOT_INFERRED'
