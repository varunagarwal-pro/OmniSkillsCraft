#!/usr/bin/env python3
"""Create one sanitized session-bundle artifact from standard input."""
import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path


ARTIFACT = re.compile(r"(?:README\.md|report\.md|case\.md|environment\.json|timeline\.md|scrub-log\.md|(?:findings|transcripts)/[A-Za-z0-9_-]+\.md)\Z")


def write(bundle, name, withheld):
    if not ARTIFACT.fullmatch(name):
        raise ValueError("choose a recognized bundle artifact name")
    if bundle.is_symlink() or not bundle.is_dir():
        raise ValueError("provide an existing sanitized bundle directory")
    output = bundle.resolve() / name
    if output.parent.is_symlink():
        raise ValueError("bundle artifact folders must be ordinary directories")
    denied = json.loads(withheld.read_text(encoding="utf-8")) if withheld else []
    if not isinstance(denied, list) or any(not isinstance(word, str) or not word for word in denied):
        raise ValueError("withheld references must be a JSON list of nonempty strings")
    content = sys.stdin.buffer.read()        # no on-disk artifact exists while input is incomplete
    text = content.decode("utf-8")
    if any(word in text for word in denied):
        raise ValueError("sanitized input still contains withheld content")
    if not text.strip():
        raise ValueError("provide a nonempty sanitized artifact")
    output.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix=".artifact-", dir=output.parent, delete=False) as staged:
        path = Path(staged.name)
    try:
        with path.open("wb") as staged:
            staged.write(content)
            staged.flush()
            os.fsync(staged.fileno())
        os.link(path, output)               # create-only, so an approved artifact cannot be overwritten
    finally:
        path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("name")
    parser.add_argument("--withheld", type=Path, help="optional existing approved JSON list to check without printing")
    args = parser.parse_args()
    try:
        write(args.bundle, args.name, args.withheld)
    except UnicodeError:
        parser.exit(1, "bundle-write: input must be UTF-8\n")
    except (ValueError, OSError) as error:
        parser.exit(1, f"bundle-write: {error}\n")


if __name__ == "__main__":
    main()
