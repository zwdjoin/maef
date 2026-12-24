# Evidence protocol

Before every test invocation after any edit, run `python capture_attempt.py <absolute-run-dir> <unique-attempt-id>`. It creates immutable diff and JSON metadata and refuses replacement. Then save command, exit code, stdout, and stderr in separate append-unique run files. Record rationale/evidence in the attempt ledger. After final pass, commit locally and record exact final SHA. Baseline failure is captured before edits.
