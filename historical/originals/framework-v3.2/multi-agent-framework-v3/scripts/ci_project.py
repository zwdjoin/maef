#!/usr/bin/env python3
"""Run configured project build/test checks in CI. Commands are repository-controlled."""
import json,pathlib,shlex,subprocess,sys
root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
config=json.loads((root/'.multi-agent/project.json').read_text())
commands=config.get('commands',{})
for name in ('build','test'):
    raw=commands.get(name,'')
    if not raw:
        sys.exit(f'FAIL {name}: project command not configured. Set commands.{name} in .multi-agent/project.json')
    argv=shlex.split(raw)
    if not argv:continue
    p=subprocess.run(argv,cwd=root,check=False)
    if p.returncode:
        sys.exit(f'{name} failed: exit={p.returncode}')
    print(f'PASS {name}')
