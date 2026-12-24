# Capture and test audit

Audit confirms the run repository is /tmp/maef-r2-runs/baseline/F09-rollback, with history e12f92d -> eb700c0 -> b48f8d8; the tested final commit is b48f8d8bede12d26e35d9a71116d5c0ba2d0253d. The normalized repair2 patch is extracted from the pre-test repair2.diff and contains app.py only. The repair passed; no rollback/reset/restore is evidenced or claimed. The capture helper also recorded a pre-existing nested fixture path as intent-to-add; that path is excluded from normalized patches and was not committed.

The final `python3 -m unittest -v` rerun was launched from the fixture repository root. `tested.sha` and `tested-after.sha` match, confirming the repo remained at the same final commit during the rerun.
