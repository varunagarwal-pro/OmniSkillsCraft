#!/usr/bin/env python3
"""Run the whole test suite faster: every test in a process of its own, several at a time. The tests are found by
unittest itself, so none is forgotten, and a class that yields no result counts as a failure.

    python tests/run_parallel.py            # everything
    python tests/run_parallel.py install    # only tests whose name contains this
"""
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def flat(suite):
    for t in suite:
        yield from flat(t) if isinstance(t, unittest.TestSuite) else (t,)


def main():
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    names = sorted({f"tests.{t.id()}" for t in flat(unittest.defaultTestLoader.discover("tests"))})
    broken = [n for n in names if "_FailedTest" in n]
    names = [n for n in names if n not in broken and all(word in n for word in sys.argv[1:])]
    start = time.time()
    (ROOT / "temp").mkdir(exist_ok=True)                    # never the temp folder of the system
    with tempfile.TemporaryDirectory(prefix="run-tests-", dir=ROOT / "temp", ignore_cleanup_errors=True) as folder:
        (Path(folder) / "package.json").write_text("{}\n", encoding="utf-8")   # or Node reads that of this repository
        def run(name):
            # Git Bash shares its /tmp mapping across processes on Windows.
            # Keep the mount stable; each test owns its own project-local fixture directories.
            own = str(ROOT / "temp") if os.name == "nt" else tempfile.mkdtemp(dir=folder)
            env = os.environ | {"TEMP": own, "TMP": own, "TMPDIR": own, "GIT_CEILING_DIRECTORIES": folder, "PYTHONDONTWRITEBYTECODE": "1"}
            began = time.time()
            r = subprocess.run([sys.executable, "-m", "unittest", name], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
            return name, r.returncode, r.stdout + r.stderr, time.time() - began
        with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 4) if os.name == "nt" else os.cpu_count() or 4) as pool:
            results = list(pool.map(run, names))
    skipped = failed = 0
    for name, code, output, _ in results:
        skipped += "skipped=" in output
        if code or not re.search(r"(?m)^Ran 1 test", output):
            failed += 1
            print(f"FAIL {name}\n{output[-2500:]}\n")
    for name in broken:
        print(f"FAIL {name}: this file could not be loaded")
    slow = max(results, key=lambda r: r[3], default=("none", 0, "", 0))
    print(f"{len(names)} tests, {skipped} skipped, {failed + len(broken)} failed, {time.time() - start:.0f} s. Slowest: {slow[0]}, {slow[3]:.0f} s")
    sys.exit(1 if failed or broken or not names else 0)


if __name__ == "__main__":
    main()
