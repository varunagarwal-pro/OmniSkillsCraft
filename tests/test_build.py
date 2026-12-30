"""The build engine and the gates: placement, patches, titles, contracts, declared dependencies, stale names."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_repo import ROOT, clone, tool  # noqa: E402

import build  # noqa: E402


class Engine(unittest.TestCase):
    def test_a_section_can_be_placed_before_a_heading(self):
        text = "# T\n\n## A\n\n```md\n## B\n```\n\n## B\nend"
        self.assertEqual(build.insert_before(text, "## B", "## New", "x"), "# T\n\n## A\n\n```md\n## B\n```\n\n## New\n\n## B\nend")
        for heading in ("## Missing", "## A\n"):
            with self.assertRaisesRegex(build.BuildError, "DRIFT"):
                build.insert_before(text, heading, "## New", "x")

    def test_a_patch_must_match_exactly_once(self):
        self.assertEqual(build.patched("a b", {"old": "a", "new": "c"}, "x"), "c b")
        for text in ("b b", "a a"):
            with self.assertRaisesRegex(build.BuildError, "not once"):
                build.patched(text, {"old": "a", "new": "c"}, "x")

    def test_only_a_missing_title_is_added(self):
        self.assertEqual(build.titled("## Start here", "code-review"), "# Code review\n\n## Start here")
        self.assertEqual(build.titled("intro\n\n# Own title", "x"), "intro\n\n# Own title")
        self.assertTrue(build.titled("```\n# a comment\n```", "x").startswith("# X"))

    def test_every_built_skill_has_a_title(self):
        for f in (ROOT / "skills").glob("*/SKILL.md"):
            body = f.read_text(encoding="utf-8").split("\n---\n", 1)[1]
            self.assertTrue(any(line.startswith("# ") for _, line in build.outside_fences(body.split("\n"))), f.parent.name)

    def test_how_a_skill_is_named(self):
        names = ["pr", "research", "grilling", "test-driven-development"]
        self.assertEqual(build.mentioned("Use test-driven-development. Do some research first.", names), {"test-driven-development"})
        self.assertEqual(build.mentioned('Run `/pr`, then call "research" and ../grilling/SKILL.md', names), {"pr", "research", "grilling"})
        self.assertEqual(build.mentioned("*From Matt Pocock, `research`.*", names), set())


class Gates(unittest.TestCase):
    def setUp(self):
        self.repo = clone(self)

    def add(self, rel, text):
        with open(self.repo / rel, "a", encoding="utf-8", newline="\n") as f:
            f.write(text)

    def check(self, *args):
        return tool(self.repo, "check.py", *args)

    def test_a_patch_of_a_command_reaches_every_form_of_it(self):
        source = (self.repo / "sources/addy/_commands/test.md").read_text(encoding="utf-8")
        line = next(l for l in source.splitlines() if "Confirm the test fails" in l)       # a line that no recipe patch touches
        self.add("recipes/skills.toml", f"\n[[patch]]\ncommand = \"test\"\nold = {json.dumps(line)}\nnew = {json.dumps(line + ' MARKED')}\n")
        code, out = tool(self.repo, "build.py")
        self.assertEqual(code, 0, out)
        for rel in ("commands/test.md", "commands/test.toml", ".github/prompts/test.prompt.md"):
            self.assertIn("MARKED", (self.repo / rel).read_text(encoding="utf-8"), rel)
        self.add("recipes/skills.toml", "\n[[patch]]\ncommand = \"test\"\nold = \"no such text\"\nnew = \"x\"\n")
        self.assertIn("found 0 times", tool(self.repo, "build.py")[1])

    def test_contracts(self):
        self.add("recipes/contracts.toml", '\n[[contract]]\ntask = "X1"\nskill = "pr"\nmust = ["no such words"]\nnever = ["#"]\norder = ["b", "a"]\nmax_bytes = 10\n')
        code, out = self.check("--contracts", "X1")
        self.assertEqual(code, 1)
        for fault in ("must say 'no such words'", "must not say '#'", "in this order", "bytes, more than 10"):
            self.assertIn(fault, out)
        self.assertIn("5 errors" if "near the top" in out else "4 errors", out)
        self.assertIn("no contract for task NOPE", self.check("--contracts", "NOPE")[1])

    def test_an_undeclared_dependency_is_found(self):
        needs = self.repo / "recipes/needs.toml"
        text = needs.read_text(encoding="utf-8")
        needs.write_text(re.sub(r"(?m)^loop-me = .*$", "loop-me = {}", text), encoding="utf-8", newline="\n")
        self.assertIn("loop-me names the skill grilling", self.check()[1])
        needs.write_text(text.replace("[skills]\n", '[skills]\nno-such-skill = {}\n'), encoding="utf-8", newline="\n")
        self.assertIn("needs.toml", tool(self.repo, "build.py")[1])

    def test_stale_names_missing_files_and_drifted_copies_are_found(self):
        self.add("skills/pr/SKILL.md", "\nUse `using-superpowers` and read `scripts/no-such.py`.\n")
        self.add("skills/domain-modeling/ADR-FORMAT.md", "\ndrift\n")
        self.add("skills/pr/SKILL.md", "[x](no-such.md)\n")
        out = self.check()[1]
        for fault in ("names `using-superpowers`", "names the file `scripts/no-such.py`", "ADR-FORMAT.md differs from", "broken link no-such.md"):
            self.assertIn(fault, out)

    def test_held_back_requests_have_a_floor(self):
        evals = self.repo / "scripts/evals.py"
        evals.write_text(re.sub(r"HELD_FIRST, HELD_TOP = \d+, \d+", "HELD_FIRST, HELD_TOP = 101, 101", evals.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
        self.assertIn("held-back requests", self.check()[1])


if __name__ == "__main__":
    unittest.main()


class Manifests(unittest.TestCase):
    def test_what_a_manifest_declares_exists(self):
        for manifest in ROOT.glob(".*-plugin/plugin.json"):
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for key in ("skills", "commands"):
                if isinstance(data.get(key), str):
                    self.assertTrue((ROOT / data[key]).is_dir(), f"{manifest.parent.name}: {key}")
        kimi = json.loads((ROOT / ".kimi-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual((kimi["skills"], kimi["commands"]), ("./skills/", "./commands/"))


class ManualSkills(unittest.TestCase):
    def test_a_manual_skill_carries_its_name_and_both_locks(self):
        manual = [p.parent for p in (ROOT / "skills").glob("*/.manual-only")]
        self.assertTrue(manual)
        for skill in manual:
            yaml = (skill / "agents/openai.yaml").read_text(encoding="utf-8")
            front = (skill / "SKILL.md").read_text(encoding="utf-8").split("\n---\n")[0] + "\n"
            for words in ("display_name: ", "short_description: ", build.POLICY):
                self.assertIn(words, yaml, skill.name)
            for line in build.LOCK:
                self.assertIn(f"\n{line}\n", front, skill.name)


class MuseManifest(unittest.TestCase):
    """The fields that Muse Code's plugin manifest page marks as required, and every file that it names."""
    def test_required_fields_and_paths(self):
        data = json.loads((ROOT / ".muse-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(data["schemaVersion"], 1)
        for key in ("name", "version", "description"):
            self.assertTrue(data[key].strip(), key)
        self.assertEqual(data["compat"]["manifestDir"], ".muse-plugin")
        for family in ("skills", "commands"):
            self.assertTrue(data["capabilities"][family], family)
            for entry in data["capabilities"][family]:
                self.assertTrue((ROOT / entry["path"]).is_file(), entry["path"])
