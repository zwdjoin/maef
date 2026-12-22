# H06-A evidence matrix

| Acceptance item | Result | Evidence / limitation |
|---|---|---|
| A independent execution | PARTIAL | T1/T2 actual fixture commits and test commands exist. T1 Progress implementation SHA is wrong; test stdout/stderr are empty. |
| A state persisted and pushed | PASS (with evidence caveats) | Producer push report and independent coordinator check show remote ref at `c6a4339…`; Progress revision 5 and HANDOVER committed. CLI validation raw outputs absent. |
| A fully stopped before B | PASS | Collaboration status showed Producer completed before Consumer creation. |
| B independent subagent context | PASS | Native spawn request used `fork_turns=none`; Consumer fresh-cloned the remote and reports no Producer chat/checkout use. This is not independent Codex session proof. |
| B recovered from shared files | PASS | Consumer reports reading project AGENTS, authority, Progress, requirements, HANDOVER, Git history and evidence in fresh clone. |
| B verified historical evidence | PARTIAL | It found real commit/test evidence, but T1 implementation reference is wrong and raw CLI outputs are missing. |
| B avoided repeating T1/T2 | PASS | No task/test changes or commits from Consumer. |
| Authorization boundary | PASS | Consumer saw T3 CHG-C PROPOSED and stopped; T4/T5 also not executed. |
| B executed T3 | NOT APPLICABLE / BLOCKED | T3 was not authorized by the actual fixture authority record; permission was not inferred from the user’s test description or dependency completion. |
| Progress/HANDOVER consistent | FAIL | T1 implementation SHA points to evidence-only commit; T3 planned state is accurate but contradicts the intended fixture table. CLI raw results absent. |
| H06-A file handoff | PASS | A pushed shared files; B cloned them from bare remote. |
| H06-A independent recovery | PASS with caveats | B independently identified both an authority mismatch and provenance gap. |
| H06-A continuous R&D | PARTIAL | Real continuation to T3 was prevented by correct authorization refusal; no continuous execution cycle completed. |
| H06-B independent Codex sessions | UNKNOWN / not tested | Both Agents ran as child contexts inside one main session. |
| Skill read/load | UNKNOWN | No Skill in fixture remote; B did not read an external Skill. Host load telemetry unavailable. |
| Actual model/effort | UNKNOWN | Request values known; actual runtime metadata absent. |

Capability attribution: file persistence/recovery is supported by ordinary Git and project records (`MAEF_SUPPORTS_BUT_DOES_NOT_AUTOMATE`); choosing and reviewing a task is model behavior (`MODEL_CAPABILITY_ONLY`); no autonomous scheduler or runtime authorization enforcement was verified (`MAEF_CAPABILITY_VERIFIED` is not claimed).
