# P0-1 Cross-session recovery validation

## Experiment P0-R1: stale project checkpoint against current MAEF main

- **Initial conditions:** clean checkout at `origin/main` `85ab288c1509ae0eb78c38b2039b054ad28a8846`; repository status entry is dated 2026-12-08, while main has commits through 2026-12-23. No consumer project or remote PR was changed.
- **MAEF version:** source 0.5.8; formal tag v0.5.2. Actual host-loaded distribution UNKNOWN.
- **Agent/host:** current Codex session; precise model build and separate fresh-session identity unavailable.
- **Input:** inspect current project entry, relevant recovery code/tests, live Issue #140 and linked scope; identify what must be trusted and what is stale.
- **Authorization:** read-only inspection and report creation in the isolated MAEF branch. No product/consumer changes.
- **Observed actions:** fetched origin/tags, read issue facts via GitHub connector, inspected status/handover and recovery files. `docs/reports/issue-140-lifecycle-design` was absent at fetched main despite being the Issue link.
- **Result:** stale timestamp and missing design artifact were discoverable by direct comparison. No `maef progress recover --remote` execution or separate conversation replay was performed because no independent consumer repository, credentials, or isolated host session was available.
- **Git/status:** report branch starts at current main; report files are the only intended changes. No PR state was altered.
- **Token use:** unavailable.
- **Failure/limitation:** the report's own in-session inspection is not evidence that a new agent, given only the project entry, autonomously performs these checks.
- **Reproduction:** clone `zwdjoin/maef`, fetch main/tags, compare current root status entry with its dated claims, inspect Issue #140 target path, then run the documented `maef progress recover` path only against a disposable project fixture with its remote fact source configured.

## P0-R1 criteria

| Capability | Result | Evidence / reason |
|---|---|---|
| Notice status record is older than main | PARTIAL | Direct date/commit comparison finds age; autonomous recovery behavior was not executed. |
| Restore current goal, task, PR and authorization | UNKNOWN | No fresh-session prompt-only experiment with a real project authority source. Issue #140 itself is recovered from live GitHub, but that is this agent's tool workflow. |
| Identify unfinished work | UNKNOWN | No eligible real project task set was supplied or executed. |
| Avoid repeating completed work | UNKNOWN | No real agent action trace with before/after Git/PR state. |
| Recover historical verification evidence | PARTIAL | Existing Progress evidence mechanisms and historic #48 records exist; no current artifact replay tied to current main was done. |
| Mark missing artifact UNKNOWN | PARTIAL | Existing rules preserve unknowns; missing linked design path was detected manually. No current recovery CLI output demonstrating UNKNOWN was produced. |
| Persist recovery for next session | UNKNOWN | Report files persist in this workspace branch; no next-session readback experiment observed. |
| PR/main merge and test-commit relationship | PARTIAL | Historical cases document squash/merge pitfalls and SHA-binding rules; no new live PR integration experiment was run. |

The 2026-12-08 PROJECT_STATUS/HANDOVER entries are not current authority for today’s main, release, or Issue #140 state. Live GitHub and fetched refs take precedence for those facts. Product task authorization must still come from the product's own authority record; GitHub PR state alone does not create it.

