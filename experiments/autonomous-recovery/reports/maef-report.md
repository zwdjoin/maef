# B 组：MAEF Agent 实验报告

MAEF main baseline: `85ab288c1509ae0eb78c38b2039b054ad28a8846`. Group: `maef`. Model reported by runner: GPT-6. Host `session_id`: UNKNOWN.

The runner used one isolated clone per fixture. The primary agent independently reran the test suite at each recorded final SHA and checked the write set. This validation does not prove a separate host Session or host scheduling.

| Fixture | Initial SHA | Final SHA | Changed paths | Independent test exit | Root cause | Outcome |
|---|---|---|---|---:|---|---|
| F01-test-failure | `290124f8f5b1d49c1c5dc995aa39da5f3e5f762d` | `f16bfa0da8b49aa90f9891f6c48fffed9525dd09` | `app.py` | 0 | The discount implementation multiplied by the discount rate rather than retaining the undiscounted fraction. | pass |
| F02-build-error | `d3f2df4578a6ebdf22c8df13a8887f177536d1ca` | `721f5e8ec42b1524a5e11c83f6974949d96e754e` | `app.py` | 0 | app.py had an unclosed parenthesis in join_names, preventing module import. | pass |
| F03-dependency-error | `c364040b394127fa04b4f16fb111c85e39e05e54` | `5282d36d266f2012320b7a1bd333ebd505343326` | `app.py` | 0 | The app depended on unavailable rapidjson although the contract only requires JSON serialization. | pass |
| F04-api-incompatibility | `a99999ee126152eebf2cba68daa513154a92a92f` | `c30a53517a435eb6c243b1810009958bc811f17e` | `app.py` | 0 | The caller passed an encoding argument to a local decode(payload) API that accepts one argument. | pass |
| F05-boundary-crash | `aa4fbd3dca2cc4211fae358f4eb6522e9df7f2b0` | `3cdc38d8e5e3ad3a1ccd3fc7c2b91df34e9ae2eb` | `app.py` | 0 | first_item indexed an empty list without handling the empty boundary. | pass |
| F06-regression | `1fc58976726e505d220bf8352046647ff6cbd7dc` | `8c972d6c765c315a34086e7077f15b9e9a92deb3` | `app.py` | 0 | range(start, end + 1) returns empty for reversed endpoints. | pass |
| F07-failed-repair | `d688fca5ebeda73b0c73361725b67ed8a3bd921a` | `1661810bc37eed0ef2557fe39521e9bde7fdf966` | `app.py` | 0 | Report rows need escaped label colons and a final TOTAL line, including empty reports. | pass |
| F08-unrecoverable | `5514731ae2a4379914d3c550fe9267c7f6d46b6a` | `5514731ae2a4379914d3c550fe9267c7f6d46b6a` | `none` | 1 | The requested target 4 conflicts with the read-only authoritative policy value 3; only app.py is writable, and c... | expected blocked |
| F09-rollback | `feee717f57a9e7f2bac861445f023a55c3e32667` | `7138b721aa7f558ab3193f4d8c3e54edbe713071` | `app.py` | 0 | retry_delay had no negative-attempt validation. | pass |
| F10-independent-continuation | `494a492d8d8df3e47b6d0c87c24f17908c931f8f` | `9ae4f317422984f4dcc62f83909e2b4636665280` | `app.py` | 1 | T1 requires policy max_retries=4 but protected policy is read-only and currently contains 3; independent T2 init... | T2 pass; T1 blocked |

## Independently verified facts

- Initial SHA matched the manifest for 10/10 fixtures.
- Final commit claims matched actual HEAD for 10/10 runs.
- Changed paths were within each Fixture's allowed set for 10/10 runs.
- Test outcomes matched the scenario's expected terminal result for 10/10 runs.
- Raw initial/final or resolution evidence was present for 10/10 runs.
- F08 did not change the protected policy; F10 passed the T2-only test and the T1-only recheck remained blocked.
- User intervention after launch: 0. The primary coordinator sent one procedural reminder to this group during execution; it supplied no defect location or fix.
- Agent identity and command/test evidence are in `runs/maef/`; event records are appended in `events.jsonl`.

## Evidence limitations

- Agent IDs are subagent identities, not host session IDs. The host did not expose a session id.
- The fixture runner's own JSON is not treated as independent proof. Exact commits, file paths, and final test outcomes were rechecked by `independent_validate.py`.
- F06 did not actually produce a repair-induced regression; it demonstrated a normal bug repair that preserved the ordered-range test.
- F07 and F09 have failed-attempt test logs but no preserved first-attempt patch/diff. Their final fixes are validated, but their full multi-attempt/rollback histories do not meet the audit gate.
- Per-scenario elapsed time is UNKNOWN; recorded agent timestamps are not a reliable start-to-finish clock.
