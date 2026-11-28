"""P2 detached human signatures and immutable requirement baseline attestation.

Trust roots are operator managed OUTSIDE the project repository. Any data in
project YAML or the agent worktree is untrusted until checked against those roots.
"""
from __future__ import annotations
import base64
import json
import os
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey, Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from .contracts import validate, digest
from .p2_schema import validate_p2
from .project import Project, ProjectError, read_yaml, git, safe_path


class AuthorizationError(ProjectError): pass


def canonical(obj: dict) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def make_signature(payload: dict, key_file: str | Path, key_id: str) -> dict:
    """For trusted *offline* operator tooling; never invoke inside Runner."""
    key=serialization.load_pem_private_key(Path(key_file).read_bytes(),password=None)
    if not isinstance(key,Ed25519PrivateKey):raise AuthorizationError('only Ed25519 operator keys supported')
    att={'schema_version':'p2','key_id':key_id,'subject_digest':digest(payload),
            'signature':base64.b64encode(key.sign(canonical(payload))).decode('ascii')}
    validate_p2(att,'signed-attestation')
    return att


class TrustStore:
    def __init__(self, trust_file: str | Path | None, *, project_root:Path|None=None):
        if not trust_file:raise AuthorizationError('no external trust-store supplied: delivery denied')
        self.path=Path(trust_file).expanduser().resolve(strict=True)
        if project_root and self.path.is_relative_to(project_root.resolve()):
            raise AuthorizationError('trust store must be outside the project repository')
        self.data=json.loads(self.path.read_text(encoding='utf-8'))
        validate_p2(self.data,'trust-store')
        if self.data.get('schema_version')!='p2' or not isinstance(self.data.get('keys'),dict):
            raise AuthorizationError('invalid trust-store')

    def verify(self, payload:dict, signature:dict, *, project_id:str, operation:str, principal:str|None=None) -> str:
        try:validate_p2(signature,'signed-attestation')
        except Exception as exc:raise AuthorizationError('invalid signature envelope') from exc
        if signature.get('schema_version')!='p2' or signature.get('subject_digest')!=digest(payload):
            raise AuthorizationError('signature digest does not match immutable content')
        key_id=signature.get('key_id')
        entry=self.data['keys'].get(key_id)
        if not entry or not entry.get('enabled',False) or operation not in entry.get('operations',[]):
            raise AuthorizationError('signature key missing or operation not authorized')
        if project_id not in entry.get('projects',[]):
            raise AuthorizationError('key does not authorize this project')
        if principal is not None and entry.get('principal_id')!=principal:
            raise AuthorizationError('signer is not the recorded human principal')
        try:
            public=Ed25519PublicKey.from_public_bytes(base64.b64decode(entry['public_key']))
            public.verify(base64.b64decode(signature['signature']),canonical(payload))
        except Exception as e:
            raise AuthorizationError('Ed25519 signature verification failed') from e
        return key_id


class ApprovalVerifier:
    def __init__(self,project:Project,trust_file:str|Path|None):
        self.project=project
        self.trust=TrustStore(trust_file,project_root=project.root)

    def _yaml(self,rel:str,kind:str)->dict:
        obj=read_yaml(safe_path(self.project.root,rel))
        validate(obj,kind)
        if obj.get('project_id')!=self.project.id:
            raise AuthorizationError('foreign project governance object')
        return obj

    def signed_decision(self, decision_id:str, operation:str,subject_type:str,subject_id:str,subject_digest:str,revision:int|None=None)->str:
        if '/' in decision_id or '..' in decision_id:raise AuthorizationError('unsafe decision id')
        dec=self._yaml(f'requirements/decisions/{decision_id}.yaml','decision')
        if dec['id']!=decision_id or dec['action']!='approve' or dec['subject']['type']!=subject_type or dec['subject']['id']!=subject_id or dec['subject_digest']!=subject_digest:
            raise AuthorizationError('decision does not authorize exact subject digest')
        if revision is not None and dec['subject'].get('revision')!=revision:
            raise AuthorizationError('approved revision mismatch')
        if dec['actor']['kind']!='human' or operation not in dec['scope']['operations'] or dec['scope']['project_id']!=self.project.id:
            raise AuthorizationError('decision actor or operation mismatch')
        signature_path=safe_path(self.project.root,f'.multiagent/attestations/{decision_id}.json')
        sig=json.loads(signature_path.read_text(encoding='utf-8'))
        return self.trust.verify(dec,sig,project_id=self.project.id,operation=operation,principal=dec['actor']['principal_id'])

    def verify_task(self,task:dict)->dict:
        definition=task['definition']
        if definition['kind'] in ('analysis','spike'):
            return {'discovery':True}
        baseline_id=definition['baseline_id']
        if not baseline_id or not definition['requirement_refs']:
            raise AuthorizationError('delivery requires non-empty approved baseline and requirements')
        if '/' in baseline_id or '..' in baseline_id:raise AuthorizationError('unsafe baseline id')
        baseline=self._yaml(f'requirements/baselines/{baseline_id}.yaml','baseline')
        if baseline['baseline_id']!=baseline_id or baseline['state']!='sealed' or baseline['manifest_digest']!=digest(baseline['manifest']):
            raise AuthorizationError('unsealed or mutated baseline manifest')
        approver_keys={self.signed_decision(baseline['seal_decision_id'],'seal_baseline','baseline',baseline_id,baseline['manifest_digest'])}
        recorded={r['ref']:r['content_digest'] for r in baseline['manifest']['requirements']}
        if len(recorded)!=len(baseline['manifest']['requirements']):
            raise AuthorizationError('duplicate requirement revision in baseline')
        req_commit=baseline['manifest']['requirement_source_commit']
        for ref in definition['requirement_refs']:
            if recorded.get(ref['ref'])!=ref['content_digest']:
                raise AuthorizationError('task requirement not present in approved baseline')
            import re
            match=re.fullmatch(r'(REQ-\d+)@r(\d+)',ref['ref'])
            if not match:raise AuthorizationError('invalid requirement revision reference')
            ident,rev=match.group(1),int(match.group(2))
            path=f'requirements/revisions/{ident}/r{rev}.yaml'
            req=self._yaml(path,'requirement')
            if req['id']!=ident or req['revision']!=rev or req['governance_status']!='approved' or req['content_digest']!=digest(req['content']) or req['content_digest']!=ref['content_digest']:
                raise AuthorizationError('requirement revision is not approved or content was changed')
            approver_keys.add(self.signed_decision(req['approval_decision_id'],'approve_requirement','requirement',ident,req['content_digest'],rev))
            # Validate the requirement existed in the exact historic Git snapshot.
            text=git(self.project.root,'show',f'{req_commit}:{path}')
            import yaml
            historical=yaml.safe_load(text)
            if historical['content_digest']!=req['content_digest'] or digest(historical['content'])!=ref['content_digest']:
                raise AuthorizationError('requirement not anchored to baseline history')
        # Approved requirements do NOT imply authorization for every possible
        # task objective. Bind the exact task definition to an operator key.
        task_subject={'schema_version':'p2','project_id':self.project.id,
                      'task_id':task['id'],'definition_digest':task['definition_digest']}
        task_signature=json.loads(safe_path(self.project.root,f'.multiagent/attestations/{task["id"]}.json').read_text(encoding='utf-8'))
        approver_keys.add(self.trust.verify(task_subject,task_signature,project_id=self.project.id,operation='authorize_task'))
        task_commit=definition['source_commit']
        git(self.project.root,'cat-file','-e',f'{task_commit}^{{commit}}')
        import subprocess
        def ancestor(a,b):
            return subprocess.run(['git','-C',str(self.project.root),'merge-base','--is-ancestor',a,b],capture_output=True).returncode==0
        if not ancestor(req_commit,task_commit):
            raise AuthorizationError('task source is older than requirement snapshot')
        # Baseline and signature must be present in the *exact* task source snapshot.
        for rel in [f'requirements/baselines/{baseline_id}.yaml',f'requirements/decisions/{baseline["seal_decision_id"]}.yaml',f'.multiagent/attestations/{baseline["seal_decision_id"]}.json']:
            git(self.project.root,'cat-file','-e',f'{task_commit}:{rel}')
        return {'baseline_id':baseline_id,'manifest_digest':baseline['manifest_digest'],
                'approved_refs':[r['ref'] for r in definition['requirement_refs']], 'approver_keys':sorted(approver_keys)}


def external_trust_path(explicit:str|Path|None=None)->str|Path|None:
    return explicit or os.environ.get('MAEF_TRUST_STORE')
