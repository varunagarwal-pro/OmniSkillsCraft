"""Review and apply donor test changes using a local repository fixture."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.scratch import fixture_root

ROOT = Path(__file__).resolve().parent.parent
CHANGED = "tests/writing-skills/test-render-graphs.sh"
REMOVED = "tests/systematic-debugging/test-find-polluter.sh"
ADDED = "tests/skill-size/test-skill-size.sh"


class DonorSync(unittest.TestCase):
    def setUp(self):
        scratch = self.enterContext(tempfile.TemporaryDirectory(dir=fixture_root()))
        self.repo = Path(scratch) / "repo"
        self.donor = Path(scratch) / "donor checkout"
        self.copy("scripts/sync.py")
        self.copy("scripts/build.py")
        self.copy("tests/test_upstream.py")
        self.write(self.repo / "recipes/skills.toml",
                   'skill = []\ncommands = []\n[singles]\n[descriptions]\n[origin]\n[packs]\n')
        self.write(self.repo / "recipes/guide.toml", "")
        self.write(self.repo / "recipes/needs.toml", "")
        self.provenance = self.repo / "sources" / "UPSTREAM.json"
        self.write(self.provenance, '{"superpowers":{"commit":"known-source"}}')
        skill = self.repo / "sources" / "superpowers" / "sample" / "SKILL.md"
        self.write(skill, "# Same skill\n")
        self.write(self.donor / "skills/sample/SKILL.md", "# Same skill\n")
        self.local = self.repo / "tests/upstream/superpowers"
        self.write(self.local / CHANGED, "old test\n")
        self.write(self.local / REMOVED, "retained test\n")
        self.write(self.donor / CHANGED, "new test\n")
        self.write(self.donor / ADDED, "new case\n")

    def copy(self, name):
        target = self.repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def sync(self, *options, expected=0):
        result = subprocess.run([sys.executable, "-B", str(self.repo / "scripts/sync.py"),
                                 "--superpowers", str(self.donor), *options], cwd=self.repo,
                                capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def preview(self, *options):
        output = self.sync(*options)
        self.assertIn("TEST CHANGED", output)
        self.assertIn("TEST ADDED", output)
        self.assertIn("TEST GONE", output)
        self.assertNotIn("Already up to date", output)
        path = self.repo / "temp/upstream/superpowers.json"
        candidate = json.loads(path.read_text(encoding="utf-8"))["candidate_sha256"]
        self.assertIn(candidate, output)
        self.assertEqual((self.local / CHANGED).read_text(encoding="utf-8"), "old test\n")
        return candidate

    def test_test_only_changes_are_reviewed_pinned_and_carried(self):
        pin = self.preview()
        self.assertIn("preview's --expect hash", self.sync("--apply", expected=1))
        preview = self.repo / "temp/upstream/tests/superpowers"
        self.assertEqual((preview / CHANGED).read_text(encoding="utf-8"), "new test\n")
        self.write(self.donor / CHANGED, "different from preview\n")
        self.assertIn("changed since preview", self.sync("--apply", "--expect", pin, expected=1))
        self.assertEqual((self.local / CHANGED).read_text(encoding="utf-8"), "old test\n")
        self.write(self.donor / CHANGED, "new test\n")
        self.sync("--apply", "--expect", pin)
        self.assertEqual((self.local / CHANGED).read_text(encoding="utf-8"), "new test\n")
        self.assertEqual((self.local / REMOVED).read_text(encoding="utf-8"), "retained test\n")
        record = json.loads(self.provenance.read_text(encoding="utf-8"))["superpowers"]
        self.assertEqual(record["commit"], "known-source")
        self.assertEqual(record["candidate_sha256"], pin)
        self.assertEqual(record["tests"]["cases"][REMOVED]["status"], "carried-local")
        self.assertEqual(record["tests"]["cases"][ADDED]["status"], "upstream")
        self.assertEqual(record["tests"]["adapter"]["path"], "tests/test_upstream.py")
        self.assertIn("Already up to date", self.sync())

    def test_retirement_is_a_distinct_pinned_decision(self):
        carry = self.preview()
        retire = self.preview("--retire-removed-tests")
        self.assertNotEqual(carry, retire)
        self.sync("--retire-removed-tests", "--apply", "--expect", retire)
        self.assertFalse((self.local / REMOVED).exists())
        record = json.loads(self.provenance.read_text(encoding="utf-8"))["superpowers"]
        self.assertEqual(record["tests"]["cases"][REMOVED]["status"], "retired")
