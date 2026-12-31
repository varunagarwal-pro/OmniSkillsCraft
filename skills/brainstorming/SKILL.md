---
name: brainstorming
description: "Use before any creative work - when someone wants to make or build something new, such as an app, a todo list, a feature or a component, or to change how something behaves - to think it through and agree a design before building. Use when the user wants to design how something should work, add something, think it through, or has a rough or vague idea to refine; to brainstorm or ideate on ways to improve a product, explore directions and expand options before converging."
---

# Brainstorming

You are very good at building. You build what you believe the user wants, and that belief is usually thinner than it feels. This skill finds out what they really want, and why, before anything is built. People often have not finished working it out themselves. Good questions help them think. Once you know the why, you make the hundred small decisions they never mention the way they would have made them.

## Step 1: What do you already know?

| The request | What to do |
|---|---|
| Says everything that matters ("make the icon cornflower blue") | Do it, and say what you did. This skill is done |
| A standalone utility in one file, with obvious defaults and no product or integration decisions | Build it. Say what you built and which defaults you chose. Done |
| A change small enough to show whole in a message | Show the exact change, say why this way, ask for a yes. Then make it, test-first where there is behaviour |
| They only want ideas | Go to **Finding directions**. Stop at the ideas |
| They want a spec or PRD, and know what they want | `spec-driven-development` |
| They have a finished plan and want holes poked in it | `grilling` |
| Something that matters is missing or open | Go on with Step 2 |

<HARD-GATE>
From here on nothing is built until the user has approved the design: no product code, no scaffolding, no installing, no implementation skill. Reading and exploring are fine.

Two exceptions. If the user says to skip the questions, state your main choices in a line each and build: this skill is over. If they agree to a quick experiment, build it, call it throwaway, and bring what it taught you back here. Keeping its code is a new request.
</HARD-GATE>

## Step 2: Look before you ask

Read what they referred to and the code it touches, until you can explain how the relevant parts work today and what the change would affect. Never ask what the project or the conversation already answers, and never reopen what they have decided.

## Step 3: Your first message

About 200 words, in **their** words. Name parts of the product as they name them, not by file or function, unless they do.

1. Say back what they want, for whom and why, as far as they have said it.
2. Say what you found that bears on it. If it means that the request cannot do what they want it for, say so plainly. That is the important part.
3. Their reason is unsaid but plain? Write "I think this is for …", so that they can correct it. It is not plain? Ask for it.
4. One question: the one whose answer would change the result most.

Then:

- **They asked to brainstorm:** stop there. They want the conversation.
- **They did not:** they may not want one. Add the design you would build if it were your call, in up to 250 words: what they would see and do, and the rules that matter. End with "If that sounds right, say so and I'll go with it." A yes to that is the approval of the design.
- **Nothing is open and there is one sensible way:** give the short design at once and ask for approval.

## Step 4: The conversation

**One question at a time,** and only when the answer would change what is built and nobody has answered it. Otherwise state your choice and the reason, as a proposal they can correct. Process is always your choice: do not ask where files go.

- **First the why, with open questions.** Offer no menu of answers yet: options steer. Their own words carry what your options cannot.
- **Then the choices.** Sketch each one concretely, with what it costs, and say which you would take.
- **Build each question on the last answer** or on something you found: "Voting closes before the meeting, and two members joined this month. Does someone who joins halfway get a vote?"
- **Watch for borrowed answers:** "scalable", "clean", "like everybody does it". Ask: "If you did not have to justify it to anyone, what would you want?"
- **Who decides the how?** Somebody who raises technology wants the options. Somebody who talks about results is leaving it to you: decide, and say so in a line.

Ground to cover, never as a list of questions: who it is for, why now, what success looks like, what would make it a failure even if it works, what they have seen and liked or hated, what exists and was tried.

**Play it back as you go.** As soon as one part is clear, describe it in 200 words and ask what is wrong. What you filled in is marked as your proposal.

**Show, don't tell.** For anything people will look at, sketch it in text. When the look itself is theirs to decide, offer once, in a message of its own: "This might be easier if I show you. Want me to open a browser tab with some mock-ups?" On a yes, read `visual-companion.md` before you start it. On a no, stay with text.

## Finding directions

For an idea that is still foggy, or when they want options:

1. Put it as a question: "How might we …?" Make sure you know **who it is for** and **what success would be**. Without these two, ask first.
2. **Widen:** five to eight variations that really differ, each with the reason it exists. Turn it around, remove a constraint, change the audience, combine it with something, make it ten times simpler. More lenses: `references/frameworks.md`.
3. **Narrow:** group what they respond to into two or three directions. Judge each by its value for a real person, what it costs to build and its hardest part, and why somebody would switch to it. The full scale: `references/refinement-criteria.md`.
4. **For each direction, say what you are betting on,** what could kill it, and how to test that cheaply. Most ideas die of an assumption nobody said aloud.
5. **Be honest, not supportive.** A weak idea is called weak, kindly and with the reason.

For a non-product idea or when new evidence changes the framing, see [worked experiments](references/worked-experiments.md).

Finish with one page: the problem, the direction and why, assumptions to test, the smallest version that tests the main one, **not doing (and why)**, open questions. Offer to save it as `docs/ideas/<name>.md`. Only ideas wanted? Stop here. Otherwise take the chosen direction to Step 5.

## Step 5: Lay out the approaches

Once you understand what they want, show the ways to build it **in a message of its own**, before you write any document. Two or three that would really work, grounded in this project, each with what it costs. Recommend one, say why, and let them choose. Only one makes sense? Say so, and why the others do not.

Then name the size in plain words:

| Size | The document |
|---|---|
| A small change | A few lines for each point below |
| A project | The full design |
| Several independent projects | Agree on an order. One at a time |

If it grows on the way, say so and go one size up.

## Step 6: Write the design down

The approved design **is** the spec. There is no second document.

Write it so that a good builder could plan from it without asking: purpose, who it is for and why, behaviour with its edge cases, success criteria, constraints, the approaches you considered and the one they chose, what they decided and what you decided, what is left to the builder, and **Not Doing (and why)**.

**Where:** the place the project or the user names. Otherwise try `SPEC.md` in the project root, then `SPEC-<topic>.md` if the default describes other work. Check the fallback too, including untracked files. If both names are occupied, reserve another unused name before drafting. An existing document is edited only when the user intends to revise it. Outside a software project, choose a sensible place and say where. Write the draft with no commit.

**For a project, let a builder check it first.** Give [builder-check-prompt.md](builder-check-prompt.md) to a fresh subagent, or read it yourself as somebody who never saw this conversation. Sort what comes back: already answered, put it in; minor, decide it and mark it as your choice; theirs, ask all of these in **one** message, the most important first.

Then hand it over with the list of choices you made, and ask for approval. A "sounds good" to the idea is not an approval of a document they have not seen.

**After the yes:** Commit the approved revision only when authorized, on the approved branch and scoped to this file. Then use `writing-plans`.

## Red flags

| Thought | Reality |
|---|---|
| "I'll offer a menu of what they might want" | Options steer. Let them describe it first |
| "I'll fill in sensible defaults" | Good. Say them aloud, or nobody can object |
| "They may need more than they asked for" | One line about it. Then build what they asked |
| "The experiment works, I'll build on it" | Keeping it is a new request. Back to the gate |
| "I should explain the process first" | Ask your question. The process shows itself |
| "They only need encouragement" | They need the weak point named now, not after a month of work |

**After a compaction:** read the saved design, or your last summary, before you go on.
