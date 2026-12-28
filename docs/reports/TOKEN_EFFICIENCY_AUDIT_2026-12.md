# Codex Token Efficiency Audit (2026-12)

## Scope and evidence

This audit checked the mounted MAEF `main` snapshot at `c475a8140609c6e9ff702f6c23c5c2d344663c1d`, its canonical Native Development Skill, the usage implementation and tests, and the existing G7 acceptance evidence. The checkout was clean before this audit. No global `/AGENTS.md` was present in this Cloud environment.

The user's reported growth rates (calls 4.6x, output 6.7x, reasoning 10x; UIM and DataCenter 93.5% of calls) are treated as hypotheses. They could not be recalculated here: `maef usage report --auto-codex --format json` returned `Codex sessions directory does not exist`, and this environment has no Codex rollout/session logs. No DataCenter checkout was present in `/workspace`. Therefore no current call, token, project share, or before/after baseline is claimed.

## Findings

| Area | Current capability on main | Gap / classification |
|---|---|---|
| Agent count and delegation | Skill says simple work uses one Agent; delegation requires independent work, a task contract, explicit boundaries, and a completion gate. Host-native delegation is preferred. | Behavioral guidance only. MAEF does not intercept the host's spawn operation or enforce a numeric per-session cap. The host and current conversation can impose tighter limits. |
| Duplicate investigations and communications | Agent contracts require non-overlapping task scopes, explicit evidence, and reuse of valid reviews/tests. | Behavioral guidance only. There is no cross-Agent evidence cache or runtime duplicate-work detector; adding one would duplicate host/session orchestration and expand MAEF's role. |
| Polling and retries | The Skill explicitly forbids tight CI/review polling and requires checking state only after a meaningful interval or before integration. Retry rules require checking changed state and retaining failures. | Behavioral guidance only. MAEF cannot control host wait loops, process polling, or model turns. It has no background watchdog, by design. |
| Deterministic work | MAEF has offline usage parsing/reporting and ordinary deterministic project commands; existing reports describe bounded usage benchmarks. | Partial. There is no MAEF runtime that automatically runs arbitrary project builds, tests, simulations, or log summaries. Those remain project/tool commands selected by the Agent. A generic runner would cross the product/task boundary and is not justified by this audit. |
| Context and recovery | Skill references are routed by task; context construction is bounded; progress/checkpoint recovery and evidence reuse exist. | Partial. These constrain MAEF-generated context and recovery records, not Codex's system prompt, host compaction, hidden history injection, or actual cache behavior. No host-level savings can be inferred from file-read counts. |
| Token measurement | MAEF v0.5 includes `maef usage report`, explicit source formats, local Codex discovery, cumulative/response accounting, deduplication, provenance, and unknown-preserving output. Native observed fields include input, cached input, cache-write input, output, reasoning output, and total where present. Thread/Agent attribution is partial. | Partial and host-format dependent. It cannot expose unsupported Cloud usage, all TUI/Desktop activity, guaranteed full-session coverage, settlement/credits, or semantic task completion without evidence. Task/PR links are separately supplied; per-tool token cost is not present in native records. |
| Real-project efficiency experiment | The G7 design and acceptance artifacts define source boundaries and paired-comparison requirements. | Not run here. There is no local token source, usable matched UIM task baseline, or verified same-quality before/after run. Tool-call counts must not stand in for tokens. |

The repository already contains the requested default-single-Agent rule, structured delegation, tight-polling prohibition, context routing, recovery checkpoints, and Codex token parser. A second runtime, session manager, or generic project runner would duplicate existing capabilities or claim control MAEF does not have. No new product behavior is supported by the evidence available in this environment.

## What the data can support

If an authorized local rollout/session export is supplied, the existing parser can report observed token dimensions for supported formats and sources. Its report must preserve unknown coverage, first-snapshot baseline limitations, duplicate/conflicting records, model/Agent attribution gaps, and parent/child inclusion uncertainty. It can associate usage with tasks only when the user supplies reliable links or when existing records contain validated task associations.

The current Cloud environment's missing sessions directory is an access/data-source limitation, not evidence that Codex did not record usage. MAEF cannot infer missing values from task duration, number of tool calls, or the conversation text. The claimed project share and growth multipliers require the original comparable raw exports and a defined time window.

## UIM validation plan and current status

Status: **NOT RUN / BLOCKED BY MEASUREMENT INPUTS**.

To make the requested comparison, use two similar authorized UIM tasks with frozen acceptance criteria and independent quality review. Capture local native token records for every included Thread/Agent and record source/build versions, project scope, task and PR links, test results, wall-clock start/end, retries, and missing intervals. Compute per-task and per-accepted-change input, cached input, uncached input, output, reasoning, and total tokens from native usage records. Report sample count, coverage, deltas, median and range; retain failed tasks and unknowns. Keep independent review and required tests in both arms. A call-count reduction alone does not pass the efficiency goal.

This Cloud session cannot run that experiment because the native session directory is absent and there is no verified matching baseline. It also cannot establish UIM product quality by changing UIM behavior, which is outside the requested MAEF implementation scope.

## Backlog

1. **P0 — Obtain comparable native source data.** Export authorized UIM and DataCenter Session records from the host that actually ran those projects; document host/build, time window, project filter, coverage and consent. Recompute the reported ratios with the existing MAEF CLI.
2. **P1 — Run the paired UIM trial.** Select a real, bounded UIM task with equivalent baseline/candidate acceptance and quality review. Use an independent reviewer and preserve required tests. Publish token metrics only if source coverage is adequate.
3. **P2 — Improve measurement associations only if the trial exposes a gap.** Prefer existing `usage` link inputs and native metadata. Add a narrowly scoped adapter/test only for a reproducible missing field or accounting defect; do not add a global scheduler, Codex Session manager, or runtime call interceptor.
4. **P3 — Review outcomes, not proxy counts.** Compare accepted deliverables, regressions, review findings, time, and token dimensions. Reassess the suggested 50% call reduction only after same-quality token baselines exist.

## Verification performed

- Inspected the main Skill, Agent contract, usage CLI/parser, G7 v0.5 acceptance matrix, and prior G7 design/report evidence.
- `PYTHONPATH=src python -m maef usage report --auto-codex --format json`: exited with the explicit missing-session-directory error; no usage totals were produced.
- `.venv/bin/python -m pytest -q tests`: **532 passed, 228 subtests passed** in 74.74 seconds. The initial standard-library discovery run (423 tests, 3 module/setup errors) was an environment dependency issue; the complete suite passed after installing the declared `contracts` extras and pytest in a repository-local `.venv`.
- Existing G7 acceptance evidence reports v0.5 local full regression and CI success for its then-final PR head. Those historical results are not substituted for this mounted main snapshot's verification.

## Final status

- Implemented and present on main: deterministic usage accounting/reporting, local discovery adapter, structured evidence/links, context routing/recovery, delegation contract, and polling/retry guidance.
- Verified in this audit: source presence and behavior boundaries; absence of local Session inputs; no measurable UIM/DataCenter baseline available.
- Not verified: claimed growth rates, current host-wide token totals, full parent/child coverage, all Desktop/TUI/Cloud usage, UIM paired outcome, and token savings.
- Host/platform limitation: MAEF cannot enforce Codex model-call frequency, hidden-context injection, host polling, or session lifecycle; those require host evidence or host capabilities.
