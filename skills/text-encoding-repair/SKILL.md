---
name: text-encoding-repair
description: "Finds and fixes damaged text files, for example Markdown: garbled characters (mojibake, such as Ã¼ for ü), replacement characters, byte-order marks, stray control characters and lost backslashes. Use when accents, quotes, dashes or emoji look garbled, when a build fails on the first character of a file, after a bulk edit or PowerShell rewrite, or before committing files with non-English text."
---

# Text Encoding Repair

## Overview

Garbled text usually means that correct bytes were read with the wrong encoding and saved again. That can often be reversed exactly. Replacement characters cannot: the original is gone and must come from Git or a backup.

## When to Use

- Text shows sequences that begin with an accented A or a similar odd letter where a dash, quote or emoji should be
- A script or build fails on an invisible character
- Checking files after a bulk edit

**When NOT to use:** converting a project from an old encoding on purpose. That is a migration and needs its own plan.

## The Process

### Step 1: Check the file, not the screen

A terminal can display good text badly. Scan the bytes:

```bash
python scripts/scan_text.py <file or folder>
```

The script changes nothing. It reports:

| Finding | Meaning | Repair |
|---|---|---|
| `mojibake` | UTF-8 read as Windows-1252 and saved again | Usually exact |
| `bom` | A byte-order mark at the start | Exact |
| `control` | A control character, often from a path such as `\build` whose backslash was interpreted | By hand |
| `tab` | In a Markdown or text file: a tab in the middle of a sentence, often from a path such as `\temp` | By hand |
| `replacement` | U+FFFD. The original character is lost | From Git or a backup |
| `not-utf8` | The file uses another encoding | Find out which, then convert |
| `uncertain` | Damaged, or correct text that looks the same, such as an accented letter before a closing quote. The script cannot tell | Read the line. If it is damaged, add `--uncertain` for that file and check the preview |

Some findings are intentional, for example a document about mojibake. Look before repairing.

For a script or a CI job, add `--json`: it prints one report with the number of files checked, every finding (file, line, kind, text) and the number of uncertain lines. The exit code is the same.

### Step 2: Find the cause

Look at the history: `git log -p -- <file>`. If one commit did the damage, restoring the earlier text and repeating the wanted edit is safer than repairing. Identify the tool that did it, or it will happen again.

### Step 3: Preview the repair

```bash
python scripts/scan_text.py <file> --fix
```

This prints each line before and after, and still writes nothing. Show the preview to the user.

### Step 4: Apply it

```bash
python scripts/scan_text.py <file> --fix --apply
```

This overwrites the file. If it is not committed in Git, add `--backup` to keep the old one beside it, ending in `.bak`.

Only `mojibake` and `bom` are repaired. Correct lost backslashes with a normal edit, and restore lost characters from an earlier version.

### Step 5: Prevent it

- Give an explicit encoding in every script that reads or writes text (see `reliable-scripting`).
- Do not rewrite files with Windows PowerShell's `Set-Content` or `>` without choosing the encoding.
- Add `* text=auto` to `.gitattributes`, and `charset = utf-8` to `.editorconfig`.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "It only looks wrong in the terminal" | Perhaps. Scan the file to find out. |
| "I'll replace the odd characters by hand" | Each has several garbled forms. Reverse the damage instead. |
| "The scan is clean, so the file is fine" | It cannot find a wrong but valid character. Read the diff too. |

## Red Flags

- A whole file rewritten to correct a few characters
- A repair applied to a folder without reading the preview
- Question marks or U+FFFD where letters used to be, accepted as repaired

## Verification

- [ ] A second scan reports nothing, or only findings known to be intentional
- [ ] The diff changes only damaged characters
- [ ] Lost characters were restored from a real source, not guessed
- [ ] The tool that caused the damage was identified
