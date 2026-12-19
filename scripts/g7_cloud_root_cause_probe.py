#!/usr/bin/env python3
"""Read-only diagnosis for Cloud Codex session/usage source availability.

The probe records metadata only. It never prints IDs, credentials, session rows,
prompts, or event bodies, and it does not change permissions or mount state.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/reports/g7/cloud-root-cause-evidence"


def run(args, timeout=30):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(args, 124, exc.stdout or "", exc.stderr or "timeout")


def dns_probe(host):
    try:
        addresses = sorted({row[4][0] for row in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)})
        return {"resolved": bool(addresses), "address_count": len(addresses)}
    except OSError as exc:
        return {"resolved": False, "error_type": type(exc).__name__,
                "resolver_errno": getattr(exc, "errno", None)}


def https_probe():
    curl = shutil.which("curl")
    if not curl:
        return {"attempted": False, "reason": "curl_unavailable"}
    with tempfile.NamedTemporaryFile(prefix="g7-headers-", delete=False) as headers:
        header_path = Path(headers.name)
    try:
        result = run([
            curl, "--silent", "--show-error", "--head", "--max-time", "10",
            "--dump-header", str(header_path), "--output", os.devnull,
            "--write-out", "http_code=%{http_code}\nremote_ip=%{remote_ip}\nssl_verify_result=%{ssl_verify_result}\n",
            "https://chatgpt.com/",
        ], timeout=12)
        raw_headers = header_path.read_text(encoding="utf-8", errors="replace")
        (EVIDENCE / "https-response-headers.txt").write_text(raw_headers, encoding="utf-8")
        summary = {"attempted": True, "exit_code": result.returncode}
        for line in result.stdout.splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                summary[key] = value
        if result.stderr:
            (EVIDENCE / "https-stderr.txt").write_text(result.stderr, encoding="utf-8")
        else:
            (EVIDENCE / "https-stderr.txt").write_text("", encoding="utf-8")
        return summary
    finally:
        header_path.unlink(missing_ok=True)


def path_metadata(path):
    result = {"exists": path.exists(), "is_dir": path.is_dir()}
    try:
        st = path.stat()
        result.update(mode=oct(st.st_mode & 0o777), uid=st.st_uid, gid=st.st_gid)
        if path.is_file():
            result["size_bytes"] = st.st_size
    except OSError as exc:
        result["stat_error_type"] = type(exc).__name__
    return result


def local_storage_probe():
    home = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
    try:
        flags = os.statvfs(home).f_flag
        read_only = bool(flags & getattr(os, "ST_RDONLY", 1))
        mount_readable = True
    except OSError as exc:
        read_only, mount_readable = None, False
        error_type = type(exc).__name__
    else:
        error_type = None
    db = home / "state_5.sqlite"
    result = {
        "codex_home": str(home),
        "effective_user_uid": os.geteuid(),
        "effective_group_gid": os.getegid(),
        "mount_metadata_readable": mount_readable,
        "mount_read_only": read_only,
        "mount_error_type": error_type,
        "home": path_metadata(home),
        "state_db": path_metadata(db),
        "sqlite_wal": path_metadata(home / "state_5.sqlite-wal"),
        "sqlite_shm": path_metadata(home / "state_5.sqlite-shm"),
        "standard_history_dirs": {
            name: path_metadata(home / name) for name in ("sessions", "threads", "history")
        },
    }
    return result


def injected_id_shapes():
    result = {}
    for name in ("CODEX_SESSION_ID", "CODEX_THREAD_ID", "CODEX_ENVIRONMENT_ID"):
        value = os.environ.get(name, "")
        result[name] = {
            "present": bool(value),
            "length": len(value),
            "uuid_like": bool(re.fullmatch(r"[0-9a-fA-F-]{32,36}", value)),
        }
    return result


def codex_cloud_list():
    env_id = os.environ.get("CODEX_ENVIRONMENT_ID")
    if not env_id:
        return {"attempted": False, "reason": "environment_id_unavailable"}
    result = run(["codex", "cloud", "list", "--env", env_id, "--limit", "20", "--json"])
    (EVIDENCE / "cloud-list.stderr.txt").write_text(result.stderr, encoding="utf-8")
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        payload = None
    return {
        "attempted": True,
        "exit_code": result.returncode,
        "stdout_bytes": len(result.stdout.encode("utf-8")),
        "stdout_persisted": False,
        "json_response": payload is not None,
        "records_count": (len(payload) if isinstance(payload, list) else None),
    }


def prior_official_probe():
    command = run([sys.executable, str(ROOT / "scripts/g7_cloud_usage_probe.py")], timeout=45)
    summary_path = ROOT / "docs/reports/g7/cloud-evidence/cloud-probe-summary.json"
    server_error = ROOT / "docs/reports/g7/cloud-evidence/app-server-read.stderr.txt"
    if summary_path.is_file():
        shutil.copyfile(summary_path, EVIDENCE / "official-probe-summary.json")
    if server_error.is_file():
        shutil.copyfile(server_error, EVIDENCE / "app-server-read.stderr.txt")
    return {
        "probe_script_exit": command.returncode,
        "summary_captured": (EVIDENCE / "official-probe-summary.json").is_file(),
        "app_server_error_captured": (EVIDENCE / "app-server-read.stderr.txt").is_file(),
    }


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    version = run(["codex", "--version"])
    result = {
        "sampled_at_utc": datetime.now(timezone.utc).isoformat(),
        "cli_version": version.stdout.strip(),
        "dns_chatgpt_com": dns_probe("chatgpt.com"),
        "https_chatgpt_com": https_probe(),
        "official_cloud_task_discovery": codex_cloud_list(),
        "local_codex_storage": local_storage_probe(),
        "injected_identifier_shapes_only": injected_id_shapes(),
        "official_app_server_probe": prior_official_probe(),
    }
    target = EVIDENCE / "root-cause-summary.json"
    target.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
