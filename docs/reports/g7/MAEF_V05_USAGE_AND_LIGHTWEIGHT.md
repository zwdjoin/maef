# MAEF v0.5 Token Collection and Python Footprint

## Evidence binding

This report is updated during the v0.5.0 workstream. Product results bind the final report to its Git commit before merge; actual Release assets will bind to the resulting main commit and asset SHA-256 values. The initial implementation worktree starts at main `42a8b55faa505d33fc21bb4806f9af3c0964b25c` (0.4.2). No Codex TUI or Desktop experiment is repeated for this work.

## Product behavior

`maef usage report --auto-codex` discovers local Sessions on demand and reads them without a model call or network request. It uses the Codex session index to select recently updated IDs, locates corresponding rollout files under `CODEX_HOME/sessions`, inspects metadata for source/project classification, and passes only selected rollout Usage rows through the existing `usage.report` accounting engine. It never reads credentials or conversation bodies. `--session-id` limits collection to caller-named Sessions; `--project` uses exact `session_meta.cwd` directory ancestry; `--all-projects` removes that project filter. The default window is 30 days, with a strict 128 Session cap and explicit discovery safety limits.

The tested local CLI path selected the three previously authorized Exec Threads by ID without file paths: 18 directory entries examined, 3 rollouts selected, 0 missing, 0 ambiguous, all classified `codex_exec_rollout`. The redacted real rollout records recalculated to input 495,873, cached input 454,510, ordinary input 41,363, output 2,405, total 498,278. Each rollout's response sum matched its last thread snapshot field by field. Repeated discovery and reporting do not write to Codex logs. Full Session lifecycle completeness remains UNKNOWN.

## Source and version boundaries

| Source | Observed capability | Product behavior and status |
|---|---|---|
| CLI local rollout, 0.179.0 | Response IDs, Thread/Session/Turn/root Turn IDs, model, per-response usage, Turn/Thread snapshots, Exec source metadata | Supported for selected rollout records. Response sum is checked against final Thread snapshot. Full Session start/coverage UNKNOWN. |
| CLI local rollout, 0.179.0-alpha.5.1 | Desktop-sourced rollout format; 30 response records, 3 turns, one observed model; response sums match final Thread snapshot | Parser format is accepted; Desktop discovery/restart coverage and complete Session UNKNOWN. Independent summary is archived without raw rollout or body text. |
| CLI local rollout, 0.178.0-alpha.5 | Cumulative `event_msg/token_count` only | Baseline-only compatibility. Initial snapshot is not treated as a full Session total. |
| CLI `exec --json`, 0.179.0 | `thread.started` and cumulative `turn.completed.usage` observations | Explicit file input only. Cumulative snapshots are differenced in caller-supplied order, never summed as turns; first baseline and full coverage UNKNOWN. Timestamp, Turn and Model attribution are UNKNOWN; time/rate/task-link filters are rejected. Do not add to a rollout report for the same Thread. |
| Codex CLI TUI | Existing repository records explicitly say TUI was not separately exercised | UNKNOWN. CLI rollout source evidence does not establish TUI interaction behavior. |
| Cloud | The existing Cloud probe found permission/availability limits and no trustworthy actual usage | UNKNOWN; not a release blocker. |
| Fees/Credits | No verified settlement values in local rollout evidence | UNKNOWN; Token totals are not fees, Credits, or subscription quota. |

Parent metadata is retained when present. Parent and child usage are never combined into a trusted total when inclusion semantics are unknown. `root_turn_id` alone is not interpreted as parent/child proof. A missing field remains unknown; a zero is reported only where the source explicitly records zero.

## Independent arithmetic and provenance

`scripts/recalculate_g7_v05_codex.py --check` independently verifies redacted fixture hashes, 25 unique response records, overlapping `token_count` snapshots, per-Thread response sums, six historical Exec stdout observations, and the final stdout/rollout agreement. Redacted Exec stdout fixtures now exercise the production adapter: four Thread A snapshots yield 290,004 observed interval tokens (288,788 input + 1,216 output), while the complete Session total remains UNKNOWN because the first snapshot is not proven to be the start. This differs from the full local rollout total because the baseline interval is intentionally excluded. The adapter derives each snapshot's `total_tokens` as input + output when those two native fields exist; it does not infer a timestamp or per-Turn split. It does not read original prompts or copy raw Exec logs. Raw Exec stdout/stderr SHA-256 values and Desktop source-document hashes are recorded in `docs/verification/evidence/g7_v05_codex/manifest.json`; raw source files remain in their original authorized locations. Desktop's selected-field redacted summary is `desktop-usage-summary.json`.

## Python footprint and performance

Measurements use the same macOS host, Python 3.11.17 environment, `scripts/benchmark_usage.py --rows 1000 --repeat 3`, and the same generated input SHA. System logical reads are available; `/proc/self/io` values are not available on this host and are recorded as UNKNOWN. Source code bytes/LOC, CLI cold start, report wall/CPU time, peak RSS, wheel and archive sizes, and test compatibility are compared against main 0.4.2. The final report will record actual paired values; no code-size or speed target is assumed.

## Release interpretation

The local automatic collector supports the validated rollout shapes and refuses unknown versions. Desktop and TUI native discovery are not claimed. Cloud, actual fees, full Session start/coverage, and parent-child additive semantics remain UNKNOWN and are non-blocking when required CI/review, installation, accounting integrity, and privacy gates pass. See `docs/verification/G7_V05_ACCEPTANCE.md` for current acceptance states.
