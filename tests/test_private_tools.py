"""Optional private overlays are tested only when the worktree contains them."""
import subprocess
import re
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
VALIDATOR = next((ROOT / "private-skills").glob("*/scripts/validate_bot_ast.py"), None)


@unittest.skipUnless(VALIDATOR is not None, "private infrastructure overlay is optional")
class PrivateOverlay(unittest.TestCase):
    def test_owner_guide_uses_checkout_relative_local_links(self):
        guide = VALIDATOR.parents[1] / "references/owner-rules.md"
        if not guide.is_file():
            self.skipTest("the local owner guide is not present")
        contents = guide.read_text(encoding="utf-8")
        self.assertNotIn("file:///", contents)
        links = re.findall(r"\]\(((?:\.\./)+[^\s)#]+)", contents)
        self.assertGreaterEqual(len(links), 5)
        links = [Path(unquote(link)) for link in links]
        self.assertTrue(all(not link.is_absolute() and not link.drive for link in links))

    def test_protocol_references_resolve_to_distributed_entry_points(self):
        text = (VALIDATOR.parents[1] / "SKILL.md").read_text(encoding="utf-8")
        for name in ("credential-and-edge-guardrails", "server-connection-registry"):
            entry = f"protocols/{name}/PROTOCOL.md"
            self.assertIn(f"`.agents/{entry}`", text)
            self.assertTrue((ROOT / entry).is_file())

    def test_a_defined_read_in_another_scope_is_not_reported_as_undefined(self):
        (ROOT / "temp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / "temp") as temp:
            file = Path(temp) / "example.py"
            file.write_text("def good(value):\n    return value\n\ndef bad():\n    return value\n", encoding="utf-8")
            result = subprocess.run([sys.executable, str(VALIDATOR), str(file)],
                                    capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("example.py:5 -> undefined name: value", result.stdout)
        self.assertNotIn("example.py:2", result.stdout)
