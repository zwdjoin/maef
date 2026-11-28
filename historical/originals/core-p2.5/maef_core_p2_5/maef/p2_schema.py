"""Additional P2 security receipts. Original v1.1 contracts remain unchanged."""
import json
from pathlib import Path
from jsonschema import Draft202012Validator,FormatChecker
ROOT=Path(__file__).resolve().parent/'schemas'/'p2'
def validate_p2(doc,kind):
    schema=json.loads((ROOT/f'{kind}.schema.json').read_text(encoding='utf-8'))
    Draft202012Validator(schema,format_checker=FormatChecker()).validate(doc)
