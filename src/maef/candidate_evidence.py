"""Read-only candidate evidence integrity, not approval or formal acceptance.
Adapted from UIM tools/m0/gates.py at ca23a05; no project policy embedded.
"""
import hashlib
import re
import stat
from pathlib import Path

VALID_COMMIT = re.compile(r'[0-9a-f]{40}')

def result(blocked):
    return {'decision': 'BLOCKED' if blocked else 'READY_FOR_INDEPENDENT_REVIEW',
            'blocked': blocked, 'formal_acceptance': False,
            'limitation': 'Artifact integrity and reviewer metadata only; no authentication or formal acceptance authority.'}

def text(v):
    return isinstance(v, str) and bool(v.strip())

def confined(root, relative):
    if not text(relative) or '\\' in relative or Path(relative).is_absolute() or any(p in ('', '.', '..') for p in relative.split('/')):
        raise ValueError('unsafe path')
    p = root
    for part in relative.split('/'):
        p = p / part
        if p.is_symlink(): raise ValueError('linked path')
    if not stat.S_ISREG(p.stat().st_mode): raise ValueError('not regular')
    return p

def evaluate(policy, evidence, root, commit):
    try:
        root = Path(root).resolve(strict=True)
        if not isinstance(policy, dict) or not isinstance(evidence, dict): return result(['input_structure'])
        required = []
        for group, key in [('gates', 'required_gates'), ('release_gates', 'release_gates')]:
            names = policy.get(key)
            if not isinstance(names, list) or (key == 'required_gates' and not names) or not all(text(n) for n in names) or len(names) != len(set(names)):
                return result(['policy_structure'])
            required.extend((group, n) for n in names)
        blocked = []
        if not isinstance(commit, str) or not VALID_COMMIT.fullmatch(commit) or evidence.get('candidate_commit') != commit:
            blocked.append('candidate_commit')
        for group, name in required:
            entries = evidence.get(group, {})
            entry = entries.get(name, {}) if isinstance(entries, dict) else {}
            ok = isinstance(entry, dict)
            if ok:
                artifacts = entry.get('artifacts')
                ok = (entry.get('status') == 'PASS' and entry.get('commit') == commit
                      and text(evidence.get('implementer')) and text(entry.get('reviewer'))
                      and entry['reviewer'] != evidence['implementer']
                      and isinstance(artifacts, list) and bool(artifacts))
                seen = set()
                for artifact in artifacts if isinstance(artifacts, list) else []:
                    try:
                        if not isinstance(artifact, dict): raise ValueError('artifact')
                        rel = artifact.get('path'); path = confined(root, rel)
                        if rel in seen: raise ValueError('duplicate artifact')
                        seen.add(rel)
                        ok = ok and hashlib.sha256(path.read_bytes()).hexdigest() == artifact.get('sha256')
                    except (OSError, ValueError, TypeError): ok = False
            if not ok: blocked.append(group + ':' + name)
        return result(blocked)
    except (OSError, TypeError, ValueError, RuntimeError):
        return result(['input_structure'])

