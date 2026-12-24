"""Build a minimal Codex/ChatGPT plugin from the canonical Skill at a Git commit.

The archive is the source of package bytes. The maintained Skill remains in
skills/maef-native-development and sync.json defines the distributable files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import tomllib
import zipfile


SKILL_PATH = "skills/maef-native-development"
CLOUD_SKILL_PATH = "skills/develop-cloud-environment"
SKILL_PATHS = (SKILL_PATH, CLOUD_SKILL_PATH)
SYNC_PATH = f"{SKILL_PATH}/sync.json"
RUNTIME_PATHS = (
    "pyproject.toml",
    "scripts/verify_skill_sync.py",
    "scripts/package_skill_plugin.py",
    "src/maef",
    "docs/contracts",
    *SKILL_PATHS,
)
INPUT_PATHS = ("pyproject.toml", "scripts/verify_skill_sync.py", "scripts/package_skill_plugin.py", *SKILL_PATHS)


def _git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(root), *args], check=check,
        capture_output=True,
    )


def _commit_tree(root: Path, commit: str) -> tuple[str, dict[str, bytes]]:
    resolved = _git(root, "rev-parse", "--verify", f"{commit}^{{commit}}").stdout.decode().strip()
    entries = _git(root, "ls-tree", "-r", "-z", "--full-tree", resolved, "--", *RUNTIME_PATHS).stdout
    files: dict[str, bytes] = {}
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        metadata, raw_path = entry.split(b"\t", 1)
        mode, object_type, object_id = metadata.decode("ascii").split()
        path = raw_path.decode("utf-8")
        if object_type != "blob" or mode not in {"100644", "100755"}:
            raise ValueError(f"Unsupported non-regular committed input: {path}")
        files[path] = _git(root, "cat-file", "blob", object_id).stdout
    return resolved, files


def _validate_checkout(root: Path, commit: str) -> None:
    changed = _git(root, "diff", "--quiet", commit, "--", *INPUT_PATHS, check=False)
    if changed.returncode:
        raise ValueError(
            "Tracked Skill or version inputs differ from the selected commit; "
            "commit or discard those changes before packaging"
        )


def _verify_committed_snapshot(files: dict[str, bytes]) -> dict:
    with tempfile.TemporaryDirectory(prefix="maef-skill-source-") as temporary:
        snapshot = Path(temporary)
        for name, content in files.items():
            target = snapshot / PurePosixPath(name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        check = subprocess.run(
            [sys.executable, str(snapshot / "scripts/verify_skill_sync.py"), "--root", str(snapshot)],
            check=False, capture_output=True, text=True,
        )
        if check.returncode:
            raise ValueError("Committed Skill synchronization check failed: " + check.stdout.strip())
        return json.loads(check.stdout)


def _skill_payload(files: dict[str, bytes], skill_path: str) -> dict[str, bytes]:
    sync_path = f"{skill_path}/sync.json"
    try:
        manifest = json.loads(files[sync_path])
    except (KeyError, json.JSONDecodeError) as exc:
        raise ValueError(f"Committed Skill sync.json is missing or invalid: {skill_path}") from exc
    listed = manifest.get("skill_files")
    if not isinstance(listed, dict):
        raise ValueError(f"Committed sync.json does not contain skill_files: {skill_path}")
    payload_paths = set()
    for name in listed:
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or not name:
            raise ValueError(f"Invalid path in Skill sync manifest: {name}")
        payload_paths.add(name if name.startswith(skill_path + "/") else f"{skill_path}/{name}")
    payload_paths.add(sync_path)
    tracked_skill_paths = {
        name for name in files
        if name.startswith(skill_path + "/")
        and "__pycache__" not in PurePosixPath(name).parts
    }
    if tracked_skill_paths != payload_paths:
        missing = sorted(tracked_skill_paths - payload_paths)
        absent = sorted(payload_paths - tracked_skill_paths)
        raise ValueError(
            f"Committed Skill file list differs from sync.json for {skill_path}; "
            f"unlisted={missing}, missing={absent}"
        )
    return {name: files[name] for name in sorted(payload_paths)}


def build(root: Path, output: Path, commit: str = "HEAD") -> dict:
    root = root.resolve()
    output = output.resolve()
    if output.exists():
        raise ValueError(f"Output already exists; choose a new path: {output}")

    resolved, files = _commit_tree(root, commit)
    _validate_checkout(root, resolved)
    if SYNC_PATH not in files:
        raise ValueError("Canonical MAEF Skill or sync.json is missing from the selected commit")
    _verify_committed_snapshot(files)
    payloads = {skill_path: _skill_payload(files, skill_path) for skill_path in SKILL_PATHS}

    project = tomllib.loads(files["pyproject.toml"].decode("utf-8"))
    project_version = project["project"]["version"]
    package_root = output / "maef"
    skill_targets = {}
    package_versions = {}
    for skill_path, payload in payloads.items():
        skill_name = PurePosixPath(skill_path).name
        sync_sha = hashlib.sha256(payload[f"{skill_path}/sync.json"]).hexdigest()
        package_version = f"{project_version}+g{resolved}.s{sync_sha}"
        package_versions[skill_path] = package_version
        skill_target = package_root / "skills" / skill_name
        skill_targets[skill_path] = skill_target
        for name, content in payload.items():
            relative = PurePosixPath(name).relative_to(skill_path)
            target = skill_target / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        native_provenance = {
        "maef_version": project_version,
        "git_commit": resolved,
        "sync_json_sha256": hashlib.sha256(payloads[SKILL_PATH][f"{SKILL_PATH}/sync.json"]).hexdigest(),
        "plugin_version": package_versions[SKILL_PATH],
    }
    (output / "provenance.json").write_text(
        json.dumps(native_provenance, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8"
    )

    archive = output / "maef-plugin.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for item in sorted((package_root / "plugin.json").parent.rglob("*")):
            if item.is_file() and (
                item == package_root / "plugin.json"
                or item.is_relative_to(skill_targets[SKILL_PATH])
            ):
                bundle.write(item, item.relative_to(package_root).as_posix())

    skill_archives = {}
    for skill_path, skill_target in skill_targets.items():
        skill_name = PurePosixPath(skill_path).name
        archive_name = "maef-skill.zip" if skill_path == SKILL_PATH else f"{skill_name}-skill.zip"
        skill_archive = output / archive_name
        with zipfile.ZipFile(skill_archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
            for item in sorted(skill_target.rglob("*")):
                if item.is_file():
                    bundle.write(item, item.relative_to(package_root / "skills").as_posix())
        skill_archives[skill_name] = str(skill_archive)



def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--commit", default="HEAD", help="Git commit used as the complete package input")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(build(args.root, args.output_dir, args.commit), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=False))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
