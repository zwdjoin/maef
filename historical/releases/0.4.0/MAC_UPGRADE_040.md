# Mac Codex Upgrade Guide: MAEF 0.4.0

Run this only in a repository where MAEF deployment is authorized. Keep the old CLI environment intact.

## 1. Check the current CLI

~~~sh
command -v maef || true
maef --version 2>/dev/null || true
python3 -m maef --version 2>/dev/null || true
~~~

Record executable paths and versions.

## 2. Download and verify the wheel

~~~sh
mkdir -p /private/tmp/maef-040
curl -fL https://github.com/zwdjoin/maef/releases/download/v0.4.0/maef_core-0.4.0-py3-none-any.whl -o /private/tmp/maef-040/maef_core-0.4.0-py3-none-any.whl
echo 'c80c89ab9a2e7d7d42ab515aab0f8427f649a447d3f0003cc7f97ad7e551d395  /private/tmp/maef-040/maef_core-0.4.0-py3-none-any.whl' | shasum -a 256 -c -
~~~

## 3. Install in an isolated venv

~~~sh
python3 -m venv "$HOME/.venvs/maef-0.4.0"
"$HOME/.venvs/maef-0.4.0/bin/python" -m pip install /private/tmp/maef-040/maef_core-0.4.0-py3-none-any.whl
"$HOME/.venvs/maef-0.4.0/bin/maef" --version
"$HOME/.venvs/maef-0.4.0/bin/python" -m maef --version
"$HOME/.venvs/maef-0.4.0/bin/maef" --help
~~~

Both version commands should report 0.4.0. Contracts dependencies are optional; install them only if you need schema contract validation.

## 4. Deploy the project-level Native Skill

~~~sh
curl -fL https://github.com/zwdjoin/maef/releases/download/v0.4.0/maef-skill.zip -o /private/tmp/maef-040/maef-skill.zip
echo 'd7ac2457918b950f97f6176a536eaea6392456e9fed9f4c46ec641ddc1515e7b  /private/tmp/maef-040/maef-skill.zip' | shasum -a 256 -c -
~~~

Inspect .agents/skills/maef-native-development first. If unused and the project owner authorizes MAEF deployment, install:

~~~sh
mkdir -p .agents/skills
unzip -n /private/tmp/maef-040/maef-skill.zip -d .agents/skills
~~~

For a fresh install, use the unzip -n command above. For an update, first confirm the existing exact directory is the MAEF Skill and is not project-owned content; preserve it with a dated backup, move it out of the target path, then extract the new archive. Do not use unzip -n as an update command because it deliberately leaves existing files unchanged.

~~~sh
backup=.agents/skills/maef-native-development.backup-$(date +%Y%m%d%H%M%S)
mv .agents/skills/maef-native-development "$backup"
unzip -n /private/tmp/maef-040/maef-skill.zip -d .agents/skills
~~~

Record the backup path. To roll back, move the new MAEF directory aside and move the backup directory back to .agents/skills/maef-native-development. Preserve all unrelated and project-owned Skills. Verify sync.json reports framework_version 0.4.0, reopen the project in Codex Desktop, and rely only on host-reported discovery/loading evidence. File presence alone does not prove body loading or rule execution; those remain UNKNOWN.

The wheel installs a Skill copy under <venv>/share/maef/skills/maef-native-development; this does not register a project Skill automatically.

## 5. Deploy the Plugin

Download maef-plugin.zip and verify SHA-256 56977113af53aaa48d15a2e180cef0b386558ce4a7d806c3ca2f7f5bd0d21713. Import it only using the host-supported Plugin installation flow. Do not copy files into a plugin cache or edit global configuration manually. Confirm metadata identifies MAEF 0.4.0 and merge commit 064e652f9351d9fd5165c38b4c9e9bd161bbb9fd.

## 6. Smoke check and rollback

Run read-only checks on a disposable project copy:

~~~sh
"$HOME/.venvs/maef-0.4.0/bin/maef" progress check --project /path/to/project-copy
"$HOME/.venvs/maef-0.4.0/bin/maef" progress recover --project /path/to/project-copy --summary
~~~

Keep the prior venv and project backup. Roll back by selecting the prior venv again, restoring the backup of only the MAEF Skill if changed, and removing only the MAEF plugin through the host-supported interface. Downgrading the CLI does not undo project writes.

## Known host limits

Windows/Linux symlink behavior and Desktop source selection/body loading/rule execution remain unverified. Do not infer successful host loading from an archive checksum or path alone.
