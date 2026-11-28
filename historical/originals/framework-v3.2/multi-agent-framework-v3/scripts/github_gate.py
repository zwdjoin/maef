#!/usr/bin/env python3
"""GitHub PR review verifier. API identity, not user-supplied approvals, is authoritative."""
import json,os,sys,urllib.request,urllib.error

def get(url,token):
    req=urllib.request.Request(url,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'multi-agent-ci'})
    with urllib.request.urlopen(req,timeout=20) as r:return json.load(r)

def verify(repo,number,sha,token,required=1):
    root=f'https://api.github.com/repos/{repo}'
    pr=get(f'{root}/pulls/{number}',token)
    if pr['head']['sha']!=sha:raise ValueError('PR head SHA mismatch; stale approval/check')
    author=pr['user']['login'].casefold()
    reviews=[];page=1
    while True:
        batch=get(f'{root}/pulls/{number}/reviews?per_page=100&page={page}',token)
        reviews+=batch
        if len(batch)<100:break
        page+=1
        if page>20:raise ValueError('review pagination limit exceeded')
    latest={}
    for r in sorted(reviews,key=lambda x:(x.get('submitted_at') or '',x['id'])):
        if r.get('state') in ('APPROVED','CHANGES_REQUESTED','DISMISSED'):
            latest[r['user']['login'].casefold()]=r
    approved=[]
    for login,r in latest.items():
        if login==author or r['state']!='APPROVED' or r.get('commit_id')!=sha:continue
        perm=get(f'{root}/collaborators/{login}/permission',token).get('permission')
        if perm in ('write','maintain','admin'):approved.append(login)
    if len(approved)<required:raise ValueError(f'requires {required} non-author current-SHA approvals with write access; found {len(approved)}')
    return {'repository':repo,'pr':number,'head_sha':sha,'approved_reviewers':approved}

if __name__=='__main__':
    try:
        token=os.environ['GITHUB_TOKEN'];repo=os.environ['GITHUB_REPOSITORY'];number=int(os.environ['PR_NUMBER']);sha=os.environ['PR_HEAD_SHA']
        result=verify(repo,number,sha,token,int(os.environ.get('REQUIRED_APPROVALS','1')))
        print('Verified GitHub approvals:',json.dumps(result))
    except (KeyError,ValueError,urllib.error.HTTPError) as exc:
        print('GITHUB APPROVAL GATE FAIL:',exc,file=sys.stderr);sys.exit(1)
