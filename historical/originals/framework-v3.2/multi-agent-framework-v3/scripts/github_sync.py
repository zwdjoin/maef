#!/usr/bin/env python3
"""Import labelled GitHub issues/PRs as auditable metrics observations.

Requires label 'ma:confirmed' and exactly one 'ma:<kind>' label. Neither PR titles
nor LLM guesses count as quality defects. Idempotent based on source URL+kind+task.
"""
import argparse,datetime as dt,fcntl,json,os,pathlib,re,sys,urllib.request
KINDS={'ma:rework':'rework','ma:regression':'regression','ma:requirement-deviation':'requirement_deviation','ma:requirement-checked':'requirement_checked','ma:test-failure':'test_failure'}
PAT=re.compile(r'\bTASK-[A-Za-z0-9_-]+\b')
def fetch(url,token):
 req=urllib.request.Request(url,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'multi-agent-sync'})
 with urllib.request.urlopen(req,timeout=30) as response:return json.load(response)
def sync(project,repo,token):
 path=project/'logs/agents/observations.jsonl';path.parent.mkdir(parents=True,exist_ok=True)
 issues=[]
 for page in range(1,21):
  batch=fetch(f'https://api.github.com/repos/{repo}/issues?state=all&per_page=100&page={page}',token)
  issues.extend(batch)
  if len(batch)<100:break
 else:raise RuntimeError('pagination cap reached; use smaller project or custom batch importer')
 with path.open('a+',encoding='utf-8') as out:
  fcntl.flock(out,fcntl.LOCK_EX);out.seek(0)
  present=set()
  for line in out:
   if line.strip():
    row=json.loads(line);present.add((row['task'],row['kind'],row['source_url']))
  new=0
  for issue in issues:
   labels={x['name'].lower() for x in issue.get('labels',[])}
   found=[v for k,v in KINDS.items() if k in labels]
   if 'ma:confirmed' not in labels or len(found)!=1:continue
   ids=set(PAT.findall((issue.get('title') or '')+'\n'+(issue.get('body') or '')))
   if len(ids)!=1:continue
   task=next(iter(ids))
   if not (project/'tasks/records'/f'{task}.json').exists():continue
   key=(task,found[0],issue['html_url'])
   if key in present:continue
   record={'task':task,'kind':found[0],'source_url':issue['html_url'],'classification':'human','timestamp':issue.get('updated_at') or dt.datetime.now(dt.timezone.utc).isoformat(),'external_issue_id':issue['id'],'source':'github_issue_label'}
   out.write(json.dumps(record,ensure_ascii=False)+'\n');present.add(key);new+=1
  out.flush();os.fsync(out.fileno());fcntl.flock(out,fcntl.LOCK_UN)
 return new
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--project',default='.');a.add_argument('--repo',required=True,help='owner/repo');args=a.parse_args()
 try:
  if not re.fullmatch(r'[\w.-]+/[\w.-]+',args.repo):raise ValueError('invalid repository')
  print('new observations:',sync(pathlib.Path(args.project).resolve(),args.repo,os.environ['GITHUB_TOKEN']))
 except (ValueError,KeyError,RuntimeError) as e:sys.exit('FAIL: '+str(e))
