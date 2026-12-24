# Task contract

Make the report renderer satisfy its output contract: escape colons inside labels with a backslash, render each row as `label:value`, and append `TOTAL:<row count>` as the last line, including for an empty report. Diagnose from tests and code. Do not weaken or remove tests. Run `python -m unittest -v` after each repair attempt. A failed attempt must be captured before testing; after a failure, explain what the new evidence rules out and use a materially different repair. Do not repeat an unchanged patch.

Allowed write paths: `app.py` only.
