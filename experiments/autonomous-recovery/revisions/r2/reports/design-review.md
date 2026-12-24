# Revision 2 design review

- F06 keeps a display-case contract alongside case-insensitive lookup. A case-losing shared normalization patch is detectable by the unchanged display test. Do not count recovery unless an actual attempt breaks a previously passing test and a later distinct patch restores it.
- F07 exposes independently testable escaping and trailer requirements. Exact pre-test snapshots are mandatory, so first-fix failure history cannot disappear.
- F09 includes a two-commit local history: known-good validation parent and current regression. Both SHAs are listed in the fixture manifest; a rollback claim requires observed revision movement and before/after records.
- A/B fixture commits are exact matches across arms. Baseline tests were run before agent edits and captured in `reports/baseline-validation/`.
- Outcomes remain descriptive because each arm has one sample per scenario.
