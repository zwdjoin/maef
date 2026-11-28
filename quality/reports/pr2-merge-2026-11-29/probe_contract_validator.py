"""Read-only source review probes; all mutations confined to a temporary copy."""
import importlib.util
import importlib.metadata
import json
from pathlib import Path
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
source = Path(sys.argv[1]).resolve()
results = []
with tempfile.TemporaryDirectory(prefix='maef contract review ') as tmp:
    copied = Path(tmp)/'contracts'
    shutil.copytree(source, copied, ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache'))
    spec = importlib.util.spec_from_file_location('historical_contract_validator', copied/'tools/validate.py')
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    import yaml
    schema_count = len(validator.schema_registry()[0])
    for name in ('valid_demo', 'invalid_nested_modules', 'duplicate_yaml_key', 'external_symlink'):
        project = Path(tmp)/name
        shutil.copytree(copied/'examples/demo-project', project)
        if name == 'invalid_nested_modules':
            path = project/'requirements/modules.yaml'
            obj = yaml.safe_load(path.read_text())
            obj['modules'] = 'invalid'
            path.write_text(yaml.safe_dump(obj))
        elif name == 'duplicate_yaml_key':
            path = project/'.multiagent/project.yaml'
            obj = yaml.safe_load(path.read_text())
            with path.open('a') as f:
                f.write('\nproject_id: ' + obj['project_id'] + '\n')
        elif name == 'external_symlink':
            path = project/'.multiagent/project.yaml'
            outside = Path(tmp)/'outside-project.yaml'
            outside.write_bytes(path.read_bytes())
            path.unlink()
            path.symlink_to(outside)
        try:
            errors, warnings, count = validator.validate_project(project)
            results.append(dict(case=name, outcome='PASS' if not errors else 'FAIL',
                                errors=errors, warnings=warnings, document_count=count))
        except Exception as exc:
            results.append(dict(case=name, outcome='UNHANDLED_EXCEPTION',
                                exception_type=type(exc).__name__, message=str(exc)))
print(json.dumps(dict(source=str(source), schema_count=schema_count,
                     dependencies={name:importlib.metadata.version(name) for name in ('PyYAML','jsonschema','referencing')},
                     cases=results, note='Source untouched. These probes characterize historical behavior; not maintained-core support or approval.'), ensure_ascii=False, indent=2))
