#!/usr/bin/env python3
"""Append-only evidence helper: snapshot current tracked/untracked patch before test."""
import hashlib, json, os, subprocess, sys, time
from pathlib import Path
if len(sys.argv) != 3: raise SystemExit("usage: capture_attempt.py RUN_DIR ATTEMPT_ID")
run=Path(sys.argv[1]).resolve(); ident=sys.argv[2]
if not ident or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in ident): raise SystemExit("invalid attempt id")
run.mkdir(parents=True, exist_ok=True)
patch=run/(ident+".diff"); meta=run/(ident+".json")
if patch.exists() or meta.exists(): raise SystemExit("refusing to overwrite existing attempt evidence")
subprocess.run(["git","add","-N","-A"],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
base=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
status=subprocess.check_output(["git","status","--porcelain=v1","-uall"],text=True)
diff=subprocess.check_output(["git","diff","--binary","HEAD"],stderr=subprocess.STDOUT)
paths=subprocess.check_output(["git","diff","--name-only","HEAD"],text=True).splitlines()
patch.write_bytes(diff)
meta.write_text(json.dumps({"attempt_id":ident,"captured_at_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"head_before_test":base,"changed_paths":paths,"status_porcelain":status,"diff_sha256":hashlib.sha256(diff).hexdigest(),"diff_file":patch.name},indent=2)+"\n")
print(json.dumps({"attempt_id":ident,"head":base,"patch":str(patch),"sha256":hashlib.sha256(diff).hexdigest(),"paths":paths}))
