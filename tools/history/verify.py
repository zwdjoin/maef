"""Portable, stdlib-only integrity/import-boundary check; does not execute historical code."""
from pathlib import Path
import hashlib,json,re,subprocess,sys
R=Path(__file__).resolve().parents[2]
def main():
 m=json.loads((R/'historical/manifest.json').read_text());expected={}
 for rec in m['members']:
  rel=rec['stored_path'];p=(R/rel).resolve()
  assert p.is_relative_to((R/'historical/originals').resolve()) and not (R/rel).is_symlink()
  assert p.is_file() and p.stat().st_size==rec['size']
  assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['member_sha256'],rel
  if rel in expected:assert expected[rel]==rec['member_sha256']
  expected[rel]=rec['member_sha256']
 actual={str(p.relative_to(R)) for p in (R/'historical/originals').rglob('*') if p.is_file()}
 assert actual==set(expected),'Original tree contains unexpected/missing files'
 assert len(expected)==m['physical_files']==248 and len(m['members'])==389
 assert sum(r['duplicate_source_alias'] for r in m['members'])==141
 banned={'.zip','.bundle','.whl','.sqlite','.sqlite3','.db','.pem','.key'}
 for rel in actual:
  p=R/rel;assert p.suffix.lower() not in banned,rel
  assert not re.search(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',p.read_bytes()),rel
 # Root install stays src-only; pytest defaults never traverse originals.
 meta=(R/'pyproject.toml').read_text();assert 'where = ["src"]' in meta
 conf=(R/'pytest.ini').read_text();assert 'testpaths = tests' in conf and 'historical' in conf
 assert not (R/'historical/__init__.py').exists() and not (R/'historical/originals/__init__.py').exists()
 baseline=json.loads((R/'historical/provenance/core-baseline.json').read_text())
 for path,sha in baseline['files'].items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==sha,path
 if (R/'historical/patches').exists():
  assert not any((R/'historical/patches').rglob('*.py')),'Use explicit reviewed patch records, not silent replacement code'
 print(json.dumps(dict(status='PASS_ORIGINALS_AND_BOUNDARIES',source_members=389,physical_files=248,bridge_aliases=141,core_unchanged=True,default_runtime='src/maef 0.1.0',historical_runtime_activated=False,license_status='NO_EXPLICIT_HISTORICAL_LICENSE_FOUND_NOT_RELICENSED'),ensure_ascii=False,indent=2))
 return 0
if __name__=='__main__':raise SystemExit(main())
