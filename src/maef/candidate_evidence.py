"""Read-only candidate evidence integrity, not approval or formal acceptance.
Deterministic candidate evidence checks; no consumer-project policy embedded.
"""
import hashlib
import re
import stat
from pathlib import Path

MAX_GATES = 256
MAX_ARTIFACTS = 256
MAX_ARTIFACT_BYTES = 16 * 1024 * 1024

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
        raw_root = Path(root)
        if raw_root.is_symlink(): return result(['input_structure'])
        root = raw_root.resolve(strict=True)
        if not root.is_dir(): return result(['input_structure'])
        if not isinstance(policy, dict) or not isinstance(evidence, dict): return result(['input_structure'])
        required = []
        for group, key in [('gates', 'required_gates'), ('release_gates', 'release_gates')]:
            names = policy.get(key)
            if not isinstance(names, list) or len(names) > MAX_GATES or (key == 'required_gates' and not names) or not all(text(n) for n in names) or len(names) != len(set(names)):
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
                      and isinstance(artifacts, list) and 0 < len(artifacts) <= MAX_ARTIFACTS)
                if isinstance(artifacts, list) and len(artifacts) > MAX_ARTIFACTS:
                    blocked.append(group + ':' + name)
                    continue
                seen = set()
                for artifact in artifacts if isinstance(artifacts, list) else []:
                    try:
                        if not isinstance(artifact, dict): raise ValueError('artifact')
                        rel = artifact.get('path'); path = confined(root, rel)
                        if rel in seen: raise ValueError('duplicate artifact')
                        seen.add(rel)
                        with path.open('rb') as stream:
                            content = stream.read(MAX_ARTIFACT_BYTES + 1)
                        ok = ok and len(content) <= MAX_ARTIFACT_BYTES and hashlib.sha256(content).hexdigest() == artifact.get('sha256')
                    except (OSError, ValueError, TypeError): ok = False
            if not ok: blocked.append(group + ':' + name)
        return result(blocked)
    except (OSError, TypeError, ValueError, RuntimeError):
        return result(['input_structure'])

