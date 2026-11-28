import subprocess,json,os,time
from pathlib import Path
repo=Path('/Users/zwd/work/project/maef');out=repo/'quality/reports/HIST-001';base=Path('/private/tmp/maef-hist-001');h=base/'venv/bin/python'
results=[]
def run(cmd,cwd=repo,env=None):
 p=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=300)
 results.append(dict(command=[str(x) for x in cmd],cwd=str(cwd),exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr,environment_delta='historical venv/bin prepended to PATH' if env else None))
 (out/'validation.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n');print(str(cmd)+' => '+str(p.returncode)+'\n'+(p.stdout+p.stderr)[-1200:],flush=True)
run([repo/'.venv/bin/python','-m','unittest','discover','-s','tests','-v'])
run([repo/'.venv/bin/python','scripts/verify_environment.py'])
env={**os.environ,'PATH':str(base/'venv/bin')+os.pathsep+os.environ['PATH'],'PYTHONDONTWRITEBYTECODE':'1'}
run([h,'-m','pip','freeze'],cwd=base)
run([h,'-m','pytest','-q','tests/test_core.py','tests/test_p2.py','tests/test_bridge.py','-p','no:cacheprovider'],cwd=base/'source',env=env)
run([h,'-m','pytest','-q','-p','no:cacheprovider'],cwd=base/'source/contracts',env=env)
run([h,'-c','from maef.runners import CodexCLIRunner; import json; print(json.dumps(CodexCLIRunner().probe()))'],cwd=base/'source',env=env)
run([repo/'.venv/bin/python',out/'probes.py','current'])
run([h,out/'probes.py','historical'],cwd=base/'source',env=env)
run([h,'-c',"from pathlib import Path; import tomllib,json; root=Path('/Users/zwd/Downloads/maef-codex-native-zh-v2.1'); items={str(p.relative_to(root)):tomllib.loads(p.read_text()) for p in root.rglob('*.toml')}; print(json.dumps(items,ensure_ascii=False,indent=2))"],cwd=base)
run(['bash','-n','/Users/zwd/Downloads/maef-codex-native-zh-v2.1/skill/maef/scripts/metrics-summary.sh'],cwd=base)
