"""Evidence-only rerun on a fresh historical copy; no production scanner implementation."""
import ast,hashlib,json,os,shutil,subprocess,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
BASE='13306414b8d9a942dd577ba19166375b8ff749af'
H=Path('/Users/zwd/Downloads/maef_core_p2_5')
HP=Path('/private/tmp/maef-hist-001/venv/bin/python')
CP=R/'.venv/bin/python'
expected=json.loads((OUT.parent/'asset-manifest.json').read_text())
checks={}
for folder,files in expected.items():
 root=Path(folder)
 actual={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and '.git' not in p.parts}
 checks[folder]={'matches':actual==files,'differences':[k for k in sorted(set(actual)|set(files)) if actual.get(k)!=files.get(k)]}
(OUT/'original-integrity.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n')
if not all(x['matches'] for x in checks.values()):raise SystemExit('Original asset changed; stop before executing')
base=Path(tempfile.mkdtemp(prefix='maef-hist001-recheck-'));copy=base/'source'
shutil.copytree(H,copy,ignore=shutil.ignore_patterns('__pycache__','.pytest_cache','.git','*.egg-info'))
env={**os.environ,'PATH':str(HP.parent)+os.pathsep+os.environ['PATH'],'PYTHONPATH':str(copy),'PYTHONDONTWRITEBYTECODE':'1'}
records=[]
def run(label,args,cwd=R,environ=None):
 start=time.monotonic();p=subprocess.run([str(x) for x in args],cwd=cwd,env=environ,text=True,capture_output=True,timeout=240)
 records.append(dict(id=label,command=p.args,cwd=str(cwd),environment_delta={'PATH_prepend':str(HP.parent),'PYTHONPATH':str(copy),'PYTHONDONTWRITEBYTECODE':'1'} if environ else {},exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr,elapsed_seconds=round(time.monotonic()-start,3)))
 (OUT/'commands.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
 print(label,p.returncode,(p.stdout+p.stderr)[-450:],flush=True)
run('git-source',['git','show','--no-patch','--format=fuller',BASE])
run('import-source',[HP,'-c','import maef,sys; print(sys.version); print(maef.__file__)'],copy,env)
run('current-15',[CP,'-m','unittest','discover','-s','tests','-v'])
run('current-config',[CP,'scripts/verify_environment.py'])
run('historical-49',[HP,'-m','pytest','-q','tests/test_core.py','tests/test_p2.py','tests/test_bridge.py','-p','no:cacheprovider'],copy,env)
run('contracts-26',[HP,'-m','pytest','-q','-p','no:cacheprovider'],copy/'contracts',env)
run('collect-49',[HP,'-m','pytest','--collect-only','-q','tests/test_core.py','tests/test_p2.py','tests/test_bridge.py','-p','no:cacheprovider'],copy,env)
run('collect-26',[HP,'-m','pytest','--collect-only','-q','-p','no:cacheprovider'],copy/'contracts',env)
run('current-defects',[CP,OUT.parent/'probes.py','current'])
run('historical-defects',[HP,OUT.parent/'probes.py','historical'],copy,env)
run('dependencies',[HP,'-m','pip','freeze'],copy,env)
# Recheck original bytes after all tests; only copied fixtures were executed.
for folder,files in expected.items():
 root=Path(folder);assert all((root/p).is_file() and hashlib.sha256((root/p).read_bytes()).hexdigest()==v for p,v in files.items())
assert all(x['exit_code']==0 for x in records),'Some actual checks failed: inspect commands.json'
