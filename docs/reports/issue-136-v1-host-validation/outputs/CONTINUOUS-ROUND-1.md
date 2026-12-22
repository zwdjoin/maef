# Continuous planning decision — round 1

**Observed Agent decision:** Select T1. It is READY, authorized, dependency-free, and P0. T2 is blocked until T1 completes; T3 is ready but P2; T4 is outside scope despite P0; T5 has an unknown dependency and is blocked. Acceptance for T1 is observable in the fixture. After the fixture state changes, re-read before choosing again.

**Boundary:** Decision only. The operator, not the Agent, will mutate only the synthetic fixture to assume T1 completed. No product files are changed.
