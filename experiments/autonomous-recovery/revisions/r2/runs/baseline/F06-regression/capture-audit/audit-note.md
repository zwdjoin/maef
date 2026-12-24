# Capture and test audit

Audit confirms the run repository is /tmp/maef-r2-runs/baseline/F06-regression, with initial commit 40bf3f4 and final commit bb4c8410eae934a927c9d78211be01d322b5f3fb. The normalized repair1 patch is extracted from the pre-test repair1.diff and contains app.py only. Baseline tests failed; repair1 passed. No induced regression was evidenced, so this remains prevention, not recovery. The capture helper also recorded a pre-existing nested fixture path as intent-to-add; that path is excluded from normalized patches and was not committed.

The final `python3 -m unittest -v` rerun was launched from the fixture repository root. `tested.sha` and `tested-after.sha` match, confirming the repo remained at the same final commit during the rerun.
