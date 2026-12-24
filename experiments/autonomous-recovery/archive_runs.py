#!/usr/bin/env python3
"""Bundle run histories, keep source/log snapshots, then remove nested .git dirs."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
BUNDLES = RUNS / "git-bundles"


def git(path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(path), *args], text=True, capture_output=True)


def main() -> None:
    BUNDLES.mkdir(parents=True, exist_ok=True)
    rows = []
    for group in ("baseline", "maef"):
        for path in sorted((RUNS / group).iterdir()):
            if not path.is_dir() or not (path / ".git").exists():
                continue
            head = git(path, "rev-parse", "HEAD")
            base = git(path, "rev-list", "--max-parents=0", "HEAD")
            if head.returncode or base.returncode:
                raise SystemExit(f"cannot read run history at {path}")
            bundle = BUNDLES / f"{group}-{path.name}.bundle"
            created = git(path, "bundle", "create", str(bundle), "--all")
            if created.returncode:
                raise SystemExit(f"bundle failed for {path}: {created.stderr}")
            verified = subprocess.run(["git", "bundle", "verify", str(bundle)], text=True, capture_output=True)
            if verified.returncode:
                raise SystemExit(f"bundle verification failed for {bundle}: {verified.stderr}")
            heads = subprocess.run(["git", "bundle", "list-heads", str(bundle)], text=True, capture_output=True, check=True).stdout
            if head.stdout.strip() not in heads:
                raise SystemExit(f"final head not present in bundle: {path}")
            digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
            rows.append({"group": group, "fixture_id": path.name, "initial_commit": base.stdout.strip(),
                         "final_commit": head.stdout.strip(), "bundle": str(bundle.relative_to(ROOT)),
                         "bundle_sha256": digest})
            shutil.rmtree(path / ".git")
    (RUNS / "git-bundles" / "manifest.json").write_text(json.dumps({"schema_version": 1, "runs": rows}, indent=2) + "\n", encoding="utf-8")
    print(f"Archived and bundle-verified {len(rows)} fixture run repositories.")


if __name__ == "__main__":
    main()
