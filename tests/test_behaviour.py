"""Pressure cases: where the proof of each is, and the bundled scripts behave as their skills say. What an agent does is measured by scripts/measure.py."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = tomllib.loads((ROOT / "evals/behaviour.toml").read_text(encoding="utf-8"))["case"]
BASH = shutil.which("bash")


def script(path, *args):
    r = subprocess.run([sys.executable, str(ROOT / "skills" / path), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


class Cases(unittest.TestCase):
    def test_every_case_says_how_it_is_proved_and_kept_rules_are_still_written(self):
        self.assertEqual(len({c["id"] for c in CASES}), len(CASES))
        for case in CASES:
            self.assertTrue(any(k in case for k in ("test", "run", "expect")), case["id"])
            if "test" in case:
                self.assertTrue((ROOT / case["test"].split(",")[0]).is_file(), case["id"])
            for skill, file, words in case.get("expect", []):
                with self.subTest(case=case["id"], skill=skill, words=words):
                    self.assertIn(words, (ROOT / "skills" / skill / file).read_text(encoding="utf-8"))

    def test_upstream_cases_name_skills_that_exist(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import evals
        files = sorted((ROOT / "sources/addy/_evals").glob("*.json"))
        self.assertGreater(len(files), 20)
        for file in files:
            data = json.loads(file.read_text(encoding="utf-8"))
            self.assertTrue((ROOT / "skills" / evals.UPSTREAM.get(data["skill_name"], data["skill_name"]) / "SKILL.md").is_file(), file.name)
            for case in data.get("evals", []):
                for folder in case.get("files", []):
                    self.assertTrue((ROOT / "sources/addy/_eval_fixtures" / folder).exists(), f"{file.name}: {folder}")


class Scripts(unittest.TestCase):
    def setUp(self):
        self.scratch = ROOT / "temp"
        self.scratch.mkdir(exist_ok=True)

    def test_a_missing_abi_is_reported(self):
        with tempfile.TemporaryDirectory(dir=self.scratch) as tmp:
            apk = Path(tmp) / "a.apk"
            with zipfile.ZipFile(apk, "w") as z:
                for name in ("lib/arm64-v8a/a.so", "lib/arm64-v8a/b.so", "lib/armeabi-v7a/a.so"):
                    z.writestr(name, "x")
            code, out = script("android-release-engineering/scripts/inspect_apk.py", apk)
            self.assertEqual((code, "MISSING b.so" in out), (1, True), out)

    def test_a_failed_server_does_not_hide_the_others(self):
        with tempfile.TemporaryDirectory(dir=self.scratch) as tmp:
            file = Path(tmp) / "s.sh"
            file.write_text("true\n", encoding="utf-8")
            code, out = script("remote-server-administration/scripts/run_remote.py", file, "--host", "nobody@127.0.0.1", "--host", "other@127.0.0.1", "--port", 1, "--timeout", 20)
            self.assertEqual(code, 1, out)
            for host in ("nobody@127.0.0.1", "other@127.0.0.1"):
                self.assertIn(f"FAIL  {host}", out)

    @unittest.skipUnless(BASH and "System32" not in BASH, "needs Bash")
    def test_standalone_hooks_allocate_scratch_under_project_temp(self):
        for stem in ("sdd-cache-test", "simplify-ignore-test"):
            script = ROOT / "hooks" / f"{stem}.sh"
            with self.subTest(hook=stem):
                result = subprocess.run([BASH, script.as_posix(), "--check-scratch"], timeout=60,
                                        capture_output=True, text=True, encoding="utf-8", errors="replace")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                raw = result.stdout.strip()
                if os.name == "nt":
                    raw = subprocess.check_output(
                        [BASH, "-c", 'cygpath -am -- "$1"', "convert", raw],
                        text=True, encoding="utf-8",
                    ).strip()
                scratch = Path(raw).resolve()
                self.assertEqual(scratch.parent, self.scratch.resolve())
                self.assertTrue(scratch.name.startswith(f"{stem}."), scratch.name)
                self.assertFalse(scratch.exists(), "the scratch probe must clean up its own directory")


if __name__ == "__main__":
    unittest.main()
