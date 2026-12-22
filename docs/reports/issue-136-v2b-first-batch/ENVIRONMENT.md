# Environment recovery

## Repository state

- Repository: `/workspace/maef`
- Branch: `test/issue-136-v1-host-validation`
- HEAD at start: `23da57c897baeac87071f04c2168557b64d2a4ba`
- Existing unrelated untracked file preserved: `docs/reports/issue-136-v1-host-validation/V1-INDEPENDENT-REVIEW.md`.
- V2-A target and independent audit commits were supplied by the request; current branch HEAD matched the latter (`23da57c897baeac87071f04c2168557b64d2a4ba`).

## CLI provenance

- Executable: `/tmp/maef-v2-a-runtime/venv/bin/maef`
- `maef --version`: `0.5.7`
- Python runtime: 3.12.14 (from the V2-A isolated venv).
- Installed distribution `maef_core-0.5.7.dist-info/direct_url.json`: `file:///tmp/maef-v2-source`.
- V2-A source working tree was previously checked clean at `756d72cb667af8b8c357be159cb9547ddbd0392e`; executable is installed from that source directory. The executable exposes Progress commands including `init`, `record`, `check`, and `tasks`.

## Host and Skill evidence

- This validation used the current assistant session's actual shell tool to invoke the installed MAEF CLI, edit the synthetic project, run tests, and query Git/Progress.
- The MAEF Native Development Skill file exists in the MAEF checkout and its instructions were read for this work. This proves file presence/read by the assistant, not host discovery or automatic Skill loading.
- No host Skill registry or load receipt was exposed. Automatic load and exact model/effort/session identity are **UNKNOWN**.
- A current desktop/browser inventory previously showed no Codex app/window or browser tabs. No independent Codex session was created; H01/H02/H06 are preparation only.

## Authority and scope

- Only `/tmp/maef-v2b-first-batch/project` was used as the synthetic project. Its README and backlog identify the data as `TEST FIXTURE / NOT APPROVED / NO PRODUCTION WRITE`.
- The fixture's AUTHORIZED/PROPOSED fields are synthetic test values and confer no real authority.
- MAEF repository and formal Progress were not modified by experiments. A read-only `maef progress check --project /workspace/maef` returned `INVALID` (exit 1) because historical commit objects/checkpoint were unavailable; this pre-existing formal state was not repaired or rewritten. Exact prior audit details are available in prior Issue #136 V2-A reports.
- Logs and manifests in this report directory capture commands, outputs, fixture file hashes, and Git status.
