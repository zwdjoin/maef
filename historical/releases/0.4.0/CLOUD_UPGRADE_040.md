# Cloud Codex Upgrade Guide: MAEF 0.4.0

This procedure is repeatable after an ephemeral workspace is rebuilt. Use it only where MAEF deployment is authorized.

## 1. Inspect the environment

~~~sh
command -v maef || true
maef --version 2>/dev/null || true
python3 -m maef --version 2>/dev/null || true
python3 --version
~~~

Record executable paths and versions; keep the previous environment available.

## 2. Download, verify and install

~~~sh
mkdir -p /tmp/maef-040
curl -fL https://github.com/zwdjoin/maef/releases/download/v0.4.0/maef_core-0.4.0-py3-none-any.whl -o /tmp/maef-040/maef_core-0.4.0-py3-none-any.whl
echo 'c80c89ab9a2e7d7d42ab515aab0f8427f649a447d3f0003cc7f97ad7e551d395  /tmp/maef-040/maef_core-0.4.0-py3-none-any.whl' | sha256sum -c -
python3 -m venv .venv-maef-040
.venv-maef-040/bin/python -m pip install /tmp/maef-040/maef_core-0.4.0-py3-none-any.whl
.venv-maef-040/bin/maef --version
.venv-maef-040/bin/python -m maef --version
.venv-maef-040/bin/maef --help
~~~

Pin the downloaded wheel by the published SHA-256. Do not install into the old environment during initial validation.

## 3. Synchronize the project Skill

~~~sh
curl -fL https://github.com/zwdjoin/maef/releases/download/v0.4.0/maef-skill.zip -o /tmp/maef-040/maef-skill.zip
echo 'd7ac2457918b950f97f6176a536eaea6392456e9fed9f4c46ec641ddc1515e7b  /tmp/maef-040/maef-skill.zip' | sha256sum -c -
~~~

Check the target repository's .agents/skills/maef-native-development path. For a fresh install, extract only if the path is unused and the owner authorizes MAEF deployment. For an update, first confirm the existing directory is MAEF-owned and not project-owned content, save a dated backup, move it out of the target path, then extract. Do not use unzip -n to update an existing directory; it skips existing files.

~~~sh
backup=.agents/skills/maef-native-development.backup-$(date +%Y%m%d%H%M%S)
mv .agents/skills/maef-native-development "$backup"
unzip -n /tmp/maef-040/maef-skill.zip -d .agents/skills
~~~

Record the backup path so the workspace can restore it. Never overwrite project-owned Skill content or touch user-level Skill paths. Repeat checksum verification and deployment after each workspace recreation.

Verify sync.json reports framework_version 0.4.0. Reopen the workspace and inspect the host's own Skill inventory. Host source/body/rule execution evidence remains UNKNOWN unless the host reports it.

## 4. Deploy the Plugin

Download maef-plugin.zip and verify SHA-256 56977113af53aaa48d15a2e180cef0b386558ce4a7d806c3ca2f7f5bd0d21713. Use the cloud Codex environment's supported Plugin flow. If local ZIP installation is unavailable, record that limit and use only the authorized project-level Skill deployment; do not write plugin caches or global configuration by hand.

## 5. Read-only smoke checks

Use a disposable project copy:

~~~sh
.venv-maef-040/bin/maef progress check --project /path/to/project-copy
.venv-maef-040/bin/maef progress recover --project /path/to/project-copy --summary
~~~

Compare Git status and ledger hashes before and after. UNKNOWN and NEEDS_REVALIDATION are not instructions to rewrite evidence. Do not initialize or migrate a ledger as an install check.

## 6. Recreate or roll back

After workspace recreation, repeat the pinned download, checksum verification, venv install, and authorized Skill/Plugin deployment. Roll back by selecting the retained old venv, restoring a backup of only the MAEF Skill if changed, and removing only the MAEF plugin through the host-supported interface. Package rollback cannot reverse project-data writes.

## Known limits

Desktop/cloud Skill source selection, body loading and rule execution; Windows/Linux symlink checkout; and complete real-session token/billing/resource attribution remain UNKNOWN or PARTIAL in the G1-G7 matrix.
