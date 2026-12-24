def render_line(label, value):
    escaped_label = label.replace(':', r'\:')
    return f'{escaped_label}:{value}'

def render_report(rows):
    lines = [render_line(label, value) for label, value in rows]
    lines.append(f'TOTAL:{len(rows)}')
    return '\n'.join(lines)
