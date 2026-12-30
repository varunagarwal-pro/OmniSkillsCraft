---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
---

Implement the work described by the user in the spec or tickets.

If the user passes a ticket reference, fetch it (and its spec, if any) from the issue tracker and state its title before starting. If the reference is ambiguous, ask.

Before you change behaviour, call the Skill tool with "test-driven-development".

Run typechecking regularly, single test files regularly, and the full test suite once at the end.

Once done, commit your work to the current branch.

That commit follows the safety rules of `executing-plans`: never on `main` or `master` without permission, and only if the user or the project allows commits.

Then call the Skill tool with "code-review-and-quality" to review all commits made in this session. Commit any fixes on top.
