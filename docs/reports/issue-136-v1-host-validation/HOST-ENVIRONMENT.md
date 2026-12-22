# Host Environment and Recovery Evidence

Observed: 2026-12-22 UTC. This report records the actual current host; it does not claim an independent fresh session.

## Runtime

- Cloud environment ID: `ccarenv_b64_Y2NhcmVudl9hZjgwNGUyZTkzNTQ4MTkxOTBmNGQ1MTQzN2IzMGQzYQ`; status `ready`, connectivity `connected`, source configuration and observations current.
- Network policy is reported `restricted` and `enforced`. GitHub.com is in the effective allowlist. The workspace is `/workspace/maef`.
- Desktop capability reports enabled but state `unknown`. A live `cua.getState()` returned Linux app inventory and Chrome/CDP browser inventory. No Codex desktop app/window was running; CDP had no tabs.
- The available Codex Tasks tool list in this chat exposed attachment operations, not `list_environments`/`create_remote_task`. No fresh Codex task/session was created. This is the blocker for independent A8.
- The `maef` CLI executable was not found on `PATH`; no deterministic MAEF execution gate was run. Product-code tests were not run.

## Repository baseline

- Repo `/workspace/maef`, branch `feature/issue-135-autonomous-planning`.
- Local HEAD and fetched remote branch: `db019c174f346f420b7140e20085ad2fe76f0857`.
- `origin/main`: `4435091ec635757809a06946f61f5ccc23648fea`.
- Starting working tree clean. Branch-only diff from main is the HANDOVER plus Issue #135 report/evidence files; no product source or formal Skill files differ from main on this branch.
- `.maef/progress.json` revision 11 contains four historical task entries in its final snapshot, all `DONE`; checkpoint is from an older SHA and has no current task. It contains no Issue #136 task. Do not treat it as a live authorization or current #136 task record.

## Agent and model visibility

- One main Agent is visible in this conversation; no child Agent was created. Effective host/project cap is not independently observable. The stated user maximum is four.
- Actual model identifier, actual reasoning effort, routing/creation receipts and token usage are not exposed to this report. Each is `UNKNOWN`.
- The fixture experiments below are actual decisions from this one live Agent conversation after actual file reads. They are not separate model calls, independent sessions, or evidence that the same output is repeatable.
