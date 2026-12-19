# MAEF 0.4.0 发布候选检查点

## 基线

- Candidate base `main`: `57f1f8ec06a44bd956fa441a9dcbeb434876ed69`
- Existing project version: `0.3.30`
- PR #120 and #121: MERGED; no `v0.4.0` tag or GitHub Release exists at candidate preparation start.
- Release branch: `release/0.4.0`
- Canonical Skill: `skills/maef-native-development`; `.agents/skills/maef-native-development` is Git symlink mode `120000` targeting `../../skills/maef-native-development`.

## Candidate preparation

- Version metadata: `pyproject.toml`, `src/maef/__init__.py`, Skill `sync.json`; plugin package version is derived by `scripts/package_skill_plugin.py` from the selected commit and sync digest.
- Version policy: one exact exception allows the explicitly authorized `0.3.30 → 0.4.0` release-candidate transition. Other minor transitions remain rejected; patch-only PR rules are unchanged.
- User-facing docs: `CHANGELOG.md`, `RELEASE_NOTES_0.4.0.md`, `UPGRADE_GUIDE.md`; README points to candidate notes and upgrade guide.
- G1–G7 status is reproduced with the same PARTIAL/PASS/UNKNOWN boundaries in the release notes. No unknown host or real-session evidence is upgraded by release preparation.

## Verification ledger

To be completed against one exact release PR head:

- Initial candidate artifact build at `c6240354557128a8369be1572d5d37e8bbfb0672` is historical and superseded by the PR-head code artifact build below.
- Intermediate artifacts from source commit `530f4665480ef7f6e9539fe1a04db8ba9b083b9d` are superseded: the pinned guard fix changed the Skill synchronization manifest, which is included in wheel/Skill/Plugin outputs.
- Artifacts built from source commit `3a1ae0f0e79ff32cab6ba6bc5a7e342e32f840db` are superseded because the focused Ruff correction updated the Skill sync manifest.
- Version transition check now pins the 0.3.30 to 0.4.0 exception to base SHA `57f1f8ec06a44bd956fa441a9dcbeb434876ed69`; 26 Skill-sync tests pass, including rejection of the same version pair from a different base SHA. Pinned-base regression tests passed in the 26-test Skill-sync suite; exact PR CI is pending.
- Python 3.11 full local test suite after the pinned guard fix: `457 passed, 77 subtests passed`. PR #122 head `abb16931e6e558d5bdcfd15acae9b1dc988a091c`: all Python 3.11/3.12/3.13 base and contracts jobs plus Docs CI PASS.
- Skill sync PASS after explicit manifest refresh; history verifier PASS; environment verifier PASS with `PYTHONPATH=src`; `git diff --check` PASS. Ruff import sorting on changed verifier/test files PASS. Ruff 0.17.8 full default check on these legacy files reports 57 style findings; main baseline has 59 findings, including two import-order findings corrected on the candidate; no unrelated bulk autofix was applied.
- Final candidate code artifact source commit: `b82b365271b6d8d17517fbe0d8c543acdaf23136`. The later evidence-only docs commit does not change packaged source.
- Wheel `maef_core-0.4.0-py3-none-any.whl`, SHA-256 `d0b1c8acc5d2223ad5d47ed587929f2cb77589ddf45d2657d23eea81b50f27e2`. Installed in an isolated Python 3.11 venv with declared contracts dependencies; CLI version, module version, help, and out-of-source distribution validation PASS (`PASS_WHEEL_OUTSIDE_SOURCE`, 22 schema files).
- Plugin ZIP SHA-256 `63c6b52f1c41820249a6d955630fafbc552d05932efb9f816c11fdcf73ebbf98`; Skill ZIP SHA-256 `a1c9be941b0f602a38ca7e1d1db70a1ebbacd9c7fe81965d7bd9afa00d387634`. Both built at source commit `b82b365271b6d8d17517fbe0d8c543acdaf23136`; sync verification PASS.
- Disposable synthetic schema-v2 project: both 0.3.30 and 0.4.0 `progress check` return VALID; recover returns `NEEDS_REVALIDATION`/exit 1 for the empty ledger without checkpoint on both versions; ledger SHA-256 remains `152c8ff16ad46c1fafda66a080f8809ca81ec670deb2ad65c0a150ae25a167a5`. Deliberately invalid candidate check exits 2; retained 0.3.30 environment remains runnable and its read-only check passes. Summary: `evidence/release-040/upgrade-validation.json`.
- Independent Reviewer reviewed PR #122 exact head `abb16931e6e558d5bdcfd15acae9b1dc988a091c` and found no blockers. This record update creates a docs-only next head; final CI/review must be confirmed there before merge.

Public merge, Tag, GitHub Release, and package upload remain outside this candidate preparation task.
