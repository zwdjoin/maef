"""Explicit, recoverable project template deployment and file handover.

The deployer intentionally manages only its private template directory. Files
seeded into a project root become project-owned and are never upgraded.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import time
import uuid

from .common import MAEFError
from importlib import resources

PROFILE_FILES = {
    "single-agent": {
        ".maef/templates/STATUS.md": "STATUS.md",
        ".maef/templates/WORKLOG.md": "WORKLOG.md",
        ".maef/templates/TASK.md": "TASK.md",
        ".maef/templates/HANDOVER.md": "HANDOVER.md",
        ".maef/templates/AGENTS.md": "AGENTS.md",
    },
    "codex-collaboration": {
        ".maef/templates/STATUS.md": "STATUS.md",
        ".maef/templates/WORKLOG.md": "WORKLOG.md",
        ".maef/templates/TASK.md": "TASK.md",
        ".maef/templates/HANDOVER.md": "HANDOVER.md",
        ".maef/templates/AGENTS.md": "AGENTS.md",
        ".codex/config.toml": "codex-config.toml",
        ".codex/agents/maef-coordinator.toml": "maef-coordinator.toml",
    },
    # An explicit sidecar for existing projects. It never owns host entry
    # points (AGENTS.md or .codex configuration); those are observations only.
    "project-sidecar": {
        ".maef/templates/STATUS.md": "STATUS.md",
        ".maef/templates/WORKLOG.md": "WORKLOG.md",
        ".maef/templates/TASK.md": "TASK.md",
        ".maef/templates/HANDOVER.md": "HANDOVER.md",
    },
}
SEEDS = {
    "AGENTS.md": "AGENTS.md",
    ".maef/STATUS.md": "STATUS.md",
    ".maef/WORKLOG.md": "WORKLOG.md",
    ".maef/HANDOVER.md": "HANDOVER.md",
}
PROFILE_SEEDS = {
    "single-agent": SEEDS,
    "codex-collaboration": SEEDS,
    # Existing-project records are created only by explicit project actions,
    # never seeded/adopted during deployment.
    "project-sidecar": {},
}
PROJECT_SIDECAR_GUARD_PATHS = (".maef/STATUS.md", ".maef/WORKLOG.md", ".maef/HANDOVER.md")
PROJECT_OWNED_REFERENCE_PATHS = (
    "AGENTS.md",
    ".codex/config.toml",
    "README.md",
    "CONTEXT.md",
    "PROJECT_STATUS.md",
    "HANDOVER.md",
    ".maef/STATUS.md",
    ".maef/WORKLOG.md",
    ".maef/HANDOVER.md",
)
LEGACY_PROJECT_OWNED_REFERENCE_PATHS_V1 = PROJECT_OWNED_REFERENCE_PATHS + (
    "engineering/project.yaml",
    "engineering/baseline.lock.yaml",
    "engineering/source_manifest.yaml",
    "engineering/framework.lock.yaml",
    "engineering/maef_adapter.yaml",)

LOCK = ".maef/framework.lock.json"
STATE = ".maef/deployments"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json(data) -> bytes:
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def _safe_rel(value: str) -> str:
    p = PurePosixPath(value)
    if p.is_absolute() or not p.parts or any(x in ("", ".", "..") for x in p.parts) or "\\" in value:
        raise MAEFError(f"非法目标路径: {value}")
    return p.as_posix()


def _check_tree(root: Path, rel: str) -> Path:
    rel = _safe_rel(rel)
    cur = root
    for i, part in enumerate(PurePosixPath(rel).parts):
        cur = cur / part
        try:
            cur.lstat()
        except FileNotFoundError:
            continue
        if cur.is_symlink():
            raise MAEFError(f"拒绝链接路径: {rel}")
        if i < len(PurePosixPath(rel).parts) - 1 and not cur.is_dir():
            raise MAEFError(f"目标父路径不是目录: {rel}")
    if not cur.resolve(strict=False).is_relative_to(root):
        raise MAEFError(f"目标路径逃逸: {rel}")
    return cur


def _root(path: str) -> Path:
    p = Path(path).expanduser().absolute()
    if not p.exists() or not p.is_dir() or p.is_symlink():
        raise MAEFError("项目路径必须是已存在的普通目录")
    return p.resolve()


def _resources(profile: str) -> dict[str, bytes]:
    if profile not in PROFILE_FILES:
        raise MAEFError(f"不支持的 profile: {profile}")
    base = resources.files("maef").joinpath("deployment_templates")
    return {target: base.joinpath(source).read_bytes() for target, source in PROFILE_FILES[profile].items()}


def _profile_seeds(profile: str) -> dict[str, str]:
    if profile not in PROFILE_SEEDS:
        raise MAEFError(f"不支持的 profile: {profile}")
    return PROFILE_SEEDS[profile]


def _validate_external_references(profile: str, refs) -> bool:
    if not isinstance(refs, dict):
        return False
    if profile != "project-sidecar":
        return not refs
    if set(refs) not in (set(PROJECT_OWNED_REFERENCE_PATHS), set(LEGACY_PROJECT_OWNED_REFERENCE_PATHS_V1)):
        return False
    for ref in refs.values():
        if not isinstance(ref, dict) or ref.get("owner") != "project":
            return False
        if ref.get("status") == "ABSENT":
            if ref.get("sha256") is not None:
                return False
        elif ref.get("status") == "PRESENT":
            digest = ref.get("sha256")
            if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                return False
        else:
            return False
    return True


def _external_references(root: Path, profile: str, paths=None) -> dict:
    if profile != "project-sidecar":
        return {}
    observed = {}
    for rel in (paths or PROJECT_OWNED_REFERENCE_PATHS):
        data = _read(root, rel)
        observed[rel] = {
            "owner": "project",
            "status": "PRESENT" if data is not None else "ABSENT",
            "sha256": _sha(data) if data is not None else None,
        }
    return observed


def _lock(root: Path):
    try:
        import fcntl
    except ImportError as e:
        raise MAEFError("项目文件写入/恢复当前仅支持提供 flock 的 POSIX 系统") from e
    lock_path = root / ".maef" / "deploy.lock"
    parent = root / ".maef"
    parent.mkdir(parents=True, exist_ok=True)
    if parent.is_symlink():
        raise MAEFError("拒绝 .maef 链接")
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
    fcntl.flock(fd, fcntl.LOCK_EX)
    return fd


def _read(root: Path, rel: str):
    p = _check_tree(root, rel)
    if not p.exists():
        return None
    if not p.is_file():
        raise MAEFError(f"目标不是普通文件: {rel}")
    return p.read_bytes()


def _current_lock(root: Path):
    raw = _read(root, LOCK)
    if raw is None:
        return {"schema": 1, "profile": None, "managed": {}}
    try:
        obj = json.loads(raw)
        if (isinstance(obj, dict) and obj.get("framework") == "maef-core"
                and isinstance(obj.get("commit"), str) and "profile" not in obj):
            raise MAEFError(
                "发现旧版集成候选记录占用了部署锁路径 `.maef/framework.lock.json`；"
                "文件未修改。请先由项目维护者审查并显式迁移该记录，再进行部署"
            )
        managed = obj.get("managed") if isinstance(obj, dict) else None
        if (not isinstance(obj, dict) or obj.get("schema") != 1 or not isinstance(managed, dict)
                or any(not isinstance(k, str) or not isinstance(v, str) or len(v) != 64 for k, v in managed.items())
                or not isinstance(obj.get("user_seeded", []), list)
                or any(not isinstance(x, str) for x in obj.get("user_seeded", []))
                or not isinstance(obj.get("external_references", {}), dict)):
            raise ValueError()
        if not _validate_external_references(obj.get("profile"), obj.get("external_references", {})):
            raise ValueError("external references")
        if obj.get("profile") == "project-sidecar" and obj.get("user_seeded", []) != []:
            raise ValueError("project-sidecar cannot claim user-seeded files")
        return obj
    except MAEFError:
        raise
    except Exception as e:
        raise MAEFError("框架锁清单无效；停止以避免覆盖") from e


def plan(path: str, profile: str | None = None) -> dict:
    root = _root(path)
    lock = _current_lock(root)
    profile = profile or lock.get("profile") or "single-agent"
    payloads = _resources(profile)
    seed_payloads_map = _profile_seeds(profile)
    existing_lock = _read(root, LOCK)
    if existing_lock is not None and lock.get("profile") != profile and (
            lock.get("profile") == "project-sidecar" or profile == "project-sidecar"):
        raise MAEFError("已有部署锁属于其他 profile；禁止隐式采纳或转换")
    reference_paths = PROJECT_OWNED_REFERENCE_PATHS
    if (profile == "project-sidecar" and lock.get("profile") == "project-sidecar"
            and set(lock.get("external_references", {})) == set(LEGACY_PROJECT_OWNED_REFERENCE_PATHS_V1)):
        reference_paths = LEGACY_PROJECT_OWNED_REFERENCE_PATHS_V1
    external_refs = _external_references(root, profile, reference_paths)
    if (profile == "project-sidecar" and existing_lock is not None
            and lock.get("profile") == "project-sidecar"
            and lock.get("external_references") != external_refs):
        raise MAEFError("项目自有引用自上次记录后已变化；停止计划，不自动采纳，请先人工审查")
    desired = dict(payloads)
    lock_data = {"schema": 1, "profile": profile,
                 "framework_version": _version(),
                 "managed": {k: _sha(v) for k, v in payloads.items()},
                 "user_seeded": sorted(seed_payloads_map),
                 "host_status": "CONFIGURED_NOT_HOST_VERIFIED" if profile == "codex-collaboration" else "SINGLE_AGENT_FALLBACK"}
    if profile == "project-sidecar":
        lock_data["host_status"] = "NOT_CONFIGURED"
        lock_data["external_references"] = external_refs
    desired[LOCK] = _json(lock_data)
    seed_payloads = {rel: payloads[f".maef/templates/{source}"] for rel, source in seed_payloads_map.items()}
    seed_paths = set(lock.get("user_seeded", []))
    desired.update(seed_payloads)
    entries = []
    for rel, blob in sorted(desired.items()):
        old = _read(root, rel)
        oldsha = _sha(old) if old is not None else None
        old_managed = lock["managed"].get(rel)
        if rel == LOCK:
            old_managed = _sha(_read(root, LOCK)) if _read(root, LOCK) is not None else None
        if rel in seed_payloads and rel in seed_paths:
            action = "keep_user" if old is not None else "missing_user_file"
        elif old is None and old_managed is not None:
            action = "MISSING_MANAGED"
        elif old is None:
            action = "create"
        elif old_managed is None:
            action = "conflict"
        elif oldsha != old_managed:
            action = "conflict"
        elif oldsha == _sha(blob):
            action = "keep"
        else:
            action = "update"
        entries.append({"path": rel, "action": action, "before_sha256": oldsha,
                        "after_sha256": _sha(blob), "bytes": len(blob)})
    for rel in sorted(set(lock["managed"]) - set(payloads)):
        old = _read(root, rel)
        entries.append({"path": rel, "action": "MISSING_MANAGED" if old is None else "keep_removed_upstream",
                        "before_sha256": _sha(old) if old else None,
                        "after_sha256": None, "bytes": len(old) if old else 0})
    if profile == "project-sidecar" and existing_lock is None:
        for rel in PROJECT_SIDECAR_GUARD_PATHS:
            old = _read(root, rel)
            entries.append({"path": rel, "action": "conflict" if old is not None else "guard_absent",
                            "before_sha256": _sha(old) if old is not None else None,
                            "after_sha256": None, "bytes": len(old) if old is not None else 0})
    src = {k: _sha(v) for k, v in sorted(payloads.items())}
    result = {"schema": 1, "project": str(root), "profile": profile,
              "framework_version": _version(), "source_resources": src,
        "entries": entries, "preconditions": {e["path"]: e["before_sha256"] for e in entries}}
    if profile == "project-sidecar":
        result["external_references"] = external_refs
    result["plan_sha256"] = _sha(_json(result))
    return result


def _version():
    from . import __version__
    return __version__


def _payload_map(profile, external_references=None):
    values = _resources(profile)
    seeds = _profile_seeds(profile)
    values.update({rel: values[f".maef/templates/{source}"] for rel, source in seeds.items()})
    lock = {"schema": 1, "profile": profile, "framework_version": _version(),
            "managed": {k: _sha(v) for k, v in _resources(profile).items()},
            "user_seeded": sorted(seeds),
            "host_status": "CONFIGURED_NOT_HOST_VERIFIED" if profile == "codex-collaboration" else "SINGLE_AGENT_FALLBACK"}
    if profile == "project-sidecar":
        lock["host_status"] = "NOT_CONFIGURED"
        lock["external_references"] = external_references or {}
    values[LOCK] = _json(lock)
    return values


def apply(path: str, plan_file: str) -> dict:
    root = _root(path)
    pobj = json.loads(Path(plan_file).read_text(encoding="utf-8"))
    claimed = pobj.pop("plan_sha256", None)
    if claimed != _sha(_json(pobj)):
        raise MAEFError("计划摘要不匹配")
    if Path(pobj.get("project", "")).resolve() != root:
        raise MAEFError("计划目标项目不匹配")
    fresh = plan(str(root), pobj.get("profile"))
    if fresh["plan_sha256"] != claimed:
        raise MAEFError("计划后源资源或目标前置状态已变化；请重新 plan")
    bad = [e["path"] for e in fresh["entries"] if e["action"] == "conflict"]
    if bad:
        raise MAEFError("检测到文件冲突，停止部署: " + ", ".join(bad))
    missing_managed = [e["path"] for e in fresh["entries"] if e["action"] == "MISSING_MANAGED"]
    if missing_managed:
        raise MAEFError("锁清单中的受管文件缺失；拒绝重建并停止: " + ", ".join(missing_managed))
    payloads = _payload_map(fresh["profile"], fresh.get("external_references"))
    fd = _lock(root)
    try:
        # Recheck all state after obtaining the project-scoped mutex.
        if plan(str(root), fresh["profile"])["plan_sha256"] != claimed:
            raise MAEFError("等待互斥锁期间目标状态变化；请重新 plan")
        op = uuid.uuid4().hex
        oprel = f"{STATE}/{op}"
        stage = _check_tree(root, oprel + "/stage")
        backup = _check_tree(root, oprel + "/backup")
        stage.mkdir(parents=True); backup.mkdir(parents=True)
        journal = {"schema": 1, "operation": op, "project": str(root), "profile": fresh["profile"],
                   "state": "staging", "plan_sha256": claimed,
                   "source_resources": fresh["source_resources"],
                   "external_references": fresh.get("external_references", {}),
                   "user_seeded": sorted(_profile_seeds(fresh["profile"])),
                   "writes": [{"path": e["path"], "before_sha256": e["before_sha256"],
                               "after_sha256": e["after_sha256"], "status": "pending"}
                              for e in sorted(fresh["entries"], key=lambda x: x["path"] == LOCK)
                              if e["action"] in ("create", "update")],
                   "created_at": time.time()}
        jpath = _check_tree(root, oprel + "/journal.json")
        _persist(jpath, journal)
        for w in journal["writes"]:
            rel = w["path"]; blob = payloads[rel]
            staged = stage / rel
            staged.parent.mkdir(parents=True, exist_ok=True)
            with staged.open("wb") as f:
                f.write(blob); f.flush(); os.fsync(f.fileno())
            _fsync_dir(staged.parent)
            before = _read(root, rel)
            if (_sha(before) if before is not None else None) != w["before_sha256"]:
                raise MAEFError(f"暂存期间目标发生变化，停止: {rel}")
            if before is not None:
                b = backup / rel; b.parent.mkdir(parents=True, exist_ok=True)
                with b.open("wb") as f:
                    f.write(before); f.flush(); os.fsync(f.fileno())
                _fsync_dir(b.parent)
        journal["state"] = "prepared"
        _persist(jpath, journal)
        for w in journal["writes"]:
            rel = w["path"]
            journal["state"] = "applying"
            _persist(jpath, journal)
            target = _check_tree(root, rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            current = _read(root, rel)
            if (_sha(current) if current is not None else None) != w["before_sha256"]:
                raise MAEFError(f"写入前检测到目标变化，停止: {rel}")
            os.replace(stage / rel, target)
            _fsync_dir(target.parent)
            w["status"] = "written"
            _persist(jpath, journal)
        journal["state"] = "complete"
        _persist(jpath, journal)
        return {"status": "APPLIED", "operation": op, "plan_sha256": claimed,
                "managed": sorted(k for k in payloads if k != LOCK and k not in _profile_seeds(fresh["profile"])),
                "user_seed_files": sorted(_profile_seeds(fresh["profile"]))}
    finally:
        os.close(fd)


def _persist(path: Path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(_json(value))
    with tmp.open("rb") as f: os.fsync(f.fileno())
    os.replace(tmp, path)
    _fsync_dir(path.parent)


def _fsync_dir(path: Path):
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try: os.fsync(fd)
    finally: os.close(fd)


def audit(path: str) -> dict:
    root = _root(path)
    if _read(root, LOCK) is None:
        return {"project": str(root), "status": "NOT_DEPLOYED", "managed": [],
                "user_records": [],
                "unknown_files": {"status": "NOT_SCANNED", "note": "仅检查锁清单路径，不枚举项目文件"}}
    lock = _current_lock(root)
    items = []
    for rel, expected in sorted(lock["managed"].items()):
        data = _read(root, rel)
        actual = _sha(data) if data is not None else None
        items.append({"path": rel, "expected_sha256": expected, "actual_sha256": actual,
                      "status": "MISSING" if data is None else "CLEAN" if actual == expected else "DRIFTED"})
    user_records = [{"path": rel, "status": "PRESENT" if _read(root, rel) is not None else "MISSING_USER_FILE"}
                    for rel in lock.get("user_seeded", [])]
    external = []
    for rel, expected in sorted(lock.get("external_references", {}).items()):
        data = _read(root, rel)
        actual = {"owner": "project", "status": "PRESENT" if data is not None else "ABSENT",
                  "sha256": _sha(data) if data is not None else None}
        status = "UNCHANGED" if actual == expected else "PROJECT_OWNED_CHANGED"
        external.append({"path": rel, "owner": "project", "current_status": actual["status"],
                         "sha256": actual["sha256"], "status": status})
    clean_managed = all(x["status"] == "CLEAN" for x in items)
    complete_records = all(x["status"] == "PRESENT" for x in user_records)
    external_stable = all(x["status"] == "UNCHANGED" for x in external)
    result = {"project": str(root), "status": "CLEAN" if clean_managed and complete_records and external_stable else "ATTENTION",
            "managed": items, "user_records": user_records,
            "unknown_files": {"status": "NOT_SCANNED", "note": "仅检查锁清单路径，不枚举项目文件"}}
    if lock.get("profile") == "project-sidecar":
        result["profile"] = "project-sidecar"
        result["external_references"] = external
    return result


def _load_journal(root: Path, operation: str, oprel: str) -> tuple[Path, dict]:
    journal_path = _check_tree(root, oprel + "/journal.json")
    if not journal_path.is_file() or journal_path.stat().st_size > 4 * 1024 * 1024:
        raise MAEFError("操作日志缺失、非普通文件或超过大小上限")
    try:
        journal = json.loads(journal_path.read_text(encoding="utf-8"))
        profile = journal["profile"]
        external_references = journal.get("external_references", {})
        if not _validate_external_references(profile, external_references):
            raise ValueError("external references")
        if profile == "project-sidecar" and journal.get("user_seeded", []) != []:
            raise ValueError("project-sidecar user_seeded")
        expected_paths = set(_payload_map(profile, external_references))
        if not isinstance(journal, dict) or journal.get("schema") != 1 or journal.get("operation") != operation:
            raise ValueError("identity")
        if journal.get("project") != str(root) or journal.get("state") not in ("staging", "prepared", "applying", "complete", "rolled_back"):
            raise ValueError("state/project")
        writes = journal.get("writes")
        if not isinstance(writes, list) or len(writes) > 32:
            raise ValueError("writes")
        seen = set()
        for w in writes:
            if not isinstance(w, dict): raise ValueError("write record")
            rel = _safe_rel(w.get("path", ""))
            before = w.get("before_sha256"); after = w.get("after_sha256")
            if rel not in expected_paths or rel in seen or not isinstance(after, str) or len(after) != 64:
                raise ValueError("write path/digest")
            if before is not None and (not isinstance(before, str) or len(before) != 64):
                raise ValueError("before digest")
            if any(c not in "0123456789abcdef" for c in after) or (before is not None and any(c not in "0123456789abcdef" for c in before)):
                raise ValueError("digest format")
            seen.add(rel)
        return journal_path, journal
    except Exception as e:
        raise MAEFError("操作日志无效；恢复/清理停止") from e


def recover(path: str, operation: str, action: str) -> dict:
    if action not in ("resume", "rollback"):
        raise MAEFError("恢复动作必须为 resume 或 rollback")
    if len(operation) != 32 or any(c not in "0123456789abcdef" for c in operation):
        raise MAEFError("operation 必须是部署生成的32位小写十六进制ID")
    root = _root(path); fd = _lock(root)
    try:
        oprel = f"{STATE}/{operation}"
        journal_path, journal = _load_journal(root, operation, oprel)
        backup = root / oprel / "backup"
        conflicts = []
        states = []
        for w in journal["writes"]:
            cur = _read(root, w["path"]); digest = _sha(cur) if cur is not None else None
            state = "old" if digest == w["before_sha256"] else "new" if digest == w["after_sha256"] else "external"
            states.append((w, state));
            if state == "external": conflicts.append(w["path"])
        if conflicts:
            raise MAEFError("检测到外部修改，恢复停止且不覆盖: " + ", ".join(conflicts))
        if action == "resume":
            if journal.get("profile") == "project-sidecar" and _external_references(root, journal["profile"]) != journal.get("external_references", {}):
                raise MAEFError("项目自有引用在中断后变化；停止 resume，保留项目文件")
            available = _resources(journal["profile"])
            source_hashes = {k: _sha(v) for k, v in sorted(available.items())}
            if source_hashes != journal.get("source_resources"):
                raise MAEFError("恢复所需源资源已变化；为避免混合版本，停止 resume")
            stage = root / oprel / "stage"
            for w, state in states:
                if state == "new": continue
                staged = _check_tree(root, oprel + "/stage/" + w["path"])
                if not staged.is_file() or _sha(staged.read_bytes()) != w["after_sha256"]:
                    blob = available.get(w["path"])
                    if w["path"] in _profile_seeds(journal["profile"]):
                        blob = available.get(f".maef/templates/{_profile_seeds(journal['profile'])[w['path']]}")
                    if w["path"] == LOCK:
                        blob = _payload_map(journal["profile"], journal.get("external_references"))[LOCK]
                    if blob is None or _sha(blob) != w["after_sha256"]:
                        raise MAEFError(f"恢复缺少匹配源资源: {w['path']}")
                    staged.parent.mkdir(parents=True, exist_ok=True)
                    with staged.open("wb") as f:
                        f.write(blob); f.flush(); os.fsync(f.fileno())
                    _fsync_dir(staged.parent)
                if w["before_sha256"] is not None:
                    old = _check_tree(root, oprel + "/backup/" + w["path"])
                    current = _read(root, w["path"])
                    if not old.is_file() or _sha(old.read_bytes()) != w["before_sha256"]:
                        if state != "old" or current is None or _sha(current) != w["before_sha256"]:
                            raise MAEFError(f"恢复缺少可验证的旧内容备份: {w['path']}")
                        old.parent.mkdir(parents=True, exist_ok=True)
                        with old.open("wb") as f:
                            f.write(current); f.flush(); os.fsync(f.fileno())
                        _fsync_dir(old.parent)
            journal["state"] = "prepared"
            _persist(journal_path, journal)
        for w, state in (reversed(states) if action == "rollback" else states):
            if action == "resume":
                if state == "new": continue
                staged = root / oprel / "stage" / w["path"]
                if not staged.exists(): raise MAEFError(f"恢复缺少暂存文件: {w['path']}")
                target = _check_tree(root, w["path"]); target.parent.mkdir(parents=True, exist_ok=True)
                current = _read(root, w["path"])
                if (_sha(current) if current is not None else None) != w["before_sha256"]:
                    raise MAEFError(f"恢复写入前目标发生变化: {w['path']}")
                os.replace(staged, target)
                _fsync_dir(target.parent)
                w["status"] = "written"
                _persist(journal_path, journal)
            elif state == "new":
                target = _check_tree(root, w["path"])
                if w["before_sha256"] is None: target.unlink()
                else:
                    old = backup / w["path"]
                    if not old.is_file() or _sha(old.read_bytes()) != w["before_sha256"]:
                        raise MAEFError(f"回滚备份缺失或摘要不符: {w['path']}")
                    os.replace(old, target)
                    _fsync_dir(target.parent)
        journal["state"] = "complete" if action == "resume" else "rolled_back"
        _persist(journal_path, journal)
        return {"status": journal["state"], "operation": operation, "paths": [w["path"] for w in journal["writes"]]}
    finally:
        os.close(fd)


def clean(path: str, operation: str) -> dict:
    """Explicitly remove only terminal operation-owned stage/backup/journal data."""
    if len(operation) != 32 or any(c not in "0123456789abcdef" for c in operation):
        raise MAEFError("operation 必须是部署生成的32位小写十六进制ID")
    root = _root(path); fd = _lock(root)
    try:
        oprel = f"{STATE}/{operation}"
        opdir = _check_tree(root, oprel)
        journal_path, journal = _load_journal(root, operation, oprel)
        if journal.get("state") not in ("complete", "rolled_back"):
            raise MAEFError("仅可清理已完成或已回滚操作；先执行 recover")
        shutil.rmtree(opdir)
        _fsync_dir(opdir.parent)
        return {"status": "CLEANED", "operation": operation, "removed": str(opdir)}
    finally:
        os.close(fd)


def handover(path: str, action: str, progress: str | None = None,
             evidence: str | None = None, next_step: str | None = None) -> dict:
    root = _root(path); target = _check_tree(root, ".maef/HANDOVER.md")
    if action == "recover":
        if not target.is_file() or target.stat().st_size > 2 * 1024 * 1024:
            raise MAEFError("交接文件不存在或超过2MiB限制")
        return {"status": "RECOVERED", "handover": target.read_text(encoding="utf-8"),
                "task_status_changed": False}
    if action != "create" or not all((progress, evidence, next_step)):
        raise MAEFError("handover create 需要 --progress、--evidence、--next")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd = _lock(root)
    try:
        # Re-read under the project mutex so another MAEF operation cannot
        # update the reference between validation and append.
        lock = _current_lock(root)
        if lock.get("profile") == "project-sidecar":
            expected = lock.get("external_references", {}).get(".maef/HANDOVER.md")
            current = _external_references(root, "project-sidecar").get(".maef/HANDOVER.md")
            if expected != current:
                raise MAEFError("项目交接记录与外部引用摘要不符；停止追加，先检查项目文件")
        body = ("# MAEF 跨会话交接\n\n"
                f"- 框架版本：{lock.get('framework_version', '未部署')}\n"
                f"- 来源资源摘要：{json.dumps(lock.get('managed', {}), ensure_ascii=False, sort_keys=True)}\n"
                "- 状态：记录进度；不产生批准，不改变任务完成状态。\n\n"
                f"## 当前进度\n\n{progress}\n\n## 验证证据\n\n{evidence}\n\n## 下一步\n\n{next_step}\n")
        # Append only: existing handover history and user edits remain intact.
        with target.open("a", encoding="utf-8") as f:
            f.write("\n---\n\n" + body)
            f.flush(); os.fsync(f.fileno())
        if lock.get("profile") == "project-sidecar":
            lock["external_references"][".maef/HANDOVER.md"] = {
                "owner": "project", "status": "PRESENT", "sha256": _sha(target.read_bytes())
            }
            _persist(_check_tree(root, LOCK), lock)
    finally:
        os.close(fd)
    return {"status": "APPENDED", "path": str(target), "task_status_changed": False}
