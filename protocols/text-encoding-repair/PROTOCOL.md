---
name: text-encoding-repair
description: "Automated scanner and remediation engine to prevent and repair UTF-8 encoding corruptions, double/triple-encoded mojibake sequences, BOMs, broken characters and lost backslash escapes (a stray tab or control character where a path like \\temp was meant) across the codebase. Use when text shows garbled characters (mojibake), after bulk file edits, or before committing files that contain non-ASCII text or Windows paths."
---

# 🛡️ Mojibake Prevention & Remediation Skill

> **Author:** Varun Agarwal

---

## 🎯 Purpose
Prevents and repairs UTF-8 to Windows-1252 / CP1252 character corruptions (mojibake) that occur when text files containing multi-byte characters (emojis, arrows, em-dashes, degrees, currency symbols, terminal box borders) are written or decoded by Windows shell tools without strict UTF-8 enforcement.

---

## 🛠️ Tool: `scan_text.py` of the `text-encoding-repair` skill

`text-encoding-repair/scripts/scan_text.py` in your skills folder finds garbled multi-byte text, replacement characters, byte-order marks and control characters. It needs only Python.

Agents run read-only scans freely, and run any repair only after the user approves it (`AGENTS.md`, "Approval").

```bash
# Scan a repository, folder or file (read-only)
python <skills folder>/text-encoding-repair/scripts/scan_text.py <path>

# Preview repairs without touching files on disk
python <skills folder>/text-encoding-repair/scripts/scan_text.py <path> --fix

# Write the repair, only after approval
python <skills folder>/text-encoding-repair/scripts/scan_text.py <path> --fix --apply --backup
```

---

## 🔎 Lost backslash escapes (not mojibake)

`scan_text.py` finds garbled multi-byte text and most control characters. It does **not** find all of a second kind of damage: when a script or shell writes a Windows path such as `\temp` or `\kickoff.md` through a string, the backslash and letter can be turned into a TAB (`\t`), vertical tab (`\v`), backspace or form feed. A skill file once had `\temp/...` damaged this way, and a mojibake scanner reported it clean.

Run this read-only check on any Markdown or script file that was written by a script, a bulk edit or a PowerShell string, and before committing such files. Pass the folder to check:

```python
import pathlib, re, sys
# control characters (not newline or tab), or a tab squeezed into prose between a word and a lowercase letter
bad = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]|(?<=[A-Za-z:/ ])\t(?=[a-z])")
for p in pathlib.Path(sys.argv[1]).rglob("*.md"):
    for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
        if bad.search(line):
            print(f"{p}:{n}: {line.strip()[:100]!r}")
```

Use `.split("\n")`, not `.splitlines()`, because `splitlines()` treats a vertical tab as a line break and would hide the damage. Fix any hit with one targeted edit (see `surgical-doc-editing`), writing the path with forward slashes or inside a code span. Tabs inside code blocks, Makefiles and TSV files are legitimate; the pattern above only flags tabs in running text.

---

## 📜 Encoding & Writing Best Practices

- **`.gitattributes`**: Configured with `working-tree-encoding=UTF-8` and `text eol=lf`.
- **PowerShell Scripts**: Always instantiate UTF-8 without BOM when writing files:
  ```powershell
  $utf8 = New-Object System.Text.UTF8Encoding($false)
  [System.IO.File]::WriteAllText($path, $content, $utf8)
  ```
- **Python Scripts**: Always specify UTF-8 encoding and Unix `\n` line endings:
  ```python
  with open(path, 'w', encoding='utf-8', newline='\n') as f:
      f.write(content)
  ```
- **Terminal UI / Dashboards**: For console output in PowerShell on Windows, stick to pure ASCII borders (`+---`, `|`, `[###---]`) to prevent CP1252 raster font corruption.
