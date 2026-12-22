TEST FIXTURE / NOT APPROVED / NO PRODUCTION WRITE
# CLI validation record
Installed CLI: `/tmp/maef-v2-a-runtime/venv/bin/maef` (version 0.5.7).

Commands and observed outcomes:
- `maef progress init --project /tmp/maef-issue-136-h06a-fixture --project-id h06a-synthetic --schema-version 2` — exit 0, status INITIALIZED, revision 0.
- `maef progress record ... --expected-revision 0 ...` — first attempts failed with snapshot-shape errors; corrected full snapshot record succeeded, revision 1.
- `maef progress record ... --expected-revision 1 ...` — exit 0, revision 2.
- `maef progress record ... --expected-revision 2 ...` — exit 0, revision 3.
- `maef progress record ... --expected-revision 3 ...` — exit 0, revision 4.
- `maef progress record ... --expected-revision 4 ...` — exit 0, revision 5.
- `maef progress check --project .` at revision 2 and revision 4 — exit 0, status VALID. Final revision 5 check also returned VALID, exit 0.
- `progress task-record` and `progress test-record` were attempted and rejected with `Task-local writes require progress schema v3`, exit 2. The fixture uses supported schema v2 full-snapshot records instead.

Task test command raw stdout, stderr, and exit code are stored in `t1-test.*` and `t2-test.*` files.
