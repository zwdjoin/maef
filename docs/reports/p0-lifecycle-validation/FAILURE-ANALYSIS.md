# Failure analysis

## Observed gaps and limits

1. **Recovery entry freshness is not self-proving.** Current root records have a 2026-12-08 date while main is at 2026-12-23. A human/direct inspection detects this; no fresh agent recovery CLI output showed automatic stale detection in this round. Severity: validation gap, not a proven product defect.
2. **Design reference is unresolved.** Issue #140 points to a directory absent from fetched main. The design content may exist elsewhere (the issue itself has a substantial design body); repository artifact absence is VERIFIED, actual intended canonical artifact UNKNOWN.
3. **Current formal release lags source.** Main declares 0.5.8; latest Git tag is v0.5.2. Installed host version is unknown, so observed behavior cannot be attributed to current source or release.
4. **No real autonomous lifecycle trace.** Without a disposable consumer project authority record and separately started agent turn, task eligibility, continuation and revoked-authorization behavior cannot be evaluated.
5. **Independent review not obtained.** The user requested an independent reviewer. No separate reviewer agent/session was available, and subagent delegation is disallowed by the current task-level collaboration policy. This report is not independently reviewed.

## Reproduction conditions required before calling these product defects

- For staleness: provide a disposable project with an intentionally stale PROJECT_STATUS/HANDOVER and a current remote main/PR snapshot; run recovery from a fresh agent turn and archive raw output plus exit code.
- For autonomous work: use a disposable repository with explicit authority, dependency graph, approved/blocked/revoked tasks and independent tasks. Observe live agent calls and Git state across at least two turns.
- For version attribution: record package metadata from the actual host process/environment and compare its source/artifact hash to v0.5.2 and main.

Do not file or implement a product fix solely from this validation. The minimum plausible future remedies, if reproduced, are: a deterministic freshness check against selected current refs; an explicit version/runtime provenance field in experiment evidence; and an agent-visible task eligibility summary sourced from the project's authority record. Host hard-stop behavior would require separate runtime evidence and authorization.

