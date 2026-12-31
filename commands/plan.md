---
description: "Break a spec into small, ordered, verifiable tasks"
disable-model-invocation: true
---

Load the `writing-plans` skill and follow it.

$ARGUMENTS

Take the spec the user names. Otherwise use the approved spec already agreed in this conversation, the project's configured spec location or tracker, and then `SPEC.md`, `SPEC-*.md` and `spec/SPEC-*.md` in the checkout. Ignore an implemented spec unless planning a change to it. Several approved specs could be meant: ask which. None exists: say so and offer `/spec`.

Save the plan to `tasks/plan.md`, or to `tasks/plan-<feature>.md` when that file holds a different plan, with a `Source spec:` line that names the spec. Write no code. Present the plan and stop for approval.
