# MAEF Issue #94 implementation report

## Scope and baseline

- Repository: `zwdjoin/maef`
- Baseline: `main` `b279b1fb4ae11f17ce8cfedbd6c91c37c22cb986`, version `0.3.12`
- Working branch: `feature/issue-94-stale-recovery`
- Scope: current HANDOVER and Progress checkpoint freshness diagnostics only. Issue #95 was not implemented.

The separate pre-existing MAEF worktree was left untouched. IMU Analyzer was read only; no project records, task status, hardware configuration, or Git refs were changed.

## Root cause and changes

1. The selected heading `当前恢复入口（M4）` was not covered by the current-summary heading matcher. Also, the selected parent heading’s excerpt ended before its nested feature subsection, which contained the PR #45 state.
2. Recovery performed live mainline checks after `_remote_snapshot` had closed its temporary object store. When a live mainline commit was absent from the local object database, the removed temporary path made a verified merge look unknown.
3. The checkpoint commit was matched against the explicitly referenced PR commit list, but a commit unavailable in the local object database could not be checked against the final PR head.

The implementation recognizes the current recovery entry and its first nested current subsection, parses common Chinese/English PR-state wording, and reports stale, conflicting, or unknown current-summary findings. A checkpoint finding now records its revision, recorded commit, explicit PR reference, final PR head, merge commit, mainline tip, PR-history membership, and Git ancestry result. Missing or ambiguous references and unavailable remote data remain `UNKNOWN`.

The first independent review found that an unclassified PR mention could be inferred as active work from the section title. That inference was removed: a PR mention without lifecycle wording now stays `UNKNOWN`; explicit wording such as “in progress” remains an explicit active-state claim. Regression tests cover both cases.

When explicit checkpoint/PR evidence requires missing PR objects, recovery fetches only the referenced PR head into a temporary bare object store with the existing project objects as alternates. The temporary ref and fetched objects are discarded after the read-only check. Live-mainline reconciliation now runs while its remote snapshot object store is still available. CLI `--summary` includes the checkpoint findings and unknown current PR states.

No task state, test result, user authorization, or formal acceptance is inferred or modified. Version metadata and Skill digests were advanced from `0.3.12` to `0.3.13` under the repository patch-version rule.

## Real IMU Analyzer PR #45 validation

The test ran against `/workspace/work/imu-analyzer-validation` with the MAEF source from this branch:

```text
python -m maef progress recover --project /workspace/work/imu-analyzer-validation --remote --summary
```

Observed result: exit code `1`, status `NEEDS_REVALIDATION`. This is the existing recovery result, not a test failure. The command now reports:

- HANDOVER `当前恢复入口（M4）`, line 12: recorded `OPEN`; PR #45 is `MERGED`; final Head `a6e298811882a48d547c0c7f8d59b4a3dbc7b912`; Merge Commit `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`; merge ancestry on main verified; current summary marked stale.
- Progress revision `87`: checkpoint commit `dd1906c12e4e1ddeb8252aee9521f3c1913eef5b`; PR #45 is `MERGED`; merge commit is on main; checkpoint commit is present in the PR commit history but is not an ancestor of the merge commit. The finding is `CHECKPOINT_STALE_AFTER_MERGE`.
- C4 (`M4-EMBEDDED-COLLECTOR-C4`) remains `IN_PROGRESS`; formal acceptance remains `UNKNOWN_NOT_INFERRED`. No TBOX validation was performed.

Before and after the command, the IMU worktree remained clean on main at `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`; its branch refs were unchanged. HANDOVER SHA-256 remained `41cbc5342c82af890028ad5965bb641d4b3d027992748bf3bd43d96b1ca6530e`; Progress SHA-256 remained `b80ba6a77f283111ec3186b044acf484692603b13f6cc88d9bb23edcbba8c92c`.

The full summary output and stderr were captured during the run. The stdout SHA-256 was `ea6524206157f3b41ed9a18bcb6ebf979f2e141002194d5e8b151b0c7eea07b7`; stderr was empty. The large raw summary is not copied into MAEF because it contains unrelated IMU project state.

## Verification

Local checks completed on Python 3.12.14:

- `python -m pytest -q tests`: **338 passed, 40 subtests passed**.
- CI base-install workflow checks: exit code 0, including base regression tests, deployment tests, inventory example, Skill sync, environment verification, and history verifier.
- Wheel build, packaged Skill digest verification, and installed-wheel distribution fixture: **passed**.
- `scripts/verify_skill_sync.py`: **PASS**, version `0.3.13`.
- `scripts/verify_environment.py`: **PASS**; its existing limit on formal schema validation and consumer/Runner validation remains.
- `tools/history/verify.py`: **PASS_ORIGINALS_AND_BOUNDARIES**.
- `git diff --check` and `python -m compileall -q src/maef`: **passed**.

Independent review passed on PR head `7095464641147ce64563a3ce815c576a26075aa2`; it confirmed the false-positive inference was fixed and the runner-only fixture correction was local to the test. GitHub PR [#96](https://github.com/zwdjoin/maef/pull/96) is open and unmerged.

The first remote CI run (#334) passed the documentation workflow and all three base-install Python jobs. Its full-install Python 3.12 job exposed a fixture-only assumption that Git identity exists globally; fail-fast cancelled the Python 3.11 and 3.13 full-install jobs. The merge fixture now supplies a local test identity explicitly and does not alter global configuration. Remote run #335 on head `7095464641147ce64563a3ce815c576a26075aa2` passed the documentation workflow and all six Python 3.11/3.12/3.13 base/contracts jobs. This report-only follow-up will trigger another check run; the live PR link above identifies its latest head and status. No merge or release is authorized by this task.

## Preserved boundaries and next state

- Issue #48 remains OPEN / VERIFYING; Issue #95 remains OPEN / PROPOSED.
- C4 remains `IN_PROGRESS`; TBOX acceptance remains incomplete.
- PR #94 will remain unmerged. Do not infer `DONE`, test success, or product acceptance from PR integration.
- After the independent review and PR checks, report the exact reviewed/checked head and the PR status. Keep unresolved evidence unknown.
