#!/usr/bin/env python3
"""MAEF v1.1 structural, digest and local-reference validator.

Not a trusted approval verifier, Git history resolver, CI check, or runner probe.
"""
from __future__ import annotations
import argparse,hashlib,json,sys
from collections import defaultdict
from pathlib import Path
import yaml
from jsonschema import Draft202012Validator,FormatChecker
from referencing import Registry, Resource

ROOT=Path(__file__).resolve().parents[1]
PATTERNS={
 '.multiagent/project.yaml':'project',
 '.multiagent/framework.lock.yaml':'framework-lock',
 '.multiagent/policy.yaml':'policy',
 'requirements/modules.yaml':'module-registry',
 'requirements/revisions/*/r*.yaml':'requirement',
 'requirements/changes/*.yaml':'change-request',
 'requirements/decisions/*.yaml':'decision',
 'requirements/baselines/*.yaml':'baseline',
 'releases/*.yaml':'release',
 'work-items/tasks/*.yaml':'task-definition',
 'work-items/bugs/*.yaml':'bug',
 'relations/*.yaml':'relation',
 'evidence/EVI-*.yaml':'evidence',
 '.multiagent/agent-contract.example.yaml':'agent-contract',
 '.multiagent/agent-result.example.yaml':'agent-result',
 '.multiagent/runtime-execution.example.yaml':'task-execution',
 '.multiagent/runtime-attempt.example.yaml':'agent-attempt',
 '.multiagent/runner-capability.example.yaml':'runner-capability',
 '.multiagent/event.example.yaml':'event',
 '.multiagent/command.example.yaml':'command',
 '.multiagent/outbox.example.yaml':'outbox',
}

def canonical_digest(o):
    return 'sha256:'+hashlib.sha256(json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf8')).hexdigest()

def schema_registry():
    docs={p.name.removesuffix('.schema.json'):json.loads(p.read_text()) for p in (ROOT/'schemas/v1.1').glob('*.schema.json')}
    for d in docs.values():Draft202012Validator.check_schema(d)
    reg=Registry().with_resources((d['$id'],Resource.from_contents(d)) for d in docs.values())
    return docs,reg

def validate_project(root:Path):
    docs,reg=schema_registry()
    errors=[];warnings=[];objects=defaultdict(dict);paths={}
    root=root.resolve()
    for pattern,kind in PATTERNS.items():
        for f in sorted(root.glob(pattern)):
            try:
                x=yaml.safe_load(f.read_text(encoding='utf8'))
                if not isinstance(x,dict):raise ValueError('YAML root must be mapping')
            except Exception as ex:
                errors.append(f'{f.relative_to(root)}: YAML parse error: {ex}');continue
            for err in Draft202012Validator(docs[kind],registry=reg,format_checker=FormatChecker()).iter_errors(x):
                errors.append(f'{f.relative_to(root)}: {list(err.path)}: {err.message}')
            key = (x.get({'requirement':'id','baseline':'baseline_id','agent-contract':'contract_id','agent-result':'contract_id','task-execution':'execution_id','agent-attempt':'attempt_id','event':'event_id','runner-capability':'runner_id'}.get(kind,'id')) or f.name)
            if kind=='requirement':key=f"{x.get('id')}@r{x.get('revision')}"
            if key in objects[kind]:errors.append(f'duplicate {kind} {key}')
            objects[kind][key]=x;paths[(kind,key)]=f.relative_to(root).as_posix()
    def err(s):errors.append(s)
    def checkhash(kind,field,payload):
        for key,o in objects[kind].items():
            try:actual=canonical_digest(o[payload])
            except Exception as ex:err(f'{key}: cannot canonicalize {payload}: {ex}');continue
            if o.get(field)!=actual:err(f'{key}: {field} mismatch (payload changed without new digest)')
    for kind,field,payload in [('requirement','content_digest','content'),('change-request','proposal_digest','proposal'),('baseline','manifest_digest','manifest'),('task-definition','definition_digest','definition')]:checkhash(kind,field,payload)
    proj=objects['project'].get('project.yaml');lock=objects['framework-lock'].get('framework.lock.yaml')
    if not proj:err('missing project descriptor')
    if not lock:err('missing framework lock')
    pid=proj.get('project_id') if proj else None
    for kind in ['requirement','change-request','baseline','decision','task-definition','release','agent-contract','agent-result','agent-attempt','task-execution','runner-capability','event']:
        for key,o in objects[kind].items():
            if pid and o.get('project_id')!=pid:err(f'{kind} {key}: project mismatch')
    modsdoc=objects['module-registry'].get('modules.yaml')
    if not modsdoc:err('missing requirements/modules.yaml')
    mods={m.get('id') for m in (modsdoc or {}).get('modules',[])}
    if len(mods)!=len((modsdoc or {}).get('modules',[])):err('duplicate module ID')
    for key,r in objects['requirement'].items():
        if paths.get(('requirement',key))!=f"requirements/revisions/{r.get('id')}/r{r.get('revision')}.yaml":err(f'{key}: revision path mismatch')
        content=r.get('content',{})
        if content.get('owner_module') not in mods:err(f'{key}: unknown owner_module')
        parent=content.get('parent_id')
        if parent and parent==r.get('id'):err(f'{key}: requirement cannot parent itself')
        if parent and not any(k.startswith(parent+'@r') for k in objects['requirement']):err(f'{key}: unknown parent requirement {parent}')
        for m in content.get('affected_modules',[]):
            if m not in mods:err(f'{key}: unknown affected module {m}')
        if r.get('governance_status')=='approved':
            d=objects['decision'].get(r.get('approval_decision_id'))
            if not d or d.get('action')!='approve' or d.get('subject')!={'type':'requirement','id':r['id'],'revision':r['revision']} or d.get('subject_digest')!=r.get('content_digest'):
                err(f'{key}: missing or content-mismatched requirement approval')
            elif 'approve_requirement' not in d.get('scope',{}).get('operations',[]):err(f'{key}: decision lacks approve_requirement scope')
            if any(q.get('blocking') and q.get('status')=='open' for q in content.get('open_questions',[])):
                err(f'{key}: approved with unresolved blocking question')
    for key,d in objects['decision'].items():
        if d.get('scope',{}).get('project_id')!=pid:err(f'{key}: approval scope project mismatch')
    for key,c in objects['change-request'].items():
        for tar in c.get('proposal',{}).get('targets',[]):
            before=tar.get('before',{}).get('ref','');after=tar.get('after',{}).get('ref','')
            if before.split('@r')[0]!=after.split('@r')[0] or (before.rsplit('@r',1)[-1].isdigit() and after.rsplit('@r',1)[-1].isdigit() and int(after.rsplit('@r',1)[-1])<=int(before.rsplit('@r',1)[-1])):
                err(f'{key}: change targets must increase revision of same requirement')
            for direction in ('before','after'):
                ref=tar[direction]['ref'];r=objects['requirement'].get(ref)
                if not r:err(f'{key}: cannot resolve {direction} {ref}')
                elif r.get('content_digest')!=tar[direction].get('content_digest'):err(f'{key}: {direction} content digest mismatch {ref}')
        if c.get('state') in ('approved','applied','verified','closed'):
            d=objects['decision'].get(c.get('decision_id'))
            if not d or d.get('subject')!={'type':'change','id':key} or d.get('action')!='approve' or d.get('subject_digest')!=c.get('proposal_digest'):
                err(f'{key}: missing or content-mismatched change approval')
            elif 'approve_change' not in d.get('scope',{}).get('operations',[]):err(f'{key}: missing approve_change operation')
    for key,b in objects['baseline'].items():
        manifest=b.get('manifest',{})
        # Historical baseline's framework_at_seal is NOT compared with active framework lock.
        for bound in manifest.get('requirements',[]):
            r=objects['requirement'].get(bound.get('ref'))
            if not r:err(f'{key}: missing historical requirement revision {bound.get("ref")}')
            elif r.get('content_digest')!=bound.get('content_digest'):err(f'{key}: requirement digest mismatch {bound.get("ref")}')
            elif r.get('governance_status')!='approved':err(f'{key}: unapproved requirement revision in baseline {bound.get("ref")}')
        if b.get('state')=='sealed':
            d=objects['decision'].get(b.get('seal_decision_id'))
            if not d or d.get('subject')!={'type':'baseline','id':key} or d.get('action')!='approve' or d.get('subject_digest')!=b.get('manifest_digest'):
                err(f'{key}: missing or content-mismatched baseline decision')
            elif 'seal_baseline' not in d.get('scope',{}).get('operations',[]):err(f'{key}: missing seal_baseline scope')
    for key,release in objects['release'].items():
        b=objects['baseline'].get(release.get('baseline_id'))
        if not b or b.get('state')!='sealed':err(f'{key}: release requires sealed baseline')
        elif release.get('baseline_digest')!=b.get('manifest_digest'):err(f'{key}: release baseline digest mismatch')
        for evid in release.get('evidence_refs',[]):
            if evid not in objects['evidence']:err(f'{key}: missing release evidence {evid}')
    for key,t in objects['task-definition'].items():
        d=t.get('definition',{});kind=d.get('kind');base=objects['baseline'].get(d.get('baseline_id'))
        if d.get('owner_module') not in mods:err(f'{key}: unknown module')
        refs=d.get('requirement_refs',[])
        if kind not in ('analysis','spike'):
            if not base or base.get('state')!='sealed':err(f'{key}: delivery task requires sealed baseline')
            for binding in refs:
                r=objects['requirement'].get(binding.get('ref'))
                if not r or r.get('governance_status')!='approved':err(f'{key}: delivery task requires approved historical requirement {binding.get("ref")}')
                elif r.get('content_digest')!=binding.get('content_digest'):err(f'{key}: requirement binding digest mismatch')
                if base and binding not in base.get('manifest',{}).get('requirements',[]):err(f'{key}: requirement not pinned in baseline')
        for dep in d.get('depends_on',[]):
            if dep==key:err(f'{key}: task self-dependency')
            if dep not in objects['task-definition']:err(f'{key}: unknown task dependency {dep}')
    # dependency DAG only for actual task execution graph
    seen=set();active=set()
    def dfs(n):
        if n in active:err(f'{n}: task dependency cycle');return
        if n in seen:return
        active.add(n)
        for d in objects['task-definition'][n].get('definition',{}).get('depends_on',[]):
            if d in objects['task-definition']:dfs(d)
        active.remove(n);seen.add(n)
    for n in objects['task-definition']:dfs(n)
    for key,ctr in objects['agent-contract'].items():
        t=objects['task-definition'].get(ctr.get('task_id'))
        if not t or t.get('definition_digest')!=ctr.get('task_definition_digest'):err(f'{key}: stale task definition')
        if t and set(ctr.get('requirement_refs',[]))!=set(z['ref'] for z in t['definition'].get('requirement_refs',[])):err(f'{key}: requirement list mismatch')
        if t and ctr.get('baseline_id')!=t['definition'].get('baseline_id'):err(f'{key}: baseline mismatch')
        if lock and ctr.get('framework_commit')!=lock['framework']['commit']:err(f'{key}: current task contract framework mismatch')
        for field in ('allowed_paths','forbidden_paths'):
            for path in ctr.get('scope',{}).get(field,[]):
                if path.startswith('/') or '\\' in path or '..' in Path(path).parts:err(f'{key}: unsafe scoped path {path}')
        if ctr.get('permissions',{}).get('approve_requirement') is not False:err(f'{key}: agent approval forbidden')
    for key,result in objects['agent-result'].items():
        ctr=objects['agent-contract'].get(result.get('contract_id'))
        if not ctr or result.get('contract_digest')!=canonical_digest(ctr):err(f'{key}: contract digest mismatch')
        if ctr and (result.get('attempt_id'),result.get('lease_epoch'))!=(ctr.get('attempt_id'),ctr.get('lease_epoch')):err(f'{key}: attempt fencing mismatch')
    for key,e in objects['event'].items():
        if e.get('sequence')!=e.get('expected_previous_sequence',-999)+1:err(f'{key}: event sequence mismatch')
    for key,rel in objects['relation'].items():
        a=rel.get('from',{});b=rel.get('to',{})
        if a==b:err(f'{key}: self relation')
        for o in (a,b):
            if o.get('type')=='requirement' and f"{o.get('id')}@r{o.get('revision')}" not in objects['requirement']:err(f'{key}: missing requirement ref')
            if o.get('type')=='task' and o.get('id') not in objects['task-definition']:err(f'{key}: missing task ref')
        if rel.get('relation')=='depends_on' and (a.get('type')!='requirement' or b.get('type')!='requirement'):
            err(f'{key}: task dependency must be stored in task definition')
    warnings.append('Offline validation only: does NOT authenticate external approvals, attest Git commits/digests, trust runner capability probes, or guarantee SQLite transactional semantics')
    return errors,warnings,sum(len(x) for x in objects.values())

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('project',type=Path)
    args=parser.parse_args();errors,warnings,n=validate_project(args.project)
    print(f'Checked {n} documents')
    for warning in warnings:print('WARNING:',warning)
    for error in errors:print('ERROR:',error)
    print('PASS' if not errors else f'FAIL: {len(errors)} error(s)')
    return 1 if errors else 0

if __name__=='__main__':sys.exit(main())
