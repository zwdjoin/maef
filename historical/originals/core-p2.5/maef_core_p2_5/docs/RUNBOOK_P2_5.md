# MAEF Core P2.5 — Cross-Session Runbook

## 1. Install and initialize a real project

The commands below require an existing MAEF project with its `.multiagent/project.yaml` and runtime DB path. The runtime DB stays Git-ignored. Use P2's `maef migrate` first if upgrading a P1 database.

```bash
python -m pip install -e '.[dev]'
maef --project /path/to/project doctor
maef --project /path/to/project bridge-init
```

`bridge-init` adds SQLite tables and a trigger without replacing the task-state data. For existing important projects, take an offline SQLite backup before the migration; the command is additive but does not automatically export a backup.

## 2. Open the Codex CLI session and hand off work

```bash
maef --project /path/to/project session start \
  --client codex-cli --actor local-codex --role developer --task-id TASK-014
# Copy the returned SES-... session_id into the commands below
maef --project /path/to/project session handoff SES-...
maef --project /path/to/project session heartbeat SES-...
```

At the end of a meaningful task, have Codex send a progress report (not an approval):

```bash
maef --project /path/to/project session send SES-... \
  --type progress --title 'TASK-014 implementation review ready' \
  --body 'Commit: <actual SHA>; tests: <actual result>; blockers: ...' \
  --idem-key 'TASK-014:progress:<actual SHA>'
```

An operator can register another session and read messages:

```bash
maef --project /path/to/project session start --client human --actor operator
maef --project /path/to/project session inbox SES-OPERATOR
maef --project /path/to/project session ack SES-OPERATOR <seq>
maef --project /path/to/project feed --after <cursor> --limit 50
maef --project /path/to/project bridge-status
```

Avoid writing access tokens, private keys or secrets into bridge messages.

## 3. Optional: Codex MCP stdio integration

For one Codex CLI session, register a bridge session as above. Configure a **project-scoped MCP server** in a trusted project's `.codex/config.toml` or using the Codex MCP CLI:

```bash
codex mcp add maef-bridge -- maef-mcp --project /path/to/project --session-id SES-...
codex mcp list
```

The command uses the local `maef-mcp` executable installed by this package; it requires no MCP Python dependency. It implements a small JSON-RPC stdio subset: initialize, tools/list, tools/call, ping and notifications/initialized. **Protocol was tested with a simulated client only, not with a real Codex CLI in this environment.**

`project_status` and `project_events` are read-only and also work without `--session-id`; `session_inbox`, `session_handoff`, `session_send`, `session_ack` require a pinned, active session at process start. No task completion or signoff tool is exposed.

## 4. Make latest progress visible to ChatGPT

```bash
maef --project /path/to/project export-status
cd /path/to/project
git diff -- .maef/handoff/STATUS.md
# Review for sensitive information; then commit and push through your normal reviewed workflow
```

The file is `.maef/handoff/STATUS.md`. It is a derived snapshot, not a replacement for official requirements, tests, signed decisions or evidence. ChatGPT cannot read a local Mac SQLite database in another session automatically. To refresh this chat, provide or connect the pushed GitHub repo and ask for the latest status or PR review.

## 5. Recovery / synchronization

- Re-opened session: `session handoff SES-...` includes the latest snapshot, incremental feed and queued messages. Persist the last acknowledged cursor.
- New session: register a new session ID, read `bridge-status` and `feed --after N`.
- Coordinator restart: task execution events have already entered the feed in the same SQLite commit as their original state transitions; no separate event publisher is required.
- Unknown external Codex side effect: continue using P2's reconciliation rules; the bridge does **not** retry or mark it complete.
- Project switching: specify the project root explicitly; cross-project SQLite connections are rejected.
- Closed session: old inbox/cursor are preserved for audit but send and heartbeat require a new active session.

## 6. Security / operational limits

This system is intended for trusted users and agents on one Mac / controlled local host. Session registration is self-declared; do not mistake it for identity attestation. Protect `.multiagent/runtime/` with OS permissions and Git ignore rules. Never expose the stdio server as a public HTTP service without a separate authenticated gateway and authorization policy. No automatic live communication with the ChatGPT conversation exists.
