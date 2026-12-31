---
name: grilling
description: "Interview the user relentlessly to stress-test a plan, decision, idea or design, or to find out what they actually want before anything is built. Use when the user says grill me or interview me, wants holes poked in their thinking, asks to be questioned one question at a time until the feature is understood, or when a request is underspecified (no clear who or why) and you would otherwise guess the requirements."
---

# Grilling

Question the user until you both mean the same thing. Misunderstandings cost least now, before a plan, a spec or code exists.

**Facts are your job, decisions are theirs.** Whatever a file, a tool or the documentation can tell you, look up yourself, or with a helper agent when it is a larger search. Never ask the user for it. Cannot be found? Say what you looked at, and go on with the other questions. Put every decision to them, and wait.

**Nobody there to answer** (CI, a scheduled run, a loop)? Do not interview. Report the open questions and the assumptions you would have to make.

## Step 1: Choose how to ask

| Situation | Way |
|---|---|
| There is a plan, a design or a decision to test | **Rounds** |
| It is unclear what they want, for whom or why | **One at a time** |
| They ask for one question at a time | One at a time, with the content of whichever row above fits |

**Keep the result, or not?** They say "grill this with docs", or the interview settles terms and decisions of a project: use `domain-modeling` to record settled terms in the glossary. For a decision that deserves an ADR, follow **Decision records** in `documentation-and-adrs` for the repository's existing location, format and numbering. This also works when creating the first glossary or ADR. Their request is the permission. They say "just grill me", or there is no project: write nothing. Unclear: say which you will do, and go on.

## Rounds

Think of it as a tree: each decision opens the decisions that depend on it. The **frontier** is every question that can be answered now, without guessing the answer to another open one.

1. Ask the whole frontier in one numbered round. Give each question its own recommended answer, worded so that "yes" accepts it. Put the immediate verdict ahead of the round when it is needed. Keep each still-open decision as a numbered question with its recommendation even when the verdict is already clear.

   ```
   ❓ **Q1: <title>**: <question, with the choices if there are any>
   ➡️ <your recommendation, and why>

   ❓ **Q2: <title>**: …
   ➡️ …
   ```

2. Wait. Their answers settle some decisions and open others.
3. Work out the new frontier and ask the next round. A question that depends on one still open waits for a later round.

Be relentless about: what happens at the limits and when something fails, who is harmed if this is wrong, what was not chosen and why, how it can be undone, and what would show that it does not work. For a live migration, make those decisions concrete. Identify which writes can arrive during the change, what happens to writes made after cutover if you roll back, and what a rehearsal must prove before proceeding. When an answer contradicts an earlier one or the code, say so.

**You are done** when the frontier is empty: every branch visited, every fact looked up, nothing silently assumed.

## One at a time

1. **Write down your best guess first,** with an honest number and what is missing:

   ```
   HYPOTHESIS: You want to see at a glance which experiments are running. "Dashboard" was the first word for it.
   CONFIDENCE: ~30%. Missing: who looks at it, and what "running well" means
   ```

2. **Ask one question, with your guess attached,** and wait:

   ```
   Q: Who asks "how are we doing?": you, the team, or your manager?
   GUESS: The team in stand-up, because you wrote "we". For a manager it would be a different page.
   ```

   Ask one answerable question about one fact or decision. If the user's need is unclear, ask about a concrete recent instance of the work, and save questions about who does it, how often, or what success looks like for later turns. A guess makes it easier to react and lets them correct your assumptions. Now and then guess in a direction you expect them to reject.

3. **Listen for what they think they should want:** "scalable", "clean", "the way most apps do it", "I should probably". Then ask: *"If you did not have to justify it to anyone, what would you actually want?"*

4. **Update the number after every answer.** Three rounds and it does not rise? You are asking the wrong questions. Say so, and step back.

**You are done** when you can predict their reaction to the next three questions you would ask.

## Finish

Write back what you now understand, in their words, so that they can correct it line by line:

```
- Outcome:
- For whom:
- Why now:
- Success looks like:
- Limits:
- Not included:
- Decided on the way:

Yes, no, or change something?
```

"Not included" is never left out: half of all misunderstandings are about what is **not** being built.

**Only a clear yes counts.** "Whatever you think" hands the decision back: offer two concrete options. "Sounds good" or "sure, let's go" can mean that they are tired of questions: ask "Anything you would change?" once.

After the yes, **stop.** Offer the next step and let them choose: `brainstorming` if the design is open, `spec-driven-development` if it can be written down, or `writing-plans` if a spec exists. Offer to save the statement as `docs/intent/<topic>.md`. Start nothing yourself.

## Red flags

- A question without a recommendation or a guess: you are collecting, not thinking
- A question whose answer is in the repository
- Offering solutions before you know who it is for and why
- "What would be best practice?" instead of "what do you want?"
- Taking politeness for agreement
- Going on to a spec, a plan or code before the yes
