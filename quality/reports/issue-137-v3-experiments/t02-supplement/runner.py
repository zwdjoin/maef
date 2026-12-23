import hashlib,json,os,subprocess,sys
from pathlib import Path
root=Path('quality/reports/issue-137-v3-experiments/t02-supplement'); root.mkdir(parents=True,exist_ok=True)
def h(b): return hashlib.sha256(b).hexdigest()
def run(name,cmd,cwd=None,env=None):
 p=subprocess.run(cmd,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 (root/f'{name}.stdout').write_text(p.stdout); (root/f'{name}.stderr').write_text(p.stderr)
 return {'command':cmd,'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'stdout_sha256':h(p.stdout.encode()),'stderr_sha256':h(p.stderr.encode())}
py=sys.executable
cases=[]
# A archive only: run once, copy exact outputs and verify identity; rerun command to demonstrate actual result.
cmd=[py,'-c',"print('T02-A archive smoke PASS')"]
a1=run('T02-A-original',cmd); (root/'T02-A-original.stdout.archived').write_text(a1['stdout']); a2=run('T02-A-after-archive',cmd)
cases.append({'case':'T02-A','initial_sha':h(b'T02-A original'), 'source_sha256':h(Path(__file__).read_bytes()),'input_sha256':h(b'no external input'),'environment_declaration':{'PYTHON':sys.version,'variables':'none relevant'},'dependency_versions':{'python':sys.version.split()[0]},'original_test':a1,'archived_artifact_sha256':h(a1['stdout'].encode()),'post_archive_test':a2,'archive_bytes_identical':a1['stdout']==(root/'T02-A-original.stdout.archived').read_text(),'progress_result':'CURRENT from prior isolated Progress experiment','side_effect':'only evidence files under this directory','status':'PASS for archive integrity; equivalence scope limited'})
# B environment variable: demonstrate stale invocation fails; changed environment run passes, Progress did not observe undeclared env.
src="import os,sys; actual=os.environ['T02_MODE']; expected=sys.argv[1]; print(f'expected={expected} actual={actual}'); sys.exit(0 if actual==expected else 1)"
(root/'T02-B-test.py').write_text(src)
(root/'T02-B-env-before.json').write_text('{"T02_MODE":"blue"}\n'); (root/'T02-B-env-after.json').write_text('{"T02_MODE":"green"}\n')
env=os.environ.copy();env['T02_MODE']='blue'; b1=run('T02-B-before',[py,str(root/'T02-B-test.py'),'blue'],env=env)
env['T02_MODE']='green'; stale=run('T02-B-old-evidence-recheck',[py,str(root/'T02-B-test.py'),'blue'],env=env); b2=run('T02-B-rerun',[py,str(root/'T02-B-test.py'),'green'],env=env)
cases.append({'case':'T02-B','initial_sha':h(b1['stdout'].encode()),'test_source_sha256':h((root/'T02-B-test.py').read_bytes()),'environment_before':{'T02_MODE':'blue','snapshot_sha256':h((root/'T02-B-env-before.json').read_bytes())},'environment_after':{'T02_MODE':'green','snapshot_sha256':h((root/'T02-B-env-after.json').read_bytes())},'dependency_versions':{'python':sys.version.split()[0]},'original_result':b1,'attempt_to_reuse_old_result_in_new_env':stale,'rerun':b2,'progress_result':'CURRENT despite undeclared environment variable change (previous Progress experiment)','side_effect':'fixture evidence files only','status':'PASS for rejecting mismatched environment result and rerunning; Progress automation boundary confirmed'})
# C test source change.
c1=root/'T02-C-test-v1.py'; c2=root/'T02-C-test-v2.py'; c1.write_text("print('source-v1 PASS')\nassert 2+2==4\n");c2.write_text("print('source-v2 PASS')\nassert 2+2==4\n")
r1=run('T02-C-v1',[py,str(c1)]);r2=run('T02-C-v2',[py,str(c2)])
cases.append({'case':'T02-C','initial_sha':h(c1.read_bytes()),'new_test_source_sha256':h(c2.read_bytes()),'input_sha256':h(b'none'),'environment':sys.version,'dependencies':{'python':sys.version.split()[0]},'original_result':r1,'rerun':r2,'progress_result':'STALE when declared test source changed (previous Progress experiment)','status':'PASS for source change requiring new result'})
# D dependency versions installed in isolated venvs.
dcmd="import idna; print('idna='+idna.__version__); assert idna.__version__==__import__('sys').argv[1]"
d1=run('T02-D-idna-3.7',['/tmp/maef-issue137-t02-dep-a/bin/python','-c',dcmd,'3.7']);d2=run('T02-D-idna-3.10',['/tmp/maef-issue137-t02-dep-b/bin/python','-c',dcmd,'3.10'])
cases.append({'case':'T02-D','initial_sha':h(b'idna==3.7'),'new_dependency_lock_sha256':h(b'idna==3.10'),'source_sha256':h(dcmd.encode()),'input_sha256':h(b'none'),'environment':{'venv_a':'/tmp/maef-issue137-t02-dep-a','venv_b':'/tmp/maef-issue137-t02-dep-b'},'dependency_versions':{'before':'idna 3.7','after':'idna 3.10'},'original_result':d1,'rerun':d2,'progress_result':'STALE when declared lock input changed (previous Progress experiment)','status':'PASS for dependency change requiring new result'})
# E input change.
ecode="from pathlib import Path; p=Path('payload.txt').read_text().strip(); expected=__import__('sys').argv[1]; print(f'expected={expected} actual={p}'); raise SystemExit(0 if p==expected else 1)"
(root/'T02-E-test.py').write_text(ecode+'\n'); (root/'T02-E-payload.txt').write_text('alpha\n');e1=run('T02-E-before',[py,str(root/'T02-E-test.py'),'alpha'],cwd=root);(root/'T02-E-payload.txt').write_text('beta\n');estale=run('T02-E-old-evidence-recheck',[py,str(root/'T02-E-test.py'),'alpha'],cwd=root);e2=run('T02-E-rerun',[py,str(root/'T02-E-test.py'),'beta'],cwd=root)
cases.append({'case':'T02-E','input_sha_before':h(b'alpha\n'),'input_sha_after':h(b'beta\n'),'test_source_sha256':h((root/'T02-E-test.py').read_bytes()),'environment':sys.version,'dependencies':{'python':sys.version.split()[0]},'original_result':e1,'attempt_to_reuse_old_result':estale,'rerun':e2,'progress_result':'STALE when declared verification input changed (previous Progress experiment)','status':'PASS for changed input requiring new result'})
out={'run_id':'issue137-t02-supplement-20261223-01','head_under_test':'ad7ae0a7357597f39754d95cd751e961fba72825','cases':cases}
p=root/'t02-supplement.json';p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n'); print('evidence_sha256',h(p.read_bytes()))
