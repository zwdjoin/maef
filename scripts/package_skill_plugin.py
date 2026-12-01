"""Build a minimal Codex/ChatGPT plugin from MAEF's canonical Skill.

The generated package is a distribution copy. The maintained Skill remains in
skills/maef-native-development and is validated against sync.json before copy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib
import zipfile


def build(root: Path, output: Path) -> dict:
    root = root.resolve()
    output = output.resolve()
    skill = root / "skills" / "maef-native-development"
    sync = skill / "sync.json"
    if not skill.is_dir() or not sync.is_file():
        raise ValueError("Canonical MAEF Skill or sync.json is missing")
    if output.exists():
        raise ValueError(f"Output already exists; choose a new path: {output}")

    commit = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    changed_skill = subprocess.run(
        ["git", "-C", str(root), "diff", "--quiet", "HEAD", "--",
         "skills/maef-native-development"],
        check=False,
    ).returncode
    if changed_skill:
        raise ValueError("Commit Skill changes before packaging so the Git SHA identifies the contents")

    check = subprocess.run(
        [sys.executable, str(root / "scripts" / "verify_skill_sync.py"), "--root", str(root)],
        check=False, capture_output=True, text=True,
    )
    if check.returncode:
        raise ValueError("Skill synchronization check failed: " + check.stdout.strip())

    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    project_version = project["project"]["version"]
    sync_sha = hashlib.sha256(sync.read_bytes()).hexdigest()
    package_version = f"{project_version}+g{commit}.s{sync_sha}"
    package_root = output / "maef"
    skill_target = package_root / "skills" / skill.name
    skill_target.parent.mkdir(parents=True)
    shutil.copytree(skill, skill_target)

    manifest = {
        "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
        "name": "maef",
        "version": package_version,
        "description": "通用 AI 软件研发协作 Skill；按项目规则推进、验证和恢复产品开发。",
        "author": {"name": "MAEF Project"},
        "homepage": "https://github.com/zwdjoin/maef",
        "repository": "https://github.com/zwdjoin/maef",
        "license": "MIT",
        "keywords": ["codex", "software-development", "multi-agent", "skill"],
        "extensions": {
            "com.openai": {
                "onboardingSkill": "./skills/maef-native-development/SKILL.md"
            }
        },
    }
    (package_root / "plugin.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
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

    provenance = {
        "maef_version": project_version,
        "git_commit": commit,
        "sync_json_sha256": sync_sha,
        "plugin_version": package_version,
    }
    (skill_target / "MAEF_VERSION.json").write_text(
        json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "provenance.json").write_text(
        json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    archive = output / "maef-plugin.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for item in sorted(package_root.rglob("*")):
            if item.is_file():
                bundle.write(item, item.relative_to(package_root).as_posix())

    skill_archive = output / "maef-skill.zip"
    with zipfile.ZipFile(skill_archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for item in sorted(skill_target.rglob("*")):
            if item.is_file():
                bundle.write(item, item.relative_to(package_root / "skills").as_posix())
    return {"package_root": str(package_root), "marketplace_root": str(output),
            "plugin_archive": str(archive), "skill_archive": str(skill_archive), **provenance}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(build(args.root, args.output_dir), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=False))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
