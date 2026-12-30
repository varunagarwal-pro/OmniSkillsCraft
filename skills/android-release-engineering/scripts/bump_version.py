#!/usr/bin/env python3
"""Set an Android app's version in every file that holds it as a literal value.

    python bump_version.py --project path/to/app --name 2.4.0 --code 58 --dry-run
    python bump_version.py ... --also README.md --also .github/workflows/release.yml
"""
import argparse
import re
import sys
from pathlib import Path

# (file, pattern with the value in group 2, which value it holds)
TARGETS = [
    ("gradle.properties", r"(?m)^(\s*(?:VERSION_CODE|versionCode)\s*=\s*)(\d+)", "code"),
    ("gradle.properties", r"(?m)^(\s*(?:VERSION_NAME|versionName)\s*=\s*)([^\s#]+)", "name"),
    ("app/build.gradle", r"(\bversionCode\s*=?\s*)(\d+)", "code"),
    ("app/build.gradle", r"(\bdef\s+(?:baseVersion|appVersion|versionName)\s*=\s*[\"'])([^\"'$]+)(?=[\"'])", "name"),
    ("app/build.gradle", r"((?<!def )\bversionName\s*=?\s*[\"'])([^\"'$]+)(?=[\"'])", "name"),
    ("app/build.gradle.kts", r"(\bversionCode\s*=\s*)(\d+)", "code"),
    ("app/build.gradle.kts", r"(\bversionName\s*=\s*\")([^\"$]+)(?=\")", "name"),
    ("app/src/main/AndroidManifest.xml", r"(android:versionCode=\")(\d+)(?=\")", "code"),
    ("app/src/main/AndroidManifest.xml", r"(android:versionName=\")([^\"@$]+)(?=\")", "name"),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", type=Path, default=Path.cwd(), help="folder that contains app/")
    ap.add_argument("--name", required=True, help="new version name, for example 2.4.0")
    ap.add_argument("--code", required=True, type=int, help="new version code, higher than the current one")
    ap.add_argument("--also", action="append", default=[], metavar="FILE", help="also replace the old version name in this file; may be repeated")
    ap.add_argument("--dry-run", action="store_true", help="show the changes without writing them")
    args = ap.parse_args()
    if not re.fullmatch(r"[0-9A-Za-z.+_-]+", args.name):
        ap.error("--name may contain only letters, digits and . + _ -")

    new = {"code": str(args.code), "name": args.name}
    texts, found = {}, []
    for rel, pattern, kind in TARGETS:
        path = args.project / rel
        if rel not in texts:
            if not path.is_file():
                continue
            with open(path, encoding="utf-8", newline="") as f:   # newline="" keeps the file's own line endings
                texts[rel] = f.read()
        values = set()

        def change(m):
            line = m.string[m.string.rfind("\n", 0, m.start(2)) + 1:m.start(2)].strip()
            if line.startswith(("//", "#", "*", "/*", "<!--")):
                return m[0]                                   # a comment, not a setting
            found.append((rel, kind, m[2]))
            if kind == "code" and re.match(r"\w|\s*[-+*]|\s*/(?!/)", m.string[m.end(2):]):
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
    for rel in args.also:
        path = args.project / rel
        if not path.is_file():
            sys.exit(f"Not found: {path}")
        rel = next((r for r in texts if (args.project / r).resolve() == path.resolve()), rel)
        if rel not in texts:
            with open(path, encoding="utf-8", newline="") as f:
                texts[rel] = f.read()
        lines = texts[rel].split("\n")
        for n, line in enumerate(lines):
            for old in old_names:
                line = re.sub(rf"(?:(?<![\w.])|(?<=\bv)){re.escape(old)}(?!\w|\.\d)", lambda m: args.name.removeprefix("v"), line)
            if line != lines[n]:
                found.append((rel, "name", f"on line {n + 1}: {lines[n].strip()[:100]}"))
                lines[n] = line
        if not any(r == rel and k == "name" for r, k, _ in found):
            print(f"NOTE: the old version name is not in {rel}")
        texts[rel] = "\n".join(lines)

    for rel, kind, value in found:
        print(f"{rel}: version {kind} {value} -> {new[kind]}")
    if not any(kind == "name" for _, kind, _ in found):
        print("NOTE: no literal version name found. Update it by hand.")
    if args.dry_run:
        print("Dry run: nothing was written.")
        return
    for rel in sorted({rel for rel, _, _ in found}):
        with open(args.project / rel, "w", encoding="utf-8", newline="") as f:
            f.write(texts[rel])
    print("Written. Now search the repository for the old version in documents and workflow files.")


if __name__ == "__main__":
    main()
