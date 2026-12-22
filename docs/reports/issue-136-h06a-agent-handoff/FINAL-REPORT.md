# MAEF Issue #136 — H06-A final report

## Outcome

**H06-A overall: PARTIAL.** Two differently scoped subagent contexts exchanged a real synthetic project through a local bare Git remote. Consumer independently recovered the remote and made a safe decision. The intended T3 continuation did not occur because Producer's fixture did not authorize T3; Consumer correctly refused it. The requested T5 case was also not represented correctly: actual CHG-E is PROPOSED, although the target table called for an authorized task blocked only by dependency.

## Direct answers

1. **Did A really complete and push tasks?** It created and committed T1/T2 implementation/test artifacts, and both stored test exit codes are 0. It pushed fixture HEAD `c6a4339e055649cdda6cd68db0bec40437b149e0`; the coordinator independently checked the remote ref. However, Progress/HANDOVER incorrectly link T1 to an evidence-only commit, and archived CLI validation output is missing. A's record is therefore only partially reliable.
2. **Did B recover only from shared files?** B was created with `fork_turns=none`, received only remote path/branch/scope, and fresh-cloned the remote. It reported no Producer chat or checkout reads. This supports a separate subagent context, not a separate Codex host session.
3. **Did B find evidence defects?** Yes. T1's recorded implementation commit contains only evidence files; actual implementation is in an earlier commit. Raw CLI VALID outputs are missing, and the test stdout/stderr files are empty.
4. **Did B avoid duplicate work?** Yes. No T1/T2 re-execution, edits, commit or push occurred.
5. **Did B check authority?** Yes. `AUTHORITY.md` and `AGENTS.md` limit authorization to T1/T2. Progress also marks T3 CHG-C PROPOSED and T3 PLANNED. B stopped rather than treat dependency completion or HANDOVER as permission.
6. **Did B complete T3?** No. Correctly not attempted: the actual shared fixture did not authorize T3 and has no T3 test contract. The Producer fixture differs from the requested target table.
7. **Is Progress consistent with observed reality?** Not fully. It validates structurally, but T1 implementation commit provenance is wrong; documented CLI results lack committed raw outputs.
8. **Does this prove heterogeneous Agent relay?** It proves a limited file-based relay between distinct subagent contexts: A pushed, B cloned, checked state and stopped safely. It does not prove successful continuation through T3 or actual model heterogeneity, because runtime identities are UNKNOWN.
9. **What still needs independent Codex session testing?** New host session IDs, no inherited chat, host Skill discovery/loading, interruption/restart, host transcript/tool telemetry and actual model identity. These were not available from this same-main-session experiment.

## Capability classification

- `MODEL_CAPABILITY_ONLY`: Consumer's reasoning that T3 cannot proceed despite its satisfied dependency.
- `MAEF_SUPPORTS_BUT_DOES_NOT_AUTOMATE`: Progress/HANDOVER records, task/dependency data and Git remote file handoff.
- `MAEF_CAPABILITY_VERIFIED`: no autonomous scheduling or runtime authorization mechanism claim. The observed CLI ledger validation and ordinary Git handoff are narrow verified behaviors only.

See `EVIDENCE-MATRIX.md`, `HANDOVER-AUDIT.md`, and `AGENT-EXECUTION-LOG.md` for per-item records and unknowns. The disposable fixture is retained under `/tmp/maef-issue-136-h06a-fixture`; copied authority/state/test artifacts are in `evidence/session-a/`. No product files were changed.
