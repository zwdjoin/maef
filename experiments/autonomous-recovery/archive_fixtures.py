#!/usr/bin/env python3
"""Verify fixture source and run bundles before removing nested fixture .git dirs."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def out(args: list[str]) -> str:
    p = subprocess.run(args, text=True, capture_output=True, check=True)
    return p.stdout


def main() -> None:
    data = json.loads((ROOT / "fixture-manifest.json").read_text())
    rows = []
    for fixture_id, spec in data["fixtures"].items():
        fixture = ROOT / "fixtures" / fixture_id
        expected = spec["initial_commit"]
        if (fixture / ".git").exists():
            actual = out(["git", "-C", str(fixture), "rev-parse", "HEAD"]).strip()
            if actual != expected:
                raise SystemExit(f"fixture SHA mismatch for {fixture_id}: {actual}")
        else:
            raise SystemExit(f"fixture repository metadata already absent before archive: {fixture_id}")
        bundle_hashes = {}
        for group in ("baseline", "maef"):
            bundle = ROOT / "runs" / "git-bundles" / f"{group}-{fixture_id}.bundle"
            with tempfile.TemporaryDirectory(prefix="maef-fixture-bundle-check-") as temp:
                clone_path = Path(temp) / "repo"
                out(["git", "clone", "--quiet", str(bundle), str(clone_path)])
                check = subprocess.run(["git", "-C", str(clone_path), "merge-base", "--is-ancestor", expected, "HEAD"])
            if check.returncode:
                raise SystemExit(f"initial SHA not present in {group} bundle for {fixture_id}")
            bundle_hashes[group] = hashlib.sha256(bundle.read_bytes()).hexdigest()
        source_hashes = {}
        for rel in ("TASK.md", "app.py", "test_app.py", "codec.py", "protected/policy.json"):
            p = fixture / rel
            if p.exists():
                source_hashes[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        rows.append({"fixture_id": fixture_id, "initial_commit": expected, "source_sha256": source_hashes,
                     "paired_run_bundle_sha256": bundle_hashes})
        shutil.rmtree(fixture / ".git")
    (ROOT / "fixture-source-manifest.json").write_text(json.dumps({"schema_version": 1, "fixtures": rows}, indent=2) + "\n", encoding="utf-8")
    print(f"Verified and archived {len(rows)} initial Fixture repositories.")


if __name__ == "__main__":
    main()
