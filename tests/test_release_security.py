"""Check the documented smoke command with synthetic credentials and real curl."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from pathlib import Path
import re
import shutil
import subprocess
from threading import Thread
import unittest


ROOT = Path(__file__).resolve().parent.parent
BASH = shutil.which("bash")
VALID = "fixture-auth-allowed-marker"
INVALID = "fixture-auth-rejected-marker"


class ProtectedRoute(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Authorization") != "Bearer " + VALID:
            status = 401
        else:
            status = 302 if self.path == "/redirect" else 200
        self.send_response(status)
        if status == 302:
            self.send_header("Location", "/admin")
        self.end_headers()
        self.wfile.write(b"fixture response body")

    def log_message(self, *_args):
        pass


@unittest.skipUnless(BASH and "system32" not in BASH.lower() and shutil.which("curl"),
                     "needs a POSIX Bash and curl")
class SmokeCommand(unittest.TestCase):
    def test_synthetic_credentials_are_not_traced_and_denials_fail(self):
        guide = ROOT / "sources/merged/security-and-hardening/SKILL.md"
        section = guide.read_text(encoding="utf-8").split("**An authenticated smoke test**", 1)[1]
        command = re.search(r"```bash\n(.*?)\n```", section, re.S)[1]
        with HTTPServer(("127.0.0.1", 0), ProtectedRoute) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for token, path, expected_status in (
                    (VALID, "/admin", None),
                    (INVALID, "/admin", "401"),
                    (None, "/admin", "Set SMOKE_TOKEN"),
                    (VALID, "/redirect", "302"),
                ):
                    with self.subTest(path=path, expected_status=expected_status):
                        self.check_smoke(command, server.server_port, token, path, expected_status)
            finally:
                server.shutdown()
                thread.join()

    def check_smoke(self, command, port, token, path, expected_status):
        env = {**os.environ, "PROTECTED_FIXTURE_URL": f"http://127.0.0.1:{port}{path}",
               "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}
        env.pop("SMOKE_TOKEN", None)
        if token is not None:
            env["SMOKE_TOKEN"] = token
        result = subprocess.run([BASH, "-x", "-c", command], env=env,
                                capture_output=True, text=True, timeout=10)
        output = result.stdout + result.stderr
        for marker in (VALID, INVALID, "fixture response body"):
            self.assertNotIn(marker, output)
        if expected_status is None:
            self.assertEqual(result.returncode, 0, output)
        else:
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn(expected_status, output)
