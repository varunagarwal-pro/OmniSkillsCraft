---
name: writing-skills
description: "Write, improve or test a SKILL.md: turn a workflow or a lesson into instructions that agents follow, find out why one never triggers or is ignored, and prove that it works before sharing it. Also use to write or tighten AGENTS.md, CLAUDE.md or other instructions that agents read."
---

# Writing Skills

A skill is a document that changes what an agent does. Whether it does so can only be seen by watching an agent, so it is written like code: the failing test first.

```
NO SKILL WITHOUT A FAILING TEST FIRST
```

If you have not seen an agent go wrong **without** the skill, you do not know whether it teaches the right thing. This holds for new skills and for every change of behaviour in an old one. A corrected typo or link needs no test.

**You write another text for agents** (`AGENTS.md`, `CLAUDE.md`, a prompt)? Go to **Write the text**, and keep only what an agent gets wrong without it.

## Step 1: Should it be a skill?

**Yes:** a method that you did not find obvious, that is needed again, and in more than one project.
**No:** a one-time solution, something well documented elsewhere, a rule of one project (rules file), or anything a linter or a hook can enforce. Automate that.

**An existing skill misbehaves?** Find out which it is:

| Sign | Cause | Go to |
|---|---|---|
| It never starts | The description does not contain the words people use | **The description** |
| It starts for the wrong things | Too broad, or like a neighbour | **The description** |
| It starts and is ignored in places | Contradictions, too long, or no clear end to a step | **Write the text** |
| It is ignored under pressure | It pleads where it must forbid | Step 3 |

## Step 2: RED. Watch an agent fail

1. Write two or three realistic tasks in which the failure happens. For a rule that is broken under pressure, combine three kinds: time, authority, effort already spent, tiredness.
2. Give each to a **fresh** agent **without** the skill. Note word for word what it does and how it justifies it.
3. **It does not fail?** Then there is nothing to teach. Stop.

| The skill is | Test whether an agent |
|---|---|
| A rule | keeps it under the heaviest pressure |
| A method | applies it to a new case, and notices when something is missing |
| A way of thinking | sees when it fits, and when it does **not** |
| A reference | finds the right place and uses it correctly |

How to build such tests: [references/testing-skills-with-subagents.md](references/testing-skills-with-subagents.md).

Run each case in a fresh standalone session through an authorized CLI or API when available. A single-shot helper with an empty context also works. Feed both routes the same fixture and permissions, without the author's discussion. **Without any authorized fresh context**, use the reported failure as the failing case, say plainly that the change is untested, and give the user the requests to try in new sessions and what to look for in each.

## Step 3: GREEN. The least that cures it

For a false trigger, put the near-miss explicitly in the trigger description as an excluded intent. Name the broader excluded intent when the same distinction also covers nearby requests. For example, spelling and punctuation repairs fall under copy edits to existing text. Keep the trigger about the requested operation and include a role only if it changes eligibility. Supply a positive and a close negative example that differ only in the operation. If the request limits the edit to the trigger, preserve the skill body and check that only the description changed.

**Choose the form by the failure.** The wrong form makes it worse.

| It failed because it | Write | Not |
|---|---|---|
| knows the rule and breaks it | A prohibition, a table of its excuses with answers, signs to stop at. Read [references/bulletproofing.md](references/bulletproofing.md) | "Prefer", "consider" |
| produced the wrong shape (too long, the result buried) | What the result **is**: its parts, in order | A list of "don'ts" |
| forgot a part | A field for it in the template it fills in | A reminder beside it |
| should act differently by situation | "If <something that can be seen>, then …" | A rule with exceptions attached |

A rule with a loophole ("unless it matters") is no rule. A real exception is a case of its own, with a sign that can be seen.

Run the same tasks **with** the skill. Then write only what these failures need, nothing for cases you imagine.

**Test the wording cheaply first:** one short task, a fresh agent each time, five times or more for each version, and always a version without the text. Read every result yourself; counting words misleads. If five runs give five different results, the wording does not bind.

## Step 4: REFACTOR. Close the gaps

It found a new excuse? Answer it, and test again. Then shorten, and test after each cut, until every sentence is needed.

**Finish one skill before you begin the next.** Untested skills in stock are untested code.

## The description

It is all that an agent sees before it decides, and it costs space in every session.

- **When, not how.** An agent that finds a summary of the method there follows the summary and never opens the skill.
- Say what it is for and then "Use when …", with the situations, signs and words that people really use. Third person. At most 1,024 characters.
- One trigger for each distinct case, not five words for one.
- A neighbour does something similar? Name the border: "For X use `other-skill`."

Structure, names and size: [references/discovery.md](references/discovery.md). Should it start by itself, or only when somebody names it? [references/skill-mechanics.md](references/skill-mechanics.md).

## Write the text

Read [references/writing-the-text.md](references/writing-the-text.md) when you write more than a few lines. The core:

- **In the order of the work.** Steps first; what is needed in every run stands in the step that needs it. What only some runs need goes to a file, behind a line that says exactly when to open it. Weak lines ("see also") are not followed.
- **Each rule once,** in one place. Two versions of a rule are a contradiction that only waits for a change. Never put a correcting list on top of an old text: change the text.
- **Every step has an end that can be checked:** "every changed model is listed", not "understand the models".
- **Say what to do.** "Write one-line comments" works better than a ban, which puts the banned thing into view. Prohibitions are for hard limits.
- **Use words the model knows** (tracer bullet, red, frontier) and use them the same way everywhere.
- **Delete what changes nothing.** Would the agent do it anyway? Then the sentence costs and does nothing. Do not copy what one command can look up.
- **One excellent example,** complete and real. Not the same in five languages, not a form to fill in, not the story of how you found it.

## The folder

```
skill-name/
  SKILL.md           required: name, description, the method
  references/        what only some runs need
  scripts/           tools that run, instead of code to copy
```

- The name has lower-case letters, digits and hyphens, at most 64 characters, the same as the folder.
- Keep `SKILL.md` under 20,000 bytes: Claude Code cuts longer ones after a compaction. If what matters stands at the end, it is lost.
- Call scripts through their interpreter (`bash scripts/x.sh`): some installers drop the executable bit.
- A diagram only where a decision is hard to see in text: [references/flowcharts.md](references/flowcharts.md).

**Where:** in the project (`.claude/skills/`, `.agents/skills/`) when only it needs the skill, otherwise in your home folder (`~/.claude/skills/`; `~/.agents/skills/` is read by several apps). Keep it in version control. Anthropic's own guidance: [references/anthropic-best-practices.md](references/anthropic-best-practices.md).

## Check

- [ ] I saw an agent fail without it, and the same task succeed with it
- [ ] For a rule: it holds under three pressures at once, and its excuses are answered
- [ ] The description says when, in the words people use, and not how
- [ ] No rule stands twice, and none contradicts another
- [ ] Every step ends with something that can be checked
- [ ] Every file is named by a line that says when to open it
- [ ] Under 20,000 bytes, and nothing is left that changes nothing

## Excuses

| Excuse | Reality |
|---|---|
| "It is obviously clear" | To you. Watch somebody else use it |
| "It is only a reference" | Then test whether the right place is found |
| "Testing is too much work" | Less than finding out why it is ignored later |
| "I read it through carefully" | Reading is not using |
| "I'll test when problems appear" | Nobody reports a skill that silently did not start |
