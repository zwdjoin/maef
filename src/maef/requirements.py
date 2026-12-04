"""Read-only syntax and evidence-reference checks for project Markdown registries."""
from __future__ import annotations

import re
from pathlib import Path

from .common import MAEFError

ID = re.compile(r'REQ-[A-Za-z0-9][A-Za-z0-9._-]*')
STATES = {'PROPOSED', 'APPROVED', 'IMPLEMENTED', 'VERIFIED'}


def check_registry(path: str) -> dict:
    """Check record syntax and presence of cited evidence fields; never changes files.

    Records use `## REQ-...` headings and `- 状态：STATE` fields. Additional
    project-local states are accepted when a registry declares `状态映射`.
    """
    registry = Path(path).expanduser()
    if not registry.is_file() or registry.is_symlink():
        raise MAEFError('需求注册表必须是存在的普通文件')
    text = registry.read_text(encoding='utf-8')
    headings = list(re.finditer(r'^##\s+(REQ-[A-Za-z0-9][A-Za-z0-9._-]*)(?:\s+[^\n]*)?$', text, re.M))
    if not headings:
        return {'status': 'INVALID', 'exit_code': 1, 'issues': ['未找到 REQ 编号标题'], 'requirements': []}
    seen = set()
    records = []
    issues = []
    declared_states = set(STATES)
    for match in re.finditer(r'(?m)^\s*(?:[-*]\s*)?状态映射\s*[:：]\s*(.+)$', text):
        declared_states.update(re.findall(r'[A-Z][A-Z0-9_-]*', match.group(1)))
    for index, heading in enumerate(headings):
        ident = heading.group(1)
        next_heading = next((candidate.start() for candidate in headings[index + 1:]
                             if not candidate.group(0).startswith('## ' + ident + '补充')), len(text))
        body = text[heading.end():next_heading]
        if not ID.fullmatch(ident):
            issues.append(f'{ident}: 编号格式非法')
        if ident in seen:
            issues.append(f'{ident}: 编号重复')
        seen.add(ident)
        state_match = re.search(r'(?m)^\s*(?:[-*]\s*)?(?:需求状态|状态)\s*[:：]\s*([A-Za-z][A-Za-z0-9_-]*)', body)
        state = state_match.group(1).upper() if state_match else 'UNKNOWN'
        if not state_match:
            issues.append(f'{ident}: 缺少状态')
        elif state not in declared_states:
            issues.append(f'{ident}: 未声明的项目状态 {state}')
        def has_field(label):
            return bool(re.search(rf'(?mi)^\s*(?:[-*]\s*)?{label}\s*[:：]\s*\S+', body))
        approval = has_field(r'(?:需求批准|批准依据)')
        implementation = has_field(r'(?:实现证据|实现)')
        verification = has_field(r'(?:验收证据|验证证据)')
        if state in {'APPROVED', 'IMPLEMENTED', 'VERIFIED'} and not approval:
            issues.append(f'{ident}: {state} 缺少需求批准依据')
        if state in {'IMPLEMENTED', 'VERIFIED'} and not implementation:
            issues.append(f'{ident}: {state} 缺少实现证据')
        if state == 'VERIFIED' and not verification:
            issues.append(f'{ident}: VERIFIED 缺少需求验收证据')
        records.append({'id': ident, 'state': state, 'approval_recorded': approval,
                        'implementation_evidence_recorded': implementation,
                        'verification_evidence_recorded': verification,
                        'product_acceptance': 'NOT_ASSESSED'})
    return {'status': 'INVALID' if issues else 'VALID', 'exit_code': 1 if issues else 0,
            'registry': str(registry.resolve()), 'requirements': records, 'issues': issues,
            'notice': '只检查记录格式和字段存在；不校验证据内容/真实性，不认证批准人，不代表正式产品验收。'}
