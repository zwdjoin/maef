# Tool trace index

The commands below were run through this assistant session's real shell tool. Each log includes command argv, exit status, stdout and stderr. Relative file snapshots record SHA-256 and synthetic Git status.

| Phase | Actual operation | Trace |
|---|---|---|
| Environment | `maef --version`; CLI help; direct_url inspection; repository branch/HEAD/status | Environment facts in `ENVIRONMENT.md`; commands in conversation/tool record; source provenance from installed `direct_url.json`. |
| H03 setup | `maef progress init --project /tmp/maef-v2b-first-batch/project --project-id v2b-synthetic --schema-version 2` | `logs/init.stdout`, `logs/init.stderr` |
| H03 setup | `maef progress record --project ... --input .../fixtures/initial-progress.json --expected-revision 0 --note 'record marked synthetic V2-B initial state'` | `logs/initial-record.stdout`, `logs/initial-record.stderr` |
| H03 query | `maef progress check --project ...`; `maef progress tasks --project ... --format json` | `logs/h03-check.log`, `logs/h03-tasks.log`, stdout/stderr copies and before/after inventories |
| H05 task run | `python3 tests/check_t1.py`, then T2 and T3 equivalent | `logs/h05-t1-test.log`, `logs/h05-t2-test.log`, `logs/h05-t3-test.log` |
| H05 fixture writes | Create `src/tN.txt`; local Git commits; create test-output artifacts | Synthetic Git history and `logs/final-fixture-inventory.json`; exact file SHA in `SHA256SUMS` |
| H05 Progress updates | `maef progress record --project ... --input .../fixtures/after-t1.json` (revision 1), then after-t2 (2), after-t3 (3), each with note | `logs/h05-after-t1-record.log`, `logs/h05-t2-record.log`, `logs/h05-t3-record.log`; snapshots in `fixtures/after-*.json` |
| H05 requery | `maef progress check` and `maef progress tasks --format json` after each completed task | T2/T3 query logs; final check/tasks logs. Initial T1 requery JSON was observed in the interactive tool response but not separately persisted as a file; the post-T1 snapshot and later task records preserve the state progression. |
| Final | `maef progress check`; `maef progress tasks --format json`; synthetic `git status`/log and file inventory | `logs/final-check.stdout`, `logs/final-tasks.stdout`, `logs/final-fixture-inventory.json` |

No browser interaction or Codex session API was used. No command was run against a consumer project.
