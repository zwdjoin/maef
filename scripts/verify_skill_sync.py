"""Read-only source/wheel skill synchronization check; refresh is explicit.

Hashes detect stale delivery, not semantic review, identity or approval.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import stat
import subprocess
import tomllib
import zipfile
from datetime import datetime, timezone
from pathlib import Path

SKILL = Path('skills/maef-native-development')
MANIFEST = SKILL / 'sync.json'
CLOUD_SKILL = Path('skills/develop-cloud-environment')
CLOUD_MANIFEST = CLOUD_SKILL / 'sync.json'
MAEF_040_RELEASE_BASE_COMMIT = '57f1f8ec06a44bd956fa441a9dcbeb434876ed69'
MAEF_050_RELEASE_BASE_COMMIT = '42a8b55faa505d33fc21bb4806f9af3c0964b25c'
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
        if path.is_file() and rel not in {MANIFEST, CLOUD_MANIFEST} and (extensions is None or path.suffix in extensions):
            result[rel.as_posix()] = _digest(path)
    return result


def snapshot(root):
    root = Path(root)
    version = tomllib.loads((root / 'pyproject.toml').read_text())['project']['version']
    if not isinstance(version, str) or not version.strip():
        raise ValueError('Missing framework version')
    init_tree = ast.parse((root / 'src/maef/__init__.py').read_text(encoding='utf-8'))
    runtime_versions = [
        ast.literal_eval(node.value)
        for node in init_tree.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == '__version__' for target in node.targets)
    ]
    if runtime_versions != [version]:
        raise ValueError('pyproject.toml project.version must match src/maef/__init__.py __version__')
    runtime = _files(root, Path('src/maef'), EXTENSIONS)
    runtime.update(_files(root, Path('docs/contracts'), EXTENSIONS))
    for name in ('pyproject.toml', 'scripts/verify_skill_sync.py', 'scripts/package_skill_plugin.py'):
        runtime[name] = _digest(root / name)
    skill = _files(root, SKILL)
    if (SKILL / 'SKILL.md').as_posix() not in skill:
        raise ValueError('Native Skill entrypoint missing')
    cloud_skill = _files(root, CLOUD_SKILL)
    if (CLOUD_SKILL / 'SKILL.md').as_posix() not in cloud_skill:
        raise ValueError('Cloud environment Skill entrypoint missing')
    return dict(schema_version=1, framework_version=version,
                runtime_files=dict(sorted(runtime.items())), skill_files=skill,
                cloud_skill_files=cloud_skill)


def _git_text(root, *args):
    result = _git_bytes(root, *args)
    return result.decode('utf-8').strip() if result is not None else None


def _version_at(root, commit):
    raw = _git_bytes(root, 'show', f'{commit}:pyproject.toml')
    if raw is None:
        raise ValueError(f'Cannot read pyproject.toml at commit {commit}')
    version = tomllib.loads(raw.decode('utf-8'))['project']['version']
    if not isinstance(version, str):
        raise ValueError(f'Invalid project version at commit {commit}')
    return version


def version_transition(root, base_ref, head_ref):
    """Validate the one-patch-per-changed-PR rule against immutable Git commits."""
    root = Path(root)
    base = _git_text(root, 'rev-parse', '--verify', '--end-of-options', f'{base_ref}^{{commit}}')
    head = _git_text(root, 'rev-parse', '--verify', '--end-of-options', f'{head_ref}^{{commit}}')
    if base is None or head is None:
        raise ValueError('Base and head must resolve to available Git commits')
    changed = _git_text(root, 'diff', '--name-only', f'{base}...{head}')
    if changed is None:
        raise ValueError('Base and head must have a common ancestor')
    files = [line for line in changed.splitlines() if line]
    base_version = _version_at(root, base)
    head_version = _version_at(root, head)
    if not files:
        return dict(status='PASS', exit_code=0, mode='version_transition',
                    base_commit=base, head_commit=head, base_version=base_version,
                    head_version=head_version, changed_files=[], rule='No repository file changes; no bump required.')

    # One-time exact transitions explicitly authorized by project decisions.
    # These tuples do not permit future minor bumps.
    if (base_version, head_version) == ('0.1.0', '0.2.0'):
        return dict(status='PASS', exit_code=0, mode='version_transition',
                    base_commit=base, head_commit=head, base_version=base_version,
                    head_version=head_version, changed_files=files,
                    rule='Authorized initial baseline transition for Issue #65.')

    if (base == MAEF_040_RELEASE_BASE_COMMIT
            and (base_version, head_version) == ('0.3.30', '0.4.0')):
        return {'status': 'PASS', 'exit_code': 0, 'mode': 'version_transition',
                'base_commit': base, 'head_commit': head, 'base_version': base_version,
                'head_version': head_version, 'changed_files': files,
                'rule': 'Authorized MAEF 0.4.0 release-candidate transition from the pinned 0.3.30 main baseline.'}

    if (base == MAEF_050_RELEASE_BASE_COMMIT
            and (base_version, head_version) == ('0.4.2', '0.5.0')):
        return {'status': 'PASS', 'exit_code': 0, 'mode': 'version_transition',
                'base_commit': base, 'head_commit': head, 'base_version': base_version,
                'head_version': head_version, 'changed_files': files,
                'rule': 'Authorized MAEF 0.5.0 release from the pinned 0.4.2 main baseline.'}

    version_pattern = re.compile(r'^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$')
    base_parts = version_pattern.fullmatch(base_version)
    head_parts = version_pattern.fullmatch(head_version)
    if not base_parts or not head_parts:
        raise ValueError('Automatic patch policy requires numeric MAJOR.MINOR.PATCH versions')
    base_numbers = tuple(map(int, base_parts.groups()))
    head_numbers = tuple(map(int, head_parts.groups()))
    if base_numbers == (0, 2, 7) and head_numbers == (0, 3, 0):
        return dict(status='PASS', exit_code=0, mode='version_transition',
                    base_commit=base, head_commit=head, base_version=base_version,
                    head_version=head_version, changed_files=files,
                    rule='Authorized one-time 0.2.7 to 0.3.0 transition from Issue #73 comment 7451420533.')
    if head_numbers[:2] != base_numbers[:2] or head_numbers[2] != base_numbers[2] + 1:
        return dict(status='FAIL', exit_code=1, mode='version_transition',
                    base_commit=base, head_commit=head, base_version=base_version,
                    head_version=head_version, changed_files=files,
                    rule='Every PR with file changes must increment PATCH exactly once; MAJOR/MINOR changes need separate approval.')
    return dict(status='PASS', exit_code=0, mode='version_transition',
                base_commit=base, head_commit=head, base_version=base_version,
                head_version=head_version, changed_files=files,
                rule='Changed PR increments PATCH exactly once, independent of commit count.')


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
    cloud_target = root / CLOUD_MANIFEST
    if target.is_symlink() or cloud_target.is_symlink():
        raise ValueError('Skill manifests must not be symlinks')
    target.write_text(json.dumps(current, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    cloud_manifest = dict(schema_version=1, framework_version=current['framework_version'],
                          skill_files={name.removeprefix(CLOUD_SKILL.as_posix() + '/'): digest
                                       for name, digest in current['cloud_skill_files'].items()},
                          review_note=note.strip())
    cloud_target.write_text(json.dumps(cloud_manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return dict(status='REFRESHED', exit_code=0, manifest=MANIFEST.as_posix(),
                additional_manifests=[CLOUD_MANIFEST.as_posix()], notice=NOTICE)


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
    cloud_target = root / CLOUD_MANIFEST
    _digest(cloud_target)
    cloud_recorded = json.loads(cloud_target.read_text(encoding='utf-8'), object_pairs_hook=_object)
    expected_cloud = {name.removeprefix(CLOUD_SKILL.as_posix() + '/'): digest
                      for name, digest in current['cloud_skill_files'].items()}
    if (not isinstance(cloud_recorded, dict)
            or set(cloud_recorded) != {'schema_version', 'framework_version', 'skill_files', 'review_note'}
            or cloud_recorded.get('schema_version') != 1
            or cloud_recorded.get('framework_version') != current['framework_version']
            or cloud_recorded.get('skill_files') != expected_cloud
            or not isinstance(cloud_recorded.get('review_note'), str)
            or not cloud_recorded['review_note'].strip()):
        issues.append('cloud_skill_manifest')
    if wheel is not None:
        with zipfile.ZipFile(wheel) as archive:
            for skill_dir, file_map, manifest_path in (
                (SKILL, current['skill_files'], target),
                (CLOUD_SKILL, current['cloud_skill_files'], cloud_target),
            ):
                expected = {name.removeprefix(skill_dir.as_posix() + '/'): digest
                            for name, digest in file_map.items()}
                expected['sync.json'] = _digest(manifest_path)
                actual = {}
                prefix = re.compile(
                    rf'^[^/]+\.data/data/share/maef/skills/{re.escape(skill_dir.name)}/(.+)
                for entry in archive.infolist():
                    match = prefix.fullmatch(entry.filename)
                    if not match:
                        continue
                    name = match[1]
                    if name in actual:
                        issues.append(f'wheel_duplicate:{skill_dir.name}/' + name)
                    actual[name] = hashlib.sha256(archive.read(entry)).hexdigest()
                if actual != expected:
                    issues.append(f'wheel_skill_files:{skill_dir.name}')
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
        skill_root = Path(path.parent)
        source_path = version.get('skill_path', SKILL.as_posix())
        source_root = Path(source_path)
        if source_root.is_absolute() or '..' in source_root.parts:
            return
        source_skill = source_root / 'SKILL.md'
        source_manifest = source_root / 'sync.json'
        if (_matches_blob(root, commit, source_skill, identity['sha256']) and
                _matches_blob(root, commit, source_manifest, sync_digest)):
            identity.update(provenance_status='SOURCE_COMMIT_VERIFIED', source_commit=commit)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass


def _verify_skill_files(directory, recorded):
    hashes = {}
    issues = []
    root = directory.resolve()
    expected = set()
    for name, digest in recorded.items():
        relative = Path(name.removeprefix(SKILL.as_posix() + '/'))
        if relative.is_absolute() or '..' in relative.parts or not relative.parts:
            raise ValueError(f'Invalid Skill manifest entry: {name}')
        target = directory / relative
        expected.add(relative.as_posix())
        if (not target.resolve().is_relative_to(root) or relative.as_posix() in hashes):
            raise ValueError(f'Invalid or duplicate Skill path: {name}')
        try:
            current = _digest(target)
        except (OSError, ValueError):
            current = None
        hashes[relative.as_posix()] = current
        if current != digest or current is None:
            issues.append(relative.as_posix())
    actual = set()
    for path in directory.rglob('*'):
        rel = path.relative_to(directory).as_posix()
        if '__pycache__' in path.parts:
            continue
        if path.is_symlink():
            issues.append('linked:' + rel)
            continue
        # These two files are distribution metadata: sync.json cannot hash itself,
        # and MAEF_VERSION.json binds the sync digest, so hashing either from
        # inside sync.json would create a recursive manifest.
        if path.is_file() and rel not in {'sync.json', 'MAEF_VERSION.json'}:
            actual.add(rel)
            if rel not in expected:
                issues.append('unlisted:' + rel)
    return dict(skill_files_status='MISMATCH' if issues else 'MATCH',
                skill_file_sha256=hashes, skill_file_issues=sorted(set(issues)),
                skill_file_count=len(actual))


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


def _package_audit(root, target, package, display_path):
    path = Path(package).expanduser()
    result = dict(path=display_path(path), package_sha256=None, package_type='UNKNOWN', built='UNKNOWN',
                  version=None, source_commit=None, files={}, issues=[])
    try:
        result['package_sha256'] = _digest(path)
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            candidates = (
                ('maef-native-development/', SKILL, target.get('skill_files', {}),
                 target.get('sync_manifest_sha256')),
                ('skills/maef-native-development/', SKILL, target.get('skill_files', {}),
                 target.get('sync_manifest_sha256')),
                ('develop-cloud-environment/', CLOUD_SKILL, target.get('cloud_skill_files', {}),
                 target.get('cloud_sync_manifest_sha256')),
                ('skills/develop-cloud-environment/', CLOUD_SKILL, target.get('cloud_skill_files', {}),
                 target.get('cloud_sync_manifest_sha256')),
            )
            matches = [item for item in candidates if any(n.startswith(item[0]) for n in names)]
            if len(matches) != 1:
                raise ValueError('Skill package layout missing or ambiguous')
            prefix, skill_dir, skill_files, sync_digest = matches[0]
            if not skill_files or not sync_digest:
                raise ValueError('Skill source manifest unavailable for package audit')
            result['package_type'] = 'plugin-zip' if prefix.startswith('skills/') else 'skill-zip'
            actual = {}
            for info in archive.infolist():
                if info.is_dir():
                    continue
                archive_path = Path(info.filename)
                if not info.filename or '..' in archive_path.parts or archive_path.is_absolute():
                    raise ValueError('unsafe package path')
                mode = info.external_attr >> 16
                if stat.S_ISLNK(mode):
                    raise ValueError('symlink resource in package')
                if info.filename in actual:
                    raise ValueError('duplicate package path: ' + info.filename)
                raw = archive.read(info)
                actual[info.filename] = dict(size=len(raw), sha256=hashlib.sha256(raw).hexdigest())

            expected = {}
            for name, digest in skill_files.items():
                relative = name.removeprefix(skill_dir.as_posix() + '/')
                source_file = root / skill_dir / relative
                expected[prefix + relative] = dict(size=source_file.stat().st_size, sha256=digest)
            manifest_path = root / skill_dir / 'sync.json'
            expected[prefix + 'sync.json'] = dict(size=manifest_path.stat().st_size, sha256=sync_digest)
            version_file_name = prefix + 'MAEF_VERSION.json'
            version_raw = archive.read(version_file_name)
            version_file_digest = dict(size=len(version_raw), sha256=hashlib.sha256(version_raw).hexdigest())
            version_entry = json.loads(version_raw, object_pairs_hook=_object)
            result['version'] = version_entry.get('maef_version')
            result['source_commit'] = version_entry.get('git_commit')
            result['version_metadata'] = version_entry
            result['metadata_files'] = {version_file_name: version_file_digest}
            expected[version_file_name] = version_file_digest

            plugin_issue = False
            plugin_manifest = next((n for n in ('plugin.json', '.codex-plugin/plugin.json') if n in names), None)
            if result['package_type'] == 'plugin-zip' and plugin_manifest is None:
                plugin_issue = True
                result['issues'].append('plugin.json: required manifest missing')
            if plugin_manifest:
                raw = archive.read(plugin_manifest)
                result['metadata_files'][plugin_manifest] = dict(size=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                plugin_data = json.loads(raw, object_pairs_hook=_object)
                if (not isinstance(plugin_data, dict) or plugin_data.get('name') != 'maef'
                        or not isinstance(plugin_data.get('version'), str)
                        or plugin_data.get('version') != version_entry.get('plugin_version')):
                    plugin_issue = True
                expected[plugin_manifest] = result['metadata_files'][plugin_manifest]

            metadata_ok = (
                version_entry.get('sync_json_sha256') == sync_digest
                and version_entry.get('maef_version') == target['maef_version']
                and version_entry.get('skill_path', skill_dir.as_posix()) == skill_dir.as_posix()
                and isinstance(version_entry.get('git_commit'), str)
                and re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', version_entry['git_commit']) is not None
            )
            result['files'] = actual
            result['issues'].extend(sorted(set(expected) ^ set(actual)) + [
                name for name in set(expected) & set(actual) if expected[name] != actual[name]])
            if not metadata_ok:
                result['issues'].append(version_file_name)
            if plugin_issue:
                result['issues'].append(plugin_manifest)
            if metadata_ok and not result['issues']:
                commit = version_entry['git_commit']
                source_files_match = all(
                    _matches_blob(root, commit, skill_dir / name.removeprefix(skill_dir.as_posix() + '/'),
                                  hashlib.sha256(archive.read(prefix + name.removeprefix(skill_dir.as_posix() + '/'))).hexdigest())
                    for name in skill_files
                )
                sync_matches = _matches_blob(root, commit, skill_dir / 'sync.json', sync_digest)
                result['provenance_status'] = 'SOURCE_COMMIT_VERIFIED' if source_files_match and sync_matches else 'UNVERIFIED'
            else:
                result['provenance_status'] = 'UNVERIFIED'
            result['built'] = 'BUILT' if not result['issues'] else 'STALE'
    except (OSError, ValueError, KeyError, TypeError, AttributeError, zipfile.BadZipFile) as exc:
        result['issues'].append(f'{type(exc).__name__}: {exc}')
        result['built'] = 'STALE'
    return result


def distribution_audit(root, scan_dirs=(), *, packages=(), loaded_path=None, loaded_evidence=None,
                       discovered_paths=(), discovery_evidence=None, registry_file=None, redact_paths=True):
    """Read-only inventory. Filesystem observations never imply host lifecycle state."""
    root = Path(root).resolve()
    target = _skill_identity(root / SKILL / 'SKILL.md')
    cloud_target = _skill_identity(root / CLOUD_SKILL / 'SKILL.md')
    target_commit = _git_text(root, 'rev-parse', 'HEAD')
    scans, copies, issues = [], [], []
    seen_paths = set()
    home = Path.home().resolve()

    def display(path):
        value = str(path)
        if redact_paths:
            try: value = '~/' + str(path.resolve().relative_to(home))
            except (ValueError, OSError): pass
        return value

    def add_copy(skill_file, host, channel, scope_root):
        full = skill_file.parent.resolve()
        if scope_root and not full.is_relative_to(scope_root.resolve()):
            issues.append(dict(path=display(skill_file), reason='path escaped scan root'))
            return
        resolved_skill = skill_file.resolve()
        if resolved_skill in seen_paths: return
        seen_paths.add(resolved_skill)
        identity = _skill_identity(skill_file)
        version_file = skill_file.parent / 'MAEF_VERSION.json'
        version_meta = {}
        version_metadata_valid = True
        if version_file.is_file() and not version_file.is_symlink():
            try:
                version_meta = json.loads(version_file.read_text(encoding='utf-8'), object_pairs_hook=_object)
                if not isinstance(version_meta, dict):
                    raise ValueError('version metadata must be a JSON object')
            except (OSError, ValueError) as exc:
                version_metadata_valid = False
                version_meta = {}
                issues.append(dict(path=display(version_file), reason=f'version metadata invalid: {exc}'))
        version = ((version_meta.get('maef_version') or identity.get('framework_version'))
                   if version_metadata_valid else None)
        source_commit = identity.get('source_commit') or version_meta.get('git_commit') or identity.get('git_commit')
        files = identity.get('skill_file_sha256') or {}
        matches = (version == target.get('framework_version') and
                   identity.get('skill_files_status') == 'MATCH' and
                   files == target.get('skill_file_sha256'))
        loaded_match = bool(loaded_path and Path(loaded_path).resolve() in (skill_file.resolve(), skill_file.parent.resolve()))
        loaded = loaded_match and bool(loaded_evidence)
        discovered_match = any(Path(p).expanduser().resolve() in (skill_file.resolve(), skill_file.parent.resolve())
                         for p in discovered_paths)
        discovered = discovered_match and bool(discovery_evidence)
        metadata_files = {}
        for metadata_name in ('sync.json', 'MAEF_VERSION.json'):
            metadata_path = skill_file.parent / metadata_name
            try:
                metadata_files[metadata_name] = dict(size=metadata_path.stat().st_size,
                    sha256=_digest(metadata_path)) if metadata_path.is_file() else None
            except (OSError, ValueError): metadata_files[metadata_name] = None
        file_sizes = {}
        for name in files:
            try:
                target_file = skill_file.parent / name
                file_sizes[name] = target_file.stat().st_size if target_file.is_file() and not target_file.is_symlink() else None
            except OSError as exc:
                file_sizes[name] = None
                issues.append(dict(path=display(skill_file.parent / name), reason=f'{type(exc).__name__}: {exc}'))
        copies.append(dict(host=host, channel=channel, path=display(skill_file.parent),
            built='UNKNOWN', installation='UNKNOWN',
            presence='PRESENT', version=version, source_commit=source_commit,
            declared_source_commit=version_meta.get('git_commit'),
            provenance_status=identity.get('provenance_status', 'UNVERIFIED'),
            source_commit_matches_target=(source_commit == target_commit if source_commit and target_commit else None),
            files=files, file_sizes=file_sizes,
            metadata_files=metadata_files,
            file_count=identity.get('skill_file_count', len(files)),
            integrity=identity.get('skill_files_status', 'UNKNOWN'),
            version_consistency=('UNKNOWN' if not version_metadata_valid else
                'MATCH' if matches else ('STALE' if identity.get('status') != 'UNKNOWN' else 'UNKNOWN')),
            registration='UNKNOWN', enabled='UNKNOWN',
            discovery='DISCOVERED' if discovered else 'UNKNOWN',
            loaded=('LOADED' if loaded else ('NOT_VERIFIED' if loaded_match or loaded_path else 'UNKNOWN')),
            evidence=dict(filesystem='read-only scan', registration='no supported registry observation',
                          enabled='no supported registry observation', discovery=('explicit host discovery observation' if discovered else 'filesystem path is only a candidate; host discovery not proven'),
                          discovery_evidence=discovery_evidence if discovered else None,
                          loaded=(loaded_evidence if loaded else ('path supplied without evidence' if loaded_path else 'no host load observation'))),
            diagnostics=[], _path=str(skill_file.parent)))

    for scan in scan_dirs:
        path = Path(scan).expanduser()
        entry = dict(path=display(path), status='SCANNED', reason=None)
        if path.is_symlink():
            entry.update(status='ERROR', reason='scan root is a symlink'); scans.append(entry)
            issues.append(dict(path=display(path), reason=entry['reason'])); continue
        if not path.exists():
            entry.update(status='MISSING', reason='directory does not exist'); scans.append(entry); continue
        if not path.is_dir():
            entry.update(status='ERROR', reason='scan path is not a directory'); scans.append(entry); continue
        scope = path.resolve()
        found = 0
        try:
            def walk_error(exc):
                issues.append(dict(path=display(getattr(exc, 'filename', path)),
                                   reason=f'{type(exc).__name__}: {exc}'))
                entry.update(status='INCOMPLETE', reason='one or more directories were unreadable')
            for current, dirs, files in os.walk(path, followlinks=False, onerror=walk_error):
                current_path = Path(current)
                linked_dirs = [d for d in dirs if (current_path / d).is_symlink()]
                for name in linked_dirs:
                    issues.append(dict(path=display(current_path / name), reason='linked directory not followed'))
                dirs[:] = sorted(d for d in dirs if d not in linked_dirs)
                for name in files:
                    if name != 'SKILL.md': continue
                    candidate = current_path / name
                    if candidate.parent.name not in {SKILL.name, CLOUD_SKILL.name}: continue
                    if candidate.is_symlink() or not candidate.resolve().is_relative_to(scope):
                        issues.append(dict(path=display(candidate), reason='symlink or path escape rejected')); continue
                    if candidate.is_file():
                        found += 1
                        rel = candidate.relative_to(path).parts
                        absolute_parts = candidate.resolve().parts
                        channel = 'plugin-cache' if 'plugins' in absolute_parts and 'cache' in absolute_parts else ('project-skill' if '.agents' in rel or '.codex' in rel else 'user-skill')
                        add_copy(candidate, 'Codex', channel, scope)
        except OSError as exc:
            entry.update(status='INCOMPLETE', reason=f'{type(exc).__name__}: {exc}')
        entry['candidates_found'] = found
        scans.append(entry)
    by_host = {}
    for copy in copies: by_host.setdefault(copy['host'], []).append(copy)
    for items in by_host.values():
        duplicate = len(items) > 1
        behavior_sets = {json.dumps(c['files'], sort_keys=True) for c in items}
        for item in items:
            if duplicate: item['diagnostics'].append('DUPLICATE')
            if duplicate and len(behavior_sets) > 1: item['diagnostics'].append('CONFLICT')
            if item['version_consistency'] == 'STALE': item['diagnostics'].append('STALE')
            if item['version_consistency'] == 'UNKNOWN': item['diagnostics'].append('UNKNOWN')
            if item['version_consistency'] == 'MATCH' and item['integrity'] == 'MATCH': item['diagnostics'].append('CONFIRMED')
    for item in copies:
        if item['integrity'] == 'MISMATCH': item['diagnostics'].append('CONFLICT')
    if issues or any(s['status'] in ('MISSING','ERROR','INCOMPLETE') for s in scans):
        issues.append(dict(reason='one or more scan roots were incomplete or contained rejected paths'))
    registry_observation = dict(status='UNKNOWN', source=None, reason='no registry file supplied')
    if registry_file:
        registry_path = Path(registry_file).expanduser()
        try:
            if registry_path.is_symlink(): raise ValueError('registry file must not be a symlink')
            registry = json.loads(registry_path.read_text(encoding='utf-8'), object_pairs_hook=_object)
            installed = registry.get('installed') if isinstance(registry, dict) else None
            if not isinstance(installed, list): raise ValueError('registry must contain an installed array')
            registry_observation = dict(status='READ', source=display(registry_path), reason=None,
                                        scope='Only entries present in this supplied snapshot are observable; absence does not prove unregistered.')
            for copy in copies:
                if copy['channel'] != 'plugin-cache': continue
                version_root = (Path(copy['_path']).resolve()) if '_path' in copy else None
                match = next((entry for entry in installed if isinstance(entry, dict) and
                              entry.get('name') == 'maef' and entry.get('source', {}).get('path') and
                              version_root and Path(entry['source']['path']).resolve() == version_root.parents[1]), None)
                if match:
                    copy['registration'] = 'REGISTERED'
                    copy['enabled'] = ('ENABLED' if match.get('enabled') is True else
                                       'DISABLED' if match.get('enabled') is False else 'UNKNOWN')
                    copy['evidence']['registration'] = display(registry_path)
                    copy['evidence']['enabled'] = display(registry_path)
                else:
                    copy['evidence']['registration'] = 'No matching entry in supplied snapshot; broader/other-host registration remains UNKNOWN.'
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            registry_observation = dict(status='UNKNOWN', source=display(registry_path), reason=f'{type(exc).__name__}: {exc}')
    for copy in copies: copy.pop('_path', None)
    target_report=dict(maef_version=target.get('framework_version'), source_commit=target_commit,
                       sync_manifest_sha256=target.get('manifest_sha256'), skill_files=target.get('skill_file_sha256',{}),
                       cloud_sync_manifest_sha256=cloud_target.get('manifest_sha256'),
                       cloud_skill_files=cloud_target.get('skill_file_sha256',{}))
    target_report['packages'] = [_package_audit(root, target_report, p, display) for p in packages]
    target_report['built'] = 'BUILT' if any(p['built'] == 'BUILT' for p in target_report['packages']) else ('STALE' if packages else 'UNKNOWN')
    return dict(schema_version=1, scanned_at=datetime.now(timezone.utc).isoformat(),
        target=target_report,
        registry=registry_observation,
        scans=scans, copies=copies, diagnostics=sorted({d for c in copies for d in c['diagnostics']} | ({'UNKNOWN'} if issues else set())),
    unknowns=issues + ([dict(reason='built package state was not supplied to this audit')] if not packages else [] ) + [
                           dict(reason='installation state is not proven by filesystem presence'),
                           dict(reason='ChatGPT managed plugin state is not observable from local Codex files'),
                           dict(reason=registry_observation['reason'] or 'registry state observed only from supplied snapshot; host freshness not verified'),
                           dict(reason='actual host selection priority is not observable')],
        status='INCOMPLETE' if issues else 'INSPECTED', exit_code=0,
        notice='Filesystem presence, discovery candidate and explicit loaded observation are separate facts; no install or host setting is changed.')


def _format_audit(report, output_format):
    if output_format == 'json': return json.dumps(report, ensure_ascii=False, indent=2)
    lines = [f"MAEF Skill 分发诊断：{report['status']}",
             f"目标版本：{report['target']['maef_version']}；源码提交：{report['target']['source_commit'] or 'UNKNOWN'}；构建={report['target']['built']}"]
    lines.extend(f"目标文件 {name}: {digest}" for name, digest in sorted(report['target']['skill_files'].items()))
    for package in report['target']['packages']:
        lines.append(f"包 {package['path']}: {package['package_type']} {package['version'] or 'UNKNOWN'}, built={package['built']}, sha256={package['package_sha256'] or 'UNKNOWN'}, source={package['source_commit'] or 'UNKNOWN'}")
    for scan in report['scans']:
        lines.append(f"扫描 {scan['path']}: {scan['status']}（候选 {scan.get('candidates_found', 0)}）{': ' + scan['reason'] if scan.get('reason') else ''}")
    for copy in report['copies']:
        lines.append(f"副本 {copy['path']}: v{copy['version'] or 'UNKNOWN'}, source={copy['source_commit'] or 'UNKNOWN'}, provenance={copy['provenance_status']}, files={copy['file_count']}, integrity={copy['integrity']}, version={copy['version_consistency']}, installed={copy['installation']}, registered={copy['registration']}, enabled={copy['enabled']}, discovered={copy['discovery']}, loaded={copy['loaded']}, diagnostics={','.join(copy['diagnostics']) or 'CONFIRMED'}")
        lines.append(f"  状态证据: registration={copy['evidence']['registration']}; enabled={copy['evidence']['enabled']}; discovery={copy['evidence']['discovery']}; loaded={copy['evidence']['loaded']}")
        for name, metadata in sorted(copy['metadata_files'].items()):
            lines.append(f"  元数据 {name}: {metadata['size'] if metadata else 'MISSING'} bytes; {metadata['sha256'] if metadata else 'MISSING'}")
        for name, digest in sorted(copy['files'].items()):
            lines.append(f"  {name} ({copy['file_sizes'].get(name, 'UNKNOWN')} bytes): {digest or 'MISSING'}")
    for item in report['unknowns']: lines.append('UNKNOWN: ' + item['reason'])
    lines.append('注册快照: ' + report['registry']['status'] + (f" ({report['registry']['source']})" if report['registry'].get('source') else ''))
    if report['registry'].get('scope'): lines.append('注册快照范围: ' + report['registry']['scope'])
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--refresh', action='store_true')
    parser.add_argument('--review-note')
    parser.add_argument('--wheel', type=Path)
    parser.add_argument('--check-version-transition', action='store_true')
    parser.add_argument('--base-ref', help='Base commit/ref for PR version policy validation')
    parser.add_argument('--head-ref', help='Head commit/ref for PR version policy validation')
    parser.add_argument('--inspect', action='store_true', help='Report distinct file sources and unknown host loading')
    parser.add_argument('--project-skill', type=Path)
    parser.add_argument('--installed-skill', type=Path)
    parser.add_argument('--explicit-skill', type=Path, help='File containing the explicitly read Skill text')
    parser.add_argument('--distribution-audit', action='store_true', help='Read-only scan explicit Skill directories')
    parser.add_argument('--scan-dir', action='append', type=Path, default=[])
    parser.add_argument('--package', action='append', type=Path, default=[], help='Skill or Plugin ZIP to compare with source')
    parser.add_argument('--loaded-path', type=Path, help='Path reported by an actual host session; omit when unobserved')
    parser.add_argument('--loaded-evidence', help='Session/provenance evidence for --loaded-path')
    parser.add_argument('--discovered-path', action='append', type=Path, default=[], help='Path explicitly reported as discovered by host')
    parser.add_argument('--discovery-evidence', help='Host observation supporting --discovered-path')
    parser.add_argument('--registry-file', type=Path, help='Read-only JSON snapshot from a supported plugin registry query')
    parser.add_argument('--format', choices=['json','text'], default='json')
    args = parser.parse_args(argv)
    try:
        source_paths = dict(project_skill=args.project_skill, installed_skill=args.installed_skill,
                            explicit_skill=args.explicit_skill)
        if args.distribution_audit:
            if args.refresh or args.wheel or args.inspect or args.check_version_transition or args.review_note is not None or any(source_paths.values()):
                raise ValueError('--distribution-audit is a separate read-only operation')
            result = distribution_audit(args.root, args.scan_dir, packages=args.package, loaded_path=args.loaded_path,
                                        loaded_evidence=args.loaded_evidence, discovered_paths=args.discovered_path,
                                        discovery_evidence=args.discovery_evidence, registry_file=args.registry_file)
        elif args.check_version_transition:
            if (not args.base_ref or not args.head_ref or args.refresh or args.wheel or args.inspect
                    or args.review_note is not None or any(source_paths.values())):
                raise ValueError('--check-version-transition requires --base-ref and --head-ref only')
            result = version_transition(args.root, args.base_ref, args.head_ref)
        elif args.base_ref or args.head_ref:
            raise ValueError('--base-ref/--head-ref require --check-version-transition')
        elif args.inspect:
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
    print(_format_audit(result, args.format) if args.distribution_audit else json.dumps(result, ensure_ascii=False, indent=2))
    return result['exit_code']


if __name__ == '__main__':
    raise SystemExit(main())
)
                for entry in archive.infolist():
                    match = prefix.fullmatch(entry.filename)
                    if not match:
                        continue
                    name = match[1]
                    if name in actual:
                        issues.append(f'wheel_duplicate:{skill_dir.name}/' + name)
                    actual[name] = hashlib.sha256(archive.read(entry)).hexdigest()
                if actual != expected:
                    issues.append(f'wheel_skill_files:{skill_dir.name}')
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
        skill_root = Path(path.parent)
        source_path = version.get('skill_path', SKILL.as_posix())
        source_root = Path(source_path)
        if source_root.is_absolute() or '..' in source_root.parts:
            return
        source_skill = source_root / 'SKILL.md'
        source_manifest = source_root / 'sync.json'
        if (_matches_blob(root, commit, source_skill, identity['sha256']) and
                _matches_blob(root, commit, source_manifest, sync_digest)):
            identity.update(provenance_status='SOURCE_COMMIT_VERIFIED', source_commit=commit)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass


def _verify_skill_files(directory, recorded):
    hashes = {}
    issues = []
    root = directory.resolve()
    expected = set()
    for name, digest in recorded.items():
        relative = Path(name.removeprefix(SKILL.as_posix() + '/'))
        if relative.is_absolute() or '..' in relative.parts or not relative.parts:
            raise ValueError(f'Invalid Skill manifest entry: {name}')
        target = directory / relative
        expected.add(relative.as_posix())
        if (not target.resolve().is_relative_to(root) or relative.as_posix() in hashes):
            raise ValueError(f'Invalid or duplicate Skill path: {name}')
        try:
            current = _digest(target)
        except (OSError, ValueError):
            current = None
        hashes[relative.as_posix()] = current
        if current != digest or current is None:
            issues.append(relative.as_posix())
    actual = set()
    for path in directory.rglob('*'):
        rel = path.relative_to(directory).as_posix()
        if '__pycache__' in path.parts:
            continue
        if path.is_symlink():
            issues.append('linked:' + rel)
            continue
        # These two files are distribution metadata: sync.json cannot hash itself,
        # and MAEF_VERSION.json binds the sync digest, so hashing either from
        # inside sync.json would create a recursive manifest.
        if path.is_file() and rel not in {'sync.json', 'MAEF_VERSION.json'}:
            actual.add(rel)
            if rel not in expected:
                issues.append('unlisted:' + rel)
    return dict(skill_files_status='MISMATCH' if issues else 'MATCH',
                skill_file_sha256=hashes, skill_file_issues=sorted(set(issues)),
                skill_file_count=len(actual))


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


def _package_audit(root, target, package, display_path):
    path = Path(package).expanduser()
    result = dict(path=display_path(path), package_sha256=None, package_type='UNKNOWN', built='UNKNOWN',
                  version=None, source_commit=None, files={}, issues=[])
    try:
        result['package_sha256'] = _digest(path)
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            candidates = (
                ('maef-native-development/', SKILL, target.get('skill_files', {}),
                 target.get('sync_manifest_sha256')),
                ('skills/maef-native-development/', SKILL, target.get('skill_files', {}),
                 target.get('sync_manifest_sha256')),
                ('develop-cloud-environment/', CLOUD_SKILL, target.get('cloud_skill_files', {}),
                 target.get('cloud_sync_manifest_sha256')),
                ('skills/develop-cloud-environment/', CLOUD_SKILL, target.get('cloud_skill_files', {}),
                 target.get('cloud_sync_manifest_sha256')),
            )
            matches = [item for item in candidates if any(n.startswith(item[0]) for n in names)]
            if len(matches) != 1:
                raise ValueError('Skill package layout missing or ambiguous')
            prefix, skill_dir, skill_files, sync_digest = matches[0]
            if not skill_files or not sync_digest:
                raise ValueError('Skill source manifest unavailable for package audit')
            result['package_type'] = 'plugin-zip' if any(
                n in names for n in ('plugin.json', '.codex-plugin/plugin.json')) else 'skill-zip'
            actual = {}
            for info in archive.infolist():
                if info.is_dir():
                    continue
                archive_path = Path(info.filename)
                if not info.filename or '..' in archive_path.parts or archive_path.is_absolute():
                    raise ValueError('unsafe package path')
                mode = info.external_attr >> 16
                if stat.S_ISLNK(mode):
                    raise ValueError('symlink resource in package')
                if info.filename in actual:
                    raise ValueError('duplicate package path: ' + info.filename)
                raw = archive.read(info)
                actual[info.filename] = dict(size=len(raw), sha256=hashlib.sha256(raw).hexdigest())

            expected = {}
            for name, digest in skill_files.items():
                relative = name.removeprefix(skill_dir.as_posix() + '/')
                source_file = root / skill_dir / relative
                expected[prefix + relative] = dict(size=source_file.stat().st_size, sha256=digest)
            manifest_path = root / skill_dir / 'sync.json'
            expected[prefix + 'sync.json'] = dict(size=manifest_path.stat().st_size, sha256=sync_digest)
            version_file_name = prefix + 'MAEF_VERSION.json'
            version_raw = archive.read(version_file_name)
            version_file_digest = dict(size=len(version_raw), sha256=hashlib.sha256(version_raw).hexdigest())
            version_entry = json.loads(version_raw, object_pairs_hook=_object)
            result['version'] = version_entry.get('maef_version')
            result['source_commit'] = version_entry.get('git_commit')
            result['version_metadata'] = version_entry
            result['metadata_files'] = {version_file_name: version_file_digest}
            expected[version_file_name] = version_file_digest

            plugin_issue = False
            plugin_manifest = next((n for n in ('plugin.json', '.codex-plugin/plugin.json') if n in names), None)
            if result['package_type'] == 'plugin-zip' and plugin_manifest is None:
                plugin_issue = True
                result['issues'].append('plugin.json: required manifest missing')
            if plugin_manifest:
                raw = archive.read(plugin_manifest)
                result['metadata_files'][plugin_manifest] = dict(size=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                plugin_data = json.loads(raw, object_pairs_hook=_object)
                if (not isinstance(plugin_data, dict) or plugin_data.get('name') != 'maef'
                        or not isinstance(plugin_data.get('version'), str)
                        or plugin_data.get('version') != version_entry.get('plugin_version')):
                    plugin_issue = True
                expected[plugin_manifest] = result['metadata_files'][plugin_manifest]

            metadata_ok = (
                version_entry.get('sync_json_sha256') == sync_digest
                and version_entry.get('maef_version') == target['maef_version']
                and version_entry.get('skill_path', skill_dir.as_posix()) == skill_dir.as_posix()
                and isinstance(version_entry.get('git_commit'), str)
                and re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', version_entry['git_commit']) is not None
            )
            result['files'] = actual
            result['issues'].extend(sorted(set(expected) ^ set(actual)) + [
                name for name in set(expected) & set(actual) if expected[name] != actual[name]])
            if not metadata_ok:
                result['issues'].append(version_file_name)
            if plugin_issue:
                result['issues'].append(plugin_manifest)
            if metadata_ok and not result['issues']:
                commit = version_entry['git_commit']
                source_files_match = all(
                    _matches_blob(root, commit, skill_dir / name.removeprefix(skill_dir.as_posix() + '/'),
                                  hashlib.sha256(archive.read(prefix + name.removeprefix(skill_dir.as_posix() + '/'))).hexdigest())
                    for name in skill_files
                )
                sync_matches = _matches_blob(root, commit, skill_dir / 'sync.json', sync_digest)
                result['provenance_status'] = 'SOURCE_COMMIT_VERIFIED' if source_files_match and sync_matches else 'UNVERIFIED'
            else:
                result['provenance_status'] = 'UNVERIFIED'
            result['built'] = 'BUILT' if not result['issues'] else 'STALE'
    except (OSError, ValueError, KeyError, TypeError, AttributeError, zipfile.BadZipFile) as exc:
        result['issues'].append(f'{type(exc).__name__}: {exc}')
        result['built'] = 'STALE'
    return result


def distribution_audit(root, scan_dirs=(), *, packages=(), loaded_path=None, loaded_evidence=None,
                       discovered_paths=(), discovery_evidence=None, registry_file=None, redact_paths=True):
    """Read-only inventory. Filesystem observations never imply host lifecycle state."""
    root = Path(root).resolve()
    target = _skill_identity(root / SKILL / 'SKILL.md')
    cloud_target = _skill_identity(root / CLOUD_SKILL / 'SKILL.md')
    target_commit = _git_text(root, 'rev-parse', 'HEAD')
    scans, copies, issues = [], [], []
    seen_paths = set()
    home = Path.home().resolve()

    def display(path):
        value = str(path)
        if redact_paths:
            try: value = '~/' + str(path.resolve().relative_to(home))
            except (ValueError, OSError): pass
        return value

    def add_copy(skill_file, host, channel, scope_root):
        full = skill_file.parent.resolve()
        if scope_root and not full.is_relative_to(scope_root.resolve()):
            issues.append(dict(path=display(skill_file), reason='path escaped scan root'))
            return
        resolved_skill = skill_file.resolve()
        if resolved_skill in seen_paths: return
        seen_paths.add(resolved_skill)
        identity = _skill_identity(skill_file)
        version_file = skill_file.parent / 'MAEF_VERSION.json'
        version_meta = {}
        version_metadata_valid = True
        if version_file.is_file() and not version_file.is_symlink():
            try:
                version_meta = json.loads(version_file.read_text(encoding='utf-8'), object_pairs_hook=_object)
                if not isinstance(version_meta, dict):
                    raise ValueError('version metadata must be a JSON object')
            except (OSError, ValueError) as exc:
                version_metadata_valid = False
                version_meta = {}
                issues.append(dict(path=display(version_file), reason=f'version metadata invalid: {exc}'))
        version = ((version_meta.get('maef_version') or identity.get('framework_version'))
                   if version_metadata_valid else None)
        source_commit = identity.get('source_commit') or version_meta.get('git_commit') or identity.get('git_commit')
        files = identity.get('skill_file_sha256') or {}
        matches = (version == target.get('framework_version') and
                   identity.get('skill_files_status') == 'MATCH' and
                   files == target.get('skill_file_sha256'))
        loaded_match = bool(loaded_path and Path(loaded_path).resolve() in (skill_file.resolve(), skill_file.parent.resolve()))
        loaded = loaded_match and bool(loaded_evidence)
        discovered_match = any(Path(p).expanduser().resolve() in (skill_file.resolve(), skill_file.parent.resolve())
                         for p in discovered_paths)
        discovered = discovered_match and bool(discovery_evidence)
        metadata_files = {}
        for metadata_name in ('sync.json', 'MAEF_VERSION.json'):
            metadata_path = skill_file.parent / metadata_name
            try:
                metadata_files[metadata_name] = dict(size=metadata_path.stat().st_size,
                    sha256=_digest(metadata_path)) if metadata_path.is_file() else None
            except (OSError, ValueError): metadata_files[metadata_name] = None
        file_sizes = {}
        for name in files:
            try:
                target_file = skill_file.parent / name
                file_sizes[name] = target_file.stat().st_size if target_file.is_file() and not target_file.is_symlink() else None
            except OSError as exc:
                file_sizes[name] = None
                issues.append(dict(path=display(skill_file.parent / name), reason=f'{type(exc).__name__}: {exc}'))
        copies.append(dict(host=host, channel=channel, path=display(skill_file.parent),
            built='UNKNOWN', installation='UNKNOWN',
            presence='PRESENT', version=version, source_commit=source_commit,
            declared_source_commit=version_meta.get('git_commit'),
            provenance_status=identity.get('provenance_status', 'UNVERIFIED'),
            source_commit_matches_target=(source_commit == target_commit if source_commit and target_commit else None),
            files=files, file_sizes=file_sizes,
            metadata_files=metadata_files,
            file_count=identity.get('skill_file_count', len(files)),
            integrity=identity.get('skill_files_status', 'UNKNOWN'),
            version_consistency=('UNKNOWN' if not version_metadata_valid else
                'MATCH' if matches else ('STALE' if identity.get('status') != 'UNKNOWN' else 'UNKNOWN')),
            registration='UNKNOWN', enabled='UNKNOWN',
            discovery='DISCOVERED' if discovered else 'UNKNOWN',
            loaded=('LOADED' if loaded else ('NOT_VERIFIED' if loaded_match or loaded_path else 'UNKNOWN')),
            evidence=dict(filesystem='read-only scan', registration='no supported registry observation',
                          enabled='no supported registry observation', discovery=('explicit host discovery observation' if discovered else 'filesystem path is only a candidate; host discovery not proven'),
                          discovery_evidence=discovery_evidence if discovered else None,
                          loaded=(loaded_evidence if loaded else ('path supplied without evidence' if loaded_path else 'no host load observation'))),
            diagnostics=[], _path=str(skill_file.parent)))

    for scan in scan_dirs:
        path = Path(scan).expanduser()
        entry = dict(path=display(path), status='SCANNED', reason=None)
        if path.is_symlink():
            entry.update(status='ERROR', reason='scan root is a symlink'); scans.append(entry)
            issues.append(dict(path=display(path), reason=entry['reason'])); continue
        if not path.exists():
            entry.update(status='MISSING', reason='directory does not exist'); scans.append(entry); continue
        if not path.is_dir():
            entry.update(status='ERROR', reason='scan path is not a directory'); scans.append(entry); continue
        scope = path.resolve()
        found = 0
        try:
            def walk_error(exc):
                issues.append(dict(path=display(getattr(exc, 'filename', path)),
                                   reason=f'{type(exc).__name__}: {exc}'))
                entry.update(status='INCOMPLETE', reason='one or more directories were unreadable')
            for current, dirs, files in os.walk(path, followlinks=False, onerror=walk_error):
                current_path = Path(current)
                linked_dirs = [d for d in dirs if (current_path / d).is_symlink()]
                for name in linked_dirs:
                    issues.append(dict(path=display(current_path / name), reason='linked directory not followed'))
                dirs[:] = sorted(d for d in dirs if d not in linked_dirs)
                for name in files:
                    if name != 'SKILL.md': continue
                    candidate = current_path / name
                    if candidate.parent.name not in {SKILL.name, CLOUD_SKILL.name}: continue
                    if candidate.is_symlink() or not candidate.resolve().is_relative_to(scope):
                        issues.append(dict(path=display(candidate), reason='symlink or path escape rejected')); continue
                    if candidate.is_file():
                        found += 1
                        rel = candidate.relative_to(path).parts
                        absolute_parts = candidate.resolve().parts
                        channel = 'plugin-cache' if 'plugins' in absolute_parts and 'cache' in absolute_parts else ('project-skill' if '.agents' in rel or '.codex' in rel else 'user-skill')
                        add_copy(candidate, 'Codex', channel, scope)
        except OSError as exc:
            entry.update(status='INCOMPLETE', reason=f'{type(exc).__name__}: {exc}')
        entry['candidates_found'] = found
        scans.append(entry)
    by_host = {}
    for copy in copies: by_host.setdefault(copy['host'], []).append(copy)
    for items in by_host.values():
        duplicate = len(items) > 1
        behavior_sets = {json.dumps(c['files'], sort_keys=True) for c in items}
        for item in items:
            if duplicate: item['diagnostics'].append('DUPLICATE')
            if duplicate and len(behavior_sets) > 1: item['diagnostics'].append('CONFLICT')
            if item['version_consistency'] == 'STALE': item['diagnostics'].append('STALE')
            if item['version_consistency'] == 'UNKNOWN': item['diagnostics'].append('UNKNOWN')
            if item['version_consistency'] == 'MATCH' and item['integrity'] == 'MATCH': item['diagnostics'].append('CONFIRMED')
    for item in copies:
        if item['integrity'] == 'MISMATCH': item['diagnostics'].append('CONFLICT')
    if issues or any(s['status'] in ('MISSING','ERROR','INCOMPLETE') for s in scans):
        issues.append(dict(reason='one or more scan roots were incomplete or contained rejected paths'))
    registry_observation = dict(status='UNKNOWN', source=None, reason='no registry file supplied')
    if registry_file:
        registry_path = Path(registry_file).expanduser()
        try:
            if registry_path.is_symlink(): raise ValueError('registry file must not be a symlink')
            registry = json.loads(registry_path.read_text(encoding='utf-8'), object_pairs_hook=_object)
            installed = registry.get('installed') if isinstance(registry, dict) else None
            if not isinstance(installed, list): raise ValueError('registry must contain an installed array')
            registry_observation = dict(status='READ', source=display(registry_path), reason=None,
                                        scope='Only entries present in this supplied snapshot are observable; absence does not prove unregistered.')
            for copy in copies:
                if copy['channel'] != 'plugin-cache': continue
                version_root = (Path(copy['_path']).resolve()) if '_path' in copy else None
                match = next((entry for entry in installed if isinstance(entry, dict) and
                              entry.get('name') == 'maef' and entry.get('source', {}).get('path') and
                              version_root and Path(entry['source']['path']).resolve() == version_root.parents[1]), None)
                if match:
                    copy['registration'] = 'REGISTERED'
                    copy['enabled'] = ('ENABLED' if match.get('enabled') is True else
                                       'DISABLED' if match.get('enabled') is False else 'UNKNOWN')
                    copy['evidence']['registration'] = display(registry_path)
                    copy['evidence']['enabled'] = display(registry_path)
                else:
                    copy['evidence']['registration'] = 'No matching entry in supplied snapshot; broader/other-host registration remains UNKNOWN.'
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            registry_observation = dict(status='UNKNOWN', source=display(registry_path), reason=f'{type(exc).__name__}: {exc}')
    for copy in copies: copy.pop('_path', None)
    target_report=dict(maef_version=target.get('framework_version'), source_commit=target_commit,
                       sync_manifest_sha256=target.get('manifest_sha256'), skill_files=target.get('skill_file_sha256',{}),
                       cloud_sync_manifest_sha256=cloud_target.get('manifest_sha256'),
                       cloud_skill_files=cloud_target.get('skill_file_sha256',{}))
    target_report['packages'] = [_package_audit(root, target_report, p, display) for p in packages]
    target_report['built'] = 'BUILT' if any(p['built'] == 'BUILT' for p in target_report['packages']) else ('STALE' if packages else 'UNKNOWN')
    return dict(schema_version=1, scanned_at=datetime.now(timezone.utc).isoformat(),
        target=target_report,
        registry=registry_observation,
        scans=scans, copies=copies, diagnostics=sorted({d for c in copies for d in c['diagnostics']} | ({'UNKNOWN'} if issues else set())),
    unknowns=issues + ([dict(reason='built package state was not supplied to this audit')] if not packages else [] ) + [
                           dict(reason='installation state is not proven by filesystem presence'),
                           dict(reason='ChatGPT managed plugin state is not observable from local Codex files'),
                           dict(reason=registry_observation['reason'] or 'registry state observed only from supplied snapshot; host freshness not verified'),
                           dict(reason='actual host selection priority is not observable')],
        status='INCOMPLETE' if issues else 'INSPECTED', exit_code=0,
        notice='Filesystem presence, discovery candidate and explicit loaded observation are separate facts; no install or host setting is changed.')


def _format_audit(report, output_format):
    if output_format == 'json': return json.dumps(report, ensure_ascii=False, indent=2)
    lines = [f"MAEF Skill 分发诊断：{report['status']}",
             f"目标版本：{report['target']['maef_version']}；源码提交：{report['target']['source_commit'] or 'UNKNOWN'}；构建={report['target']['built']}"]
    lines.extend(f"目标文件 {name}: {digest}" for name, digest in sorted(report['target']['skill_files'].items()))
    for package in report['target']['packages']:
        lines.append(f"包 {package['path']}: {package['package_type']} {package['version'] or 'UNKNOWN'}, built={package['built']}, sha256={package['package_sha256'] or 'UNKNOWN'}, source={package['source_commit'] or 'UNKNOWN'}")
    for scan in report['scans']:
        lines.append(f"扫描 {scan['path']}: {scan['status']}（候选 {scan.get('candidates_found', 0)}）{': ' + scan['reason'] if scan.get('reason') else ''}")
    for copy in report['copies']:
        lines.append(f"副本 {copy['path']}: v{copy['version'] or 'UNKNOWN'}, source={copy['source_commit'] or 'UNKNOWN'}, provenance={copy['provenance_status']}, files={copy['file_count']}, integrity={copy['integrity']}, version={copy['version_consistency']}, installed={copy['installation']}, registered={copy['registration']}, enabled={copy['enabled']}, discovered={copy['discovery']}, loaded={copy['loaded']}, diagnostics={','.join(copy['diagnostics']) or 'CONFIRMED'}")
        lines.append(f"  状态证据: registration={copy['evidence']['registration']}; enabled={copy['evidence']['enabled']}; discovery={copy['evidence']['discovery']}; loaded={copy['evidence']['loaded']}")
        for name, metadata in sorted(copy['metadata_files'].items()):
            lines.append(f"  元数据 {name}: {metadata['size'] if metadata else 'MISSING'} bytes; {metadata['sha256'] if metadata else 'MISSING'}")
        for name, digest in sorted(copy['files'].items()):
            lines.append(f"  {name} ({copy['file_sizes'].get(name, 'UNKNOWN')} bytes): {digest or 'MISSING'}")
    for item in report['unknowns']: lines.append('UNKNOWN: ' + item['reason'])
    lines.append('注册快照: ' + report['registry']['status'] + (f" ({report['registry']['source']})" if report['registry'].get('source') else ''))
    if report['registry'].get('scope'): lines.append('注册快照范围: ' + report['registry']['scope'])
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--refresh', action='store_true')
    parser.add_argument('--review-note')
    parser.add_argument('--wheel', type=Path)
    parser.add_argument('--check-version-transition', action='store_true')
    parser.add_argument('--base-ref', help='Base commit/ref for PR version policy validation')
    parser.add_argument('--head-ref', help='Head commit/ref for PR version policy validation')
    parser.add_argument('--inspect', action='store_true', help='Report distinct file sources and unknown host loading')
    parser.add_argument('--project-skill', type=Path)
    parser.add_argument('--installed-skill', type=Path)
    parser.add_argument('--explicit-skill', type=Path, help='File containing the explicitly read Skill text')
    parser.add_argument('--distribution-audit', action='store_true', help='Read-only scan explicit Skill directories')
    parser.add_argument('--scan-dir', action='append', type=Path, default=[])
    parser.add_argument('--package', action='append', type=Path, default=[], help='Skill or Plugin ZIP to compare with source')
    parser.add_argument('--loaded-path', type=Path, help='Path reported by an actual host session; omit when unobserved')
    parser.add_argument('--loaded-evidence', help='Session/provenance evidence for --loaded-path')
    parser.add_argument('--discovered-path', action='append', type=Path, default=[], help='Path explicitly reported as discovered by host')
    parser.add_argument('--discovery-evidence', help='Host observation supporting --discovered-path')
    parser.add_argument('--registry-file', type=Path, help='Read-only JSON snapshot from a supported plugin registry query')
    parser.add_argument('--format', choices=['json','text'], default='json')
    args = parser.parse_args(argv)
    try:
        source_paths = dict(project_skill=args.project_skill, installed_skill=args.installed_skill,
                            explicit_skill=args.explicit_skill)
        if args.distribution_audit:
            if args.refresh or args.wheel or args.inspect or args.check_version_transition or args.review_note is not None or any(source_paths.values()):
                raise ValueError('--distribution-audit is a separate read-only operation')
            result = distribution_audit(args.root, args.scan_dir, packages=args.package, loaded_path=args.loaded_path,
                                        loaded_evidence=args.loaded_evidence, discovered_paths=args.discovered_path,
                                        discovery_evidence=args.discovery_evidence, registry_file=args.registry_file)
        elif args.check_version_transition:
            if (not args.base_ref or not args.head_ref or args.refresh or args.wheel or args.inspect
                    or args.review_note is not None or any(source_paths.values())):
                raise ValueError('--check-version-transition requires --base-ref and --head-ref only')
            result = version_transition(args.root, args.base_ref, args.head_ref)
        elif args.base_ref or args.head_ref:
            raise ValueError('--base-ref/--head-ref require --check-version-transition')
        elif args.inspect:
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
    print(_format_audit(result, args.format) if args.distribution_audit else json.dumps(result, ensure_ascii=False, indent=2))
    return result['exit_code']


if __name__ == '__main__':
    raise SystemExit(main())
