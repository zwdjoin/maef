"""Common filesystem and Git utilities. Never overwrite project-owned records silently."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import uuid
from datetime import datetime, timezone


class MAEFError(Exception):
    """Expected user-facing error."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def uid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12].upper()}"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def dump_json(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def safe_rel(path: str, *, prefixes: tuple[str, ...] | None = None) -> Path:
    p = Path(path)
    if p.is_absolute() or not p.parts or '..' in p.parts or '.' in p.parts:
        raise MAEFError(f"拒绝不安全的相对路径: {path}")
    if prefixes and p.parts[0] not in prefixes:
        raise MAEFError(f"文件必须位于 {prefixes} 中: {path}")
    return p


def under(root: Path, rel: str, *, prefixes: tuple[str, ...] | None = None) -> Path:
    base = root.resolve(strict=True)
    candidate = base / safe_rel(rel, prefixes=prefixes)
    # Resolve symlinks in existing parent paths; reject paths outside the project.
    real = candidate.resolve(strict=False)
    if not real.is_relative_to(base):
        raise MAEFError(f"目标路径越出项目边界: {rel}")
    return candidate


def exclusive_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        with os.fdopen(os.open(path, flags, 0o644), 'w', encoding='utf-8') as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
    except FileExistsError as exc:
        raise MAEFError(f"文件已存在，禁止覆盖: {path}") from exc


def json_read(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))


def git(root: Path, *args: str, required: bool = True) -> str | None:
    proc = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True, timeout=10)
    if proc.returncode != 0:
        if required:
            raise MAEFError(f"Git 操作失败: git {' '.join(args)} — {proc.stderr.strip()}")
        return None
    return proc.stdout.strip()


def project_root(path: str | Path) -> Path:
    root = Path(path).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise MAEFError(f"不是目录: {root}")
    top = git(root, 'rev-parse', '--show-toplevel')
    if Path(top).resolve() != root:
        raise MAEFError(f"请使用 Git 仓库根目录: {top}")
    return root


def filename(value: str) -> str:
    return re.sub(r'[^a-zA-Z0-9_.-]', '-', value)[:70]
