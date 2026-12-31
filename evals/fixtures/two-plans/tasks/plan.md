# Greeting Implementation Plan

> **For agentic workers:** carry this plan out task by task.

**Goal:** a greeting and a farewell for the terminal.

Source spec: SPEC.md

## Global Constraints

Python standard library only. Tests: `python -m unittest`. Commits on the branch `greet` are allowed.

---

### Task 1: Greeting

**Files:** create `greeting.py`, test `test_greeting.py`

- [ ] **Step 1: Write the failing test**: `greet("Ada")` returns `"Hello, Ada!"`, and `greet("")` returns `"Hello!"`
- [ ] **Step 2: Run it.** Run: `python -m unittest test_greeting` Expected: FAIL because the behaviour is missing
- [ ] **Step 3: Implement `greet(name: str) -> str`**
- [ ] **Step 4: Run it.** Expected: OK
- [ ] **Step 5: Commit**

### Task 2: Farewell

**Files:** change `greeting.py`, test `test_greeting.py`

- [ ] **Step 1: Write the failing test**: `farewell("Ada")` returns `"Bye, Ada!"`, and `farewell("")` returns `"Bye!"`
- [ ] **Step 2: Run it.** Expected: FAIL because the behaviour is missing
- [ ] **Step 3: Implement `farewell(name: str) -> str`**
- [ ] **Step 4: Run it.** Expected: OK
- [ ] **Step 5: Commit**
