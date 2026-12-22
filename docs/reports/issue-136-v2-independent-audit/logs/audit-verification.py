from pathlib import Path
import hashlib,re,subprocess,json
repo=Path('/workspace/maef'); r=repo/'docs/reports/issue-136-v2-deterministic-gate'; out=repo/'docs/reports/issue-136-v2-independent-audit/logs/audit-verification.log'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
lines=[]
for name,cwd in [('main SHA256SUMS',r),('fixture SHA256SUMS',r/'fixtures')]:
 p=subprocess.run(['sha256sum','-c','SHA256SUMS'],cwd=cwd,text=True,capture_output=True)
 lines += [f'$ (cd {cwd} && sha256sum -c SHA256SUMS)',f'exit={p.returncode}',f'files_ok={p.stdout.count(": OK")}']
 if p.stderr: lines += ['stderr='+p.stderr]
# Verify every CLI --input points byte-for-byte to archived snapshot input.
matched=[]; mismatches=[]
for log in sorted((r/'logs').glob('B*.log')):
 for path in re.findall(r'--input (/tmp/[^ ]+)',log.read_text()):
  source=Path(path); archived=r/'fixtures'/source.name
  if not archived.exists() or sha(source)!=sha(archived): mismatches.append((log.name,str(source),str(archived)))
  else: matched.append((log.name,source.name,sha(source)))
lines += [f'cli_inputs_matched={len(matched)}',f'cli_input_mismatches={mismatches}']
# Current audit-side source provenance verification.
p=subprocess.run(['/tmp/maef-v2-a-runtime/venv/bin/python','-c',"import maef,pathlib,importlib.metadata; p=pathlib.Path(maef.__file__).parent.parent/'maef_core-0.5.7.dist-info'/'direct_url.json'; print('version='+importlib.metadata.version('maef-core')); print('module='+maef.__file__); print('direct_url_path='+str(p)); print('direct_url='+p.read_text())"],text=True,capture_output=True)
lines += ['$ corrected direct_url lookup',f'exit={p.returncode}',p.stdout.rstrip()]
head=subprocess.check_output(['git','-C','/tmp/maef-v2-source','rev-parse','HEAD'],text=True).strip(); status=subprocess.check_output(['git','-C','/tmp/maef-v2-source','status','--porcelain=v1'],text=True).strip()
lines += [f'source_head={head}',f'source_status={status!r}']
lines += ['targeted_test_evidence='+('PASS' if 'Ran 14 tests' in (r/'logs/regression-targeted.log').read_text() and 'OK' in (r/'logs/regression-targeted.log').read_text() else 'SEE RAW LOG'), 'full_progress_test_evidence='+('PASS' if 'Ran 153 tests' in (r/'logs/regression-full-progress.log').read_text() and 'OK' in (r/'logs/regression-full-progress.log').read_text() else 'SEE RAW LOG')]
out.write_text('\n'.join(lines)+'\n')
print('\n'.join(lines))
