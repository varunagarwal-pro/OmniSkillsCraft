"""Create a detached review worktree at a verified project scratch path."""
import argparse
import os
from pathlib import Path
import subprocess
import sys


def git(cwd, *args):
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=False)
    if result.returncode:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise ValueError(detail or f"git {args[0]} exited {result.returncode}")
    return os.fsdecode(result.stdout).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision", help="pinned revision to inspect")
    parser.add_argument("output", type=Path, help="new directory in the project's ignored temp/ folder")
    args = parser.parse_args()

    try:
        root = Path(git(Path.cwd(), "rev-parse", "--show-toplevel")).resolve()
        requested = root / args.output
        if requested.exists() or requested.is_symlink():
            raise ValueError("choose a new review directory")
        output = requested.resolve()
        temp = root / "temp"
        if output == temp or not output.is_relative_to(temp):
            raise ValueError("place the worktree inside the project's temp/ folder")
        try:
            git(root, "check-ignore", "--quiet", "--", output.relative_to(root).as_posix() + "/")
        except ValueError as error:
            raise ValueError("Git must ignore the review directory under temp/") from error

        commit = git(root, "rev-parse", "--verify", "--end-of-options", args.revision + "^{commit}")
        output.parent.mkdir(parents=True, exist_ok=True)
        git(root, "worktree", "add", "--detach", "--", str(output), commit)
        print(output)
        return 0
    except (OSError, ValueError) as error:
        print(f"review-worktree: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
