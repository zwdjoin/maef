"""Read every attachment member; safe temporary materialization, never execute assets."""
from pathlib import Path,PurePosixPath
import ast,collections,hashlib,itertools,json,os,stat,subprocess,tempfile,zipfile
R=Path(__file__).resolve().parents[3];A=Path('/Users/zwd/work/project/attach');O=Path(__file__).resolve().parent
BASE='3a7662abf17d6060a03a0462a18547914040c31c'
def sha(b):return hashlib.sha256(b).hexdigest()
def write(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
cur={}
for name in subprocess.check_output(['git','ls-tree','-r','--name-only','-z',BASE],cwd=R).decode().rstrip('\0').split('\0'):
 b=subprocess.check_output(['git','show',f'{BASE}:{name}'],cwd=R);cur[name]=sha(b)
bysha=collections.defaultdict(list)
for p,h in cur.items():bysha[h].append(p)
T=Path(tempfile.mkdtemp(prefix='maef-hist002-'));packages=[];entries=[];maps={};textpaths=[]
for i,p in enumerate(sorted(A.iterdir()),1):
 if not p.is_file():raise RuntimeError(f'Unreviewed surface: {p}')
 raw=p.read_bytes();pid=f'H2-A{i:02}';assert zipfile.is_zipfile(p),p
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  records=[];mapping={};dirs=[]
  for ix,info in enumerate(z.infolist()):
   if info.is_dir():dirs.append(info.filename);continue
   b=z.read(info);parts=PurePosixPath(info.filename).parts
   assert parts and not info.filename.startswith('/') and '..' not in parts and '\\' not in info.filename
   assert not stat.S_ISLNK(info.external_attr>>16)
   rel='/'.join(parts[1:]);assert rel and rel not in mapping
   h=sha(b);mapping[rel]=h
   rec=dict(asset_id=f'{pid}:{ix:03}',package_id=pid,member=info.filename,logical_path=rel,size=len(b),sha256=h,crc32=f'{info.CRC:08x}',exact_current_paths=bysha[h],same_path_current_sha=cur.get(rel),mapped_src_current_sha=cur.get('src/'+rel) if rel.startswith('maef/') else None)
   try:
    text=b.decode('utf-8');rec['read_status']='FULL_UTF8';rec['lines']=len(text.splitlines())
    suffix=Path(rel).suffix.lower();rec['category']=('code' if suffix=='.py' and not ('tests/' in rel or 'policy_tests/' in rel or 'contract_tests/' in rel) else 'test' if suffix=='.py' else 'contract/config' if suffix in ('.json','.yaml','.yml','.toml','.sql') or Path(rel).name in ('.gitignore','CODEOWNERS') else 'document/template' if suffix in ('.md','.csv','.sh') else 'other_text')
    if suffix=='.py':
     tree=ast.parse(text);rec['symbols']=[dict(name=n.name,line=n.lineno,kind=type(n).__name__) for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.ClassDef))]
     rec['imports']=sorted({n.module or '' for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}|{a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names})
    if suffix=='.json':
     obj=json.loads(text);rec['json_top_keys']=list(obj) if isinstance(obj,dict) else []
    dest=T/pid/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);rec['temporary_path']=str(dest);textpaths.append(str(dest))
   except UnicodeDecodeError:rec['read_status']='FULL_BINARY';rec['category']='binary'
   records.append(rec);entries.append(rec)
  packages.append(dict(package_id=pid,path=str(p),sha256=sha(raw),bytes=len(raw),members=len(records),directory_entries=dirs,uncompressed_bytes=sum(r['size'] for r in records),crc_ok=True,categories=dict(collections.Counter(r['category'] for r in records))))
  maps[pid]=mapping
relationships=[]
for a,b in itertools.combinations(maps,2):
 ma,mb=maps[a],maps[b];common=set(ma)&set(mb);same=sorted(p for p in common if ma[p]==mb[p]);changed=sorted(p for p in common if ma[p]!=mb[p]);oa=sorted(set(ma)-set(mb));ob=sorted(set(mb)-set(ma))
 relationships.append(dict(a=a,b=b,same_logical_path_and_bytes=same,changed_same_path=changed,only_a=oa,only_b=ob,relation='IDENTICAL_CONTENT_TREE' if not(changed or oa or ob) else 'A_EXACT_SUBSET_OF_B' if not(changed or oa) else 'B_EXACT_SUBSET_OF_A' if not(changed or ob) else 'PARTIAL_OR_DIVERGENT'))
content=collections.defaultdict(list)
for rec in entries:content[rec['sha256']].append(rec['asset_id'])
write('packages.json',packages);write('members.json',entries);write('package-relations.json',relationships);write('duplicate-content.json',[dict(sha256=h,asset_ids=ids) for h,ids in content.items() if len(ids)>1]);write('read-summary.json',dict(source=str(A),comparison_commit=BASE,temporary_root=str(T),packages=len(packages),members=len(entries),utf8_members=sum(r['read_status']=='FULL_UTF8' for r in entries),binary_members=sum(r['read_status']=='FULL_BINARY' for r in entries),unique_content=len(content),uncompressed_bytes=sum(r['size'] for r in entries),code_executed=False))
(O/'temp-root.txt').write_text(str(T)+'\n')
print(json.dumps(json.loads((O/'read-summary.json').read_text()),ensure_ascii=False))
for r in relationships: print(r['a'],r['b'],r['relation'],len(r['same_logical_path_and_bytes']),len(r['changed_same_path']),len(r['only_a']),len(r['only_b']))
