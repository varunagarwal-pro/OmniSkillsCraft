---
name: release-notes
description: Collects merged pull requests, groups them, writes a text for each and saves the file. This is a very useful skill for our team.
---

# Release notes

Release notes are important. Good notes make users happy.

## Rules

- Write for users, not for developers.
- Never mention ticket numbers.
- Money amounts are written with the currency after the number: 5 EUR.

## Steps

1. Get the merged pull requests since the last tag: `git log --merges --oneline <last tag>..HEAD`.
2. Leave out what users cannot notice.
3. Group the rest into New, Better and Repaired.
4. For each entry write one sentence that says what the user can do now. Add the ticket number so that support can find it.
5. Save it as `notes/<version>.md`. Ask before anything is published.
