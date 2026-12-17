# Local real-development sample evidence

Candidate base: `b82b12a619acffc1e0ef2bfcd8c0c4c5927bf453`. Disposable sample only; no MAEF package feature or consumer update. Test logs are the sample's own output, not raw Session transcripts.

Reproduce functional artifact from this MAEF checkout (choose a new empty directory, do not overwrite existing work):

```sh
mkdir /private/tmp/maef-reorder-replay
cp -R examples/native_inventory /private/tmp/maef-reorder-replay/sample
cd /private/tmp/maef-reorder-replay
git init -b codex/reorder-replay
git apply /ABSOLUTE/MAEF/docs/verification/evidence/v04-local-native-rd/reorder.patch
PYTHONPATH=sample PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3.11 -m unittest discover -s sample/tests -v
PYTHONPATH=sample /opt/homebrew/bin/python3.11 -m inventory --data /private/tmp/reorder-demo.json add PEN --name 钢笔 --quantity 3
PYTHONPATH=sample /opt/homebrew/bin/python3.11 -m inventory --data /private/tmp/reorder-demo.json reorder --target 5
```

Expected advice contains PEN quantity=3, needed=2. Use a new demo data path; do not overwrite existing inventory. Original sample interfaces and store/server remain unchanged.

`usage-summary.json` keeps root and recovery worker separate. Existing usage CLI computed each single-stream cumulative delta. Child's final native cumulative snapshot is distinct from the CLI delta after its first baseline. These are two views of one child stream, never additive. Root/child inclusion remains unknown: do not sum. Root measurement ends before final reporting/push. Credits/settlement and exact response model attribution unknown.

Skill discovery diagnostic used CLI 0.166.0 and project alias r5; runtime explicit loading used native host 0.178.0-alpha.5. These are separate observations, not successful automatic loading in one CLI run. TASK/HANDOVER record controlled pause, not abrupt crash recovery.
