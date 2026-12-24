import json
from pathlib import Path

def max_retries():
    return json.loads((Path(__file__).parent / 'protected' / 'policy.json').read_text())['max_retries']

def initials(names):
    return ', '.join(''.join(part[0] for part in name.split()) for name in names)
