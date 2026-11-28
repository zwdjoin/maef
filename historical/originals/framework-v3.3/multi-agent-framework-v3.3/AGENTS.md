# Codex development controls

This repository uses `.codex-multi-agent/` as a durable engineering record. Before changing application code, locate or create the relevant task with `scripts/engine.py` and keep its evidence current.

## Required behavior

- Separate facts, assumptions, open questions, and approved decisions in `requirements.md`. Do not implement while any high-impact assumption is unresolved.
- Keep the change within its recorded write scope. Explain every new module, abstraction, public interface, or dependency in `minimal-change.md`.
- Verify each new external API against a repository source, installed SDK/header, or official documentation; record both source and check in `api-evidence.md`.
- Map modified paths to affected modules and run their recorded regression commands.
- After two failed implementation/test attempts, stop and write `rca.md` before another attempt.
- Do not implement or release a high-risk change until a human approval record exists.
- Run configured build and test commands. Never claim success without their exit status and output summary recorded in `evidence.json`.

Use native Codex subagents only for independent tasks. Give each one a narrow scope and expected evidence; do not allow concurrent agents to edit the same paths.
