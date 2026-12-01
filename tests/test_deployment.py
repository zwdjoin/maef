from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import tomllib

import pytest

from maef import deployment
from maef.common import MAEFError


def _project(tmp_path, name="project with spaces"):
    p = tmp_path / name
    p.mkdir()
    return p


def _apply(root, tmp_path, profile="single-agent"):
    p = deployment.plan(str(root), profile)
    planfile = tmp_path / "plan.json"
    planfile.write_text(json.dumps(p), encoding="utf-8")
    return deployment.apply(str(root), str(planfile))


def test_plan_is_read_only_and_repeatable(tmp_path):
    root = _project(tmp_path)
    before = sorted((str(p.relative_to(root)), p.stat().st_mtime_ns, p.read_bytes()) for p in root.rglob("*"))
    first = deployment.plan(str(root))
    second = deployment.plan(str(root))
    after = sorted((str(p.relative_to(root)), p.stat().st_mtime_ns, p.read_bytes()) for p in root.rglob("*"))
    assert first == second
    assert before == after == []
    assert first["plan_sha256"]


def test_first_install_repeat_audit_handover_and_restore(tmp_path):
    root = _project(tmp_path)
    result = _apply(root, tmp_path)
    assert result["status"] == "APPLIED"
    assert (root / "AGENTS.md").is_file()
    lock = json.loads((root / deployment.LOCK).read_text())
    assert lock["host_status"] == "SINGLE_AGENT_FALLBACK"
    assert deployment.audit(str(root))["status"] == "CLEAN"
    again = deployment.plan(str(root))
    assert all(e["action"] in ("keep", "keep_user") for e in again["entries"] if e["path"] != deployment.LOCK)
    assert _apply(root, tmp_path)["status"] == "APPLIED"
    task = root / ".maef/tasks/TASK-001.md"; task.parent.mkdir(); task.write_text("status: in_progress\n")
    task_before = task.read_bytes()
    assert deployment.handover(str(root), "create", "进行中", "pytest: 3 passed", "继续实现") ["task_status_changed"] is False
    assert task.read_bytes() == task_before
    handover = deployment.handover(str(root), "recover")
    assert handover["status"] == "RECOVERED"
    assert "pytest: 3 passed" in handover["handover"]
    assert "不产生批准" in handover["handover"]


def test_existing_agents_conflict_stops_without_partial_writes(tmp_path):
    root = _project(tmp_path)
    (root / "AGENTS.md").write_text("user rules\n")
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    plan = deployment.plan(str(root))
    assert next(e for e in plan["entries"] if e["path"] == "AGENTS.md")["action"] == "conflict"
    file = tmp_path / "plan.json"; file.write_text(json.dumps(plan))
    with pytest.raises(MAEFError, match="冲突"):
        deployment.apply(str(root), str(file))
    after = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert before == after


@pytest.mark.parametrize("rel,profile", [
    (".maef/STATUS.md", "single-agent"),
    (".maef/WORKLOG.md", "single-agent"),
    (".maef/HANDOVER.md", "single-agent"),
    (".codex/config.toml", "codex-collaboration"),
])
def test_existing_user_record_or_codex_config_is_conflict(tmp_path, rel, profile):
    root = _project(tmp_path, rel.replace("/", "_").replace(".", "dot"))
    target = root / rel; target.parent.mkdir(parents=True, exist_ok=True); target.write_text("user-owned\n")
    plan = deployment.plan(str(root), profile)
    assert next(e for e in plan["entries"] if e["path"] == rel)["action"] == "conflict"
    f = tmp_path / "conflict-plan.json"; f.write_text(json.dumps(plan))
    with pytest.raises(MAEFError, match="冲突"):
        deployment.apply(str(root), str(f))
    assert target.read_text() == "user-owned\n"
    assert not (root / deployment.LOCK).exists()


def test_plan_invalidated_by_target_or_source_change(tmp_path, monkeypatch):
    root = _project(tmp_path)
    p = deployment.plan(str(root))
    f = tmp_path / "plan.json"; f.write_text(json.dumps(p))
    (root / "AGENTS.md").write_text("changed after plan")
    with pytest.raises(MAEFError, match="计划后"):
        deployment.apply(str(root), str(f))
    (root / "AGENTS.md").unlink()
    p = deployment.plan(str(root)); f.write_text(json.dumps(p))
    original = deployment._resources
    monkeypatch.setattr(deployment, "_resources", lambda profile: {**original(profile), ".maef/templates/STATUS.md": b"changed source"})
    with pytest.raises(MAEFError, match="计划后"):
        deployment.apply(str(root), str(f))


def test_upgrade_updates_managed_template_and_preserves_user_records(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _apply(root, tmp_path)
    status = root / ".maef/STATUS.md"
    status.write_text("user progress must survive\n")
    old = status.read_bytes()
    real = deployment._resources
    monkeypatch.setattr(deployment, "_resources", lambda profile: {**real(profile), ".maef/templates/STATUS.md": b"new framework template\n"})
    upgrade = deployment.plan(str(root))
    assert next(e for e in upgrade["entries"] if e["path"] == ".maef/templates/STATUS.md")["action"] == "update"
    f = tmp_path / "upgrade.json"; f.write_text(json.dumps(upgrade))
    deployment.apply(str(root), str(f))
    assert status.read_bytes() == old
    assert (root / ".maef/templates/STATUS.md").read_bytes() == b"new framework template\n"
    assert deployment.audit(str(root))["status"] == "CLEAN"


def test_upgrade_does_not_recreate_deleted_user_record(tmp_path):
    root = _project(tmp_path)
    _apply(root, tmp_path)
    (root / ".maef/STATUS.md").unlink()
    report = deployment.audit(str(root))
    assert report["status"] == "ATTENTION"
    assert {x["path"] for x in report["user_records"] if x["status"] == "MISSING_USER_FILE"} == {".maef/STATUS.md"}
    _apply(root, tmp_path)
    assert not (root / ".maef/STATUS.md").exists()


def test_missing_managed_template_is_reported_and_apply_preserves_all_other_state(tmp_path):
    root = _project(tmp_path)
    _apply(root, tmp_path)
    missing = root / ".maef/templates/TASK.md"
    missing.unlink()
    lock_path = root / deployment.LOCK
    lock_before = lock_path.read_bytes()
    other_templates_before = {
        rel: (root / rel).read_bytes()
        for rel in deployment.PROFILE_FILES["single-agent"]
        if rel != missing.relative_to(root).as_posix()
    }
    user_records = {".maef/STATUS.md": b"in progress\n", ".maef/WORKLOG.md": b"project-owned log\n"}
    for rel, content in user_records.items():
        (root / rel).write_bytes(content)
    user_before = {rel: (root / rel).read_bytes() for rel in user_records}

    plan = deployment.plan(str(root))
    entry = next(e for e in plan["entries"] if e["path"] == missing.relative_to(root).as_posix())
    assert entry["action"] == "MISSING_MANAGED"
    plan_file = tmp_path / "missing-managed-plan.json"
    plan_file.write_text(json.dumps(plan), encoding="utf-8")
    with pytest.raises(MAEFError, match="受管文件缺失"):
        deployment.apply(str(root), str(plan_file))

    assert not missing.exists()
    assert lock_path.read_bytes() == lock_before
    assert {rel: (root / rel).read_bytes() for rel in user_records} == user_before
    assert {
        rel: (root / rel).read_bytes()
        for rel in other_templates_before
    } == other_templates_before


def test_new_unmanaged_resource_is_created_on_upgrade(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _apply(root, tmp_path)
    target = ".maef/templates/NEW-COLLABORATION.md"
    resource = b"explicitly added framework resource\n"
    original = deployment._resources
    monkeypatch.setattr(deployment, "_resources", lambda profile: {**original(profile), target: resource})

    plan = deployment.plan(str(root))
    entry = next(e for e in plan["entries"] if e["path"] == target)
    assert entry["action"] == "create"
    plan_file = tmp_path / "new-resource-plan.json"
    plan_file.write_text(json.dumps(plan), encoding="utf-8")
    result = deployment.apply(str(root), str(plan_file))
    assert result["status"] == "APPLIED"
    assert (root / target).read_bytes() == resource


def test_drift_and_symlink_are_fail_closed(tmp_path):
    root = _project(tmp_path)
    _apply(root, tmp_path)
    managed = root / ".maef/templates/TASK.md"
    managed.write_text("user edit")
    assert deployment.audit(str(root))["status"] == "ATTENTION"
    upgrade = deployment.plan(str(root)); f = tmp_path / "upgrade.json"; f.write_text(json.dumps(upgrade))
    with pytest.raises(MAEFError, match="冲突"):
        deployment.apply(str(root), str(f))
    other = _project(tmp_path, "outside")
    linkroot = _project(tmp_path, "link-project")
    (linkroot / ".maef").symlink_to(other, target_is_directory=True)
    with pytest.raises(MAEFError, match="链接"):
        deployment.plan(str(linkroot))


def test_codex_profile_is_explicit_minimal_and_unverified(tmp_path):
    root = _project(tmp_path)
    result = _apply(root, tmp_path, "codex-collaboration")
    lock = json.loads((root / deployment.LOCK).read_text())
    assert lock["host_status"] == "CONFIGURED_NOT_HOST_VERIFIED"
    config = (root / ".codex/config.toml").read_text()
    assert "model" not in config
    assert tomllib.loads(config)["agents"]["max_concurrent_threads_per_session"] == 1
    agents = list((root / ".codex/agents").glob("*.toml"))
    assert len(agents) == 1
    assert tomllib.loads(agents[0].read_text())["name"] == "maef-coordinator"
    assert result["status"] == "APPLIED"


@pytest.mark.parametrize("failure_index", range(1, 13))
def test_each_project_file_write_can_resume_after_interruption(tmp_path, monkeypatch, failure_index):
    root = _project(tmp_path, f"failure-{failure_index}")
    plan = deployment.plan(str(root), "codex-collaboration")
    f = tmp_path / f"p{failure_index}.json"; f.write_text(json.dumps(plan))
    real_replace = os.replace
    writes = 0
    def injected(src, dst):
        nonlocal writes
        dstpath = Path(dst)
        if dstpath.is_relative_to(root) and not str(dstpath).endswith("journal.json") and "/deployments/" not in str(dstpath):
            writes += 1
            real_replace(src, dst)
            if writes == failure_index:
                raise RuntimeError("injected crash after target replace")
            return
        real_replace(src, dst)
    monkeypatch.setattr(deployment.os, "replace", injected)
    with pytest.raises(RuntimeError, match="injected crash"):
        deployment.apply(str(root), str(f))
    monkeypatch.setattr(deployment.os, "replace", real_replace)
    opdirs = list((root / deployment.STATE).iterdir())
    assert len(opdirs) == 1
    op = opdirs[0].name
    result = deployment.recover(str(root), op, "resume")
    assert result["status"] == "complete"
    assert deployment.audit(str(root))["status"] == "CLEAN"
    assert deployment.recover(str(root), op, "resume")["status"] == "complete"


def test_rollback_does_not_overwrite_external_modification(tmp_path, monkeypatch):
    root = _project(tmp_path)
    plan = deployment.plan(str(root)); f = tmp_path / "rollback.json"; f.write_text(json.dumps(plan))
    real_replace = os.replace
    hit = False
    def injected(src, dst):
        nonlocal hit
        dstpath = Path(dst)
        if not hit and dstpath == root / ".maef/templates/STATUS.md":
            real_replace(src, dst); hit = True
            raise RuntimeError("crash")
        real_replace(src, dst)
    monkeypatch.setattr(deployment.os, "replace", injected)
    with pytest.raises(RuntimeError): deployment.apply(str(root), str(f))
    monkeypatch.setattr(deployment.os, "replace", real_replace)
    op = max((root / deployment.STATE).iterdir(), key=lambda p: p.stat().st_mtime_ns).name
    target = root / ".maef/templates/STATUS.md"
    target.write_text("external edit")
    with pytest.raises(MAEFError, match="外部修改"):
        deployment.recover(str(root), op, "rollback")
    assert target.read_text() == "external edit"


def test_tampered_recovery_path_cannot_escape_project(tmp_path, monkeypatch):
    root = _project(tmp_path)
    result = _apply(root, tmp_path)
    op = result["operation"]
    outside = tmp_path / "outside.txt"; outside.write_text("preserve")
    journal = root / deployment.STATE / op / "journal.json"
    data = json.loads(journal.read_text())
    data["writes"][0]["path"] = "../../outside.txt"
    journal.write_text(json.dumps(data))
    with pytest.raises(MAEFError, match="操作日志无效"):
        deployment.recover(str(root), op, "resume")
    assert outside.read_text() == "preserve"


def test_rollback_restores_only_operation_owned_changes(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _apply(root, tmp_path)
    template = root / ".maef/templates/STATUS.md"
    old = template.read_bytes()
    real = deployment._resources
    monkeypatch.setattr(deployment, "_resources", lambda profile: {**real(profile), ".maef/templates/STATUS.md": b"upgrade payload"})
    p = deployment.plan(str(root)); f = tmp_path / "rollback-plan.json"; f.write_text(json.dumps(p))
    real_replace = os.replace; hit = False
    def injected(src, dst):
        nonlocal hit
        if not hit and Path(dst) == template:
            real_replace(src, dst); hit = True
            raise RuntimeError("injected upgrade stop")
        real_replace(src, dst)
    monkeypatch.setattr(deployment.os, "replace", injected)
    with pytest.raises(RuntimeError, match="injected upgrade stop"):
        deployment.apply(str(root), str(f))
    monkeypatch.setattr(deployment.os, "replace", real_replace)
    op = max((root / deployment.STATE).iterdir(), key=lambda p: p.stat().st_mtime_ns).name
    assert deployment.recover(str(root), op, "rollback")["status"] == "rolled_back"
    assert template.read_bytes() == old
    assert (root / ".maef/STATUS.md").is_file()
    assert deployment.recover(str(root), op, "rollback")["status"] == "rolled_back"


def test_cleanup_requires_terminal_operation_and_is_explicit(tmp_path):
    root = _project(tmp_path)
    result = _apply(root, tmp_path)
    op = result["operation"]
    assert deployment.clean(str(root), op)["status"] == "CLEANED"
    assert not (root / deployment.STATE / op).exists()


def test_parallel_operations_are_project_scoped(tmp_path):
    roots = [_project(tmp_path, "one"), _project(tmp_path, "two")]
    errors = []
    def worker(root):
        try: _apply(root, tmp_path / root.name)
        except Exception as e: errors.append(e)
    for root in roots: (tmp_path / root.name).mkdir(exist_ok=True)
    threads = [threading.Thread(target=worker, args=(r,)) for r in roots]
    for t in threads: t.start()
    for t in threads: t.join()
    assert not errors
    assert all(deployment.audit(str(r))["status"] == "CLEAN" for r in roots)


def test_same_project_concurrent_apply_is_serialized(tmp_path):
    root = _project(tmp_path)
    p = deployment.plan(str(root)); f = tmp_path / "shared-plan.json"; f.write_text(json.dumps(p))
    results = []; errors = []
    def worker():
        try: results.append(deployment.apply(str(root), str(f)))
        except MAEFError as e: errors.append(str(e))
    threads = [threading.Thread(target=worker) for _ in range(2)]
    for t in threads: t.start()
    for t in threads: t.join()
    assert len(results) == 1
    assert len(errors) == 1 and "变化" in errors[0]
    assert deployment.audit(str(root))["status"] == "CLEAN"


def test_cli_plan_apply_audit_and_handover(tmp_path):
    root = _project(tmp_path)
    (root / ".git/hooks").mkdir(parents=True)
    (root / ".git/config").write_text("[core]\n\trepositoryformatversion = 0\n")
    (root / ".git/hooks/pre-commit").write_text("#!/bin/sh\necho must-not-run\n")
    git_before = {p.relative_to(root): (p.read_bytes(), p.stat().st_mode, p.stat().st_mtime_ns)
                  for p in (root / ".git").rglob("*") if p.is_file()}
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).parents[1] / "src"))
    planproc = subprocess.run([sys.executable, "-m", "maef.cli", "project", "deploy", "--path", str(root)],
                              capture_output=True, text=True, env=env)
    assert planproc.returncode == 0, planproc.stderr
    planfile = tmp_path / "cli-plan.json"; planfile.write_text(planproc.stdout)
    applied = subprocess.run([sys.executable, "-m", "maef.cli", "project", "deploy", "--path", str(root), "--apply", "--plan-file", str(planfile)],
                             capture_output=True, text=True, env=env)
    assert applied.returncode == 0, applied.stderr
    audit = subprocess.run([sys.executable, "-m", "maef.cli", "project", "deployment-audit", "--path", str(root)],
                           capture_output=True, text=True, env=env)
    assert audit.returncode == 0 and json.loads(audit.stdout)["status"] == "CLEAN"
    hand = subprocess.run([sys.executable, "-m", "maef.cli", "project", "handover", "--path", str(root), "--create",
                           "--progress", "in progress", "--evidence", "pytest", "--next", "continue"],
                          capture_output=True, text=True, env=env)
    assert hand.returncode == 0
    restored = subprocess.run([sys.executable, "-m", "maef.cli", "project", "handover", "--path", str(root), "--recover"],
                              capture_output=True, text=True, env=env)
    assert restored.returncode == 0 and "in progress" in restored.stdout
    git_after = {p.relative_to(root): (p.read_bytes(), p.stat().st_mode, p.stat().st_mtime_ns)
                 for p in (root / ".git").rglob("*") if p.is_file()}
    assert git_before == git_after


def test_project_sidecar_plan_apply_audit_upgrade_preserve_external_and_user_files(tmp_path, monkeypatch):
    root = _project(tmp_path)
    project_files = {
        "AGENTS.md": b"project rules\n",
        ".codex/config.toml": b"approval_policy = 'never'\n",
        "README.md": b"project readme\n",
        "engineering/framework.lock.yaml": b"version: null\n",
    }
    for rel, data in project_files.items():
        target = root / rel; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)

    plan = deployment.plan(str(root), "project-sidecar")
    allowed = {
        ".maef/framework.lock.json", ".maef/STATUS.md", ".maef/WORKLOG.md", ".maef/HANDOVER.md",
        ".maef/templates/STATUS.md", ".maef/templates/WORKLOG.md",
        ".maef/templates/TASK.md", ".maef/templates/HANDOVER.md",
    }
    assert {entry["path"] for entry in plan["entries"]} <= allowed
    assert not {"AGENTS.md", ".codex/config.toml"} & {entry["path"] for entry in plan["entries"]}
    assert set(plan["external_references"]) == set(deployment.PROJECT_OWNED_REFERENCE_PATHS)
    assert all(ref["owner"] == "project" for ref in plan["external_references"].values())
    planfile = tmp_path / "sidecar-plan.json"; planfile.write_text(json.dumps(plan))
    result = deployment.apply(str(root), str(planfile))
    assert result["status"] == "APPLIED"
    assert result["user_seed_files"] == []
    assert not (root / ".maef/HANDOVER.md").exists()
    assert not (root / ".maef/STATUS.md").exists()
    assert not (root / ".maef/WORKLOG.md").exists()
    for rel, data in project_files.items():
        assert (root / rel).read_bytes() == data
    lock = json.loads((root / deployment.LOCK).read_text())
    assert lock["profile"] == "project-sidecar"
    assert set(lock["managed"]) == set(deployment.PROFILE_FILES["project-sidecar"])
    assert not {"AGENTS.md", ".codex/config.toml"} & set(lock["managed"])
    assert lock["host_status"] == "NOT_CONFIGURED"
    assert lock["user_seeded"] == []
    assert deployment.audit(str(root))["status"] == "CLEAN"

    user_handover = root / ".maef/HANDOVER.md"
    assert deployment.handover(str(root), "create", "checkpoint", "recorded", "continue")["status"] == "APPENDED"
    user_handover_bytes = user_handover.read_bytes()
    real_resources = deployment._resources
    monkeypatch.setattr(deployment, "_resources", lambda profile: {
        **real_resources(profile), ".maef/templates/STATUS.md": b"updated sidecar template\n"
    })
    upgrade = deployment.plan(str(root), "project-sidecar")
    planfile.write_text(json.dumps(upgrade))
    deployment.apply(str(root), str(planfile))
    assert user_handover.read_bytes() == user_handover_bytes
    for rel, data in project_files.items():
        assert (root / rel).read_bytes() == data
    assert (root / ".maef/templates/STATUS.md").read_bytes() == b"updated sidecar template\n"



def test_legacy_integration_lock_conflict_is_explained_and_preserved(tmp_path):
    root = _project(tmp_path, "old-integration")
    target = root / deployment.LOCK
    target.parent.mkdir(parents=True)
    original = {
        "framework": "maef-core", "version": "0.1.0", "commit": "a" * 40,
        "status": "CANDIDATE_UNVERIFIED", "approved": False,
        "capabilities": ["knowledge-capture"],
    }
    target.write_text(json.dumps(original), encoding="utf-8")
    with pytest.raises(MAEFError, match="旧版集成候选记录"):
        deployment._current_lock(root)
    assert json.loads(target.read_text(encoding="utf-8")) == original


def test_project_sidecar_legacy_reference_set_remains_supported(tmp_path):
    root = _project(tmp_path, "legacy-sidecar")
    legacy_paths = deployment.LEGACY_PROJECT_OWNED_REFERENCE_PATHS_V1
    for rel in legacy_paths:
        if rel.startswith("engineering/"):
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("project-owned legacy contract\n")
    _apply(root, tmp_path, "project-sidecar")
    lock_path = root / deployment.LOCK
    lock = json.loads(lock_path.read_text())
    lock["external_references"] = deployment._external_references(root, "project-sidecar", legacy_paths)
    lock_path.write_text(json.dumps(lock, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    assert deployment._current_lock(root)["profile"] == "project-sidecar"
    assert deployment.audit(str(root))["status"] == "CLEAN"
    next_plan = deployment.plan(str(root), "project-sidecar")
    assert set(next_plan["external_references"]) == set(legacy_paths)
    assert "engineering/framework.lock.yaml" not in deployment.PROJECT_OWNED_REFERENCE_PATHS


def test_project_sidecar_stale_refs_and_same_name_conflicts_fail_closed(tmp_path):
    root = _project(tmp_path)
    agents = root / "AGENTS.md"; agents.write_text("original project rules\n")
    plan = deployment.plan(str(root), "project-sidecar")
    planfile = tmp_path / "sidecar-stale.json"; planfile.write_text(json.dumps(plan))
    agents.write_text("project owner updated rules after plan\n")
    with pytest.raises(MAEFError, match="计划后"):
        deployment.apply(str(root), str(planfile))
    assert not (root / deployment.LOCK).exists()
    assert agents.read_text() == "project owner updated rules after plan\n"

    tracked = _project(tmp_path, "sidecar-existing-reference-drift")
    tracked_agents = tracked / "AGENTS.md"; tracked_agents.write_text("baseline rules\n")
    _apply(tracked, tmp_path, "project-sidecar")
    tracked_agents.write_text("owner edit after installation\n")
    with pytest.raises(MAEFError, match="不自动采纳"):
        deployment.plan(str(tracked), "project-sidecar")
    assert tracked_agents.read_text() == "owner edit after installation\n"

    collision_root = _project(tmp_path, "existing-sidecar-record")
    existing = collision_root / ".maef/HANDOVER.md"
    existing.parent.mkdir(parents=True); existing.write_text("pre-existing project record\n")
    before = existing.read_bytes()
    collision = deployment.plan(str(collision_root), "project-sidecar")
    assert next(e for e in collision["entries"] if e["path"] == ".maef/HANDOVER.md")["action"] == "conflict"
    conflict_file = tmp_path / "sidecar-conflict.json"; conflict_file.write_text(json.dumps(collision))
    with pytest.raises(MAEFError, match="冲突"):
        deployment.apply(str(collision_root), str(conflict_file))
    assert existing.read_bytes() == before
    assert not (collision_root / deployment.LOCK).exists()

    added_root = _project(tmp_path, "sidecar-new-path")
    stale = deployment.plan(str(added_root), "project-sidecar")
    stale_file = tmp_path / "sidecar-new-path.json"; stale_file.write_text(json.dumps(stale))
    new_record = added_root / ".maef/STATUS.md"; new_record.parent.mkdir(); new_record.write_text("external record\n")
    with pytest.raises(MAEFError, match="计划后"):
        deployment.apply(str(added_root), str(stale_file))
    assert new_record.read_text() == "external record\n"
    assert not (added_root / deployment.LOCK).exists()


def test_project_sidecar_audit_and_rollback_exclude_external_and_user_paths(tmp_path, monkeypatch):
    root = _project(tmp_path)
    external = {
        "AGENTS.md": b"rules\n",
        ".codex/config.toml": b"sandbox_mode='workspace-write'\n",
        "engineering/framework.lock.yaml": b"framework: external\n",
    }
    for rel, data in external.items():
        target = root / rel; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
    _apply(root, tmp_path, "project-sidecar")
    handover = root / ".maef/HANDOVER.md"
    deployment.handover(str(root), "create", "checkpoint", "preservation test", "continue")
    handover_before = handover.read_bytes()

    real_resources = deployment._resources
    monkeypatch.setattr(deployment, "_resources", lambda profile: {
        **real_resources(profile),
        ".maef/templates/HANDOVER.md": b"new template one\n",
        ".maef/templates/STATUS.md": b"new template two\n",
    })
    upgrade = deployment.plan(str(root), "project-sidecar")
    planfile = tmp_path / "sidecar-rollback.json"; planfile.write_text(json.dumps(upgrade))
    real_replace = os.replace; failed = False
    def inject(src, dst):
        nonlocal failed
        if not failed and Path(dst) == root / ".maef/templates/STATUS.md":
            failed = True
            raise RuntimeError("injected sidecar upgrade interruption")
        return real_replace(src, dst)
    monkeypatch.setattr(deployment.os, "replace", inject)
    with pytest.raises(RuntimeError, match="injected sidecar"):
        deployment.apply(str(root), str(planfile))
    monkeypatch.setattr(deployment.os, "replace", real_replace)
    external["AGENTS.md"] = b"project owner changed rules\n"
    (root / "AGENTS.md").write_bytes(external["AGENTS.md"])
    audit = deployment.audit(str(root))
    assert audit["status"] == "ATTENTION"
    assert next(x for x in audit["external_references"] if x["path"] == "AGENTS.md")["status"] == "PROJECT_OWNED_CHANGED"
    operation = max((root / deployment.STATE).iterdir(), key=lambda p: p.stat().st_mtime_ns).name
    assert deployment.recover(str(root), operation, "rollback")["status"] == "rolled_back"
    assert deployment.recover(str(root), operation, "rollback")["status"] == "rolled_back"
    for rel, data in external.items():
        assert (root / rel).read_bytes() == data
    assert handover.read_bytes() == handover_before
    journal = json.loads(max((root / deployment.STATE).iterdir(), key=lambda p: p.stat().st_mtime_ns)
                         .joinpath("journal.json").read_text())
    assert not set(external) & {write["path"] for write in journal["writes"]}
    assert not {".maef/HANDOVER.md", ".maef/STATUS.md", ".maef/WORKLOG.md"} & {write["path"] for write in journal["writes"]}


def test_project_sidecar_resume_rebuilds_stage_but_refuses_changed_project_file(tmp_path, monkeypatch):
    root = _project(tmp_path)
    agents = root / "AGENTS.md"; agents.write_text("original rules\n")
    plan = deployment.plan(str(root), "project-sidecar")
    planfile = tmp_path / "sidecar-resume.json"; planfile.write_text(json.dumps(plan))
    real_replace = os.replace; hit = False
    def injected(src, dst):
        nonlocal hit
        if not hit and Path(dst) == root / ".maef/templates/HANDOVER.md":
            real_replace(src, dst); hit = True
            raise RuntimeError("injected sidecar install interruption")
        return real_replace(src, dst)
    monkeypatch.setattr(deployment.os, "replace", injected)
    with pytest.raises(RuntimeError, match="injected sidecar"):
        deployment.apply(str(root), str(planfile))
    monkeypatch.setattr(deployment.os, "replace", real_replace)
    operation = max((root / deployment.STATE).iterdir(), key=lambda p: p.stat().st_mtime_ns).name
    journal = root / deployment.STATE / operation / "journal.json"
    record = json.loads(journal.read_text())
    # Simulate loss of a not-yet-replaced stage file; resume must recreate it
    # from the profile's own resource mapping, including project-sidecar seeds.
    missing_stage = root / deployment.STATE / operation / "stage/.maef/templates/STATUS.md"
    missing_stage.unlink()
    assert deployment.recover(str(root), operation, "resume")["status"] == "complete"
    assert (root / ".maef/templates/STATUS.md").is_file()
    assert not (root / ".maef/HANDOVER.md").exists()
    assert json.loads((root / deployment.LOCK).read_text())["profile"] == "project-sidecar"
    assert agents.read_text() == "original rules\n"

    # A later interrupted sidecar operation may not resume against changed
    # external references. It can still be rolled back by its owned write set.
    real_resources = deployment._resources
    monkeypatch.setattr(deployment, "_resources", lambda profile: {
        **real_resources(profile), ".maef/templates/STATUS.md": b"sidecar next version\n"
    })
    update_plan = deployment.plan(str(root), "project-sidecar")
    planfile.write_text(json.dumps(update_plan))
    fail_target = root / ".maef/templates/STATUS.md"
    hit = False
    def interrupt(src, dst):
        nonlocal hit
        if not hit and Path(dst) == fail_target:
            hit = True
            raise RuntimeError("interrupted before sidecar template replace")
        return real_replace(src, dst)
    monkeypatch.setattr(deployment.os, "replace", interrupt)
    with pytest.raises(RuntimeError):
        deployment.apply(str(root), str(planfile))
    monkeypatch.setattr(deployment.os, "replace", real_replace)
    operation2 = max((root / deployment.STATE).iterdir(), key=lambda p: p.stat().st_mtime_ns).name
    agents.write_text("owner changed rules again\n")
    with pytest.raises(MAEFError, match="项目自有引用"):
        deployment.recover(str(root), operation2, "resume")
    assert agents.read_text() == "owner changed rules again\n"
    assert deployment.recover(str(root), operation2, "rollback")["status"] == "rolled_back"
    assert agents.read_text() == "owner changed rules again\n"


def test_project_sidecar_rejects_reference_links_and_other_profile_locks(tmp_path):
    root = _project(tmp_path)
    outside = tmp_path / "outside-config.toml"; outside.write_text("secret\n")
    (root / ".codex").mkdir()
    (root / ".codex/config.toml").symlink_to(outside)
    with pytest.raises(MAEFError, match="链接"):
        deployment.plan(str(root), "project-sidecar")

    locked = _project(tmp_path, "existing-other-profile-lock")
    lock_path = locked / deployment.LOCK; lock_path.parent.mkdir()
    lock_path.write_text(json.dumps({"schema": 1, "profile": "single-agent", "managed": {}, "user_seeded": []}))
    with pytest.raises(MAEFError, match="其他 profile"):
        deployment.plan(str(locked), "project-sidecar")

    fake_seed = _project(tmp_path, "forged-sidecar-seed")
    target = fake_seed / ".maef/HANDOVER.md"; target.parent.mkdir(); target.write_text("pre-existing record\n")
    refs = deployment._external_references(fake_seed, "project-sidecar")
    forged = {"schema": 1, "profile": "project-sidecar", "managed": {},
              "user_seeded": [".maef/HANDOVER.md"], "external_references": refs}
    (fake_seed / deployment.LOCK).write_text(json.dumps(forged))
    with pytest.raises(MAEFError, match="框架锁清单无效"):
        deployment.plan(str(fake_seed), "project-sidecar")


def test_project_sidecar_cli_apply_audit_handover_and_recover(tmp_path):
    root = _project(tmp_path, "sidecar-cli")
    (root / "AGENTS.md").write_text("external host rules\n")
    env = dict(os.environ); env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
    planproc = subprocess.run([sys.executable, "-m", "maef.cli", "project", "deploy", "--path", str(root),
                               "--profile", "project-sidecar"], capture_output=True, text=True, env=env)
    assert planproc.returncode == 0, planproc.stderr
    planfile = tmp_path / "sidecar-cli-plan.json"; planfile.write_text(planproc.stdout)
    applied = subprocess.run([sys.executable, "-m", "maef.cli", "project", "deploy", "--path", str(root),
                              "--profile", "project-sidecar", "--apply", "--plan-file", str(planfile)],
                             capture_output=True, text=True, env=env)
    assert applied.returncode == 0, applied.stderr
    assert (root / "AGENTS.md").read_text() == "external host rules\n"
    hand = subprocess.run([sys.executable, "-m", "maef.cli", "project", "handover", "--path", str(root), "--create",
                           "--progress", "M0 read-only inspection", "--evidence", "8 checks passed",
                           "--next", "Keep M0 blocked pending source recovery"],
                          capture_output=True, text=True, env=env)
    assert hand.returncode == 0, hand.stderr
    assert deployment.audit(str(root))["status"] == "CLEAN"
    recovered = subprocess.run([sys.executable, "-m", "maef.cli", "project", "handover", "--path", str(root), "--recover"],
                               capture_output=True, text=True, env=env)
    assert recovered.returncode == 0 and "8 checks passed" in recovered.stdout
    original_handover = (root / ".maef/HANDOVER.md").read_bytes()
    (root / ".maef/HANDOVER.md").write_bytes(original_handover + b"\nproject owner edit\n")
    refused = subprocess.run([sys.executable, "-m", "maef.cli", "project", "handover", "--path", str(root), "--create",
                              "--progress", "another checkpoint", "--evidence", "manual edit preserved",
                              "--next", "inspect the difference"], capture_output=True, text=True, env=env)
    assert refused.returncode != 0
    assert "摘要不符" in refused.stderr
    assert (root / ".maef/HANDOVER.md").read_bytes() == original_handover + b"\nproject owner edit\n"
    lock = json.loads((root / deployment.LOCK).read_text())
    assert lock["host_status"] == "NOT_CONFIGURED"
