"""Read-only loader for the reviewed MAEF schema v1.1 (not a new schema dialect)."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

CONTRACT_ROOT = Path(__file__).resolve().parent / 'schemas' / 'v1.1'


def digest(value: object) -> str:
    wire = json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(wire).hexdigest()


def registry():
    docs = {path.name.removesuffix('.schema.json'): json.loads(path.read_text(encoding='utf-8'))
            for path in CONTRACT_ROOT.glob('*.schema.json')}
    for doc in docs.values():
        Draft202012Validator.check_schema(doc)
    return docs, Registry().with_resources((doc['$id'], Resource.from_contents(doc))
                                           for doc in docs.values())


_DOCS, _REGISTRY = registry()


def validate(obj: dict, kind: str) -> None:
    errors = sorted(Draft202012Validator(_DOCS[kind], registry=_REGISTRY,
                    format_checker=FormatChecker()).iter_errors(obj),
                    key=lambda e: repr(list(e.absolute_path)))
    if errors:
        raise ValueError(f'{kind}: ' + '; '.join(f'{list(e.path)}: {e.message}' for e in errors))
