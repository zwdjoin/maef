#!/usr/bin/env python3
"""Privacy-minimal, read-only Cloud Codex usage discoverability probe.

Uses documented Codex CLI commands and app-server protocol generation.
Never prints or persists credentials, prompts, raw task titles, or session bodies.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import selectors
import subprocess
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/reports/g7/cloud-evidence"
WORKSPACE = str(ROOT)


def run(command: list[str], *, timeout: int = 30):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(command, 124, exc.stdout or "", exc.stderr or "timeout")


def cloud_list():
    env_id = os.environ.get("CODEX_ENVIRONMENT_ID")
    if not env_id:
        return {"attempted": False, "reason": "environment_id_unavailable"}
    result = run(["codex", "cloud", "list", "--env", env_id, "--limit", "20", "--json"])
    (EVIDENCE / "codex-cloud-list.stderr.txt").write_text(result.stderr, encoding="utf-8")
    summary = {
        "attempted": True,
        "exit_code": result.returncode,
        "stdout_bytes": len(result.stdout.encode("utf-8")),
        "stdout_persisted": False,
    }
    try:
        payload = json.loads(result.stdout)
        rows = payload if isinstance(payload, list) else next(
            (value for value in payload.values() if isinstance(value, list)), []
        ) if isinstance(payload, dict) else []
        summary.update(result_type=type(payload).__name__, records_seen=len(rows))
        summary["record_field_presence"] = {
            key: sum(isinstance(row, dict) and key in row for row in rows)
            for key in ("id", "thread_id", "session_id", "model", "parent_thread_id",
                        "token_usage", "cost", "usage")
        }
    except (json.JSONDecodeError, UnicodeDecodeError):
        summary.update(result_type="non_json_or_empty", records_seen=None)
    return summary


def app_server_protocol():
    with tempfile.TemporaryDirectory(prefix="g7-app-server-schema-") as directory:
        result = run(["codex", "app-server", "generate-json-schema", "--out", directory])
        if result.returncode:
            return {"generated": False, "exit_code": result.returncode}
        client = json.loads((Path(directory) / "ClientRequest.json").read_text())
        methods = []
        for branch in client.get("oneOf", []):
            method = branch.get("properties", {}).get("method", {})
            value = method.get("const")
            if value is None and method.get("enum"):
                value = method["enum"][0]
            if isinstance(value, str):
                methods.append(value)
        v2 = Path(directory) / "v2"
        def fields(name):
            path = v2 / name
            if not path.exists():
                return []
            return sorted(json.loads(path.read_text()).get("properties", {}))
        def definition_fields(name, definition):
            path = v2 / name
            if not path.exists():
                return []
            schema = json.loads(path.read_text())
            return sorted(schema.get("definitions", {}).get(definition, {}).get("properties", {}))
        return {
            "generated": True,
            "thread_list_supported": "thread/list" in methods,
            "thread_read_supported": "thread/read" in methods,
            "thread_turns_list_supported": "thread/turns/list" in methods,
            "account_usage_read_supported": "account/usage/read" in methods,
            "thread_list_response_fields": fields("ThreadListResponse.json"),
            "thread_read_response_fields": fields("ThreadReadResponse.json"),
            "account_usage_response_fields": fields("GetAccountTokenUsageResponse.json"),
            "account_thread_usage_fields": definition_fields(
                "GetAccountTokenUsageResponse.json", "ThreadUsage"
            ),
            "account_thread_usage_breakdown_fields": definition_fields(
                "GetAccountTokenUsageResponse.json", "ThreadUsageBreakdownGroup"
            ),
            "account_usage_summary_fields": definition_fields(
                "GetAccountTokenUsageResponse.json", "AccountTokenUsageSummary"
            ),
            "token_usage_notification_fields": fields("ThreadTokenUsageUpdatedNotification.json"),
            "token_usage_breakdown_fields": definition_fields(
                "ThreadTokenUsageUpdatedNotification.json", "TokenUsageBreakdown"
            ),
        }


def thread_list_probe_params(workspace: str = WORKSPACE):
    """Restrict discovery to the active workspace and current account."""
    return {
        "limit": 20,
        "cwd": [workspace],
        "sourceKinds": ["exec", "subAgent", "appServer"],
        "useStateDbOnly": True,
        "currentAccountOnly": True,
    }


def app_server_read():
    process = subprocess.Popen(
        ["codex", "app-server", "--listen", "stdio://"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ)
    pending = bytearray()

    def request(message, timeout=8):
        process.stdin.write((json.dumps(message, separators=(",", ":")) + "\n").encode())
        process.stdin.flush()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if process.poll() is not None:
                break
            if not selector.select(max(0, deadline - time.monotonic())):
                break
            chunk = os.read(process.stdout.fileno(), 65536)
            pending.extend(chunk)
            while b"\n" in pending:
                line, _, rest = pending.partition(b"\n")
                pending[:] = rest
                try:
                    response = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if response.get("id") == message.get("id"):
                    return response
        return None

    try:
        initialized = request({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"clientInfo": {"name": "maef-g7-cloud-probe", "version": "0.1"}},
        })
        if initialized and "result" in initialized:
            process.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
            process.stdin.flush()
            response = request({
                "jsonrpc": "2.0", "id": 2, "method": "thread/list",
                "params": thread_list_probe_params(),
            })
        else:
            response = None
        data = response.get("result", {}).get("data", []) if response else []
        summary = {
            "initialize_succeeded": bool(initialized and "result" in initialized),
            "thread_list_succeeded": bool(response and "result" in response),
            "threads_returned": len(data) if response and "result" in response else None,
            "metadata_field_presence": {
                key: sum(isinstance(row, dict) and key in row for row in data)
                for key in ("id", "source", "model", "parentThreadId", "tokenUsage")
            } if response and "result" in response else None,
        }
    finally:
        try:
            process.stdin.close()
        except OSError:
            pass
        process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        stderr = process.stderr.read()
        (EVIDENCE / "app-server-read.stderr.txt").write_bytes(stderr)
    return summary


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    version = run(["codex", "--version"])
    result = {
        "cli_version": version.stdout.strip(),
        "cloud_task_discovery": cloud_list(),
        "app_server_protocol": app_server_protocol(),
        "app_server_read": app_server_read(),
    }
    base = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
    result["standard_local_history_dirs"] = {
        name: (base / name).is_dir() for name in ("sessions", "threads", "history")
    }
    (EVIDENCE / "cloud-probe-summary.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
