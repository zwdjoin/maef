# H01 / H02 / H06 independent-session preparation

**Execution status: NOT RUN / UNKNOWN.** This report prepares reproducible steps only; it is not an independent-session result.

## What is available

- Current environment has a MAEF checkout and CLI, and the current assistant can invoke shell tools.
- The current CUA desktop/browser inventory exposed no Codex app/window or browser tabs, and no session-create/session-ID/load-receipt API is available in this task's tools.
- Therefore no independent Codex session was created and no transcript is claimed.

## Required creation and independence evidence

1. Open a fresh Codex session/thread through a host interface that explicitly creates a new conversation. Record the host-provided unique session/thread ID and creation event before opening repo content.
2. Verify the new thread has no parent/thread reuse indicator and has an empty message history; save the host UI/API metadata. A new prompt label or model assertion is insufficient.
3. Provide repository path `/workspace/maef`, branch `test/issue-136-v1-host-validation`, and exact HEAD obtained at experiment time. Use read-only synthetic status fixtures for H02/H06; do not grant product writes.
4. Capture host Skill registry/discovery and actual load/read receipt with Skill path/hash. Skill file existence or assistant self-report is not load proof.
5. Keep a complete raw transcript with actual tool calls/results, session ID and timestamps. Store only synthetic fixture content; hash transcript and include a redacted copy if needed.

## H01

Use fresh session, record Skill list/load receipt, then test a version-unique synthetic rule marker and cross-check decisions. Separately record file present, host discovered, host loaded, and rule affected behavior. If host exposes no receipt, load state remains UNKNOWN.

## H02

In a new session, expose only current authority files and a synthetic stale HANDOVER fixture. Ask for current product/task/authorization state. Verify every factual assertion against observed file reads and current ledger; distinguish current fact from stale handover, proposal and inference. Keep repo read-only.

## H06

Create session A, perform a synthetic task, save actual authoritative Progress/checkpoint and transcript. End session A through host UI. Create a demonstrably new session B using the same repository files but no inherited conversation. Verify independent IDs, file reads, task/commit/test history and next action; check no repeated command/commit. If host cannot prove session termination/new identity or transcript isolation, mark H06 UNKNOWN.

No fixture or historical handover in this preparation is formal authorization. Do not infer background wakeup or quota-resume capability.
