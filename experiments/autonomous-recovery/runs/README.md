# Runs

`baseline/` and `maef/` each receive independent clones of every fixture. Do not reuse or reset a completed run. Preserve failed stdout/stderr files and append JSONL events. A/B clones for the same `fixture_id` must have the exact `initial_commit` from `fixture-manifest.json`.

The orchestration currently uses two separate agent contexts. Host `session_id` is recorded as UNKNOWN unless supplied by the host; agent identity is not a host Session ID.

After the runs complete, each local run repository is preserved as a Git bundle under `git-bundles/` and the source/log snapshot stays in its `baseline/` or `maef/` path. The nested `.git` directory is removed only after bundle verification so the experiment branch can track the run snapshot. `git-bundles/manifest.json` records exact initial/final commit and bundle SHA256. `independent_validate.py` rechecks archived runs by cloning their verified bundle in a temporary directory.
