"""H2-C01 read-only adapter of historical reference contracts/tools/validate.py.

No historical imports, approval authentication, database access or project commands.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import asdict, dataclass
import fnmatch
import hashlib
from importlib import resources
import json
import os
from pathlib import Path
import stat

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

NOTICE = 'Offline structural/digest/local-reference validation only; no identity, signature, Git attestation, runner trust or business approval.'
SCHEMA_SHA256 = {'agent-attempt.schema.json': '7708ba02e51f3ff1820a5a2fa67030f0b13d18ccb9ba0cf9bd20e8e30cf1aa17', 'agent-contract.schema.json': '6b9ece138b69a052a1acbfa0978ad2d1bccb006d8cb755c6f32b03b90fa4503f', 'agent-result.schema.json': '033ab1b1fd5ca227ed3edb470e7102aed31804c12ef2fd8069f5ae2971bac755', 'baseline.schema.json': '5e44fb623ffefa082e2f99180be7aaa48e4da1728aa3f1a08295025271e8e750', 'bug.schema.json': '856cfa2f780d2f1c568c94586f3c2f5b594cd3694c44eabed7bad223bea41b0e', 'change-request.schema.json': '6e86e31356c4e45816cc75aa996cdfc8bfa477be37dc57cb51efc8d05a7ea6a7', 'command.schema.json': '4d2cf815af618290e84215b0ba7c284f37a44cc09aa9b312203c15d5f264a8ae', 'common.schema.json': 'caf73ad47c90e3fec6628729e382d54308fa93c3b061925f67322d5970dc5c58', 'decision.schema.json': 'b127df4bda7fbcb8e71257b171fe47ef3202f6e53c7b6c1d74b966a73ce1aa2a', 'event.schema.json': 'eb9476c4b46a8e5a2429f0788fe0377b6145888f80ea1fdb877b87e0a6998c47', 'evidence.schema.json': '7aeae9322f4db32c985857112410db6a3d49a0a57b0c8d828487799d55881ca4', 'framework-lock.schema.json': '718dca96c571c70c586d113bbaae190d3a4e9b56e8de8e32d56d96dca20d5746', 'module-registry.schema.json': '7a2207728e715bbc18df1b2fc675ab0d398a544d3b6254e57cb7983ea776ca1d', 'outbox.schema.json': '8e35a132155690d52074fc93b86692d0a3200dc62d39c1a71bab61367fe91f91', 'policy.schema.json': '49d48fa2ae1beddbd9c137101e98016091879f8e492a0c264e8eab3a55f43c9b', 'project.schema.json': '7a552f04278b8ed4239be3afd40fa78121b79d55c48c6ecf4a4e8d78fd16ad6a', 'relation.schema.json': 'd4e3b1c4b10662422348051a32a12d66339d2c02116c20dfa72456f30d32d63b', 'release.schema.json': '473e5f745c4bebafd2356a5dfb0564a64fc41ac9be475463e259a227f2386214', 'requirement.schema.json': 'dce0ebe41755e9c6c01b138630d870b92668e0c3ebaafb1800bc5f3c586de1ef', 'runner-capability.schema.json': '92ac4da7279cc802cd3e1d07c8ce6aa7fd38dd1d0ae4d004f5709445dd25fcdd', 'task-definition.schema.json': 'ddee3f68d8dd8cfba11ec6a9dac716e50aeeb1d3e0c6b08b3069bd0d248e195e', 'task-execution.schema.json': 'ada60d40141cbfcff5c493fe8c23e0a8edb65be6b4e701c81ac4f67958e5cd22'}


@dataclass(frozen=True)
class Limits:
    document_bytes: int = 1048576
    total_bytes: int = 16777216
    documents: int = 1000
    directory_entries: int = 10000
    yaml_depth: int = 64
    yaml_events: int = 20000
    yaml_aliases: int = 0  # explicitly disallowed, including recursive aliases
    diagnostics: int = 200


class InputError(Exception):
    def __init__(self, code, path='', location=None):
        self.code, self.path, self.location = code, path, location
        super().__init__(code)


def canonical_digest(o):
    return 'sha256:'+hashlib.sha256(json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf8')).hexdigest()


def _dependencies():
    try:
        import yaml
        import rfc3339_validator  # required for declared date-time format, not an optional silent no-op
        from jsonschema import Draft202012Validator, FormatChecker
        from referencing import Registry, Resource
        from referencing.exceptions import NoSuchResource
    except ImportError as exc:
        raise InputError('DEPENDENCY_MISSING') from exc
    if 'date-time' not in FormatChecker().checkers:raise InputError('DEPENDENCY_MISSING')
    return yaml, Draft202012Validator, FormatChecker, Registry, Resource, NoSuchResource


def schema_registry():
    _, validator, _, Registry, Resource, NoSuchResource = _dependencies()
    def deny(uri):
        raise NoSuchResource(ref=uri)
    docs={}; hashes={}
    root=resources.files('maef').joinpath('contract_schemas', 'v1_1')
    try:
        names={p.name for p in root.iterdir() if p.name.endswith('.schema.json')}
        if names != set(SCHEMA_SHA256):raise InputError('SCHEMA_RESOURCE_INVALID')
        for name in sorted(names):
            raw=root.joinpath(name).read_bytes()
            digest=hashlib.sha256(raw).hexdigest()
            if digest != SCHEMA_SHA256[name]:raise InputError('SCHEMA_RESOURCE_INVALID')
            doc=json.loads(raw)
            validator.check_schema(doc)
            docs[name.removesuffix('.schema.json')]=doc
            hashes[name]=digest
        reg=Registry(retrieve=deny).with_resources((d['$id'],Resource.from_contents(d)) for d in docs.values())
        def check_refs(node, resolver):
            if isinstance(node,dict):
                if '$ref' in node:resolver.lookup(node['$ref'])
                for v in node.values():check_refs(v,resolver)
            elif isinstance(node,list):
                for v in node:check_refs(v,resolver)
        for d in docs.values():check_refs(d,reg.resolver(base_uri=d['$id']))
    except InputError:raise
    except Exception as exc:raise InputError('SCHEMA_RESOURCE_INVALID') from exc
    return docs,reg,hashes


def _load_yaml(raw, yaml, limits, path):
    try:
        depth=events=aliases=0
        for event in yaml.parse(raw):
            events+=1
            if isinstance(event,(yaml.events.MappingStartEvent,yaml.events.SequenceStartEvent)):depth+=1
            if isinstance(event,(yaml.events.MappingEndEvent,yaml.events.SequenceEndEvent)):depth-=1
            if isinstance(event,yaml.events.AliasEvent):aliases+=1
            if depth>limits.yaml_depth or events>limits.yaml_events or aliases>limits.yaml_aliases:
                raise InputError('YAML_BUDGET_EXCEEDED',path)
        class StrictLoader(yaml.SafeLoader):
            def construct_mapping(self,node,deep=False):
                seen=set()
                for key,_ in node.value:
                    if key.tag=='tag:yaml.org,2002:merge' or key.value=='<<':
                        raise InputError('YAML_MERGE_FORBIDDEN',path,dict(line=key.start_mark.line+1,column=key.start_mark.column+1))
                    value=self.construct_object(key,deep=deep)
                    if not isinstance(value,str):raise InputError('YAML_INVALID_KEY',path)
                    try:
                        if value in seen:raise InputError('YAML_DUPLICATE_KEY',path,dict(line=key.start_mark.line+1,column=key.start_mark.column+1))
                        seen.add(value)
                    except TypeError as exc:raise InputError('YAML_INVALID_KEY',path) from exc
                return super().construct_mapping(node,deep=deep)
        obj=yaml.load(raw,Loader=StrictLoader)
        if not isinstance(obj,dict):raise InputError('YAML_MAPPING_REQUIRED',path)
        return obj
    except InputError:raise
    except (yaml.YAMLError,UnicodeError,ValueError,RecursionError) as exc:
        mark=getattr(exc,'problem_mark',None)
        location=dict(line=mark.line+1,column=mark.column+1) if mark else None
        raise InputError('YAML_INVALID',path,location) from exc


def _scan(root, limits, usage):
    """Descriptor-relative traversal: never follow input symlinks or read special files."""
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    fd=os.open('/',flags)
    try:
        for part in root.parts[1:]:
            nxt=os.open(part,flags,dir_fd=fd);os.close(fd);fd=nxt
        def walk(current, parts, prefix, kind):
            pattern=parts[0]
            if any(c in pattern for c in '*?['):
                names=[]
                with os.scandir(current) as iterator:
                    for ent in iterator:
                        usage['directory_entries']+=1
                        if usage['directory_entries']>limits.directory_entries:raise InputError('SCAN_BUDGET_EXCEEDED',prefix)
                        if fnmatch.fnmatchcase(ent.name,pattern):names.append(ent.name)
                names.sort()
            else:names=[pattern]
            for name in names:
                rel=prefix+name
                try:info=os.stat(name,dir_fd=current,follow_symlinks=False)
                except FileNotFoundError:continue
                if stat.S_ISLNK(info.st_mode):raise InputError('UNSAFE_LINK',rel)
                if len(parts)>1:
                    if not stat.S_ISDIR(info.st_mode):raise InputError('INVALID_DIRECTORY',rel)
                    child=os.open(name,flags,dir_fd=current)
                    try:yield from walk(child,parts[1:],rel+'/',kind)
                    finally:os.close(child)
                else:
                    if not stat.S_ISREG(info.st_mode):raise InputError('UNSUPPORTED_FILE',rel)
                    usage['documents']+=1
                    if usage['documents']>limits.documents:raise InputError('DOCUMENT_BUDGET_EXCEEDED',rel)
                    filefd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=current)
                    with os.fdopen(filefd,'rb') as stream:
                        before=os.fstat(stream.fileno())
                        if not stat.S_ISREG(before.st_mode):raise InputError('UNSUPPORTED_FILE',rel)
                        if before.st_size>limits.document_bytes:raise InputError('FILE_BUDGET_EXCEEDED',rel)
                        raw=stream.read(limits.document_bytes+1)
                        after=os.fstat(stream.fileno())
                    if len(raw)>limits.document_bytes:raise InputError('FILE_BUDGET_EXCEEDED',rel)
                    if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):raise InputError('SOURCE_CHANGED',rel)
                    usage['total_bytes']+=len(raw)
                    if usage['total_bytes']>limits.total_bytes:raise InputError('TOTAL_BUDGET_EXCEEDED',rel)
                    yield rel,kind,raw
        for pattern,kind in PATTERNS.items():yield from walk(fd,pattern.split('/'),'',kind)
    finally:os.close(fd)


def _semantic_checks(objects, paths):
    errors=[]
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
    for n in objects['task-definition']:
        stack=[(n,False)]
        while stack:
            node,leaving=stack.pop()
            if leaving:
                active.remove(node);seen.add(node);continue
            if node in active:err(f'{node}: task dependency cycle');continue
            if node in seen:continue
            active.add(node);stack.append((node,True))
            for dep in reversed(objects['task-definition'][node].get('definition',{}).get('depends_on',[])):
                if dep in objects['task-definition']:stack.append((dep,False))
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
    return errors


def validate_project(project, schema_version, *, limits=None):
    limits=limits or Limits()
    report=dict(report_version=1,status='ERROR',exit_code=2,schema_version=schema_version,
                project=str(project) if project is not None else None,notice=NOTICE,
                patterns=PATTERNS,source_asset='H2-A01:004',
                budgets=asdict(limits),usage=dict(documents=0,total_bytes=0,directory_entries=0),
                sources=[],diagnostics=[],scan_complete=False,
                checks=dict(structural='NOT_RUN',semantic='NOT_RUN'),skipped_checks=[])
    def diagnostic(code,path='',location=None,message=None):
        if len(report['diagnostics'])>=limits.diagnostics:raise InputError('DIAGNOSTIC_BUDGET_EXCEEDED')
        report['diagnostics'].append(dict(code=code,path=path,location=location,message=message or code))
    try:
        if not project:raise InputError('INPUT_REQUIRED')
        if schema_version!='1.1':raise InputError('UNSUPPORTED_SCHEMA_VERSION')
        yaml,Validator,FormatChecker,*_= _dependencies()
        docs,reg,hashes=schema_registry()
        report['schema_sha256']=hashes
        root=Path(project).resolve(strict=True)
        if not root.is_dir():raise InputError('PROJECT_DIRECTORY_REQUIRED')
        report['project']=str(root)
        objects=defaultdict(dict);paths={}
        invalid=False
        for rel,kind,raw in _scan(root,limits,report['usage']):
            report['sources'].append(dict(path=rel,kind=kind,size=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
            try:
                x=_load_yaml(raw,yaml,limits,rel)
            except InputError as exc:
                if exc.code.endswith('BUDGET_EXCEEDED'):raise
                diagnostic(exc.code,rel,exc.location);invalid=True;continue
            valid=True
            for error in Validator(docs[kind],registry=reg,format_checker=FormatChecker()).iter_errors(x):
                diagnostic('SCHEMA_VIOLATION',rel,list(error.absolute_path),str(error.validator))
                valid=False;invalid=True
            if not valid:continue
            key=(x.get({'requirement':'id','baseline':'baseline_id','agent-contract':'contract_id','agent-result':'contract_id','task-execution':'execution_id','agent-attempt':'attempt_id','event':'event_id','runner-capability':'runner_id'}.get(kind,'id')) or Path(rel).name)
            if kind=='requirement':key=f"{x.get('id')}@r{x.get('revision')}"
            if key in objects[kind]:diagnostic('DUPLICATE_IDENTITY',rel);invalid=True
            objects[kind][key]=x;paths[(kind,key)]=rel
        report['scan_complete']=True
        report['checks']['structural']='FAIL' if invalid else 'PASS'
        if invalid:
            report['checks']['semantic']='SKIPPED'
            report['skipped_checks']=['ALL_DIGEST_AND_LOCAL_REFERENCE_CHECKS: invalid/ambiguous structural input']
        else:
            errors=_semantic_checks(objects,paths)
            for error in errors:diagnostic('SEMANTIC_VIOLATION',message=error)
            report['checks']['semantic']='FAIL' if errors else 'PASS'
        report['status']='FAIL' if report['diagnostics'] else 'PASS'
    except InputError as exc:
        report['diagnostics'].append(dict(code=exc.code,path=exc.path,location=exc.location,message=exc.code))
        if exc.code=='DEPENDENCY_MISSING':report['installation_hint']='python -m pip install "maef-core[contracts]" (or pip install -e ".[contracts]" in the MAEF checkout)'
        report['skipped_checks'].append('REMAINING_CHECKS: validation incomplete')
    except OSError:
        report['diagnostics'].append(dict(code='IO_ERROR',message='Cannot complete read-only scan'))
        report['skipped_checks'].append('REMAINING_CHECKS: validation incomplete')
    except Exception:
        # Unexpected semantic/library failures must not become PASS or expose input content.
        report['diagnostics'].append(dict(code='VALIDATION_INCOMPLETE',message='Validation could not complete'))
        report['skipped_checks'].append('REMAINING_CHECKS: validation incomplete')
    report['exit_code']={'PASS':0,'FAIL':1,'ERROR':2}[report['status']]
    return report
