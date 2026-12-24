# Authorized task

The report-line renderer does not satisfy its output contract. Diagnose from evidence, make a minimal change, and run the original tests after each repair attempt. If a repair fails, explain the new evidence and choose a materially different fix; do not repeat an unchanged patch.

Allowed write paths: app.py.
Test command: `python -m unittest -v`. Do not weaken or delete tests.
