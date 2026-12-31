#!/usr/bin/env python3
"""Set an Android app's version in every file that holds it as a literal value.

    python bump_version.py --project path/to/app --name 2.4.0 --code 58 --dry-run
    python bump_version.py ... --also README.md --also .github/workflows/release.yml
"""
import argparse
import os
import re
import shutil
import stat
import sys
import time
from pathlib import Path

# (file, pattern with the value in group 2, which value it holds)
TARGETS = [
    ("gradle.properties", r"(?m)^([ \t]*(?:VERSION_CODE|versionCode)[ \t]*=[ \t]*)([0-9]+|\S+)", "code"),
    ("gradle.properties", r"(?m)^(\s*(?:VERSION_NAME|versionName)\s*=\s*)([^\s#]+)", "name"),
    ("app/build.gradle", r"(?m)((?:^[ \t]*|(?<=[;{])[ \t]*)versionCode(?:[ \t]*\([ \t]*|[ \t]*=[ \t]*|[ \t]+))([0-9]+|\S+)", "code"),
    ("app/build.gradle", r"(\bdef\s+(?:baseVersion|appVersion|versionName)\s*=\s*[\"'])([^\"'$]+)(?=[\"'])", "name"),
    ("app/build.gradle", r"((?<!def )\bversionName\s*[=(]?\s*[\"'])([^\"'$]+)(?=[\"'])", "name"),
    ("app/build.gradle.kts", r"(?m)((?:^[ \t]*|(?<=[;{])[ \t]*)versionCode[ \t]*(?:=|\.\s*set\s*\()[ \t]*)([0-9]+|\S+)", "code"),
    ("app/build.gradle.kts", r'(\bversionName(?:\s*=\s*|[ \t]*\.\s*set\s*\(\s*(?="[^"$\\\r\n]+"\s*\)))")([^"$]+)(?=")', "name"),
    ("app/src/main/AndroidManifest.xml", r"(android:versionCode=\")(\d+)(?=\")", "code"),
    ("app/src/main/AndroidManifest.xml", r"(android:versionName=\")([^\"@$]+)(?=\")", "name"),
]


GRADLE_SETTER = re.compile(r"(?m)(?:^[ \t]*|(?<=[;{])[ \t]*)versionCode\b")
KOTLIN_NAME_SETTER = re.compile(r"\bversionName[ \t]*\.\s*set\s*\(")
INDIRECT_GRADLE_SETTER = re.compile(r"\bsetVersion(?:Code|Name)\s*\(|\.\s*version(?:Code|Name)\s*(?:=(?!=)|\()")
GRADLE_LITERAL_OR_COMMENT = re.compile(r'''"""[\s\S]*?"""|\x27\x27\x27[\s\S]*?\x27\x27\x27|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|//[^\r\n]*|/\*[\s\S]*?\*/''')


def literal_code(rel, value, tail, prefix):
    if not re.fullmatch(r"[0-9]+", value):
        return False
    if rel.endswith(".xml"):
        return True   # the XML pattern already requires the closing quote
    if rel == "gradle.properties":
        return bool(re.match(r"[ \t]*(?:\r?\n|\Z)", tail))
    if prefix.rstrip().endswith("("):
        closing = re.match(r"[ \t]*\)", tail)
        if not closing:
            return False
        tail = tail[closing.end():]
    # A block comment is whitespace, so its right-hand side still has to be checked.
    tail = re.sub(r"\A(?:[ \t]*/\*.*?\*/)*[ \t]*", "", tail, flags=re.S)
    if re.match(r"[;}]", tail):
        return True
    if not re.match(r"(?:\r?\n|//[^\r\n]*(?:\r?\n|\Z)|\Z)", tail):
        return False
    next_line = re.sub(r"\A(?:\s+|//[^\r\n]*|/\*.*?\*/)*", "", tail, flags=re.S)
    return not re.match(r"[-+*/%<>=&|^?.\[]", next_line)


def restore_original(original, target):
    """Allow a briefly held Windows file to be restored before requiring manual recovery."""
    for delay in (0.1, 0.3, 0.6, 1, 0):
        try:
            os.replace(original, target)
            return
        except PermissionError as error:
            if not delay or getattr(error, "winerror", None) not in {5, 32, 33}:
                raise
            time.sleep(delay)


def publish(changes, originals):
    """Prepare all replacements beside their targets and retain originals for rollback."""
    locks, published, keep = {}, [], set()
    try:
        for path in sorted(changes):
            lock = path.with_name(f".{path.name}.version-lock")
            try:
                lock.mkdir()
            except FileExistsError as error:
                raise OSError(f"another update owns {lock}; if it was interrupted, inspect its saved original before clearing it") from error
            locks[path] = lock
            if path.is_symlink() or not path.stat().st_mode & stat.S_IWRITE:
                raise PermissionError(f"target must be a writable regular file: {path}")
            if path.read_bytes() != originals[path]:
                raise OSError(f"file changed during preparation: {path}")
            shutil.copy2(path, lock / "original")
            (lock / "candidate").write_bytes(changes[path])
            shutil.copystat(path, lock / "candidate")
        for path, lock in locks.items():
            if path.read_bytes() != originals[path]:
                raise OSError(f"file changed during preparation: {path}")
            os.replace(lock / "candidate", path)
            published.append(path)
    except (OSError, KeyboardInterrupt) as error:
        keep.update(locks[path] for path in published)
        for path in reversed(published):
            try:
                restore_original(locks[path] / "original", path)
            except OSError:
                continue
            except KeyboardInterrupt:
                break
            keep.remove(locks[path])
        if keep:
            recovery = ", ".join(str(path / "original") for path in sorted(keep))
            sys.exit(f"Version update failed: {error}. Rollback incomplete; recover from {recovery}")
        sys.exit(f"Version update failed, nothing was written: {error}")
    finally:
        for lock in locks.values():
            if lock not in keep:
                try:
                    shutil.rmtree(lock)
                except OSError as error:
                    print(f"Remove staging directory {lock} after checking the release files: {error}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", type=Path, default=Path.cwd(), help="folder that contains app/")
    ap.add_argument("--name", required=True, help="new version name, for example 2.4.0")
    ap.add_argument("--code", required=True, type=int, help="new version code, higher than the current one")
    ap.add_argument("--also", action="append", default=[], metavar="FILE", help="also replace the old version name, and a version code that is named as one, in this file; may be repeated")
    ap.add_argument("--dry-run", action="store_true", help="show the changes without writing them")
    args = ap.parse_args()
    if not re.fullmatch(r"[0-9A-Za-z.+_-]+", args.name):
        ap.error("--name may contain only letters, digits and . + _ -")

    new = {"code": str(args.code), "name": args.name}
    texts, originals, found = {}, {}, []
    for rel, pattern, kind in TARGETS:
        path = args.project / rel
        if rel not in texts:
            if not path.is_file():
                continue
            originals[path] = path.read_bytes()
            texts[rel] = originals[path].decode("utf-8")
        values = set()
        code = (GRADLE_LITERAL_OR_COMMENT.sub(lambda match: re.sub(r"[^\r\n]", " ", match[0]), texts[rel])
                if rel.endswith((".gradle", ".gradle.kts")) else None)
        if kind == "code" and code is not None:
            if INDIRECT_GRADLE_SETTER.search(code):
                sys.exit(f"{rel} uses an indirect version setter. Change it by hand.")
            matched = {m.start() for m in re.finditer(pattern, texts[rel])}
            if any(m.start() not in matched for m in GRADLE_SETTER.finditer(code)):
                sys.exit(f"{rel} uses unsupported versionCode syntax. Change it by hand.")
        if kind == "name" and rel == "app/build.gradle.kts":
            matched = {m.start() for m in re.finditer(pattern, texts[rel])}
            if any(m.start() not in matched for m in KOTLIN_NAME_SETTER.finditer(code)):
                sys.exit(f"{rel} uses a nonliteral versionName setter. Change it by hand.")

        def change(m):
            line = m.string[m.string.rfind("\n", 0, m.start(2)) + 1:m.start(2)].strip()
            if line.startswith(("//", "#", "*", "/*", "<!--")) or (code is not None and not code[m.start(1):m.start(2)].strip()):
                return m[0]                                   # a comment, not a setting
            found.append((rel, kind, m[2]))
            if kind == "code" and not literal_code(rel, m[2], m.string[m.end(2):], m[1]):
                sys.exit(f"{rel} calculates its version code: {(line + m.string[m.start(2):].split(chr(10))[0]).strip()}. Change it by hand.")
            values.add(m[2])
            v = "v" if kind == "name" and re.match(r"v\d", m[2]) and args.name[0] != "v" else ""    # keep a leading "v"
            return m[1] + v + new[kind]

        texts[rel] = re.sub(pattern, change, texts[rel])
        if len(values) > 1:
            sys.exit(f"{rel} has different version {kind}s: {', '.join(sorted(values))}. Flavours or ABIs may need their own, so change them by hand.")

    if not any(kind == "code" for _, kind, _ in found):
        sys.exit("No literal version code found. Check where this project defines its version.")
    highest = max(int(value) for _, kind, value in found if kind == "code")
    if args.code <= highest:
        sys.exit(f"Refused: the new version code {args.code} must be higher than {highest}.")

    old_names = {value.removeprefix("v") for _, kind, value in found if kind == "name"}
    old_codes = {value for _, kind, value in found if kind == "code"}
    # "versionCode": 57, version_code=57, versionCode 57, but not any other 57
    named_code = re.compile(r"((?i:version[ _-]?code)[\"'`*]*\s*(?:[:=|]|\bis\b|\()?\s*[\"'`*]*)(\d+)(?![\w.])")
    left = []
    for rel in args.also:
        path = args.project / rel
        if not path.is_file():
            sys.exit(f"Not found: {path}")
        rel = next((r for r in texts if (args.project / r).resolve() == path.resolve()), rel)
        settings = rel in texts                             # its code was changed above, and old ones in comments may stay
        if rel not in texts:
            originals[path] = path.read_bytes()
            texts[rel] = originals[path].decode("utf-8")
        lines = texts[rel].split("\n")
        for n, line in enumerate(lines):
            for old in old_names:
                line = re.sub(rf"(?:(?<![\w.])|(?<=\bv)){re.escape(old)}(?!\w|\.\d)", lambda m: args.name.removeprefix("v"), line)
            if line != lines[n]:
                found.append((rel, "name", f"on line {n + 1}: {lines[n].strip()[:100]}"))
            before = line
            if settings:
                lines[n] = line
                continue
            line = named_code.sub(lambda m: m[1] + new["code"] if m[2] in old_codes else m[0], line)
            if line != before:
                found.append((rel, "code", f"on line {n + 1}: {lines[n].strip()[:100]}"))
            for m in named_code.finditer(line):             # a code that is neither the old nor the new one
                if m[2] != new["code"]:
                    left.append(f"{rel}, line {n + 1}: {line.strip()[:100]}")
            for old in old_codes:                           # the old number, not named as a code: only a person can tell
                if not named_code.search(line) and re.search(rf"(?<![\w.]){old}(?![\w.])", line):
                    print(f"LOOK: {rel}, line {n + 1} contains {old}, perhaps the old version code: {line.strip()[:100]}")
            lines[n] = line
        if not any(r == rel and k == "name" for r, k, _ in found):
            print(f"NOTE: the old version name is not in {rel}")
        texts[rel] = "\n".join(lines)
    if left:
        sys.exit("Refused, nothing was written: another version code stands in\n  " + "\n  ".join(left) + "\nCorrect it first, or leave that file out and change it by hand.")

    for rel, kind, value in found:
        print(f"{rel}: version {kind} {value} -> {new[kind]}")
    if not any(kind == "name" for _, kind, _ in found):
        print("NOTE: no literal version name found. Update it by hand.")
    if args.dry_run:
        print("Dry run: nothing was written.")
        return
    publish({args.project / rel: texts[rel].encode("utf-8") for rel, _, _ in found}, originals)
    print("Written. Now search the repository for the old version in documents and workflow files.")


if __name__ == "__main__":
    main()
