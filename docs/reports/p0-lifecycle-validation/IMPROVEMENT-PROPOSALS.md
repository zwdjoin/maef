# Improvement proposals

These are evidence-driven candidates for review, not implementation authorization.

1. **Make recovery freshness evidence explicit.** A recovery result should report the exact source revision and timestamp/hash of each status entry, and identify stale or missing current summaries distinctly from historical differences. Validate against a deliberately stale PROJECT_STATUS case and a squash/merge case.
2. **Capture runtime provenance with every behavioral experiment.** Record source commit, installed package version/hash, Skill version/hash, host/runtime identity, model where exposed, and whether evidence is fixture, CLI, live agent, or runtime-enforced. If unavailable, store UNKNOWN.
3. **Prototype a real-agent authorization/continuation evaluation.** Use a disposable project with authoritative goal/task/authorization records and a revocation event. Observe across fresh sessions whether the agent stops revoked work and proceeds with unrelated eligible work. Do not build a scheduler or treat policy text as an enforcement mechanism.

Skill/rule changes could clarify restoration and decision steps, but cannot prove that a host loaded those rules or force an immediate stop. Deterministic CLI checks can report refs, task dependencies and evidence applicability. Host Runtime is required only if the desired guarantee is hard prevention of writes after revocation or guaranteed background continuation; both are currently UNKNOWN and need separate scope and approval.

