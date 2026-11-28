"""Explicit, opt-in isolated validation of restored families. Never activates originals."""
from __future__ import annotations
import argparse,concurrent.futures,hashlib,json,os,shutil,subprocess,sys,tempfile,threading,time
from pathlib import Path
R=Path(__file__).resolve().parents[2]
FAMILIES={'core-p2.5':'maef_core_p2_5','policy-starter':'codex-policy-starter-zh','native-skill-v2.1':'maef-codex-native-zh-v2.1','framework-v3.2':'multi-agent-framework-v3','framework-v3.3':'multi-agent-framework-v3.3'}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--work-root',type=Path);ap.add_argument('--family',choices=['all','main',*FAMILIES],default='all');a=ap.parse_args()
 out=a.output.resolve()
 if out.is_relative_to((R/'historical/originals').resolve()):raise SystemExit('Output must not be inside originals')
 out.mkdir(parents=True,exist_ok=True)
 work=a.work_root or Path(tempfile.mkdtemp(prefix='maef-history-validation-'))
 work=work.resolve()
 allowed_temp=(Path(tempfile.gettempdir()).resolve(),Path('/tmp').resolve())
 if work.is_relative_to(R) or not any(work.is_relative_to(t) for t in allowed_temp):raise SystemExit('Work root must be an external temporary directory')
 work.mkdir(parents=True,exist_ok=True)
 records=[];lock=threading.Lock();cache=work/'pip-cache'
 # Disable real model/remote tools and Python network access only during tests (not dependency installation).
 guard=work/'guard';guard.mkdir()
 for name in ('codex','gh'):
  p=guard/name;p.write_text('#!/bin/sh\necho "Real remote/model tools disabled in historical tests" >&2\nexit 97\n');p.chmod(0o755)
 (guard/'sitecustomize.py').write_text('import socket\ndef denied(*a, **k): raise RuntimeError("Network disabled in historical tests")\nsocket.socket.connect=denied\nsocket.socket.connect_ex=denied\nsocket.create_connection=denied\n')
 def run(family,label,args,cwd,env=None,timeout=300):
  start=time.monotonic()
  try:
   p=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout)
   code,stdout,stderr=p.returncode,p.stdout,p.stderr
  except subprocess.TimeoutExpired as exc:
   code=124;stdout=exc.stdout or '';stderr=exc.stderr or ''
   if isinstance(stdout,bytes):stdout=stdout.decode(errors='replace')
   if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
   stderr+='\nHARNESS TIMEOUT (partial output retained)'
  result=dict(family=family,label=label,command=[str(x) for x in args],cwd=str(cwd),exit_code=code,stdout=stdout,stderr=stderr,seconds=round(time.monotonic()-start,3))
  with lock:
   records.append(result);(out/'commands.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
  print(f'{family} / {label}: exit {code}',flush=True)
  return code
 def prepare(family):
  envdir=work/'envs'/family
  if run(family,'create-venv',[sys.executable,'-m','venv',envdir],R):return None
  py=envdir/'bin/python'
  target=work/'sources'/family
  target.parent.mkdir(parents=True,exist_ok=True)
  if family=='main':
   base=json.loads((R/'historical/manifest.json').read_text())['integration_base']
   if run(family,'clone-main',['git','clone','--no-hardlinks','--no-checkout',R,target],R):return None
   if run(family,'checkout-main',['git','-C',target,'checkout','--detach',base],R):return None
   if run(family,'install-main',[py,'-m','pip','install','--cache-dir',cache,'-e',target,'pytest>=8,<10'],target):return None
  else:
   shutil.copytree(R/'historical/originals'/family/FAMILIES[family],target)
   if family=='core-p2.5' and run(family,'install-original',[py,'-m','pip','install','--cache-dir',cache,'-e',str(target)+'[dev]'],target):return None
  env={k:v for k,v in os.environ.items() if not any(t in k.upper() for t in ('TOKEN','SECRET','API_KEY','PASSWORD'))}
  env.update(PATH=str(guard)+os.pathsep+str(py.parent)+os.pathsep+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(guard)+os.pathsep+str(target),PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',TMPDIR=str(work),GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='commit.gpgsign',GIT_CONFIG_VALUE_0='false',GIT_CONFIG_KEY_1='tag.gpgsign',GIT_CONFIG_VALUE_1='false')
  run(family,'interpreter',[py,'-c','import sys; print(sys.version); print(sys.prefix)'],target,env)
  if family in ('main','core-p2.5'):run(family,'dependencies',[py,'-m','pip','freeze'],target,env)
  return py,target,env
 def validate(family):
  data=prepare(family)
  if not data:return
  py,target,env=data
  if family=='main':
   run(family,'origin-main-tests',[py,'-m','unittest','discover','-s','tests','-v'],target,env)
   run(family,'origin-main-config',[py,'scripts/verify_environment.py'],target,env)
   # Install candidate only in this main-only environment; root src remains unchanged.
   if run(family,'install-candidate',[py,'-m','pip','install','--cache-dir',cache,'-e',R],R):return
   env['PYTHONPATH']=str(guard)+os.pathsep+str(R/'src')
   run(family,'candidate-tests',[py,'-m','unittest','discover','-s','tests','-v'],R,env)
   run(family,'candidate-config',[py,'scripts/verify_environment.py'],R,env)
   run(family,'root-pytest-collection',[py,'-m','pytest','--collect-only','-q','-p','no:cacheprovider'],R,env)
   run(family,'root-unittest-discovery',[py,'-m','unittest','discover','-v'],R,env)
  elif family=='core-p2.5':
   run(family,'import-location',[py,'-c','import maef; print(maef.__file__)'],target,env)
   run(family,'core-p2-bridge-tests',[py,'-m','pytest','-q','tests/test_core.py','tests/test_p2.py','tests/test_bridge.py','-p','no:cacheprovider'],target,env)
   run(family,'reference-contracts-tests',[py,'-m','pytest','-q','-p','no:cacheprovider'],target/'contracts',env)
  elif family=='policy-starter':
   for suite in ('policy_tests','tests','contract_tests'):run(family,suite,[py,'-m','unittest','discover','-s',suite,'-v'],target,env)
  elif family=='native-skill-v2.1':
   run(family,'toml-parse',[py,'-c',"from pathlib import Path; import tomllib; ps=list(Path('.').rglob('*.toml')); [tomllib.loads(p.read_text()) for p in ps]; print('Parsed TOML files:',len(ps))"],target,env)
   run(family,'shell-syntax',['bash','-n','skill/maef/scripts/metrics-summary.sh'],target,env)
   run(family,'empty-template-metrics',['sh','skill/maef/scripts/metrics-summary.sh','skill/maef/assets/templates/metrics-tasks.csv'],target,env)
  else:run(family,'original-tests',[py,'-m','unittest','discover','-s','tests','-v'],target,env)
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
  selected=('main',*FAMILIES) if a.family=='all' else (a.family,)
  results=[pool.submit(validate,f) for f in selected]
  for future in results:future.result()
 summary=dict(work_root=str(work),separate_venvs=len(selected),source_copies='temporary only',test_network='Python socket calls denied; codex/gh stubs exit97; this is not OS sandbox attestation',patches_applied=[],failed_commands=[dict(family=r['family'],label=r['label'],exit_code=r['exit_code']) for r in records if r['exit_code']],historical_runtime_integrated=False)
 (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(summary,ensure_ascii=False,indent=2))
 return 1 if summary['failed_commands'] else 0
if __name__=='__main__':raise SystemExit(main())
