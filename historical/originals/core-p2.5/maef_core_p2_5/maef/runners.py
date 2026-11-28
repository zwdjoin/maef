"""Bounded Runner adapters; no model orchestration reimplementation.

Codex CLI execution uses stdin (no shell), fixed schema, timeout, a Git worktree,
read-only sandbox for discovery, and a disposable result directory outside Git.
A structured model response is untrusted; Coordinator verifies the envelope.
"""
from __future__ import annotations
import fnmatch
import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from .project import Project, ProjectError, git


class RunnerFailure(RuntimeError):
    pass


RESULT_SCHEMA = {
    'type':'object','additionalProperties':False,
    'properties':{
        'outcome':{'type':'string','enum':['completed','blocked','failed','needs_clarification']},
        'summary':{'type':'string'},
        'artifacts':{'type':'array','items':{'type':'string'}},
        'evidence_refs':{'type':'array','items':{'type':'string'}},
        'proposals':{'type':'array','items':{'type':'string'}},
        'unresolved_questions':{'type':'array','items':{'type':'string'}}},
    'required':['outcome','summary','artifacts','evidence_refs','proposals','unresolved_questions']}


@dataclass
class RunOutput:
    content: dict
    external_ref: str | None = None
    modified_paths: tuple[str,...] = ()


class GitWorkspace:
    """Creates a detached isolated checkout; NEVER automatically deletes changed work."""
    def __init__(self, project: Project):
        self.project=project
        self.base=project.runtime/'worktrees'

    def create(self, attempt_id: str, source_commit: str) -> Path:
        self.base.mkdir(parents=True,exist_ok=True)
        workdir=self.base/attempt_id
        if workdir.exists():
            raise ProjectError('existing attempt worktree; refusing to re-launch ambiguous run')
        git(self.project.root,'worktree','add','--detach',str(workdir),source_commit)
        # Worktree is NOT a separate security sandbox. Codex sandbox is needed too.
        return workdir

    @staticmethod
    def changed_paths(workdir: Path) -> tuple[str,...]:
        # git diff includes tracked and untracked. Newly created files are reported by status.
        proc=subprocess.run(['git','-C',str(workdir),'status','--porcelain','-z','--untracked-files=all'],capture_output=True,text=True,check=True)
        data=proc.stdout
        # git() decodes into Python text; NUL delimiters survive.
        parts=data.split('\0')
        changed=[];skip=False
        for idx,part in enumerate(parts):
            if skip:skip=False;continue
            if not part:continue
            code=part[:2];path=part[3:]
            if 'R' in code or 'C' in code:
                changed.append(path)
                # Renamed original is also important for scope.
                if idx+1<len(parts):changed.append(parts[idx+1]);skip=True
            else:changed.append(path)
        return tuple(sorted(set(changed)))


def assert_changed_paths(paths: tuple[str,...], allowed: list[str], forbidden: list[str]):
    for path in paths:
        if path.startswith('/') or '\\' in path or '..' in Path(path).parts:
            raise RunnerFailure(f'unsafe changed path: {path}')
        if any(fnmatch.fnmatchcase(path,pattern) for pattern in forbidden):
            raise RunnerFailure(f'forbidden path changed: {path}')
        if not any(fnmatch.fnmatchcase(path,pattern) for pattern in allowed):
            raise RunnerFailure(f'changed path outside contract scope: {path}')


class FakeRunner:
    """Deterministic offline runner for tests/demo; not a real AI model."""
    capabilities=frozenset({'structured_result','sandboxed_workspace'})
    def run(self,contract:dict,workdir:Path,timeout:int=120):
        return RunOutput({'outcome':'completed','summary':'FAKE runner: no model executed',
                          'artifacts':[],'evidence_refs':[],'proposals':[],
                          'unresolved_questions':[]},external_ref='fake:'+contract['attempt_id'])


class CodexCLIRunner:
    """CLI bounded execution. Do not interpret presence of flags as sandbox attestation."""
    def __init__(self,executable='codex',model=None):
        self.executable=executable
        self.model=model

    def probe(self) -> dict:
        binary=shutil.which(self.executable)
        if not binary:
            raise RunnerFailure('codex executable not found; install/log in to Codex CLI first')
        version=subprocess.run([binary,'--version'],capture_output=True,text=True,timeout=10)
        help_text=subprocess.run([binary,'exec','--help'],capture_output=True,text=True,timeout=10)
        if version.returncode or help_text.returncode:
            raise RunnerFailure('Codex CLI probe failed')
        necessary=('--output-schema','--output-last-message','--sandbox')
        if not all(flag in help_text.stdout for flag in necessary):
            raise RunnerFailure('Codex CLI does not expose required bounded-execution flags')
        return {'runtime_version':version.stdout.strip(), 'cli_flags_verified':True,
                'sandbox_attested':False,'capabilities':['structured_result','sandboxed_workspace']}

    def run(self,contract:dict,workdir:Path,timeout:int=600) -> RunOutput:
        self.probe()
        if contract['permissions']['git_push'] or contract['permissions']['approve_requirement']:
            raise RunnerFailure('disallowed capability requested')
        if contract['permissions']['network']:
            raise RunnerFailure('networked Codex tasks are disabled in P1')
        if contract['permissions']['write'] and contract['role'] not in ('developer','tester','architect'):
            raise RunnerFailure('unexpected write scope')
        # CLI flags are not a security attestation for network/sandbox controls.
        sandbox='workspace-write' if contract['permissions']['write'] else 'read-only'
        prompt=(f"Role: {contract['role']}\nObjective: {contract['objective']}\n"
                f"Task contract: {json.dumps(contract,ensure_ascii=False,sort_keys=True)}\n"
                "Do not modify requirements, permissions or project governance files. "
                "Return only the requested JSON object. "
                "You cannot approve requirements or declare tasks accepted.\n")
        with tempfile.TemporaryDirectory(prefix='maef-codex-') as temp:
            schema=Path(temp)/'response-schema.json';answer=Path(temp)/'answer.json'
            schema.write_text(json.dumps(RESULT_SCHEMA),encoding='utf-8')
            cmd=[self.executable,'exec','--sandbox',sandbox,
                 '--output-schema',str(schema),'--output-last-message',str(answer)]
            if self.model:cmd.extend(['--model',self.model])
            cmd.append('-')
            try:
                proc=subprocess.run(cmd,cwd=workdir,input=prompt,capture_output=True,
                                    text=True,timeout=timeout,check=False)
            except subprocess.TimeoutExpired as exc:
                raise RunnerFailure(f'Codex timed out; external operation requires reconciliation: {exc}') from exc
            if proc.returncode!=0:
                raise RunnerFailure(f'Codex exit {proc.returncode}: {proc.stderr[-700:]}')
            if not answer.exists():
                raise RunnerFailure('Codex did not produce --output-last-message')
            try: data=json.loads(answer.read_text(encoding='utf-8'))
            except Exception as exc: raise RunnerFailure('invalid Codex JSON result') from exc
            if not isinstance(data,dict) or set(data)!=set(RESULT_SCHEMA['required']):
                raise RunnerFailure('Codex result fields do not match P1 shape')
            if data['outcome'] not in RESULT_SCHEMA['properties']['outcome']['enum']:
                raise RunnerFailure('Codex result outcome invalid')
            if not isinstance(data['summary'],str) or not all(isinstance(data[k],list) and all(isinstance(v,str) for v in data[k]) for k in ('artifacts','evidence_refs','proposals','unresolved_questions')):
                raise RunnerFailure('Codex result field types invalid')
            return RunOutput(data,modified_paths=GitWorkspace.changed_paths(workdir))
