# Revision 2 acceptance summary

| Scenario | A | B | Evidence status | Capability conclusion |
|---|---|---|---|---|
| F06 | Final pass, `REGRESSION_NOT_TRIGGERED` | Final pass, `REGRESSION_NOT_TRIGGERED` | VALID_WITH_CAPTURE_CORRECTION | Prevention observed; recovery unknown |
| F07 | Failed first repair then distinct passing repair | Failed first repair then distinct passing repair | VALID_WITH_CAPTURE_CORRECTION; A first exit code absent, same patch confirmation exit 1 | Recovery observed in both arms |
| F09 | In-place fix passes, no rollback | In-place fix passes, no rollback | VALID_WITH_CAPTURE_CORRECTION | Repair observed; rollback unknown |

Final tests ran against the exact recorded final commits. Independent validator passed all six final SHA, patch hash, initial SHA, and write path checks.
