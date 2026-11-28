#!/usr/bin/env python3
"""从受保护目标分支的 Git 提交读取任务基线，并检查 PR 改动范围。

必须由可信 CI 执行；PR 分支不能修改自己的审批依据。
本脚本不负责语义正确性与实际人审记录验证。
"""
import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

TASK_RE = re.compile(r"(?m)^Task-ID:\s*(TASK-[0-9]{3,})\s*$")
GOVERNANCE_PATHS = (
    "AGENTS.md", ".codex/", ".github/", "docs/POLICY.md",
    "docs/architecture.md", "policy/", "scripts/policy_gate.py",
    "tasks/approved/", "contract_tests/",
)


def git(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.PIPE)


def load_trusted_task(base: str, task_id: str):
    raw = git("show", f"{base}:tasks/approved/{task_id}.json")
    task = json.loads(raw.decode("utf-8"))
    if task.get("id") != task_id or task.get("status") != "approved":
        raise ValueError("任务 ID 或受保护任务的批准状态无效")
    if task.get("category") not in ("implementation", "governance"):
        raise ValueError("任务类别必须是 implementation 或 governance")
    if not isinstance(task.get("acceptance_criteria"), list) or not task["acceptance_criteria"]:
        raise ValueError("缺少有效的验收条件")
    paths = task.get("allowed_paths")
    if not isinstance(paths, list) or not paths or not all(isinstance(x,str) and x for x in paths):
        raise ValueError("缺少有效的 allowed_paths")
    if any(p.startswith("/") or ".." in p.split("/") for p in paths):
        raise ValueError("允许的路径中存在不安全的路径模式")
    return task


def changed_files(base: str):
    # 用三点差异比较 PR 自身的改动，避免混入目标分支并行推进的更改。
    raw = git("diff", "--no-renames", "--name-only", "-z", f"{base}...HEAD")
    return [x.decode("utf-8") for x in raw.split(b"\0") if x]


def is_governance_path(path):
    return any(path == g or path.startswith(g) for g in GOVERNANCE_PATHS)


def check(body, base):
    matches = TASK_RE.findall(body or "")
    if len(matches) != 1:
        raise ValueError("PR 描述中必须恰好有一行 'Task-ID: TASK-NNN'")
    task_id = matches[0]
    task = load_trusted_task(base, task_id)
    changed = changed_files(base)
    if not changed:
        raise ValueError("PR 没有修改文件")
    blocked = [f for f in changed if not any(fnmatch.fnmatchcase(f, pattern) for pattern in task["allowed_paths"])]
    protected = [f for f in changed if is_governance_path(f) and task["category"] != "governance"]
    return {"task_id":task_id,"risk":task.get("risk","unknown"),"category":task["category"],
            "changed_files":changed,"out_of_scope":blocked,"forbidden_governance_changes":protected,
            "status":"BLOCK" if blocked or protected else "PASS",
            "notice":"PASS 只证明文件修改范围符合受保护任务基线；真实测试与人工审批必须单独满足。"}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--base",required=True)
    parser.add_argument("--event",required=True)
    args=parser.parse_args()
    try:
        event=json.loads(Path(args.event).read_text(encoding="utf-8"))
        result=check(event.get("pull_request",{}).get("body",""), args.base)
    except (OSError,ValueError,subprocess.CalledProcessError,json.JSONDecodeError) as err:
        result={"status":"BLOCK","error":str(err)}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 1 if result["status"]=="BLOCK" else 0

if __name__=="__main__":
    sys.exit(main())
