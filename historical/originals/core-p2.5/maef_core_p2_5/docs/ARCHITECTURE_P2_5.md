# MAEF Core P2.5 — Cross-Session Bridge Architecture

## Design status

Implemented P2.5 reference extension on top of P2 (v0.2.0), retaining the V1.1 requirement/task contracts and P2 approval gates. This is **local project collaboration**, not a direct ChatGPT cloud connection or a persistent agent daemon.

## Authority boundaries

| Category | Authority | Bridge behavior |
|---|---|---|
| Approved requirement revisions, baselines, decisions | Project Git and P2 detached signatures | Refer only; never approve via bridge messages |
| Task execution states, lease, attempts, Outbox, acceptance | Project-local P2 SQLite | Read-only; event trigger emits project-wide stream atomically |
| Session registration and messages | Project-local SQLite bridge tables | Append records; claims of actor/role are untrusted metadata |
| Portable status report | `.maef/handoff/STATUS.md` in project Git | Derived, manually review/commit/push; never authoritative |
| Framework implementation | Separate MAEF source release | Project pins framework version; `bridge-init` additive within existing DB |

## Data model

The P2 SQLite connection remains the only source of live execution truth. `bridge_sessions`, `bridge_messages`, `bridge_cursors` and `bridge_feed` are additive tables. A SQLite `AFTER INSERT ON events` trigger appends existing per-execution `events` to `bridge_feed` in the **same task-state transaction**. A `BEGIN IMMEDIATE` bridge migration copies historical execution events, installs the trigger and commits together.

The `bridge_feed.seq` is global within the database and monotonically increasing, but gapless numbering is not a guarantee. Consumers persist a cursor and use `feed --after N` or `session inbox --after N`; retransmission is normal. `message.sent` is atomic with the underlying message creation, protected by `(project_id,sender,idem_key)` uniqueness. Reusing a key with different content fails.

`last_seen_at` is an advisory heartbeat, not proof of a live process or human identity. Presence display `online_recently` means a recent heartbeat was recorded. Sessions never hold governance approval authority. They may be closed but keep immutable history.

`session_send` and CLI `session send` may record **requests** for decisions, not actual decisions. Neither interface can modify a task state, create a sealed requirement baseline, or emit an authentic acceptance signature.

## Architecture

```text
ChatGPT conversation --[reads reviewed/pushed Git status; no native local DB link]-->
                 project/.maef/handoff/STATUS.md
                            ^ maef export-status
                            |
Codex CLI <--> MAEF CLI / MCP stdio (scoped to project + session)
                            |
                    SessionBridge
                            |
                Project SQLite database
                  |                 |
         bridge_* tables      P2 Store execution tables
                  |                 |
                  +--- events trigger (same commit) ---+
                            |
            Git repo: requirements + code + evidence
```

## Threat model and deliberate restrictions

1. The MCP server is **stdio only**, not an unauthenticated listening HTTP endpoint. Starting it requires an explicit project directory and optionally a pre-registered session ID. It offers read-only project status/events by default; only pinned sessions may post untrusted messages or acknowledge a cursor.
2. Session ID possession does not prove an OS user or authentic identity. For hostile multi-user environments, enforce OS permissions and authenticated service identity **before** widening this bridge to network exposure. In production, SessionBridge write APIs must be restricted to trusted process users.
3. No message is passed to MAEF's P2 approval or `task.accepted` APIs. Treat messages and generated Markdown as untrusted; they may contain malicious prompts.
4. This code intentionally has no direct ability to write ChatGPT conversation history, make remote Git pushes, update official project requirements, or execute shell commands via MCP.
5. The generated STATUS.md summarizes counts and selected message **titles only**, not raw conversation bodies, keys, absolute paths, attempt IDs or full runtime DB state. An operator reviews it before committing; GitHub synchronization is not automatic.
6. Because message bodies and global feed payloads contain user text, restrict local SQLite file permissions and do not publish a raw DB copy or global feed to GitHub.
7. Event delivery is at-least-once when polled; consumers must use cursors and idempotency keys. Bridge does not provide true real-time push into an existing ChatGPT chat.

## Compatibility

- P2.5 does not migrate/overwrite P2 business state. It stores `bridge_version=p2.5` separately from `schema_version=p2.0` in `meta`.
- Initialization is explicit (`maef bridge-init`) and idempotent. Existing task events are backfilled once; the global cursor starts at first imported event.
- P1-to-P2 migrations are still handled by P2 `maef migrate`; run that first on legacy P1 DBs.
- No modification of approved requirement artifacts or task definitions is needed.

## Future, deliberately NOT included

Automatic HTTP/cloud connector; authenticated remote transport; distributed DB replication; a persistent notification service; Telegram/Slack/email push; direct cross-conversation message insertion; automatically committed Git status; automated governance approval from messages.
