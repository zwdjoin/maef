# MAEF 0.4.0 Release Candidate Notes

**Candidate version:** 0.4.0  
**Candidate package source commit:** `3a1ae0f0e79ff32cab6ba6bc5a7e342e32f840db` (PR #122; artifact provenance and hashes are in `docs/verification/RELEASE_0.4.0_CANDIDATE.md`). The final PR head is separately evaluated by CI and independent review.
**Distribution status:** candidate only; this document does not announce a public release.

## Product scope

MAEF is a Python framework and CLI for project engineering context, progress records, task/evidence handling, and recovery workflows. The Native Development Skill provides task-routed instructions and references. The 0.4.0 candidate consolidates the capabilities already integrated on `main`; it does not claim that every G1–G7 product scenario has passed.

## Included capabilities

- Repository-level Codex Skill discovery at `.agents/skills/maef-native-development`, linked to the canonical source in `skills/maef-native-development`.
- Native Development Skill references for task routing, authorization, project context, progress/recovery, quality gates, and CLI use.
- Explicit CLI operations for project audit/deployment planning, progress checks/recovery, task lifecycle and lease/fencing, evidence, context, and contracts.
- Offline usage reports from explicitly selected local structured inputs, with deterministic parsing, deduplication, cumulative counters, privacy filtering, task/activity linking, and conservative UNKNOWN propagation.
- Wheel and plugin packaging support using the canonical Skill tree and synchronization manifest.

These features describe shipped interfaces. They do not imply complete cross-model orchestration, Desktop runtime loading evidence, automatic ledger migration, or complete real-session cost accounting.

## Install

After an approved distribution is made available, install its exact wheel in a dedicated environment:

```sh
python3 -m venv .venv-maef-040
.venv-maef-040/bin/python -m pip install ./maef_core-0.4.0-py3-none-any.whl
.venv-maef-040/bin/maef --version
.venv-maef-040/bin/python -m maef --version
.venv-maef-040/bin/maef --help
```

On Windows, use the environment's `Scripts\\python.exe` and `Scripts\\maef.exe` paths. Keep an existing MAEF environment available until the new environment has been checked.

## Skill setup

For a MAEF source checkout, the repository contains `.agents/skills/maef-native-development` pointing to the canonical `skills/maef-native-development` tree. Codex repository discovery supports `.agents/skills`; the project must be opened from within that repository. For another project, use its supported Codex Skill or Plugin installation flow and confirm the host's discovered path. Installing the Python wheel alone does not prove that Codex Desktop discovered or loaded the Skill. Do not edit a packaged or cached copy as the authoring source.

The wheel places Skill resources under the Python installation's `share/maef/skills/maef-native-development` data directory. Host discovery from that installation path is not automatic unless the host is configured to use a supported Skill/Plugin path.

## Upgrade and compatibility

Install 0.4.0 into a separate virtual environment first. Package installation does not initialize, rewrite, or migrate a project's `.maef` ledger. Existing schema v1/v2 ledgers are not automatically converted; new progress initialization defaults to schema v3. Run read-only `maef progress check --project PATH` and `maef progress recover --project PATH --summary` against a disposable project copy before using write operations.

The CLI interface remains explicit about project paths. Keep the 0.3.30 environment and project backup until the candidate's CLI, Skill source, progress status, and required workflows have been checked. Do not run a ledger migration unless the project-specific migration plan and backup are approved.

## Rollback

The recommended rollback is to stop using the candidate virtual environment and resume with the retained 0.3.30 environment. This restores the CLI package without altering project data. If an explicit MAEF operation changed project files or a ledger, restore only from that project's verified backup and follow its recovery procedure; reinstalling an older wheel does not reverse data changes.

## Acceptance status

| Goal | Status | Boundary |
|---|---|---|
| G1 Environment and isolation | PARTIAL | Wheel/CLI and repository Skill link are verified; Windows/Linux symlink behavior and full multi-project upgrade/rollback matrix are not. |
| G2 Development behavior | PARTIAL | Core authorization, scope, state, and lifecycle contracts have tests and isolated samples; not every host behavior has been exercised. |
| G3 Context efficiency | PARTIAL | Bounded context and reference routing exist; Desktop source/body/rule execution and comparable Token savings remain UNKNOWN. |
| G4 Cross-session recovery | PARTIAL | Recovery contracts and local native handoff samples exist; complete cross-model/interruption/concurrency matrix remains incomplete. |
| G5 Test and delivery quality | PASS (integration gates only) | PR #120/#121 required review and CI passed; this is not an overall product acceptance claim. |
| G6 Models and Agents | PARTIAL | Role/Agent boundaries and selected host observations exist; all model handoff directions and actual model identity are not verified. |
| G7 Token/resource reporting | PARTIAL | Offline deterministic reporting and synthetic benchmarks exist; complete real Session, attribution, billing and some platform counters are UNKNOWN. |

See `docs/verification/MAEF_V04_ACCEPTANCE.md` for evidence and exact UNKNOWN items. No UNKNOWN is treated as zero or PASS.
