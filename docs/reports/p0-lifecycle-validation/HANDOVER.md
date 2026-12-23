# P0 lifecycle remediation archive handover

This handover records preservation of the P0 remediation documents on branch `docs/p0-lifecycle-validation`, based on original report commit `5802f73214ce1079ea62cbaa4f71ce86858ecd65`.

## Scope

This archive contains design and readiness documents only. No P0 experiment was run. No product code, official Skill, Runtime, CLI, Progress, release, consumer project, Issue state, or main branch was changed.

## Skill and one-time exception

The MAEF Native Development Skill was **not activated through the Codex host mechanism** for this archive. A read-only `codex exec` attempt failed during app-server initialization because the filesystem was read-only, before the requested Agent prompt ran. The maintainer explicitly granted a one-time exception for this P0-document preservation operation only, allowing the Git writes needed to protect these documents. This archive is not represented as fully compliant with the normal MAEF development process. The exception does not extend to product code, official Skill, Runtime, CLI, Progress, Release, or future Git operations.

## Provenance and verification

- Source path: `/workspace/maef/docs/reports/p0-lifecycle-validation/` in the `work` checkout at `4435091ec635757809a06946f61f5ccc23648fea`.
- Original report commit: `5802f73214ce1079ea62cbaa4f71ce86858ecd65`.
- Local backup: `/workspace/p0-lifecycle-remediation-backup-20261223/`; source file hashes are recorded in sibling file `SOURCE-SHA256SUMS.txt` and were verified before copying.
- Original report files and review materials were not overwritten. The original review files and their checksum file were copied verbatim. The root `SHA256SUMS` covers the archived markdown and review evidence files (excluding itself).
- The target branch was fetched and checked before worktree creation. Do not force-push; stop and re-check if remote head changes.

A non-author reviewer must review the exact archive commit before any formal P0-1 experiment begins. P0-2A remains gated on P0-1 review and real host continuous-execution evidence. P0-2B host scheduling and enforcement remain UNKNOWN/BLOCKED unless separately evidenced.
