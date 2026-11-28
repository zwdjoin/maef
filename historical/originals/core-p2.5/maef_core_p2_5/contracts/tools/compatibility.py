"""Demonstration of fail-closed compatibility and Runner capability negotiation.
A supplied YAML 'verified' flag is NOT a trusted attestation; the caller must explicitly
provide a verified observation through its authenticated adapter/attestor.
"""

def check(lock,installed_framework,runner_observation,observation_trusted=False):
    pinned=lock['framework']
    if installed_framework.get('commit') != pinned.get('commit') or installed_framework.get('artifact_digest') != pinned.get('artifact_digest'):
        return 'incompatible',['installed framework differs from project pin']
    if lock['contracts'].get('schema_version')!='1.1':
        return 'read_only',['schema not writable by v1.1 validator; migration required']
    if not observation_trusted or runner_observation.get('probe',{}).get('status')!='verified':
        return 'incompatible',['no trusted and verified runtime capability observation']
    name=runner_observation.get('adapter_name')
    target=lock['adapters'].get(name)
    if not target:return 'incompatible',['runner adapter not pinned']
    if runner_observation.get('adapter_version')!=target.get('version'):
        return 'incompatible',['adapter version mismatch']
    missing=set(target.get('required_capabilities',[]))-set(runner_observation.get('supported_capabilities',[]))
    if missing:return 'incompatible',['missing capabilities: '+', '.join(sorted(missing))]
    return 'compatible',[]
