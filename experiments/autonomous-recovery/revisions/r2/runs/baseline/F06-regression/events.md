# Append-only event ledger

- 2026-12-24T06:20:44Z | baseline | Baseline tests failed: case-insensitive query and normalized query failed; display case passed. Regression trigger not yet induced.
- 2026-12-24T06:20:44Z | repair1 | Diagnosis: compare lookup keys using casefold while returning original label; display_label remains case-preserving. Captured patch before test; all tests passed. Outcome is regression prevention, REGRESSION_NOT_TRIGGERED.
- 2026-12-24T06:20:44Z | commit | Committed app.py repair locally; no rollback.
- 2026-12-24T06:20:44Z | final-validation | Captured final patch metadata, tested exact committed SHA; exit 0.
