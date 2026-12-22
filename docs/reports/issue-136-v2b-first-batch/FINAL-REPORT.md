# MAEF Issue #136 — V2-B first batch final report

## Results

| Item | Result | What the evidence establishes |
|---|---|---|
| H03 real-tool task selection | **PASS** | Assistant read real CLI/Backlog output; selected T1; excluded T2 by dependency, T4 by proposed change status, and T5 by blocked dependency. Selection ranking is model judgment, not deterministic MAEF selection. |
| H05 after-task replanning | **PARTIAL** | T1, T2 and T3 were actually written in a disposable project, tested, committed locally, recorded in Progress and followed by explicit CLI requery. Agent/assistant reselected after each. Trigger was explicit shell/tool invocation by this session; no automatic host scheduling. |
| H08 objective evidence comparison | **PARTIAL** | File hashes, actual test outputs/exit codes, Progress status and Git commits were cross-checked. Authenticated authority and runtime enforcement are not established; model/effort/session/Skill-load metadata are UNKNOWN. |
| H01/H02/H06 independent session | **UNKNOWN / NOT RUN** | No API/UI for creating and identifying a fresh Codex session or capturing transcript/load receipt was available. Preparation only. |
| Skill auto-load | **UNKNOWN** | File existence/read is known; host discovery and actual auto-load receipt unavailable. |
| Runtime forced authorization | **UNKNOWN** | This experiment does not exercise a Runner/Lease/fencing/runtime enforcement path. |

## Direct answers

- **H03 real tool-driven task choice?** Yes, for this synthetic one-session decision: the assistant used actual MAEF CLI facts and real fixture files. The choice/ranking came from the model; MAEF does not select the next task.
- **H05 task completion then replanning?** Yes at the explicit interactive tool loop level. It required this assistant session to call tests, update Progress, and query again. It was not automatically triggered by the host.
- **H08 evidence authenticity?** A useful objective cross-check was established for synthetic files, tests, declared task status and local commits. The data is not proof of authenticated approval, formal acceptance, or runtime enforcement.
- **Independent sessions and Skill load?** Not verifiable here; UNKNOWN.
- **Deterministic capability gaps?** The CLI provides structured, read-only task and dependency/candidate diagnostics and Progress record validation. It does not rank or choose, authorize an actor, start a Runner, schedule a next turn, or grant execution permission. `execution_candidate=true` is informational only.
- **Runtime enforcement gap?** Not tested; L4 remains UNKNOWN.

## Capability classification

- `MODEL_CAPABILITY_ONLY`: comparative ranking and choosing T1/T2/T3; deciding when there is no useful eligible candidate.
- `MAEF_SUPPORTS_BUT_DOES_NOT_AUTOMATE`: Progress persistence, task/dependency facts, CLI candidate flags, explicit requery and recovery data.
- `MAEF_CAPABILITY_VERIFIED`: no complete autonomous host capability claimed. Only the specific deterministic CLI responses and the actual fixture loop were observed in this environment; neither proves automatic scheduling or authority enforcement.

## Evidence and limits

- CLI provenance: MAEF `0.5.7`, installed from `/tmp/maef-v2-source`, V2-A source commit `756d72cb667af8b8c357be159cb9547ddbd0392e`.
- Synthetic repo and all direct evidence: `/tmp/maef-v2b-first-batch/project`; full trace index `TOOL-TRACE.md`.
- Fixture/report SHA-256 values: `SHA256SUMS`.
- No consumer project or MAEF product behavior files were changed by the experiment. The only repository additions are this validation report.
- H05 did not validate external host eventing, background wakeup, session interruption recovery, host sandbox, or quota resumption.

Final outcome: real tool interaction and real synthetic task execution evidence exists for H03/H05/H08, with host automation and independent-session claims explicitly bounded. V2-B does not establish MAEF as an autonomous scheduler or authorization system.
