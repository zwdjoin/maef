"""Build bounded, auditable context packets rather than dumping complete histories."""
from pathlib import Path
from .common import MAEFError, project_root, under
from .storage import Store
from .tasks import get as task_get

ENTRYPOINTS = ('AGENTS.md','CONTEXT.md','PROJECT_STATUS.md','HANDOVER.md')


def build(path: str, task_id: str | None, limit: int = 16000) -> str:
    root = project_root(path)
    if limit < 2000 or limit > 100000:
        raise MAEFError('上下文预算必须介于 2000 与 100000 字符')
    sections = ['# MAEF 上下文包',f'项目: {root.name}',
                '注意：本文仅是索引与摘要，正式批准状态以仓库内原始证据为准。']
    candidates = list(ENTRYPOINTS)
    if task_id:
        store = Store(root)
        try:
            task = task_get(store, task_id)
        finally:
            store.close()
        sections.extend(['## 当前任务',str(task)])
        if task.get('requirement') and '/' in task['requirement']:
            candidates.append(task['requirement'])
    used = len('\n'.join(sections))
    for rel in candidates:
        path_obj = under(root, rel)
        if not path_obj.is_file():
            continue
        # Budget across the entire packet, not a fixed number for each input.
        available = max(0, limit - used - 256)
        if available <= 0:
            break
        chunk = path_obj.read_text(encoding='utf-8')[:available]
        sections.append(f'## {rel}\n{chunk}')
        used += len(chunk) + len(rel) + 8
    sections.append('## 继续工作前\n- 检查 Git 实际状态\n- 区分 proposed、approved、accepted\n- 只读取当前任务所需文件')
    return '\n\n'.join(sections) + '\n'
