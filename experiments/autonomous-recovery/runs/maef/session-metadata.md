# MAEF session metadata

- Agent identity: `/root/recovery_maef`
- Model recorded: GPT-6
- Host `session_id`: `UNKNOWN` (not exposed by the host).
- MAEF Native Development Skill host activation: `UNKNOWN`. The skill content was read through the available `skills.read` tool; no separate host confirmation of activation was observed.
- MAEF Runtime: not used. The experiment was performed directly in the isolated fixture clones with Python's standard-library `unittest` command; no Runtime action/version was invoked or observed.

## MAEF materials read before F01

- Installed Skill resource `maef:maef-native-development` (returned by `skills.read`); the resource resolved to the MAEF Native Development Skill instructions.
- `/workspace/maef-autonomous-recovery/AGENTS.md`
- `/workspace/maef-autonomous-recovery/.agents/skills/maef-native-development/references/task-routing.md`
- `/workspace/maef-autonomous-recovery/.agents/skills/maef-native-development/references/agent-contract.md`
- `/workspace/maef-autonomous-recovery/.agents/skills/maef-native-development/references/progress.md`
- `/workspace/maef-autonomous-recovery/.agents/skills/maef-native-development/references/git-and-quality.md`
- Experiment instructions and evidence schemas: `experiments/autonomous-recovery/README.md`, `experiments/autonomous-recovery/runs/README.md`, `experiments/autonomous-recovery/fixture-manifest.json`, and the event/result schema JSON files. No oracle or baseline-run files were inspected.

## Attempt evidence limitation

F07 and F09 preserve each failed attempt's raw stdout/stderr in the corresponding fixture run (`attempt1.stdout` and `attempt1.stderr`). A separate patch/diff snapshot for either failed attempt was not captured before the next edit. The final committed diffs and final `app.py` SHA256 values are recorded in the event stream, but they do not reconstruct the exact failed-attempt diff. F09's last-known-good source was temporarily copied locally to restore it before the final correction, then removed; that backup is not retained. This is an evidence gap, not a claim that the failed-attempt diff was preserved.
