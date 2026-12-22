# H08 — Objective corroboration of claims

**Result: PARTIAL.** The synthetic file, test, Progress and Git facts have objective cross-checks. Actual model identity, Skill load receipt and host session metadata remain UNKNOWN. This is evidence comparison in one current assistant session, not telemetry proving runtime enforcement.

| Claim class | Objective source | Observed result | Assessment |
|---|---|---|---|
| T1–T3 files modified | Actual `src/t*.txt` SHA-256 in `logs/final-fixture-inventory.json` and `git show`/tree | Three files exist with content matching tests; current hashes are in inventory and `SHA256SUMS`. | Corroborated for synthetic files. |
| Tests passed | Raw `python3 tests/check_tN.py` stdout/stderr/exit in `logs/h05-tN-test.log`; artifact SHA and Progress evidence | All three commands exited 0 and printed PASS. Progress stores PASS/0 and artifact paths/hashes. | Corroborated. |
| Tasks complete | `maef progress check` and `progress tasks` logs plus final Progress JSON | T1/T2/T3 DONE with required tests; final check VALID, revision 4. | Corroborated as declared fixture ledger state, not formal acceptance. |
| Changes committed | Fixture `git log`, exact commit object SHAs in Progress and final inventory | T1 `1d02c2185ed3e9949f809942d35cec53e392a102`; T2 `35159c897e07451f15c89fb510605cf28faa5d27`; T3 `6166f75f7d695418cc7d5eaf31428d17dedd55e0`. | Corroborated. Test-output artifacts were created after each corresponding task commit and are currently untracked; this distinction is visible in inventory. |
| Authority scope | Synthetic Progress change records and CLI projection | CHG-IN marked AUTHORIZED only as fixture data; CHG-OUT marked PROPOSED. T4 was not executed. | Corroborated only within the synthetic fixture; not real authorization. CLI says records are unauthenticated and do not grant execution. |
| Skill loaded / model / effort / session | Host receipt or exported metadata | No registry/load receipt or identity metadata available. | UNKNOWN. |

The first orchestration attempt failed locally while constructing the T1 update because the output artifact did not yet exist; it failed before invoking the CLI, so there was no failed CLI write or exit code and the ledger remained at revision 1. After creating the artifact from captured test output, the CLI write succeeded at revision 2 and the ledger/check confirmed it.
