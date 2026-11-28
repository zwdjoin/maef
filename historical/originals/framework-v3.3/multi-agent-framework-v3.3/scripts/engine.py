#!/usr/bin/env python3
"""Dependency-free task controls for the Codex multi-agent framework."""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANAGED = ("AGENTS.md", ".codex-multi-agent/project.toml", ".codex-multi-agent/agents")

def now(): return datetime.now(timezone.utc).isoformat()
def framework_file(name): return ROOT / name
def state_root(repo): return Path(repo).resolve() / ".codex-multi-agent"
def task_dir(repo, task_id): return state_root(repo) / "tasks" / task_id
def load_task(repo, task_id):
    path = task_dir(repo, task_id) / "task.json"
    if not path.exists(): raise SystemExit(f"task not found: {task_id}")
    return json.loads(path.read_text(encoding="utf-8"))
def write_task(repo, task_id, task):
    path = task_dir(repo, task_id) / "task.json"
    path.write_text(json.dumps(task, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
def audit(repo, task_id, event, **data):
    log = state_root(repo) / "audit.jsonl"; log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as out:
        out.write(json.dumps({"time": now(), "task": task_id, "event": event, **data}, ensure_ascii=False) + "\n")
def copy_if_missing(src, dst):
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, dst)
def init(repo):
    repo = Path(repo).resolve(); repo.mkdir(parents=True, exist_ok=True)
    state = state_root(repo); state.mkdir(exist_ok=True)
    copy_if_missing(framework_file("gates/policy.toml"), state / "project.toml")
    if not (repo / "AGENTS.md").exists(): copy_if_missing(framework_file("AGENTS.md"), repo / "AGENTS.md")
    else: print("NOTE: existing AGENTS.md preserved; merge framework guidance manually.")
    dst_agents = state / "agents"; dst_agents.mkdir(exist_ok=True)
    for profile in (ROOT / "agents").glob("*.toml"): copy_if_missing(profile, dst_agents / profile.name)
    (state / "tasks").mkdir(exist_ok=True); audit(repo, "SYSTEM", "initialized")
    print(f"initialized {repo}")
def create_task(repo, task_id, title, scope, risks):
    init(repo); d = task_dir(repo, task_id)
    if d.exists(): raise SystemExit(f"task already exists: {task_id}")
    d.mkdir(parents=True)
    task = json.loads((ROOT / "templates/task.json").read_text(encoding="utf-8"))
    task.update({"id": task_id, "title": title, "write_scope": scope, "risk_categories": risks, "events": [{"time": now(), "event": "created"}]})
    write_task(repo, task_id, task)
    for name in ("requirements.md", "minimal-change.md", "api-evidence.md", "rca.md", "approval.md"):
        shutil.copy2(ROOT / "templates" / name, d / name)
    audit(repo, task_id, "created", scope=scope, risks=risks); print(f"created {task_id}")
def has_high_open_assumption(d):
    p = d / "requirements.md"
    return p.exists() and any("impact=high" in x and "status=open" in x for x in p.read_text(encoding="utf-8").splitlines())
def nonempty(path):
    if not path.exists(): return False
    for line in path.read_text(encoding="utf-8").splitlines():
        line=line.strip()
        if line and "|" not in line and not line.startswith(("#", "<!--")) and not line.endswith(":"):
            return True
    return False
def gate_check(repo, task_id):
    task = load_task(repo, task_id); d = task_dir(repo, task_id); failures=[]
    if has_high_open_assumption(d): failures.append("unresolved high-impact assumption")
    if not nonempty(d / "minimal-change.md"): failures.append("minimal-change rationale incomplete")
    if not nonempty(d / "api-evidence.md"): failures.append("API reality evidence incomplete")
    if task["attempts"] >= 2 and not nonempty(d / "rca.md"): failures.append("RCA required after two failed attempts")
    if task["risk_categories"] and not nonempty(d / "approval.md"): failures.append("human approval required for high-risk change")
    if task["changed_paths"] and not task["regression_commands"]: failures.append("regression commands required for changed paths")
    audit(repo, task_id, "gate_checked", passed=not failures, failures=failures)
    if failures:
        print("BLOCKED\n- " + "\n- ".join(failures)); return 1
    print("PASS: task controls satisfied"); return 0
def attempt(repo, task_id, result, note):
    task=load_task(repo, task_id)
    if result == "failed": task["attempts"] += 1
    task["events"].append({"time":now(), "event":"attempt", "result":result, "note":note}); task["version"] += 1
    write_task(repo, task_id, task); audit(repo, task_id, "attempt", result=result, note=note); print(f"attempts={task['attempts']}")
def add_change(repo, task_id, paths, regressions):
    task=load_task(repo, task_id); task["changed_paths"] = paths; task["regression_commands"] = regressions; task["version"] += 1
    write_task(repo, task_id, task); audit(repo, task_id, "change-recorded", paths=paths, regressions=regressions)
def scope_check(repo, task_id, base):
    task=load_task(repo, task_id); repo=Path(repo).resolve()
    p=subprocess.run(["git","diff","--name-only",base],cwd=repo,text=True,capture_output=True)
    if p.returncode: raise SystemExit(p.stderr.strip())
    changed=[x for x in p.stdout.splitlines() if x]
    allowed=task["write_scope"]
    outside=[x for x in changed if not any(fnmatch.fnmatch(x, pattern) or x.startswith(pattern.rstrip("/")+"/") for pattern in allowed)]
    audit(repo,task_id,"scope-checked",base=base,changed=changed,outside=outside)
    if outside: print("OUT OF SCOPE\n- " + "\n- ".join(outside)); return 1
    print("PASS: changed files stay in write scope"); return 0
def run(repo, task_id, kind):
    task=load_task(repo, task_id); cfg=state_root(repo)/"project.toml"; command=""
    for line in cfg.read_text(encoding="utf-8").splitlines():
        if line.startswith(kind + " = "): command=line.split("=",1)[1].strip().strip('"')
    if not command: raise SystemExit(f"{kind} command is not configured")
    p=subprocess.run(command, cwd=Path(repo), shell=True, text=True, capture_output=True)
    evidence={"time":now(), "kind":kind, "command":command, "exit_code":p.returncode, "stdout":p.stdout[-4000:], "stderr":p.stderr[-4000:]}
    (task_dir(repo, task_id)/"evidence.json").write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")
    audit(repo, task_id, "command", **evidence); print(f"{kind}: exit {p.returncode}"); return p.returncode
def worktree_create(repo, task_id, branch, location):
    repo=Path(repo).resolve(); task=load_task(repo, task_id); location=Path(location).resolve()
    if location.exists(): raise SystemExit(f"worktree location exists: {location}")
    p=subprocess.run(["git","worktree","add","-b",branch,str(location)],cwd=repo,text=True,capture_output=True)
    if p.returncode: raise SystemExit(p.stderr.strip())
    task["worktree"]={"branch":branch,"path":str(location)}; task["version"]+=1; write_task(repo,task_id,task)
    audit(repo,task_id,"worktree-created",branch=branch,path=str(location)); print(str(location))
def worktree_remove(repo, task_id):
    repo=Path(repo).resolve(); task=load_task(repo,task_id); meta=task.get("worktree")
    if not meta: raise SystemExit("task has no worktree")
    p=subprocess.run(["git","worktree","remove",meta["path"]],cwd=repo,text=True,capture_output=True)
    if p.returncode: raise SystemExit(p.stderr.strip())
    task.pop("worktree"); task["version"]+=1; write_task(repo,task_id,task); audit(repo,task_id,"worktree-removed")
def main():
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest="cmd",required=True)
    p=sub.add_parser("init"); p.add_argument("repo")
    p=sub.add_parser("create-task"); p.add_argument("repo"); p.add_argument("task_id"); p.add_argument("title"); p.add_argument("--scope",nargs="+",required=True); p.add_argument("--risk",action="append",default=[])
    p=sub.add_parser("check"); p.add_argument("repo"); p.add_argument("task_id")
    p=sub.add_parser("attempt"); p.add_argument("repo"); p.add_argument("task_id"); p.add_argument("result",choices=("passed","failed")); p.add_argument("--note",default="")
    p=sub.add_parser("record-change"); p.add_argument("repo"); p.add_argument("task_id"); p.add_argument("--paths",nargs="+",required=True); p.add_argument("--regression",action="append",default=[])
    p=sub.add_parser("run"); p.add_argument("repo"); p.add_argument("task_id"); p.add_argument("kind",choices=("build","test"))
    p=sub.add_parser("worktree-create"); p.add_argument("repo"); p.add_argument("task_id"); p.add_argument("branch"); p.add_argument("location")
    p=sub.add_parser("worktree-remove"); p.add_argument("repo"); p.add_argument("task_id")
    p=sub.add_parser("check-scope"); p.add_argument("repo"); p.add_argument("task_id"); p.add_argument("--base",default="HEAD")
    a=ap.parse_args()
    if a.cmd=="init": init(a.repo)
    elif a.cmd=="create-task": create_task(a.repo,a.task_id,a.title,a.scope,a.risk)
    elif a.cmd=="check": return gate_check(a.repo,a.task_id)
    elif a.cmd=="attempt": attempt(a.repo,a.task_id,a.result,a.note)
    elif a.cmd=="record-change": add_change(a.repo,a.task_id,a.paths,a.regression)
    elif a.cmd=="worktree-create": worktree_create(a.repo,a.task_id,a.branch,a.location)
    elif a.cmd=="worktree-remove": worktree_remove(a.repo,a.task_id)
    elif a.cmd=="check-scope": return scope_check(a.repo,a.task_id,a.base)
    else: return run(a.repo,a.task_id,a.kind)
if __name__ == "__main__": raise SystemExit(main())
