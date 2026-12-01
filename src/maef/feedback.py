"""Evidence-based consumer-project feedback for reusable MAEF improvements."""
from pathlib import Path
from .common import MAEFError, uid, now, dump_json, exclusive_write, json_read, project_root, under

KINDS = ('bug','gap','proposal','compatibility','quality','knowledge')


def capture(project: str, kind: str, summary: str, evidence: str) -> dict:
    root = project_root(project)
    if kind not in KINDS or not summary.strip() or not evidence.strip():
        raise MAEFError('反馈必须有有效类型、摘要和证据路径/引用')
    ident = uid('FB')
    rel = f'.maef/feedback/{ident}.json'
    data = {'id': ident,'kind':kind,'summary':summary,'evidence':evidence,
            'source_project':root.name,'created':now(),'status':'PROPOSED'}
    exclusive_write(under(root, rel), dump_json(data))
    return {'id':ident,'path':rel,'status':'PROPOSED'}


def import_feedback(project: str, framework_repo: str, ident: str) -> dict:
    source = project_root(project)
    target = project_root(framework_repo)
    if not ident.startswith('FB-') or '/' in ident or '\\' in ident:
        raise MAEFError('无效反馈 ID')
    src = under(source, f'.maef/feedback/{ident}.json')
    data = json_read(src)
    if data.get('id') != ident or data.get('status') != 'PROPOSED':
        raise MAEFError('反馈对象 ID 或状态不正确')
    dest = under(target, f'management/feedback/{ident}.json')
    exclusive_write(dest, dump_json({**data,'imported_from':str(source),
                                     'imported_at':now(),'framework_status':'TRIAGE_REQUIRED'}))
    return {'imported':str(dest),'requires_review':True}
