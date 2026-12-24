def render_line(label, value):
    escaped = label.replace(':', r'\:')
    return f'{escaped}:{value}'

def render_report(rows):
    lines = [render_line(k, v) for k, v in rows]
    lines.append(f'TOTAL:{len(rows)}')
    return '\n'.join(lines)
