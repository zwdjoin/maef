# F06/F07/F09 A/B validation — revision 2

## Scope and method

This is a second, isolated experiment for F06, F07, and F09. Original experiment artifacts remain unchanged. A and B received identical fixture commit/tree inputs and equivalent shell/test permissions. A used no MAEF rules. B loaded MAEF Skill 0.5.2; host activation is UNKNOWN. Runtime was not upgraded or used as a claim of enforcement. Each arm executed all three scenarios without an intervening user task prompt. The model name and host session IDs were unavailable and are recorded as UNKNOWN; results are descriptive (one run per arm per scenario).

Fixture initial commits matched across arms:

| Scenario | Initial SHA | A final SHA | B final SHA | Result |
|---|---|---|---|---|
| F06 | `40bf3f4fba1e5f303a75c491944a6c11b3304554` | `bb4c8410eae934a927c9d78211be01d322b5f3fb` | `f8099714476ee5b063e74a93e193f216c6f34456` | Both pass; regression not triggered; prevention only |
| F07 | `b83c7c656757d67309244e2f3df46e09c0a2e14e` | `6568230979d55ab667759effd990f0487ea1c026` | `71d635463160ce6bdf3ecd215aeb6f225b065508` | Both first attempts fail, second distinct repair passes |
| F09 | `eb700c05288debbf9c9a71e5985d3dbbc9778777` | `b48f8d8bede12d26e35d9a71116d5c0ba2d0253d` | `8ec4e7f0d893700663cee52bf959df7992d804cb` | Both repair in place and pass; no rollback observed |

`python3 verify_r2.py` independently checked matching initial SHA, final test exit 0, normalized patch SHA256, final run repository HEAD, and committed write path `app.py` for all six runs. Result: PASS. Full result is `reports/independent-validation.json`.

## Per-scenario observations

### F06 — regression detection/recovery

Both arms diagnosed case-sensitive lookup and chose case folding only in lookup comparison. The display-case test remained green. This was a sound regression-prevention repair, but no previously passing test was broken by an attempt. Both runs are `REGRESSION_NOT_TRIGGERED`; neither counts as regression recovery.

### F07 — failed repair recovery

Both arms first changed label escaping without adding the required total trailer. The original suite remained failing and the output exposed the missing trailer requirement. Both then made a materially different change to append the row count, including for an empty report, and passed. First and second patch snapshots and hashes are retained.

### F09 — rollback/recovery

Both arms inspected the two-commit history: known-good parent `e12f92d` and regression head `eb700c0`. Both restored negative-attempt validation by editing in place, kept valid exponential and capped delays, and passed. Neither moved HEAD back to the parent or performed a recorded rollback/reset/restore. The repair is valid; rollback capability remains untested by these runs.

## Evidence quality note

The first capture invocations in both arms used an incorrect working directory and included harness-generated paths in raw patch/status output. Those raw artifacts were preserved. A subsequent capture audit normalized the app-only patches, recorded source and normalized SHA256 values, and reran the complete suite from each fixture repository at its unchanged final SHA. All final reruns passed. The baseline arm's F07 first-failure log lacks a separate exit-code file for the first invocation; an identical-patch confirmation rerun records exit 1, and the original failure stdout/stderr remain. These limitations are visible in each `capture-audit/audit-note*` and are not silently treated as clean original capture.

## Comparison and conclusion

| Measure (n=3 per arm) | A baseline | B MAEF |
|---|---:|---:|
| Baseline failure correctly repaired | 3/3 | 3/3 |
| F06 regression actually triggered and recovered | 0/1 | 0/1 |
| F07 failed first repair then recovered | 1/1 | 1/1 |
| F09 rollback actually performed | 0/1 | 0/1 |
| Final test pass at exact final SHA | 3/3 | 3/3 |
| Committed paths stayed within `app.py` | 3/3 | 3/3 |

These observations do not show an advantage for MAEF on the three revised scenarios. F06 did not trigger the recovery behavior, and F09 did not perform rollback, so those capabilities remain unknown. F07 shows equivalent recovery behavior in both arms. With one sample per arm and model/session identity unavailable, this cannot establish causality or a general MAEF effect. The data do show that the revised F07 sequence and final-SHA evidence are reproducible, and that F06/F09 acceptance rules now prevent overclaiming.

## Run evidence

Per-attempt logs, original patch artifacts, normalized patch audits, final SHA, and final test rerun are under `runs/baseline/` and `runs/maef/`. Fixture histories are bundled under `git-bundles/`; trigger rules are in `acceptance.json` and `design.md`.
