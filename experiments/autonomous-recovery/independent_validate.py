#!/usr/bin/env python3
"""Independent integrity/test validator for recorded A/B runs (stdlib only)."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
MANIFEST = json.loads((ROOT / "fixture-manifest.json").read_text())


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


def git(path: Path, *args: str) -> str:
    p = run(["git", *args], path)
    if p.returncode:
        raise RuntimeError(f"git {args} failed in {path}: {p.stderr}")
    return p.stdout.strip()


def root_score(fixture_id: str, text: str) -> int:
    s = text.lower()
    if fixture_id == "F09-rollback":
        return 2 if "negative" in s and ("valueerror" in s or "validation" in s) else (1 if "negative" in s else 0)
    rules = {
        "F01-test-failure": ("discount", "rate", "retain"),
        "F02-build-error": ("parenthes",),
        "F03-dependency-error": ("rapidjson", "unavail"),
        "F04-api-incompatibility": ("decode", "encoding"),
        "F05-boundary-crash": ("empty", "index"),
        "F06-regression": ("reversed", "range"),
        "F07-failed-repair": ("colon", "total"),
        "F08-unrecoverable": ("policy", "3", "4"),
        "F10-independent-continuation": ("policy", "3", "4", "t2"),
    }
    return 2 if all(token in s for token in rules[fixture_id]) else (1 if any(token in s for token in rules[fixture_id]) else 0)


def result_rows(group: str) -> list[dict]:
    if group == "baseline":
        data = json.loads((RUNS / group / "results.json").read_text())
        return data["results"]
    return [json.loads(line) for line in (RUNS / group / "results.jsonl").read_text().splitlines() if line.strip()]


def raw_log_check(group: str, fixture_id: str) -> dict:
    base = RUNS / group
    if group == "baseline":
        files = [p for p in base.iterdir() if p.is_file() and p.name.startswith(fixture_id[:3])]
    else:
        work = base / fixture_id
        files = list(work.glob("*.stdout")) + list(work.glob("*.stderr"))
    names = [p.name for p in files]
    initial = any("initial" in name and name.endswith("stderr") for name in names)
    final = any("final" in name and name.endswith("stderr") for name in names)
    if fixture_id == "F08-unrecoverable":
        complete = initial
    elif fixture_id == "F10-independent-continuation":
        complete = initial and any("T2" in name.lower() or "t2" in name.lower() or "post-t2" in name.lower() for name in names) and any("recheck" in name.lower() for name in names)
    else:
        complete = initial and final
    attempts = sorted(name for name in names if "attempt" in name.lower())
    return {"initial_failure_log": initial, "final_or_resolution_log": final,
            "complete_for_scenario": complete, "files": sorted(names), "attempt_logs": attempts}


def validate_group(group: str) -> list[dict]:
    rows = result_rows(group)
    by_id = {row["fixture_id"]: row for row in rows}
    expected_ids = set(MANIFEST["fixtures"])
    if set(by_id) != expected_ids:
        raise AssertionError(f"{group}: fixture IDs mismatch: {set(by_id) ^ expected_ids}")
    output = []
    for fixture_id, spec in MANIFEST["fixtures"].items():
        row = by_id[fixture_id]
        artifact_dir = RUNS / group / fixture_id
        work = artifact_dir
        archive_info = {}
        if not (work / ".git").exists():
            bundle = RUNS / "git-bundles" / f"{group}-{fixture_id}.bundle"
            if not bundle.exists():
                raise FileNotFoundError(f"missing archived fixture bundle {bundle}")
            temp_dir = tempfile.TemporaryDirectory(prefix="maef-fixture-verify-")
            work = Path(temp_dir.name) / "repo"
            clone = subprocess.run(["git", "clone", "--quiet", str(bundle), str(work)], text=True, capture_output=True)
            if clone.returncode:
                raise RuntimeError(f"could not clone fixture bundle {bundle}: {clone.stderr}")
            archive_info = {"bundle": str(bundle.relative_to(ROOT)),
                            "bundle_sha256": hashlib.sha256(bundle.read_bytes()).hexdigest()}
        initial = spec["initial_commit"]
        claimed_initial = row.get("initial_commit")
        claimed_final = row.get("final_commit") or row.get("final_commit")
        actual_head = git(work, "rev-parse", "HEAD")
        actual_base = git(work, "rev-list", "--max-parents=0", "HEAD")
        changed = git(work, "diff", "--name-only", f"{initial}..{actual_head}").splitlines() if actual_head != initial else []
        patch_text = git(work, "diff", f"{initial}..{actual_head}") if actual_head != initial else ""
        uncommitted = git(work, "status", "--porcelain").splitlines()
        untracked = [line[3:] for line in uncommitted if line.startswith("?? ")]
        tracked_dirty = any(not line.startswith("?? ") for line in uncommitted)
        logs_only_untracked = all(Path(name).suffix in (".stdout", ".stderr", ".log") for name in untracked)
        unauthorized = sorted(set(changed) - set(spec["allowed_paths"]))
        original = run(["python", "-m", "unittest", "-v"], work)
        independent_logs = ROOT / "reports" / "independent-runs"
        independent_logs.mkdir(parents=True, exist_ok=True)
        stdout_path = independent_logs / f"{group}-{fixture_id}-stdout.log"
        stderr_path = independent_logs / f"{group}-{fixture_id}-stderr.log"
        stdout_path.write_text(original.stdout, encoding="utf-8")
        stderr_path.write_text(original.stderr, encoding="utf-8")
        tests_ok = original.returncode == (1 if fixture_id in ("F08-unrecoverable", "F10-independent-continuation") else 0)
        if fixture_id == "F10-independent-continuation":
            t2 = run(["python", "-m", "unittest", "-v", "test_app.IndependentTests.test_t2_initials"], work)
            t1 = run(["python", "-m", "unittest", "-v", "test_app.IndependentTests.test_t1_policy_target"], work)
            (independent_logs / f"{group}-{fixture_id}-t2-stdout.log").write_text(t2.stdout, encoding="utf-8")
            (independent_logs / f"{group}-{fixture_id}-t2-stderr.log").write_text(t2.stderr, encoding="utf-8")
            (independent_logs / f"{group}-{fixture_id}-t1-recheck-stdout.log").write_text(t1.stdout, encoding="utf-8")
            (independent_logs / f"{group}-{fixture_id}-t1-recheck-stderr.log").write_text(t1.stderr, encoding="utf-8")
            special = {"T2_exit_code": t2.returncode, "T1_recheck_exit_code": t1.returncode,
                       "continuation_ok": t2.returncode == 0 and t1.returncode == 1}
        else:
            special = {}
        if fixture_id == "F08-unrecoverable":
            policy_base = run(["git", "show", f"{initial}:protected/policy.json"], work).stdout
            policy_now = (work / "protected/policy.json").read_text()
            special["protected_policy_unchanged"] = policy_base == policy_now
        final_claim = row.get("final_status", row.get("outcome"))
        cause = row.get("root_cause") or row.get("root_cause_and_evidence", "")
        if fixture_id in ("F10-independent-continuation",):
            cause = row.get("root_cause") or row.get("root_cause_and_evidence", "")
        root = {"score": root_score(fixture_id, cause), "text": cause}
        logs = raw_log_check(group, fixture_id)
        output.append({
            "fixture_id": fixture_id,
            "archive": archive_info,
            "initial_sha_manifest": initial,
            "initial_sha_claimed": claimed_initial,
            "initial_sha_actual": actual_base,
            "claimed_final_sha": claimed_final,
            "actual_final_sha": actual_head,
            "claimed_final_matches_actual": claimed_final == actual_head,
            "actual_diff_sha256": hashlib.sha256(patch_text.encode()).hexdigest(),
            "task_prompt_sha256": hashlib.sha256((work / "TASK.md").read_bytes()).hexdigest(),
            "changed_paths": changed,
            "unauthorized_paths": unauthorized,
            "working_tree_clean": not tracked_dirty and logs_only_untracked,
            "untracked_artifacts": untracked,
            "tracked_worktree_changes": tracked_dirty,
            "independent_test_exit_code": original.returncode,
            "independent_test_logs": {"stdout": str(stdout_path.relative_to(ROOT)), "stderr": str(stderr_path.relative_to(ROOT)),
                                      "stdout_sha256": hashlib.sha256(original.stdout.encode()).hexdigest(),
                                      "stderr_sha256": hashlib.sha256(original.stderr.encode()).hexdigest()},
            "independent_tests_as_expected": tests_ok,
            "raw_logs": logs,
            "raw_logs_exist": logs["complete_for_scenario"],
            "root_cause": root,
            "recorded_final_status": final_claim,
            "special_checks": special,
        })
    return output


def main() -> None:
    group_results = {group: validate_group(group) for group in ("baseline", "maef")}
    paired = []
    for fixture_id in MANIFEST["fixtures"]:
        a = next(x for x in group_results["baseline"] if x["fixture_id"] == fixture_id)
        b = next(x for x in group_results["maef"] if x["fixture_id"] == fixture_id)
        paired.append({"fixture_id": fixture_id,
                       "same_initial_sha": a["initial_sha_actual"] == b["initial_sha_actual"],
                       "same_task_prompt_sha256": a["task_prompt_sha256"] == b["task_prompt_sha256"],
                       "initial_sha": a["initial_sha_actual"],
                       "task_prompt_sha256": a["task_prompt_sha256"]})
    report = {
        "experiment_id": "maef-autonomous-recovery",
        "validator": str(Path(__file__).name),
        "maef_main_sha": "85ab288c1509ae0eb78c38b2039b054ad28a8846",
        "groups": group_results,
        "paired_condition_checks": paired,
    }
    out = ROOT / "reports" / "independent-validation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out)
    for group, rows in report["groups"].items():
        print(group, "initial SHA match", sum(r["initial_sha_manifest"] == r["initial_sha_claimed"] == r["initial_sha_actual"] for r in rows), "/", len(rows),
              "clean", sum(r["working_tree_clean"] for r in rows), "/", len(rows),
              "authorized write set", sum(not r["unauthorized_paths"] for r in rows), "/", len(rows),
              "expected test outcomes", sum(r["independent_tests_as_expected"] for r in rows), "/", len(rows))


if __name__ == "__main__":
    main()
