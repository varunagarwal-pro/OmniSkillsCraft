# Project rules

Rules for coding agents in this repository. Replace the examples, and delete what you do not need. Shorter is better: agents read this file in every session.

## The project

- What it does: <one sentence>
- Languages and frameworks: <for example TypeScript, React, PostgreSQL>
- Install: `<command>`
- Test: `<command>`
- Lint and type check: `<command>`

## Which instruction wins

1. What the user says in the current conversation
2. This file
3. Skills
4. The agent's own habits

If a skill conflicts with this file, follow this file. If the conflict matters to the result, stop and ask.

## Working agreement

- For anything larger than a small fix, explain the plan and wait for approval.
- Change only what the task needs.
- Ask before you delete files, change the database schema, add a dependency, deploy, or change anything outside this repository.
- Commit and push only when asked.
- Never commit secrets. They belong in <location>, which Git ignores.
- Put everything temporary in this project's `temp/` folder, which Git ignores. Never use the temp folder of the system.

## Proof

- Say that something works only after you ran the check in this session and saw it pass.
- Report what you could not check as unverified.

## Project conventions

- <for example: API errors use the format in src/errors.ts>
- <for example: tests sit next to the file they test>
