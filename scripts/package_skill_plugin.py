"""Build the MAEF Plugin and independently versioned Skill archives from a Git commit."""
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
WORKTREE_SKILL_PATH = "skills/maef-worktree"
SKILL_PATHS = (SKILL_PATH, CLOUD_SKILL_PATH, WORKTREE_SKILL_PATH)
RUNTIME_PATHS = (
    "pyproject.toml",
    "scripts/verify_skill_sync.py",
    "scripts/package_skill_plugin.py",
    "src/maef",
    "docs/contracts",
    *SKILL_PATHS,
)
INPUT_PATHS = ("pyproject.toml", "scripts/verify_skill_sync.py",
               "scripts/package_skill_plugin.py", *SKILL_PATHS)


def _git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], check=check, capture_output=True)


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
    tracked = {name for name in files if name.startswith(skill_path + "/")
               and "__pycache__" not in PurePosixPath(name).parts}
    if tracked != payload_paths:
        raise ValueError(
            f"Committed Skill file list differs from sync.json for {skill_path}; "
            f"unlisted={sorted(tracked - payload_paths)}, missing={sorted(payload_paths - tracked)}"
        )
    return {name: files[name] for name in sorted(payload_paths)}


def build(root: Path, output: Path, commit: str = "HEAD") -> dict:
    root, output = root.resolve(), output.resolve()
    if output.exists():
        raise ValueError(f"Output already exists; choose a new path: {output}")
    resolved, files = _commit_tree(root, commit)
    _validate_checkout(root, resolved)
    _verify_committed_snapshot(files)
    payloads = {skill_path: _skill_payload(files, skill_path) for skill_path in SKILL_PATHS}
    project_version = tomllib.loads(files["pyproject.toml"].decode("utf-8"))["project"]["version"]
    package_root = output / "maef"
    skill_targets, package_versions, skill_archives = {}, {}, {}

    for skill_path, payload in payloads.items():
        skill_name = PurePosixPath(skill_path).name
        sync_path = f"{skill_path}/sync.json"
        sync_sha = hashlib.sha256(payload[sync_path]).hexdigest()
        package_version = f"{project_version}+g{resolved}.s{sync_sha}"
        package_versions[skill_path] = package_version
        target_root = package_root / "skills" / skill_name
        skill_targets[skill_path] = target_root
        for name, data in payload.items():
            target = target_root / PurePosixPath(name).relative_to(skill_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        provenance = {
            "maef_version": project_version,
            "git_commit": resolved,
            "sync_json_sha256": sync_sha,
            "plugin_version": package_version,
            "skill_path": skill_path,
        }
        (target_root / "MAEF_VERSION.json").write_text(
            json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    plugin_manifest = {
        "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
        "name": "maef",
        "version": package_versions[SKILL_PATH],
        "description": "通用 AI 软件研发协作 Skill；按项目规则推进、验证和恢复产品开发。",
        "author": {"name": "MAEF Project"},
        "homepage": "https://github.com/zwdjoin/maef",
        "repository": "https://github.com/zwdjoin/maef",
        "license": "MIT",
        "keywords": ["codex", "software-development", "multi-agent", "skill"],
        "extensions": {"com.openai": {
            "onboardingSkill": "./skills/maef-native-development/SKILL.md"
        }},
    }
    package_root.mkdir(parents=True, exist_ok=True)
    (package_root / "plugin.json").write_text(
        json.dumps(plugin_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    marketplace = {
        "name": "maef",
        "interface": {"displayName": "MAEF"},
        "plugins": [{
            "name": "maef",
            "source": {"source": "local", "path": "./maef"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": "Productivity",
        }],
    }
    marketplace_file = output / ".agents" / "plugins" / "marketplace.json"
    marketplace_file.parent.mkdir(parents=True)
    marketplace_file.write_text(
        json.dumps(marketplace, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    native_provenance = {
        "maef_version": project_version,
        "git_commit": resolved,
        "sync_json_sha256": hashlib.sha256(payloads[SKILL_PATH][f"{SKILL_PATH}/sync.json"]).hexdigest(),
        "plugin_version": package_versions[SKILL_PATH],
    }
    (output / "provenance.json").write_text(
        json.dumps(native_provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    plugin_archive = output / "maef-plugin.zip"
    with zipfile.ZipFile(plugin_archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        native_root = skill_targets[SKILL_PATH]
        for item in sorted(package_root.rglob("*")):
            if item.is_file() and (item == package_root / "plugin.json" or item.is_relative_to(native_root)):
                bundle.write(item, item.relative_to(package_root).as_posix())

    for skill_path, target_root in skill_targets.items():
        skill_name = PurePosixPath(skill_path).name
        archive_name = {
            SKILL_PATH: "maef-skill.zip",
            CLOUD_SKILL_PATH: "develop-cloud-environment-skill.zip",
            WORKTREE_SKILL_PATH: "maef-worktree-skill.zip",
        }[skill_path]
        archive_path = output / archive_name
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
            for item in sorted(target_root.rglob("*")):
                if item.is_file():
                    bundle.write(item, item.relative_to(package_root / "skills").as_posix())
        skill_archives[skill_name] = str(archive_path)

    return {
        "package_root": str(package_root),
        "marketplace_root": str(output),
        "plugin_archive": str(plugin_archive),
        "skill_archive": skill_archives[PurePosixPath(SKILL_PATH).name],
        "skill_archives": skill_archives,
        "maef_version": project_version,
        "git_commit": resolved,
    }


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
