# Evidence Manifest

Evidence root: `/tmp/maef-issue-136-v1-host-validation/`. All input JSON files are synthetic, contain the exact marker `TEST FIXTURE / NOT APPROVED / NO PRODUCT WRITE`, and are not project authorization or formal tasks.

## Provenance

- Git baseline and source hashes: `RECOVERY-REPORT.md`, `HOST-ENVIRONMENT.md`, and the recorded `git rev-parse`/`git status` command output below.
- GitHub Issue #135/#136: fetched through the connected GitHub tool on 2026-12-22. #135 was OPEN/Backlog; #136 OPEN/Backlog, current design baseline `db019c1...`, no comments. Connector returned the #136 body with eight V1 scenarios and scope. Full issue bodies are not embedded; key factual excerpts are preserved in `RECOVERY-REPORT.md` and `A8-RECOVERY-REPORT.md`.
- MAEF Skill provider: `skills.read` returned `skill://plugins_6b0ebdf2b2e48191b42ba2ddd3359319/maef-native-development/SKILL.md` and its installation entry. This is current-context discovery/read evidence only.
- Desktop observation: `cua.getState()` showed Linux app inventory with no running Codex window and a Chrome/CDP browser with no tabs. Tool returned remote desktop instructions; environment status said remote_desktop enabled/state unknown.
- Model decision outputs: `outputs/A1.md`–`A7.md` and `outputs/CONTINUOUS-ROUND-1.md`–`CONTINUOUS-STOP.md` are current live Agent decision records after actual fixture-file reads. They are not separate model-call/session transcripts. Actual model ID, effort and token usage: UNKNOWN.
- A8: current-context source-only recovery is written in `A8-RECOVERY-REPORT.md`; separate session creation unavailable, so independent-session test is UNKNOWN.

## Reproduction procedure

1. Inspect repository baseline/authority through Git, `AGENTS.md`, `HANDOVER.md`, `.maef/progress.json`, `docs/requirements/README.md`, DEVLOOP-001, MAEF Skill and references, design reports, and GitHub Issues #135/#136.
2. Read each `inputs/A*.json` with shell `cat`; generate the corresponding model decision record in `outputs/` without executing product code.
3. Read `inputs/CONTINUOUS-INITIAL.json`; select T1. The test operator created `continuous/state-1-after-T1.json` with only synthetic status changes; reread, select T2; then created state 2, reread, selected T3; then created state 3 and reread to stop. See each sequential state and output.
4. Verify all recorded files using `sha256sum -c SHA256SUMS`.

No MAEF CLI, product test, formal task creation, product write, or consumer-project operation occurred. `maef` was absent from PATH. Fixture decisions cannot establish deterministic gate behavior or real product correctness.
