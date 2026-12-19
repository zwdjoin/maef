# MAEF 0.4.0 Release Record

## Release identity

- Version: 0.4.0
- Main merge commit and tag target: 064e652f9351d9fd5165c38b4c9e9bd161bbb9fd
- PR #122: MERGED on 2026-12-19; PR head aa2548d620670858d415e27b4fed65a0a93947d7
- Tag: v0.4.0, annotated, points to the merge commit above.
- GitHub Release: https://github.com/zwdjoin/maef/releases/tag/v0.4.0
- All release assets were built from the merge commit above.

## Release assets

| File | Size (bytes) | SHA-256 | Published download |
|---|---:|---|---|
| maef_core-0.4.0-py3-none-any.whl | 207625 | c80c89ab9a2e7d7d42ab515aab0f8427f649a447d3f0003cc7f97ad7e551d395 | [wheel](https://github.com/zwdjoin/maef/releases/download/v0.4.0/maef_core-0.4.0-py3-none-any.whl) |
| maef-skill.zip | 53748 | d7ac2457918b950f97f6176a536eaea6392456e9fed9f4c46ec641ddc1515e7b | [Native Skill ZIP](https://github.com/zwdjoin/maef/releases/download/v0.4.0/maef-skill.zip) |
| maef-plugin.zip | 54579 | 56977113af53aaa48d15a2e180cef0b386558ce4a7d806c3ca2f7f5bd0d21713 | [Plugin ZIP](https://github.com/zwdjoin/maef/releases/download/v0.4.0/maef-plugin.zip) |

## Package inventory

- Wheel: 70 entries including the maef Python package, 22 v1.1 schemas, deployment templates, dist-info, and the canonical Native Skill with 13 Markdown references and one agent descriptor.
- Native Skill ZIP: 17 entries: SKILL.md, sync.json, MAEF_VERSION.json, 13 references, and one agent descriptor.
- Plugin ZIP: 18 entries: plugin.json plus the same Skill payload. Plugin version metadata is 0.4.0+g064e652f9351d9fd5165c38b4c9e9bd161bbb9fd.s9c3362a5c49d48b99e08c5f9debbda0b49f9e42f4d976e7971c6f0cbe1e688b9.
- Wheel METADATA reports 0.4.0. Sync validation passed for the wheel and both ZIPs. Archive scan found no test fixtures, credentials, pycache, or temporary paths.
- GitHub asset metadata and downloaded copies matched the local SHA-256 and byte sizes.

## Quality evidence

- PR #122 head: Python 3.11/3.12/3.13 base and contracts checks plus Docs CI passed.
- Main merge commit: Python CI and Docs CI passed.
- Independent reviewer checked the final PR head and found no blockers.
- Python 3.11 full suite after release guard changes: 457 passed, 77 subtests passed.
- Clean Python 3.11 venv install from the merge-commit wheel: both CLI entry points reported 0.4.0; help and out-of-source wheel contract validation passed (22 schemas).
- Installed Skill location: <venv>/share/maef/skills/maef-native-development; SKILL.md and sync.json exist with 13 references and one agent descriptor.
- Release transition policy is pinned to main base SHA 57f1f8ec06a44bd956fa441a9dcbeb434876ed69; same version pair from a different base is rejected.

## G1-G7 acceptance

- G1 PARTIAL; G2 PARTIAL; G3 PARTIAL; G4 PARTIAL; G5 PASS, scoped to integration/release CI and delivery gates only; G6 PARTIAL; G7 PARTIAL.
- Desktop Skill source selection, body loading and rule execution; Windows/Linux symlink checkout; full real-session model/token attribution and billing; and selected OS resource counters remain UNKNOWN.
- The release does not claim complete multi-model acceptance or full real-host telemetry.

## Compatibility and rollback

Installing the wheel does not initialize or migrate project ledgers. Existing schema v1/v2 ledgers are not automatically converted; new initialization defaults to schema v3. Test read-only commands on a disposable copy before write operations. Roll back the CLI by returning to the retained previous venv; restore a Skill backup or remove only the MAEF plugin through the host-supported interface. Package downgrade does not reverse project-data writes.

See MAC_UPGRADE_040.md and CLOUD_UPGRADE_040.md.


## Preserved chronology discrepancy

The source snapshot contains pre-existing entries dated 2026-12-23 that say PR #120 is still Draft and release is blocked. Those dates are later than the verified PR #122 merge and v0.4.0 publication on 2026-12-19, and their claims conflict with GitHub state. The entries were preserved; their provenance and timestamp remain UNKNOWN. Current release status is supported by GitHub PR, merge, tag, Release and downloaded-asset evidence recorded above.
