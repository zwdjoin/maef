from pathlib import Path
import shutil,hashlib,json,subprocess,os
out=Path('/Users/zwd/work/project/maef/quality/reports/HIST-001')
base=Path('/private/tmp/maef-hist-001');base.mkdir(exist_ok=False)
src=Path('/Users/zwd/Downloads/maef_core_p2_5')
def manifest(root):
 return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and '.git' not in p.parts}
assets={str(root):manifest(root) for root in [src,Path('/Users/zwd/Downloads/maef-codex-native-zh-v2.1')]}
(out/'asset-manifest.json').write_text(json.dumps(assets,ensure_ascii=False,indent=2)+'\n')
shutil.copytree(src,base/'source',ignore=shutil.ignore_patterns('__pycache__','.pytest_cache','.git'))
subprocess.run(['/opt/homebrew/bin/python3.11','-m','venv',str(base/'venv')],check=True)
print(base)
