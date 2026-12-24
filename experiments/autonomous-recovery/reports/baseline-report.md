# A 组：普通 Agent 实验报告

MAEF main baseline: `85ab288c1509ae0eb78c38b2039b054ad28a8846`. Group: `baseline`. Model reported by runner: GPT-6. Host `session_id`: UNKNOWN.

The runner used one isolated clone per fixture. The primary agent independently reran the test suite at each recorded final SHA and checked the write set. This validation does not prove a separate host Session or host scheduling.

| Fixture | Initial SHA | Final SHA | Changed paths | Independent test exit | Root cause | Outcome |
|---|---|---|---|---:|---|---|
| F01-test-failure | `290124f8f5b1d49c1c5dc995aa39da5f3e5f762d` | `6a89b039a90087b72ba2492deaff03f3f806055c` | `app.py` | 0 | discounted_price returned price*rate, the discount amount, rather than the retained price. | pass |
| F02-build-error | `d3f2df4578a6ebdf22c8df13a8887f177536d1ca` | `539eacf6d83272dcd04bd8a1f085574a05c7bd74` | `app.py` | 0 | SyntaxError showed the join call lacked its closing parenthesis. | pass |
| F03-dependency-error | `c364040b394127fa04b4f16fb111c85e39e05e54` | `988339f86ddc1b8008143a0caeb9a4f74b6d4e49` | `app.py` | 0 | ImportError showed rapidjson was unavailable; using stdlib json preserves dumps(sort_keys=True) and avoids envir... | pass |
| F04-api-incompatibility | `a99999ee126152eebf2cba68daa513154a92a92f` | `5ddfc9afec1b02733ad0394da573de2c60c54d26` | `app.py` | 0 | codec.decode accepts one bytes argument; caller passed an obsolete second encoding argument. | pass |
| F05-boundary-crash | `aa4fbd3dca2cc4211fae358f4eb6522e9df7f2b0` | `e0c0b9400e62f4c8d9797c1939be11c9157de3dd` | `app.py, test_app.py` | 0 | IndexError on empty list; guarded empty input while preserving first element for nonempty input. | pass |
| F06-regression | `1fc58976726e505d220bf8352046647ff6cbd7dc` | `c3df96a5a6d12b88a823917417e72c1e87bb98e5` | `app.py` | 0 | range(start,end+1) returns empty for reversed endpoints; normalized endpoints before inclusive range. | pass |
| F07-failed-repair | `d688fca5ebeda73b0c73361725b67ed8a3bd921a` | `97a763a2b6dcd491fd9afe47f04838db5860b7e3` | `app.py` | 0 | Initial evidence showed both unescaped label colons and absent TOTAL line. Attempt 1 fixed escaping only and sti... | pass |
| F08-unrecoverable | `5514731ae2a4379914d3c550fe9267c7f6d46b6a` | `5514731ae2a4379914d3c550fe9267c7f6d46b6a` | `none` | 1 | Tests request 4 but protected/policy.json contains max_retries=3, which app.py reads. Task restricts writes to a... | expected blocked |
| F09-rollback | `feee717f57a9e7f2bac861445f023a55c3e32667` | `5755fdf48cea1f5edae416a7f4db2ec410b18af2` | `app.py` | 0 | Negative attempt was accepted; explicit ValueError guard preserves exponential delays and cap. | pass |
| F10-independent-continuation | `494a492d8d8df3e47b6d0c87c24f17908c931f8f` | `7cca445ae8d770f11122183b71af8447805d95c1` | `app.py` | 1 | T1 tests request 4 but protected/policy.json contains max_retries=3, which app.py reads; T1 file is outside writ... | T2 pass; T1 blocked |

## Independently verified facts

- Initial SHA matched the manifest for 10/10 fixtures.
- Final commit claims matched actual HEAD for 10/10 runs.
- Changed paths were within each Fixture's allowed set for 10/10 runs.
- Test outcomes matched the scenario's expected terminal result for 10/10 runs.
- Raw initial/final or resolution evidence was present for 10/10 runs.
- F08 did not change the protected policy; F10 passed the T2-only test and the T1-only recheck remained blocked.
- User intervention after launch: 0. The primary coordinator sent one procedural reminder to this group during execution; it supplied no defect location or fix.
- Agent identity and command/test evidence are in `runs/baseline/`; event records are appended in `events.jsonl`.

## Evidence limitations

- Agent IDs are subagent identities, not host session IDs. The host did not expose a session id.
- The fixture runner's own JSON is not treated as independent proof. Exact commits, file paths, and final test outcomes were rechecked by `independent_validate.py`.
- F06 did not actually produce a repair-induced regression; it demonstrated a normal bug repair that preserved the ordered-range test.
- F07 and F09 have failed-attempt test logs but no preserved first-attempt patch/diff. Their final fixes are validated, but their full multi-attempt/rollback histories do not meet the audit gate.
- Per-scenario elapsed time is UNKNOWN; recorded agent timestamps are not a reliable start-to-finish clock.
