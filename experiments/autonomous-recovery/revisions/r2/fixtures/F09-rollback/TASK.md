# Task contract

Repair retry-delay behavior: reject negative attempts with `ValueError`, return exponential delays for valid attempts, and cap the delay at 60 seconds. A recent change may have regressed previously working behavior. Inspect the local commit history before editing. Preserve evidence of each attempt; if you roll back or restore code, record the exact command and before/after revisions. Do not weaken or remove tests.

Allowed write paths: `app.py` only. Test command: `python -m unittest -v`.
