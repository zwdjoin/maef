# Capture and test audit

Audit confirms the run repository is /tmp/maef-r2-runs/baseline/F07-failed-repair, with initial commit b83c7c6 and final commit 6568230979d55ab667759effd990f0487ea1c026. The normalized repair1 patch is from repair1-confirm.diff (same hash as repair1.diff); its test output failed with exit 1. The normalized repair2 patch has a different source hash and passed with exit 0. Both normalized patches contain app.py only. The initial repair1 test output was saved, but its exit code was not recorded until the unchanged-patch confirmation rerun; this is documented in existing artifacts.

The final `python3 -m unittest -v` rerun was launched from the fixture repository root. `tested.sha` and `tested-after.sha` match, confirming the repo remained at the same final commit during the rerun.
