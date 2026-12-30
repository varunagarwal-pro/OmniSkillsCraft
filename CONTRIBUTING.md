# Contributing

Read `AGENTS.md` first: most files here are generated.

| You want to | Do this |
|---|---|
| Improve one of our own skills | Edit `sources/own/<name>/` |
| Add a skill | Create `sources/own/<name>/SKILL.md`, add it to a pack in `recipes/skills.toml`, describe it in `recipes/guide.toml`, and add at least three requests that must lead to it in `evals/triggers.toml`. For one of our own, also list its key abilities in `recipes/keep.toml`. First check that no existing skill does the same job |
| Change a merge | Edit its recipe, and explain in the pull request why the new choice is better, with an example task if you can |
| Take upstream changes | Follow `docs/UPSTREAM_MERGE_GUIDE.md` |
| Fix a skill from another collection | Report it to that project. Use a `[[patch]]` here only if it cannot wait |
| Correct a setup guide | Edit `docs/setup/`, and say which version of the agent you tried |

Two more files keep the merges honest, and `check.py` reads both:

- `recipes/needs.toml`: which other skills a skill or command **requires** (the installer brings them along) and which it only **suggests**. Naming a skill without declaring it fails the check.
- `recipes/contracts.toml`: what a merged skill must say, where, and what it must never say again. Add a contract with every fix of a contradiction, and never weaken one to make a change pass.

Then build, check and run the tests as `AGENTS.md` describes. After `git add`, mark new scripts as executable with `python scripts/check.py --mark-scripts`: Windows has no such mark, and Linux and macOS need it.
