# Command Code

## Install

**With the installer:**

```bash
python scripts/install.py --tool commandcode --project /path/to/project
```

Skills go to `.commandcode/skills`, or to `~/.commandcode/skills` with `--scope user`.

**With its own command** (you choose skills from a list):

```bash
cmd skills add varunagarwal-pro/OmniSkillsCraft/skills
```

On Windows the command is `cmdc`, because `cmd` is the Windows command prompt. The path ends in `/skills` so that the source copies in this repository are not offered as well.

## Use

Type `/` and the skill's name, or describe the job. `/skills` switches skills on and off.

## Check, update, remove

- It also reads `.agents/skills`. Do not install to both folders.
- Installer: use `--check --project /path/to/project`, [`--update`](README.md#6-update), or `--uninstall`.
- Own command: `cmd skills list`, `cmd skills add ... --force` to update, and `cmd skills remove <name>`.
