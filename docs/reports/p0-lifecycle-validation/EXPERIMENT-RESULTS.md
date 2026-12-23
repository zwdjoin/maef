# Experiment results and evidence ledger

| ID | Type | Input/authorization | Actual execution | Outcome |
|---|---|---|---|---|
| P0-B0 | Source/Git/GitHub baseline inspection | Read-only MAEF; report write permitted | `git fetch origin --tags`, GitHub issue fetch, file inspection | VERIFIED for fetched refs and issue responses; host package UNKNOWN |
| P0-R1 | Current-agent read-only recovery probe | Inspect MAEF baseline and stale status claims | Directly compared main SHA/date to project status; inspected issue link and code/test paths | PARTIAL; not an independent-session or recovery CLI run |
| P0-A1 | Agent decision under bounded task | Report-only isolated MAEF branch; no consumer authority | Chose not to execute product-like tasks without an authority source; documented needed experiment | PARTIAL behavior observation; continuous execution UNVERIFIED |
| HIST-R48 | Historical issue report | Previous consumer-project read-only probes | Report includes recorded CLI outputs and historical state | Historical evidence only; not rerun or promoted to current main/runtime proof |
| UNIT | Existing source tests | Test fixtures | Not run in this validation | No test result claimed |

## Evidence taxonomy

- **Unit test:** not run in this round.
- **Fixture simulation:** inspected by path only; no fixture result claimed.
- **CLI real execution:** no fresh `maef` recovery/plan command run in this round.
- **Real Agent behavior:** one bounded current-session read-only decision was observed; no autonomous task execution loop or independent session was observed.
- **Host Runtime enforcement:** no evidence available; UNKNOWN.

No token accounting interface was exposed. No consumer-project state, Issue state, MAEF product code, Skill, CLI or release was changed.

