"""The Android version script: no file may keep the old number unnoticed."""
import subprocess
import sys
import tempfile
import unittest
import runpy
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills/android-release-engineering/scripts/bump_version.py"


class Bump(unittest.TestCase):
    def bump(self, extra, *args, gradle='versionCode 57\nversionName "2.3.9"\n', filename="build.gradle"):
        scratch = ROOT / "temp"
        scratch.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)
        (self.p / "app").mkdir()
        (self.p / "app" / filename).write_text(gradle, encoding="utf-8")
        (self.p / "extra").write_text(extra, encoding="utf-8", newline="\n")
        r = subprocess.run([sys.executable, str(SCRIPT), "--project", str(self.p), "--name", "2.4.0", "--code", "58", "--also", "extra", *args], capture_output=True, text=True, encoding="utf-8")
        return r.returncode, r.stdout + r.stderr, (self.p / "extra").read_text(encoding="utf-8")

    def test_the_code_in_another_file_moves_with_the_name(self):
        for text in ('{"versionName": "2.3.9", "versionCode": 57}\n', "version_code=57 name=2.3.9\n", "| Version code | 57 | 2.3.9 |\n", "versionCode: '57' # 2.3.9\n"):
            code, out, new = self.bump(text)
            self.assertEqual(code, 0, out)
            self.assertEqual(new, text.replace("57", "58").replace("2.3.9", "2.4.0"))

    def test_another_number_is_shown_and_not_touched(self):
        code, out, new = self.bump("2.3.9 has 57 screens, build 1.57 and versionCode 57\n57 devices\n")
        self.assertEqual((code, new), (0, "2.4.0 has 57 screens, build 1.57 and versionCode 58\n57 devices\n"), out)
        self.assertIn("LOOK: extra, line 2", out)

    def test_a_third_code_stops_everything(self):
        code, out, new = self.bump('2.3.9 "versionCode": 41\n')
        self.assertEqual(code, 1)
        self.assertIn("Refused, nothing was written", out)
        self.assertIn("2.3.9", new)
        self.assertIn("versionCode 57", (self.p / "app/build.gradle").read_text(encoding="utf-8"))

    def test_gradle_expressions_stop_before_any_release_file_is_written(self):
        metadata = '{"versionName": "2.3.9", "versionCode": 57}\n'
        for expression in ("57 % 10", "57 shl 1", "57 /* partial */ % 10", "57\n    % 10"):
            with self.subTest(expression=expression):
                gradle = f'versionCode = {expression}\nversionName = "2.3.9"\n'
                code, out, new = self.bump(metadata, gradle=gradle, filename="build.gradle.kts")
                self.assertEqual(code, 1, out)
                self.assertIn("calculates its version code", out)
                self.assertEqual(new, metadata)
                self.assertEqual((self.p / "app/build.gradle.kts").read_text(encoding="utf-8"), gradle)

    def test_a_literal_with_a_valid_end_is_changed(self):
        gradle = 'android { versionCode = 57; versionName = "2.3.9" }\n'
        code, out, _ = self.bump("versionCode: 57\n", gradle=gradle, filename="build.gradle.kts")
        self.assertEqual(code, 0, out)
        self.assertIn("versionCode = 58;", (self.p / "app/build.gradle.kts").read_text(encoding="utf-8"))

    def test_groovy_parenthesized_setter_moves_with_release_metadata(self):
        comment = '/*\nversionCode(41)\nversionName("comment")\n*/\n'
        code, out, metadata = self.bump("versionCode: 57\n", gradle=comment + 'versionCode(57)\nversionName("2.3.9")\n')
        self.assertEqual(code, 0, out)
        self.assertEqual(metadata, "versionCode: 58\n")
        self.assertIn('versionCode(58)\nversionName("2.4.0")', (self.p / "app/build.gradle").read_text(encoding="utf-8"))
        self.assertIn(comment, (self.p / "app/build.gradle").read_text(encoding="utf-8"))

    def test_indirect_gradle_setters_are_refused_before_writing_a_literal_elsewhere(self):
        manifest = '<manifest android:versionCode="57" android:versionName="2.3.9" />\n'
        for setter in ("defaultConfig.setVersionCode(57)", "defaultConfig.versionCode = 57", 'defaultConfig.setVersionName("2.3.9")'):
            gradle = f'android {{ {setter} }}\n'
            with self.subTest(setter=setter):
                with tempfile.TemporaryDirectory(dir=ROOT / "temp") as tmp:
                    project = Path(tmp)
                    (project / "app/src/main").mkdir(parents=True)
                    build_file = project / "app/build.gradle"
                    manifest_file = project / "app/src/main/AndroidManifest.xml"
                    build_file.write_bytes(gradle.encode())
                    manifest_file.write_bytes(manifest.encode())
                    result = subprocess.run([sys.executable, str(SCRIPT), "--project", tmp, "--name", "2.4.0", "--code", "58"],
                                            capture_output=True, text=True, encoding="utf-8")
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn("indirect version setter", result.stderr)
                    self.assertEqual(build_file.read_bytes(), gradle.encode())
                    self.assertEqual(manifest_file.read_bytes(), manifest.encode())

    def test_a_failed_later_publish_restores_all_version_files(self):
        keys = runpy.run_path(str(SCRIPT))
        publish = keys["publish"]
        import os

        scratch = ROOT / "temp"
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            first, last = Path(tmp) / "first", Path(tmp) / "last"
            for path in (first, last):
                path.write_bytes(b"version 57\n")

            replace = os.replace

            def fail_later(src, dest):
                if dest == last and Path(src).name == "candidate":
                    raise PermissionError("fixture replacement refused")
                replace(src, dest)

            with patch("os.replace", side_effect=fail_later), self.assertRaisesRegex(SystemExit, "nothing was written"):
                publish({first: b"version 58\n", last: b"version 58\n"}, {first: b"version 57\n", last: b"version 57\n"})
            self.assertEqual(first.read_bytes(), b"version 57\n")
            self.assertEqual(last.read_bytes(), b"version 57\n")
            self.assertCountEqual(Path(tmp).iterdir(), [first, last])

    def test_rollback_retries_a_temporary_windows_sharing_violation(self):
        self.check_windows_rollback(2, False)

    def test_rollback_retains_the_backup_when_windows_keeps_the_target_locked(self):
        self.check_windows_rollback(100, True)

    def test_interrupting_rollback_preserves_all_pending_originals(self):
        import os

        publish = runpy.run_path(str(SCRIPT))["publish"]
        scratch = ROOT / "temp"
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            targets = [Path(tmp) / name for name in ("a-first", "b-middle", "c-last")]
            first, middle, last = targets
            old, new = b"version 57\n", b"version 58\n"
            for path in targets:
                path.write_bytes(old)

            replace = os.replace

            def interrupt_rollback(src, dest):
                if dest == last and Path(src).name == "candidate":
                    raise PermissionError("fixture replacement refused")
                if Path(src).name == "original":
                    raise KeyboardInterrupt
                replace(src, dest)

            with patch("os.replace", side_effect=interrupt_rollback), self.assertRaisesRegex(SystemExit, "Rollback incomplete"):
                publish(dict.fromkeys(targets, new), dict.fromkeys(targets, old))
            self.assertEqual(last.read_bytes(), old)
            for path in (first, middle):
                self.assertEqual(path.read_bytes(), new)
                self.assertEqual((path.with_name(f".{path.name}.version-lock") / "original").read_bytes(), old)

    def check_windows_rollback(self, blocked_attempts, incomplete):
        import os

        publish = runpy.run_path(str(SCRIPT))["publish"]
        scratch = ROOT / "temp"
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            first, last = Path(tmp) / "first", Path(tmp) / "last"
            old, new = b"version 57\n", b"version 58\n"
            for path in (first, last):
                path.write_bytes(old)

            replace = os.replace
            restore_attempts = 0

            def fail_later(src, dest):
                nonlocal restore_attempts
                if dest == last and Path(src).name == "candidate":
                    raise PermissionError("fixture replacement refused")
                if dest == first and Path(src).name == "original":
                    restore_attempts += 1
                    if restore_attempts <= blocked_attempts:
                        error = PermissionError("sharing violation")
                        error.winerror = 32
                        raise error
                replace(src, dest)

            message = "Rollback incomplete" if incomplete else "nothing was written"
            with patch("os.replace", side_effect=fail_later), patch("time.sleep"), self.assertRaisesRegex(SystemExit, message):
                publish({first: new, last: new}, {first: old, last: old})
            self.assertEqual(last.read_bytes(), old)
            if incomplete:
                self.assertLess(restore_attempts, blocked_attempts)
                self.assertGreater(restore_attempts, 1)
                self.assertEqual(first.read_bytes(), new)
                self.assertEqual((Path(tmp) / ".first.version-lock/original").read_bytes(), old)
            else:
                self.assertEqual(restore_attempts, blocked_attempts + 1)
                self.assertEqual(first.read_bytes(), old)
                self.assertCountEqual(Path(tmp).iterdir(), [first, last])


if __name__ == "__main__":
    unittest.main()
