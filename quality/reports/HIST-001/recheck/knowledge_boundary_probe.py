"""Probe existing newline/metadata semantics on synthetic data, without core edits."""
from pathlib import Path
import tempfile,subprocess,json
from maef import projects,knowledge
from maef.storage import Store
with tempfile.TemporaryDirectory(prefix='maef-knowledge-boundary-') as temp:
 root=Path(temp);subprocess.run(['git','init','-q',str(root)],check=True);projects.initialize(str(root),'probe');s=Store(root)
 try:
  item=knowledge.capture(s,root,'alpha\r\nbeta',category='general',source='synthetic',source_ref='unique-ref-only-in-db')
  path=root/item['path'];knowledge.propose(s,item['id'],'docs/research/probe.md')
  before=path.read_bytes()
  try:knowledge.approve(s,root,item['id'],'synthetic','fixture-only')
  except Exception as exc:rejection=str(exc)
  else:raise AssertionError('Expected legacy CRLF mismatch')
  assert before==path.read_bytes()
  print(json.dumps({'id':'C-04','raw_crlf_present':b'\r\n' in before,'unchanged_file_approval_rejected':rejection,'source_ref_in_body':b'unique-ref-only-in-db' in before,'source_ref_in_database':knowledge.get(s,item['id'])['source_ref'],'limit':'direct capture API synthetic CRLF; CLI text input may already normalize; no approval authority created'},ensure_ascii=False,indent=2))
 finally:s.close()
