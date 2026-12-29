# Tasks template

Copy from the line below into `Tasks.md`.

---

# Tasks: <project>

**Legend:** ✅ done | 🔄 in progress | ⬜ pending | 🚫 blocked | 📝 note

## 1. <Section>

📝 Proposed: awaiting approval

| ID / Status | Task and acceptance criteria | Depends on | Check | Code changed | Verified |
|---|---|---|---|---|---|
| 1.1 ⬜ | Sign-in rejects an expired token with status 401 | — | `pytest tests/test_auth.py` | ⬜ | ⬜ |
| 1.2 ⬜ | The user sees a message and a link to sign in again | 1.1 | `npm test -- signin` | ⬜ | ⬜ |

- 📝 Notes go here: blockers, results, approved changes

---

## How the columns move

1. "Code changed" goes from ⬜ to 🔄 to ✅.
2. "Verified" goes from ⬜ to 🔄 to ✅, and only after "Code changed" is ✅ and the check passed.
3. "ID / Status" becomes ✅ when both are ✅. Use 🚫 with a note when the task is blocked.

## An approved change, as a note

- 📝 2026-01-15, approved by the user: 1.2 changed from "The user sees a message" to "The user sees a message and a link to sign in again".
