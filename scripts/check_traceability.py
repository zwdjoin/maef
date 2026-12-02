"""Read-only traceability review of explicitly selected project files.

The registry and task files supply the recorded links. Goal and roadmap scope
mappings are reviewer inputs, not a project approval or an inferred policy.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re

import yaml


def _load(path):
    content = yaml.safe_load(path.read_text(encoding='utf-8'))
    if not isinstance(content, dict):
        raise ValueError(f'Expected mapping in {path}')
    return content


def _index(records):
    index = {}
    for record, location in records:
        ident = record['id']
        if ident in index:
            raise ValueError(f'Duplicate identifier {ident} in {location}')
        index[ident] = record, location
    return index


def _roadmap_ids(line, prefix):
    # The full prefix works for individual IDs. Numeric ranges also support
    # common shortened REQ notation, with endpoints of the same width.
    head = rf'(?:{re.escape(prefix)}|REQ[- ]?)'
    ranges = rf'[0-9]+(?:[–—-](?:{head})?[0-9]+)?'
    for group in re.finditer(rf'(?<![\w-]){head}({ranges}(?:[/,，、]\s*{ranges})*)', line):
        for start, stop in re.findall(rf'([0-9]+)(?:[–—-](?:{head})?([0-9]+))?', group[1]):
            if not stop:
                yield prefix + start
            elif int(start) <= int(stop) <= int(start) + 1000:
                for number in range(int(start), int(stop) + 1):
                    yield prefix + str(number).zfill(len(start))
            else:
                raise ValueError(f'Invalid requirement range: {start}–{stop}')


def check(requirements, tasks, tests, *, goals=None, evidence=None, roadmap=None,
          scopes=None, requirement_prefix='REQ-'):
    issues = []

    def report(kind, ident, location, detail=None):
        issues.append(dict(kind=kind, id=ident, location=str(location), detail=detail))

    req_data = _load(requirements)
    reqs = _index((row, requirements) for row in req_data['requirements'])
    task_index = _index((_load(path), path) for path in tasks)
    test_index = _index((row, tests) for row in _load(tests)['test_cases'])
    tasks_for = {ident: set() for ident in reqs}
    tests_for = {ident: set() for ident in reqs}
    explicitly_candidate = str(req_data.get('status', '')).lower() == 'candidate'
    candidate = {ident for ident, (row, _) in reqs.items()
                 if str(row.get('status', '')).lower() in ('candidate', 'proposed')}

    for index, backlinks, role in ((task_index, tasks_for, 'TASK'), (test_index, tests_for, 'TEST')):
        for ident, (row, path) in index.items():
            refs = row.get('requirement_refs') or []
            if not refs and role == 'TASK' and not row.get('requirement_exemption'):
                report('TASK_WITHOUT_REQUIREMENT_SOURCE', ident, path, 'Check whether this is an engineering/support task.')
            for ref in refs:
                if ref in reqs:
                    backlinks[ref].add(ident)
                else:
                    report('UNKNOWN_REQUIREMENT', ref, path, ident)

    for ident, (row, path) in reqs.items():
        if explicitly_candidate and ident not in candidate:
            report('CANDIDATE_REGISTRY_STATUS_CONFLICT', ident, path, row.get('status'))
        for key, index, backlinks, label in (
            ('task_refs', task_index, tasks_for, 'TASK'), ('test_refs', test_index, tests_for, 'TEST'),
        ):
            refs = set(row.get(key) or [])
            if not (refs | backlinks[ident]):
                report(f'REQUIREMENT_WITHOUT_{label}', ident, path)
            for ref in sorted(refs - index.keys()):
                report(f'UNKNOWN_{label}', ref, path, ident)
            for ref in sorted((refs & index.keys()) ^ backlinks[ident]):
                report(f'{label}_LINK_MISMATCH', ref, path, ident)

    for ident, (row, path) in test_index.items():
        if row.get('executable') is not True or row.get('expected') in (None, '', [], {}):
            report('TEST_WITHOUT_EXECUTABLE_ASSERTION', ident, path)

    if goals is not None:
        for goal, requirement_ids in _load(goals).items():
            if not isinstance(requirement_ids, list):
                raise ValueError(f'Expected requirement list for goal {goal}')
            if not requirement_ids:
                report('GOAL_WITHOUT_REQUIREMENTS', goal, goals)
            for ident in requirement_ids:
                if ident not in reqs:
                    report('UNKNOWN_REQUIREMENT', ident, goals, goal)
    if roadmap is not None:
        lines = roadmap.read_text(encoding='utf-8').splitlines()
        for number, line in enumerate(lines, 1):
            for ident in dict.fromkeys(_roadmap_ids(line, requirement_prefix)):
                location = f'{roadmap}:{number}'
                if ident not in reqs:
                    report('UNKNOWN_REQUIREMENT', ident, location)
                    continue
                prefixes = (scopes or {}).get(number)
                if prefixes and not any(task.startswith(prefixes) for task in tasks_for[ident]):
                    report('ROADMAP_SCOPE_MISMATCH', ident, location, list(prefixes))
        for number in (scopes or {}):
            if number < 1 or number > len(lines) or not list(_roadmap_ids(lines[number - 1], requirement_prefix)):
                report('ROADMAP_SCOPE_WITHOUT_REQUIREMENTS', None, f'{roadmap}:{number}')

    if evidence is not None:
        for row in _load(evidence)['evidence']:
            ident = row['requirement_id']
            if ident not in reqs:
                report('UNKNOWN_REQUIREMENT', ident, evidence)
                continue
            if row.get('claim') != 'formal_acceptance':
                continue
            if ident in candidate:
                report('CANDIDATE_CLAIMED_FORMAL', ident, evidence)
            if row.get('kind') in ('experiment', 'ci'):
                report('EXPERIMENT_OR_CI_CLAIMED_ACCEPTED', ident, evidence)
            commit = row.get('commit')
            test = test_index.get(row.get('test_id'))
            if (not isinstance(commit, str) or not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', commit)
                    or not row.get('receipt') or row.get('kind') != 'formal'
                    or not test or row['test_id'] not in tests_for[ident]
                    or test[0].get('executable') is not True or test[0].get('expected') in (None, '', [], {})):
                report('FORMAL_EVIDENCE_INCOMPLETE', ident, evidence, 'Requires a linked executable test, commit and receipt.')

    status = 'ISSUES' if issues else ('INCOMPLETE' if goals is None or evidence is None else 'LINKS_CHECKED')
    return dict(status=status, issues=issues, counts=dict(Counter(item['kind'] for item in issues)),
                goals='CHECKED' if goals is not None else 'UNKNOWN',
                acceptance_evidence='STRUCTURE_ONLY' if evidence is not None else 'UNKNOWN',
                formal_acceptance='UNKNOWN_NOT_INFERRED')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--requirements', required=True, type=Path)
    parser.add_argument('--tasks', required=True, type=Path, nargs='+')
    parser.add_argument('--tests', required=True, type=Path)
    parser.add_argument('--goals', type=Path, help='Optional mapping from goal references to requirement IDs')
    parser.add_argument('--evidence', type=Path, help='Optional existing evidence mapped to checker field names')
    parser.add_argument('--roadmap', type=Path)
    parser.add_argument('--roadmap-scope', action='append', default=[], metavar='LINE=TASK_PREFIX,TASK_PREFIX')
    parser.add_argument('--requirement-prefix', default='REQ-')
    args = parser.parse_args(argv)
    try:
        scopes = {}
        for entry in args.roadmap_scope:
            line, prefixes = entry.split('=', 1)
            number = int(line)
            prefixes = tuple(prefix.strip() for prefix in prefixes.split(','))
            if not args.roadmap or number in scopes or number < 1 or not all(prefixes):
                raise ValueError('Roadmap scope needs a unique positive line and nonempty task prefixes')
            scopes[number] = prefixes
        result = check(args.requirements, args.tasks, args.tests, goals=args.goals,
                       evidence=args.evidence, roadmap=args.roadmap, scopes=scopes,
                       requirement_prefix=args.requirement_prefix)
        code = 1 if result['issues'] else 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError, yaml.YAMLError) as exc:
        result, code = dict(status='ERROR', error=str(exc)), 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
