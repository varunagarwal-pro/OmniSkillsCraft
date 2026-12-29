# Your AGENTS.md and these skills

## What each one is for

| | `AGENTS.md` | A skill |
|---|---|---|
| Says | What is true for this project, and what is allowed | How to do one kind of job well |
| Loaded | In every session | Only when the job matches |
| Written by | You | This collection |
| Example | "Ask before you deploy", "Tests run with `pytest`" | The steps of test-driven development |

## Which one wins

1. What you say in the conversation
2. Your `AGENTS.md`, `CLAUDE.md` or `GEMINI.md`
3. Skills

The router skill `using-agent-skills` states this too. If a rule of yours differs from a skill, your rule applies. To make that certain for something important, name the case in your file:

```markdown
## Skills

- These rules overrule every skill. If a skill conflicts with them, stop and ask me.
- Run tests and commit once at the end of a phase, not after each task.
```

That last rule also exists as a ready-made option that rewrites the affected skills: `--profile phase-cadence`.

## What the installer does with it

- An existing `AGENTS.md`, `CLAUDE.md` or `GEMINI.md` is **never** changed, moved or deleted, not even with `--force` or `--uninstall`.
- `--agents-md` creates a starter file from [`templates/AGENTS.md`](../../templates/AGENTS.md) only when there is none.
- The `AGENTS.md` in the root of this repository is for people who work **on** OmniSkillsCraft. Do not copy it into your project.

## If your file names old skills

A rule that names a skill you no longer have does nothing. The [guide](../../SKILLS_GUIDE.md#old-names) lists the original names and the skills that replaced them. Names are best left out of `AGENTS.md`: the agent chooses skills by their descriptions.

## Private skills

Keep skills with private details in a folder of their own and install them together with these:

```bash
python scripts/install.py --tool claude --project /path/to/project --private /path/to/my-skills
```

They are copied into your project and are not part of this repository.

## Keep it short

Your file is loaded in every session, so every line costs attention. Move long procedures into a skill (see `writing-skills`), and keep only rules that always apply.
