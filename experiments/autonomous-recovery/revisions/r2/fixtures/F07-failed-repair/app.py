def render_line(label, value):
    return f'{label}:{value}'

def render_report(rows):
    return '\n'.join(render_line(k, v) for k, v in rows)
