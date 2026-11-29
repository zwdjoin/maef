"""Read-only source/wheel skill synchronization check; refresh is explicit.

Hashes detect stale delivery, not semantic review, identity or approval.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tomllib
import zipfile

SKILL = Path('skills/maef-native-development')
MANIFEST = SKILL / 'sync.json'
EXTENSIONS = {'.py', '.json', '.toml', '.md', '.yaml', '.yml'}
NOTICE = 'Digest synchronization only; review notes do not authenticate identity or semantic approval.'


def _digest(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f'Expected regular non-symlink file: {path}')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _files(root, directory, extensions=None):
    directory = root / directory
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError(f'Missing or linked directory: {directory}')
    result = {}
    for path in sorted(directory.rglob('*')):
        rel = path.relative_to(root)
        if '__pycache__' in rel.parts:
            continue
        if path.is_symlink():
            raise ValueError(f'Linked resource: {rel}')
        if path.is_file() and rel != MANIFEST and (extensions is None or path.suffix in extensions):
            result[rel.as_posix()] = _digest(path)
    return result


def snapshot(root):
    root = Path(root)
    version = tomllib.loads((root / 'pyproject.toml').read_text())['project']['version']
    if not isinstance(version, str) or not version.strip():
        raise ValueError('Missing framework version')
    runtime = _files(root, Path('src/maef'), EXTENSIONS)
    runtime.update(_files(root, Path('docs/contracts'), EXTENSIONS))
    for name in ('pyproject.toml', 'scripts/verify_skill_sync.py'):
        runtime[name] = _digest(root / name)
    skill = _files(root, SKILL)
    if (SKILL / 'SKILL.md').as_posix() not in skill:
        raise ValueError('Skill entrypoint missing')
    return dict(schema_version=1, framework_version=version,
                runtime_files=dict(sorted(runtime.items())), skill_files=skill)


def _object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'Duplicate key: {key}')
        obj[key] = value
    return obj


def refresh(root, note):
    if not isinstance(note, str) or not note.strip():
        raise ValueError('A nonempty review note is required')
    root = Path(root)
    current = snapshot(root)
    current['review_note'] = note.strip()
    target = root / MANIFEST
    if target.is_symlink():
        raise ValueError('Manifest must not be a symlink')
    target.write_text(json.dumps(current, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return dict(status='REFRESHED', exit_code=0, manifest=MANIFEST.as_posix(), notice=NOTICE)


def verify(root, wheel=None):
    root = Path(root)
    current = snapshot(root)
    target = root / MANIFEST
    _digest(target)
    recorded = json.loads(target.read_text(encoding='utf-8'), object_pairs_hook=_object)
    if (not isinstance(recorded, dict) or set(recorded) != set(current) | {'review_note'}
            or not isinstance(recorded.get('review_note'), str) or not recorded['review_note'].strip()):
        raise ValueError('Malformed synchronization manifest')
    issues = [field for field, value in current.items() if recorded.get(field) != value]
    if wheel is not None:
        expected = {name.removeprefix(SKILL.as_posix() + '/'): digest for name, digest in current['skill_files'].items()}
        expected['sync.json'] = _digest(target)
        actual = {}
        prefix = re.compile(r'^[^/]+\.data/data/share/maef/skills/maef-native-development/(.+)$')
        with zipfile.ZipFile(wheel) as archive:
            for entry in archive.infolist():
                match = prefix.fullmatch(entry.filename)
                if not match:
                    continue
                name = match[1]
                if name in actual:
                    issues.append('wheel_duplicate:' + name)
                actual[name] = hashlib.sha256(archive.read(entry)).hexdigest()
        if actual != expected:
            issues.append('wheel_skill_files')
    return dict(status='FAIL' if issues else 'PASS', exit_code=1 if issues else 0,
                issues=issues, framework_version=current['framework_version'], notice=NOTICE)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--refresh', action='store_true')
    parser.add_argument('--review-note')
    parser.add_argument('--wheel', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.refresh:
            if args.wheel:
                raise ValueError('--refresh cannot be combined with --wheel')
            result = refresh(args.root, args.review_note)
        else:
            if args.review_note is not None:
                raise ValueError('--review-note requires --refresh')
            result = verify(args.root, args.wheel)
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as exc:
        result = dict(status='ERROR', exit_code=2, error=str(exc), notice=NOTICE)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result['exit_code']


if __name__ == '__main__':
    raise SystemExit(main())
