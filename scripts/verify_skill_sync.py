"""Read-only source/wheel skill synchronization check; refresh is explicit.

Hashes detect stale delivery, not semantic review, identity or approval.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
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


def _git_bytes(directory, *args):
    env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    env.update(GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1')
    try:
        proc = subprocess.run(['git', '-c', 'protocol.allow=never', '-C', str(directory), *args],
                              env=env, capture_output=True, timeout=5)
        return proc.stdout if proc.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def _matches_blob(root, commit, path, digest):
    blob = _git_bytes(root, 'show', f'{commit}:{path}')
    return blob is not None and hashlib.sha256(blob).hexdigest() == digest


def _git_file_commit(path, digest):
    location = _git_bytes(path.parent, 'rev-parse', 'HEAD', '--show-prefix')
    if location:
        try:
            commit, prefix = location.decode().splitlines()
        except ValueError:
            return None
        if _matches_blob(path.parent, commit, prefix + path.name, digest):
            return commit
    return None


def _package_provenance(root, path, identity):
    version_file = path.with_name('MAEF_VERSION.json')
    if not version_file.exists():
        return
    identity['provenance_status'] = 'UNVERIFIED'
    try:
        _digest(version_file)
        version = json.loads(version_file.read_text(encoding='utf-8'), object_pairs_hook=_object)
        commit = version['git_commit']
        if not (isinstance(commit, str) and re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', commit)):
            return
        identity['declared_source_commit'] = commit
        sync_digest = identity.get('manifest_sha256')
        if (identity.get('skill_files_status') != 'MATCH' or
                version.get('sync_json_sha256') != sync_digest or
                version.get('maef_version') != identity['framework_version']):
            return
        identity['provenance_status'] = 'MANIFEST_MATCH'
        if (_matches_blob(root, commit, SKILL / 'SKILL.md', identity['sha256']) and
                _matches_blob(root, commit, MANIFEST, sync_digest)):
            identity.update(provenance_status='SOURCE_COMMIT_VERIFIED', source_commit=commit)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass


def _verify_skill_files(directory, recorded):
    hashes = {}
    issues = []
    root = directory.resolve()
    for name, digest in recorded.items():
        relative = Path(name.removeprefix(SKILL.as_posix() + '/'))
        if relative.is_absolute() or '..' in relative.parts or not relative.parts:
            raise ValueError(f'Invalid Skill manifest entry: {name}')
        target = directory / relative
        if (not target.resolve().is_relative_to(root) or relative.as_posix() in hashes):
            raise ValueError(f'Invalid or duplicate Skill path: {name}')
        try:
            current = _digest(target)
        except (OSError, ValueError):
            current = None
        hashes[relative.as_posix()] = current
        if current != digest or current is None:
            issues.append(relative.as_posix())
    return dict(skill_files_status='MISMATCH' if issues else 'MATCH',
                skill_file_sha256=hashes, skill_file_issues=issues)


def _skill_identity(path):
    if path is None:
        return dict(status='UNKNOWN', path=None, sha256=None, git_commit=None, framework_version=None)
    path = path.absolute()
    identity = dict(status='UNKNOWN', path=str(path), sha256=None, git_commit=None, framework_version=None)
    try:
        digest = _digest(path)
        identity.update(status='FILE_VERIFIED', sha256=digest, git_commit=_git_file_commit(path, digest))
        manifest = path.with_name('sync.json')
        identity['manifest_sha256'] = _digest(manifest)
        data = json.loads(manifest.read_text(encoding='utf-8'), object_pairs_hook=_object)
        files = data['skill_files']
        entries = [value for name, value in files.items() if name == 'SKILL.md' or name.endswith('/SKILL.md')]
        if entries == [digest]:
            identity.update(manifest_status='ENTRYPOINT_MATCH',
                            framework_version=data.get('framework_version'),
                            manifest_git_commit=_git_file_commit(manifest, identity['manifest_sha256']))
        else:
            identity['manifest_status'] = 'ENTRYPOINT_MISMATCH'
        if path.name == 'SKILL.md':
            identity.update(_verify_skill_files(path.parent, files))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        identity['manifest_status'] = 'UNKNOWN'
    return identity


def inspect_sources(root, *, project_skill=None, installed_skill=None, explicit_skill=None):
    sources = dict(upstream=_skill_identity(root / SKILL / 'SKILL.md'),
                   project=_skill_identity(project_skill),
                   installed=_skill_identity(installed_skill),
                   explicitly_read=_skill_identity(explicit_skill))
    upstream = sources['upstream']
    upstream_digest = upstream['sha256']
    for source in sources.values():
        digest = source['sha256']
        source['entrypoint_matches_upstream'] = digest == upstream_digest if digest and upstream_digest else None
        available = source.get('skill_file_sha256') is not None and upstream.get('skill_files_status') == 'MATCH'
        source['manifest_files_match_upstream'] = (
            source.get('skill_files_status') == 'MATCH' and
            source['skill_file_sha256'] == upstream['skill_file_sha256']
        ) if available else None
        if digest:
            _package_provenance(root, Path(source['path']), source)
    sources['host_discovered'] = dict(status='UNKNOWN', reason='No host discovery metadata was provided.')
    sources['host_loaded'] = dict(
        status='UNKNOWN', path=None, sha256=None, git_commit=None, framework_version=None,
        reason='This verifier has no host-provided observation of the Skill loaded in the active session.',
    )
    return dict(status='INSPECTED' if upstream_digest else 'UNKNOWN', exit_code=0 if upstream_digest else 1,
                sources=sources, notice=NOTICE)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--refresh', action='store_true')
    parser.add_argument('--review-note')
    parser.add_argument('--wheel', type=Path)
    parser.add_argument('--inspect', action='store_true', help='Report distinct file sources and unknown host loading')
    parser.add_argument('--project-skill', type=Path)
    parser.add_argument('--installed-skill', type=Path)
    parser.add_argument('--explicit-skill', type=Path, help='File containing the explicitly read Skill text')
    args = parser.parse_args(argv)
    try:
        source_paths = dict(project_skill=args.project_skill, installed_skill=args.installed_skill,
                            explicit_skill=args.explicit_skill)
        if args.inspect:
            if args.refresh or args.wheel or args.review_note is not None:
                raise ValueError('--inspect is a separate read-only operation')
            result = inspect_sources(args.root, **source_paths)
        elif any(source_paths.values()):
            raise ValueError('Source paths require --inspect')
        elif args.refresh:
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
