#!/usr/bin/env python3
"""Report invalid names, duplicates and block/allow conflicts in DNS lists. Changes nothing.

    python check_lists.py --block blocklist.txt --allow allowlist.txt
"""
import argparse
import re
import sys
from pathlib import Path

LABEL = r"[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?"
NAME = re.compile(rf"(?=.{{4,253}}$)(?:\*\.)?(?:{LABEL}\.)+(?:[a-z]{{2,63}}|xn--[a-z0-9-]+)")
HOSTS = re.compile(r"^(?:0\.0\.0\.0|127\.0\.0\.1|255\.255\.255\.255|::1?|(?:fe80|ff0[0-9a-f])::[0-9a-f:]*(?:%\w+)?)\s+")
LOCAL = {"localhost", "localhost.localdomain", "local", "broadcasthost", "0.0.0.0"} | {f"ip6-{x}" for x in ("localhost", "loopback", "localnet", "mcastprefix", "allnodes", "allrouters", "allhosts")}


def read(path):
    """Return ([(line number, name, is an exception rule)], [problems])."""
    names, problems = [], []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8-sig", errors="replace").split("\n"), 1):
        line = line.strip()
        if not line or line[0] in "#![":
            continue
        line = re.split(r"\s+#", line)[0].strip()
        line = HOSTS.sub("", line)
        rule = re.fullmatch(r"(?:@@)?\|\|([^/^|$]+)\^?", line)
        for name in ([rule[1]] if rule else line.split()):
            if name in LOCAL:
                continue
            if NAME.fullmatch(name):
                names.append((n, name, line.startswith("@@")))
            else:
                hint = " (use lowercase)" if NAME.fullmatch(name.lower()) else ""
                problems.append(f"{path}:{n}: not a plain hostname: {name}{hint}")
    return names, problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--block", action="append", default=[], help="blocklist file; may be repeated")
    ap.add_argument("--allow", action="append", default=[], help="allowlist file; may be repeated")
    args = ap.parse_args()
    if not args.block + args.allow:
        ap.error("give at least one --block or --allow file")

    problems, seen = [], {"block": {}, "allow": {}}
    for kind, paths in (("block", args.block), ("allow", args.allow)):
        for path in paths:
            if not Path(path).is_file():
                sys.exit(f"not found: {path}")
            names, bad = read(path)
            problems += bad
            for n, name, exception in names:
                target = seen["allow" if exception else kind]      # @@ rules allow, whatever file they are in
                if name in target:
                    problems.append(f"{path}:{n}: duplicate of {target[name]}: {name}")
                else:
                    target[name] = f"{path}:{n}"
    for name in sorted(seen["block"].keys() & seen["allow"].keys()):
        problems.append(f"{seen['block'][name]}: also allowed at {seen['allow'][name]}: {name}")

    print("\n".join(problems))
    print(f"{len(seen['block'])} blocked, {len(seen['allow'])} allowed, {len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
