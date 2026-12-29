---
name: react-doctor
description: "Use after React changes, before committing React code, or when asked to scan or clean up a React codebase - runs the react-doctor scanner and triages what it reports."
---

# React Doctor

[react-doctor](https://github.com/millionco/react-doctor) is a third-party scanner by Million Software. It has its own licence and telemetry settings: read them before using it on private or commercial code. None of its text or code is included here.

## Workflow

1. Confirm the project uses React (`react` in `package.json`).
2. Tell the user what will be run. Pin a version instead of `@latest`, choosing one that is at least two weeks old.
3. Run it with the version you pinned: `npx react-doctor@<version> . --verbose` (check `--help` for the flag that limits the scan to changed files and the one that turns telemetry off).
4. Record the score and findings before changing anything.
5. Fix in this order: security, correctness, performance, architecture, style. One group at a time, with tests between groups.
6. Do not silence a rule to raise the score. Disable one only with a written reason the user accepts.
7. Re-run and report the before and after scores, and any finding left open.
