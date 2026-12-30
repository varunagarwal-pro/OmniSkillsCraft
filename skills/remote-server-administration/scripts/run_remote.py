#!/usr/bin/env python3
"""Run a local shell script on one or more servers over SSH and report each result.

    python run_remote.py temp/check.sh --host web-1 --host deploy@203.0.113.10

A host is an alias from ~/.ssh/config, or user@address. The script is copied to a
temporary file on the server, run with bash, and removed again.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OPTIONS = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
           "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=3"]


# Runs only a complete copy, so a lost connection cannot run half a script. The script itself gets no input,
# so no command in it can wait for an answer.
REMOTE = r"""bash -c 'f=$(mktemp) || exit 125; trap "rm -f \"\$f\"" EXIT; cat > "$f"; if [ $(wc -c < "$f") -ne %d ]; then echo "The script did not arrive completely" >&2; exit 125; fi; bash "$f" < /dev/null'"""


def run(host, script, args):
    command = ["ssh", *OPTIONS]
    if args.port:
        command += ["-p", str(args.port)]
    if args.identity:
        command += ["-i", str(args.identity)]
    command += ["--", host, REMOTE % len(script)]
    try:
        r = subprocess.run(command, input=script, capture_output=True, timeout=args.timeout)
        return host, r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired as e:
        note = f"\nNo result after {args.timeout} seconds. The script may still be running on the server.\n"
        return host, "timeout", e.stdout or b"", (e.stderr or b"") + note.encode()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script", type=Path)
    ap.add_argument("--host", action="append", required=True)
    ap.add_argument("--port", type=int)
    ap.add_argument("--identity", type=Path, help="private key file")
    ap.add_argument("--timeout", type=int, default=120, help="seconds allowed for each server (default 120)")
    ap.add_argument("--sequential", action="store_true", help="one server at a time, stopping at the first failure")
    args = ap.parse_args()
    if any(h.startswith("-") for h in args.host):
        ap.error("a host cannot start with '-'")
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")

    script = args.script.read_bytes().removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n")
    hosts = list(dict.fromkeys(args.host))
    results = []

    def show(result):
        host, code, out, err = result
        results.append((host, code))
        print(f"\n===== {host} (exit {code}) =====")
        print(out.decode("utf-8", "replace").rstrip())
        if err.strip():
            print("--- stderr ---\n" + err.decode("utf-8", "replace").rstrip())

    if args.sequential:
        for host in hosts:
            show(run(host, script, args))
            if results[-1][1] != 0:
                break
    else:
        with ThreadPoolExecutor(max_workers=8) as pool:
            for result in pool.map(lambda h: run(h, script, args), hosts):
                show(result)

    print("\n===== Summary =====")
    done = dict(results)
    for host in hosts:
        code = done.get(host, "not run")
        print(f"{'PASS' if code == 0 else 'FAIL'}  {host}  ({code})")
    sys.exit(0 if all(done.get(h) == 0 for h in hosts) else 1)


if __name__ == "__main__":
    main()
