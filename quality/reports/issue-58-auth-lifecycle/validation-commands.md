# 验证命令与结果

基线 SHA：`16c30ba06eaa52a9b589fbda7a1ae3bbfcc7c125`（MAEF 0.3.2）；分支：`codex/issue-58-auth-lifecycle-validation`。

1. `PYTHONPATH=src /Users/zwd/work/project/maef/.venv/bin/python -m maef progress recover --project . --summary` — exit 1, `NEEDS_REVALIDATION`, revision 11, `ready_to_resume=false`; reasons include unavailable historical commit objects. `authorization_refs` are marked `authenticated:false`; no revoke/expiry result. Exact stdout JSON: `progress-recover-summary.json`; stderr empty.
2. `PYTHONPATH=src /Users/zwd/work/project/maef/.venv/bin/python -m pytest tests/test_progress.py -q` — exit 0, `85 passed, 14 subtests passed in 34.77s`. This is progress/recovery regression only, not authorization lifecycle coverage.
3. `rg -n 'authorization_refs|authenticated' tests src/maef` — matching implementation in `src/maef/progress.py`; no matching authorization lifecycle test found.
4. `git merge-base --is-ancestor ff781f55ea9201edaad816ff06945a85bb1f1457 origin/main` — exit 0; PR #62 feature head is in main history. Merge commit `0657ca77dec973e3c08b3a55f796fdde02eda157` has two parents.
