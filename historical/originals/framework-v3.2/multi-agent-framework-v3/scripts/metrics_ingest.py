#!/usr/bin/env python3
"""Append GitHub issue/PR-derived observations to project audit file; no invented classification."""
import argparse,datetime as dt,json,pathlib,sys,uuid

def main():
 p=argparse.ArgumentParser();p.add_argument('--project',default='.');p.add_argument('--task',required=True);p.add_argument('--kind',required=True,choices=['requirement_checked','requirement_deviation','rework','regression','pr_merged','test_failure']);p.add_argument('--source-url',required=True);p.add_argument('--observed-at');p.add_argument('--classification',choices=['human','ci','heuristic'],default='human');a=p.parse_args()
 root=pathlib.Path(a.project).resolve();task=root/'tasks/records'/f'{a.task}.json'
 if not task.exists() or not a.task.startswith('TASK-'):sys.exit('unknown task')
 if not a.source_url.startswith('https://github.com/'):sys.exit('source URL must point to GitHub issue/PR')
 rec={'id':uuid.uuid4().hex,'timestamp':a.observed_at or dt.datetime.now(dt.timezone.utc).isoformat(),'task':a.task,'kind':a.kind,'source_url':a.source_url,'classification':a.classification}
 path=root/'logs/agents/observations.jsonl';path.parent.mkdir(parents=True,exist_ok=True)
 import fcntl
 with path.open('a') as f:
  fcntl.flock(f,fcntl.LOCK_EX);f.write(json.dumps(rec)+'\n');f.flush();fcntl.flock(f,fcntl.LOCK_UN)
 print(json.dumps(rec))
if __name__=='__main__':main()
