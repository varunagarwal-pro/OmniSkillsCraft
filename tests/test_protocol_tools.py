"""The two tools of the protocols, run for real in small throwaway repositories."""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

from tests.scratch import fixture_root

ROOT = Path(__file__).resolve().parent.parent / "protocols"
GATE = ROOT / "task-tracking/scripts/evidence_gate.py"
SYNC = ROOT / "fork-maintenance/scripts/check_upstream_sync.py"
ENV = os.environ | {"PYTHONDONTWRITEBYTECODE": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
DONE, OPEN, BUSY = "\u2705", "\u2b1c", "\U0001f504"


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=fixture_root(), ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "-q", "-b", "main")

    def git(self, *args):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false", *args], cwd=self.repo, env=ENV, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def write(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def tool(self, script, *args, code=0):
        r = subprocess.run([sys.executable, str(script), *args], cwd=self.repo, env=ENV, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout


class Evidence(Base):
    def check(self, status, code):
        self.assertIn(f"[{status}]", self.tool(GATE, "report", "--match", "Store the key", code=code))

    def test_a_finished_task_needs_a_real_untouched_receipt(self):
        self.write("Tasks.md", f"| ID / Status | Task | Dependencies | Focused Verification | Code Changes | Verified |\n|---|---|---|---|---|---|\n| 1.1 {OPEN} | Store the key | none | `ok.py` | {DONE} | {DONE} |\n")
        self.write("ok.py", "print('fine')\n")
        self.write("bad.py", "raise SystemExit(3)\n")
        self.check("NO-EVIDENCE", 1)
        self.assertIn("WEAK", self.tool(GATE, "run", "--task", "Store the key", "--", sys.executable, "--version"))
        self.check("WEAK-ONLY", 1)
        self.tool(GATE, "run", "--task", "Store the key", "--", sys.executable, "ok.py")
        self.check("OK", 0)
        self.tool(GATE, "run", "--id", "failed", "--task", "Store the key", "--", sys.executable, "bad.py", code=3)
        self.check("LATEST-FAILED", 1)
        self.tool(GATE, "run", "--id", "last", "--task", "Store the key", "--", sys.executable, "ok.py")
        self.assertIn("INTACT", self.tool(GATE, "verify", "last"))
        self.assertIn("SAME RESULT", self.tool(GATE, "rerun", "last"))
        self.write("temp/evidence/last.out.txt", "all tests passed")
        self.check("TAMPERED", 1)
        self.write("Tasks.md", f"| 1.1 {OPEN} | Store the key | none | x | {BUSY} | {DONE} |\n")
        self.check("CODE-INCOMPLETE", 1)

    def test_verbose_test_run_is_proof_but_a_version_call_is_not(self):
        r = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, sys.argv[1]); import evidence_gate as g; print(json.dumps([bool(g._weak_reason(c.split())) for c in sys.argv[2:]]))",
                            str(GATE.parent), "pytest -v", "tox -v", "pytest -v --version", "pytest -V", "node -v", "npm -v test"], env=ENV, capture_output=True, text=True)
        self.assertEqual(json.loads(r.stdout), [False, False, True, True, True, True])

    def test_receipt_survives_the_final_status_change(self):
        self.write("ok.py", "print('fine')\n")
        self.tool(GATE, "run", "--task", f"| 1.1 {OPEN} | Store the key | none | x | {OPEN} | {OPEN} |", "--", sys.executable, "ok.py")
        for glyph in (OPEN, DONE):
            self.write("Tasks.md", f"| 1.1 {glyph} | Store the key | none | x | {DONE} | {DONE} |\n")
            self.check("OK", 0)
        self.write("Tasks.md", f"| 1.2 {DONE} | Store the key | none | x | {DONE} | {DONE} |\n")
        self.check("NO-EVIDENCE", 1)

    def test_scan_finds_stubs_and_invented_results(self):
        self.write("README.md", "x\n")
        self.commit("start")
        self.write("app.py", "def save():\n    pass\n\n\ndef accuracy():\n    return 0.93\n")
        out = self.tool(GATE, "scan", "--git-changed", code=1)
        self.assertIn("STUB", out)
        self.assertIn("CONST-RESULT", out)
        self.write("app.py", "def save(path, text):\n    path.write_text(text)\n")
        self.assertIn("0 ERROR", self.tool(GATE, "scan", "--git-changed"))


class UpstreamSync(Base):
    LEDGER = "Last synced upstream SHA: `{base}`\nTest command: `{cmd}`\n\n| # | SHA | Purpose | Outcome | Status | Local commit | Files | Evidence | Docs |\n|---|---|---|---|---|---|---|---|---|\n{rows}"

    def setUp(self):
        super().setUp()
        self.write("app.py", "@login_required\ndef page():\n    return load_page()\n")
        self.write("UPSTREAM_DIVERGENCE_MAP.md", "# Map\n\n## 6. Ratchet needles\n- has:app.py::login_required\n")
        self.write(".gitignore", "temp/\n")
        self.base = self.commit("start")
        self.git("switch", "-q", "-c", "upstream")
        self.write("cache.py", "def cache_lookup():\n    return 1\n")
        self.up = self.commit("add a cache")
        self.git("switch", "-q", "main")
        self.write("test_app.py", "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_page(self):\n        self.assertIn('login', open('app.py').read())\n")
        self.ledger("")
        self.commit("ledger")

    def ledger(self, rows):
        self.write("UPSTREAM_SYNC_LEDGER.md", self.LEDGER.format(base=self.base, cmd=f'"{sys.executable}" -m unittest', rows=rows))

    def row(self, outcome="NOT_APPLICABLE", status="DONE", commit="-", files="-", evidence="absent:cache_lookup", docs="none: nothing to describe"):
        self.ledger(f"| 1 | {self.up[:7]} | Faster page loads | {outcome} | {status} | {commit} | {files} | {evidence} | {docs} |\n")

    def test_whole_cycle(self):
        plan = ("--mode", "plan", "--upstream-ref", "upstream")
        self.assertIn("has no ledger row", self.tool(SYNC, *plan, code=1))
        self.write("cache.py", "def cache_lookup():\n    return 1\n")
        self.row("PORT", "PLANNED", evidence="-")
        local = self.commit(f"sync(upstream {self.up[:7]}): cache")
        self.assertIn("PASS", self.tool(SYNC, *plan))
        self.row("PORT", commit=local[:10], files="cache.py", evidence="-")
        self.commit("close the row")
        done = ("--mode", "done", "--upstream-ref", "upstream")
        self.assertIn("no test receipt", self.tool(SYNC, *done, code=1))
        self.assertIn("PASS: tests passed", self.tool(SYNC, "--mode", "run-tests"))
        self.assertIn("PASS: mode=done", self.tool(SYNC, *done))
        log = next((self.repo / "temp/test_receipts").glob("*.log"))
        log.write_text("1 passed", encoding="utf-8")
        self.assertIn("modified after the run", self.tool(SYNC, *done, code=1))

    def test_false_claims_are_rejected(self):
        self.row(evidence="absent:something_else")
        self.assertIn("not in the upstream diff", self.tool(SYNC, code=1))
        self.write("temp/notes.py", "cache_lookup = 1\n")
        self.row()
        self.assertIn("PASS", self.tool(SYNC))
        self.write("mine.py", "cache_lookup = 1\n")
        self.assertIn("claimed absent", self.tool(SYNC, code=1))        # also before Git knows the file
        self.git("add", "mine.py")
        self.assertIn("claimed absent", self.tool(SYNC, code=1))
        self.git("rm", "-q", "-f", "mine.py")
        self.row("PORT", commit=self.base[:10], files="app.py")
        self.assertIn("does not mention upstream", self.tool(SYNC, code=1))
        self.row()
        self.assertIn("PASS", self.tool(SYNC))

    def test_features_and_security_only_move_forward(self):
        self.row()
        self.write("app.py", "def page():\r\n    return load_page(verify=False)\r\n")
        out = self.tool(SYNC, code=1)
        for problem in ("authentication/authorization lines removed", "insecure setting added", "no longer found", "CRLF"):
            self.assertIn(problem, out)

    def test_an_agent_cannot_change_the_rules(self):
        self.write(".agents/protocols/fork-maintenance/PROTOCOL.md", "softer\n")
        self.row()
        self.assertIn("protected file modified", self.tool(SYNC, code=1))
        (self.repo / ".agents/protocols/fork-maintenance/PROTOCOL.md").unlink()
        self.commit("done row")
        self.ledger("")
        self.assertIn("DONE row was deleted", self.tool(SYNC, code=1))


if __name__ == "__main__":
    unittest.main()
