#!/usr/bin/env python3
"""Find damaged text in files. Reports only, unless --fix --apply is given.

    python scan_text.py docs                 # report
    python scan_text.py notes.md --fix       # preview the repair
    python scan_text.py notes.md --fix --apply
"""
import argparse
import json
import re
import sys
from pathlib import Path

SUFFIXES = {".md", ".txt", ".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".toml", ".yaml", ".yml", ".html", ".css",
            ".sh", ".ps1", ".kt", ".kts", ".java", ".gradle", ".xml", ".dart", ".cs", ".go", ".rs", ".properties"}
SKIP = {".git", "node_modules", "__pycache__", "build", "dist", ".venv"}

# Each byte as Windows-1252 shows it. The five bytes it leaves undefined map to themselves.
TO_BYTE = {}
for b in range(0x80, 0x100):
    try:
        TO_BYTE[bytes([b]).decode("cp1252")] = b
    except UnicodeDecodeError:
        TO_BYTE[chr(b)] = b
for b in range(0x80, 0xA0):          # text that was read as Latin-1 keeps these as control characters
    TO_BYTE.setdefault(chr(b), b)
RUN = re.compile("[" + re.escape("".join(TO_BYTE)) + "]{2,}")
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
LOST = re.compile(r"(?<=[A-Za-z:/ ])\t(?=[a-z])")       # in prose: "\temp" written through a string


# Correct text can look like damage. A word that ends in an accented letter before a closing quote or a dash,
# as in German, French or Portuguese, is also a valid garbled sequence. So every sequence is judged by itself.
NEVER = set("\u20ac\u02c6\u2030\u02dc\u0160\u0152\u017d\u0178\u00a1\u00a2\u00a3\u00a4\u00a5\u00a6\u00a7\u00a8\u00a9\u00ac\u00ad\u00ae\u00af\u00b4\u00b5\u00b6\u00b8\u00bc\u00bd\u00be\u00bf")   # never directly after an accented letter
PAUSE = set("\u2013\u2014\u2026\u2019")         # dashes, ellipsis, apostrophe: may stand between two letters


def certain(seq, char, before, after):
    """Is this garbled sequence damage beyond doubt? before and after are its neighbours in the line."""
    lead, rest = seq[0], seq[1:]
    if char > "\uffff" or any("\x80" <= c <= "\x9f" for c in seq):
        return True
    if len(seq) == 2:
        if lead == "\u00c2":
            return rest not in PAUSE and rest not in "\u201c\u201d\u2018\u201a\u201e\u00ab\u00bb\u2039\u203a" and not (rest == "\u00a0" and before.isupper())
        if lead not in "\u00c3\u00c4\u00c5\u00ce\u00cf\u00d0\u00d1":
            return False
        if rest == "\u00a0":
            return lead == "\u00c3" and not before.isupper()
        if rest in NEVER or rest == "\u2122" or (rest == "\u00b0" and lead in "\u00d0\u00d1\u00ce\u00cf\u00c4") or (rest in "\u0161\u0153\u017e\u0192" and lead in "\u00c3\u00c4\u00c5"):
            return True
        if lead == "\u00c3" and rest in "\u00aa\u00b1\u00b2\u00b3\u00b9\u00ba\u00b7\u00b0" and before.islower():
            return True
        if seq == "\u00c3\u2014" and (before.isdigit() or after.isdigit()):
            return True                                       # a multiplication sign
        if rest in PAUSE:
            return lead == "\u00c3" and char.isalpha() and after.islower() and not before.isalpha()
        return char.isalpha() and after.isalpha()             # a closing quote or symbol, and the word goes on
    if any(c in NEVER for c in rest) or seq.startswith(("\u00e2\u0153", "\u00e2\u2020", "\u00e2\u2021")):
        return True
    return char.isalpha() and after.isalpha() and rest[-1] not in PAUSE


def undo(text, everything):
    """Decode once. Returns (new text, number of sequences left alone as uncertain)."""
    out, skipped = [], 0
    for line in text.split("\n"):
        def fix(m):
            nonlocal skipped
            raw, parts, i = bytes(TO_BYTE[c] for c in m[0]), [], 0
            while i < len(raw):
                size = 2 if 0xC2 <= raw[i] <= 0xDF else 3 if 0xE0 <= raw[i] <= 0xEF else 4 if 0xF0 <= raw[i] <= 0xF4 else 1
                try:
                    if size == 1:
                        raise ValueError
                    parts.append((m[0][i:i + size], raw[i:i + size].decode("utf-8"), i))
                    i += size
                except ValueError:            # not a garbled character: keep it as it is
                    parts.append((m[0][i], None, i))
                    i += 1
            sure = []
            for n, (seq, char, at) in enumerate(parts):
                if char is None:
                    sure.append(False)
                    continue
                a = b = n                     # neighbours that also decode to letters: a word in another alphabet
                while a > 0 and parts[a - 1][1] and parts[a - 1][1].isalpha():
                    a -= 1
                while b + 1 < len(parts) and parts[b + 1][1] and parts[b + 1][1].isalpha():
                    b += 1
                word = char.isalpha() and b - a + 1 >= (2 if len(seq) == 3 else 3)
                start, end = m.start() + at, m.start() + at + len(seq)
                sure.append(everything or word or certain(seq, char, line[start - 1:start] if start else "", line[end:end + 1]))
            new = []
            for n, (seq, char, _) in enumerate(parts):
                beside = any(sure[max(0, n - 1):n + 2])       # text that was garbled twice: its pieces touch each other
                if char is not None and (sure[n] or (beside and (seq[0] in "\u00c2\u00c3" or seq in ("\u00cb\u0153", "\u00cb\u2020")))):
                    new.append(char)
                else:
                    new.append(seq)
                    skipped += char is not None
            return "".join(new)
        out.append(RUN.sub(fix, line))
    return "\n".join(out), skipped


def repair(text, everything=False):
    """Undo UTF-8 that was read as Windows-1252, up to three times over."""
    for n in range(3):
        new, _ = undo(text, everything and n == 0)
        if new == text:
            break
        text = new
    return text


def files(paths):
    for path in map(Path, paths):
        if path.is_file():
            yield path
        elif path.is_dir():
            for p in sorted(path.rglob("*")):
                if p.is_file() and p.suffix.lower() in SUFFIXES and not SKIP & set(p.relative_to(path).parts):
                    yield p
        else:
            sys.exit(f"not found: {path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--fix", action="store_true", help="preview the repair of mojibake and byte-order marks")
    ap.add_argument("--uncertain", action="store_true", help="also treat uncertain sequences as damage; read the preview")
    ap.add_argument("--apply", action="store_true", help="with --fix, write the repair")
    ap.add_argument("--backup", action="store_true", help="with --apply, keep the old file beside it, ending in .bak")
    ap.add_argument("--json", action="store_true", help="print one JSON report instead of the lines")
    args = ap.parse_args()
    if args.apply and not args.fix:
        ap.error("--apply needs --fix")
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")

    found = checked = left = doubt = 0
    report, repaired = [], []
    say = (lambda *_: None) if args.json else print

    def finding(path, line, kind, text=""):
        report.append({"file": str(path), "line": line, "kind": kind, "text": text})

    for path in files(args.paths):
        checked += 1
        try:
            text = path.read_bytes().decode("utf-8")
        except UnicodeDecodeError as e:
            say(f"{path}: not-utf8 at byte {e.start}")
            finding(path, None, "not-utf8", f"byte {e.start}")
            found += 1
            left += 1
            continue
        body = text.removeprefix("\ufeff")
        if body != text:
            say(f"{path}:1: bom")
            finding(path, 1, "bom")
            found += 1
        for n, line in enumerate(body.split("\n"), 1):
            line = line.rstrip("\r")
            fixed = repair(line, args.uncertain)
            if undo(fixed, False)[1]:
                doubt += 1
                say(f"{path}:{n}: uncertain: {fixed.strip()[:160]}")
                finding(path, n, "uncertain", fixed.strip()[:160])
            for kind, hit in (("mojibake", fixed != line), ("replacement", "\ufffd" in line), ("control", CONTROL.search(line)), ("tab", path.suffix.lower() in (".md", ".txt") and LOST.search(line))):
                if hit:
                    found += 1
                    left += kind != "mojibake"
                    say(f"{path}:{n}: {kind}: {line.strip()[:120]!a}")
                    finding(path, n, kind, line.strip()[:120])
            if args.fix and fixed != line:
                say(f"    - {line.strip()[:160]}\n    + {fixed.strip()[:160]}")
        if args.apply and repair(body, args.uncertain) != text:
            if args.backup:
                path.with_name(path.name + ".bak").write_bytes(path.read_bytes())
            path.write_bytes(repair(body, args.uncertain).encode("utf-8"))
            say(f"{path}: repaired")
            repaired.append(str(path))
    if args.json:
        print(json.dumps({"files": checked, "findings": report, "uncertain": doubt, "repaired": repaired}, ensure_ascii=False, indent=2))
    say(f"{checked} files checked, {found} findings, {doubt} uncertain lines")
    if args.fix and not args.apply:
        say("Preview only: nothing was written.")
    if args.apply and left:
        say(f"{left} findings need a repair by hand.")
    sys.exit(1 if (left if args.apply else found) else 0)


if __name__ == "__main__":
    main()
