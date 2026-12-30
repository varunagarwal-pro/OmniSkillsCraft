"""What an install must bring along: requirements, personas, fallbacks and every file that is named."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_repo import ROOT, run  # noqa: E402

import build  # noqa: E402
import check  # noqa: E402
import install  # noqa: E402

INDEX = json.loads((ROOT / "skills/index.json").read_text(encoding="utf-8"))


class Requirements(unittest.TestCase):
    def test_each_skill_alone_brings_what_it_needs(self):
        for skill in INDEX["skills"]:
            with self.subTest(skill["name"]):
                chosen = set(install.select(set(), [skill["name"]]))
                self.assertLessEqual(set(skill["requires"]), chosen)
                for other in chosen:            # and so on, all the way down
                    self.assertLessEqual(set(next(s for s in INDEX["skills"] if s["name"] == other)["requires"]), chosen)

    def test_each_command_alone_brings_what_it_needs(self):
        for name, command in INDEX["commands"].items():
            with self.subTest(name):
                self.assertLessEqual(set(command["requires"]), set(install.select(set(), [command["skill"]])))

    def test_the_cases_of_the_audit(self):
        chosen = set(install.select(set(), ["executing-plans"]))
        self.assertLessEqual({"test-driven-development", "verification-before-completion", "finishing-a-development-branch"}, chosen)
        self.assertLessEqual({"research", "prototype", "grilling", "domain-modeling", "setup-matt-pocock-skills"}, set(install.select(set(), ["wayfinder"])))


class Installed(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def install(self, *args, tool="claude"):
        return run("install.py", "--tool", tool, "--project", self.tmp, *args)

    def test_one_skill_installs_its_command_and_what_the_command_needs(self):
        out = self.install("--skill", "incremental-implementation")
        self.assertTrue((self.tmp / ".claude/commands/build.md").exists())
        for name in INDEX["commands"]["build"]["requires"]:
            self.assertTrue((self.tmp / ".claude/skills" / name / "SKILL.md").exists(), name)
        self.assertIn("Also useful and not installed: ", out)

    def test_an_installed_command_survives_a_later_install_and_your_own_skill_counts(self):
        self.install("--skill", "incremental-implementation")
        self.install("--uninstall", "--skill", "diagnosing-bugs")              # like a command installed before it needed this one
        out = self.install("--skill", "pr")
        self.assertTrue((self.tmp / ".claude/commands/build.md").exists())
        self.assertIn("/build needs diagnosing-bugs", out)
        other = self.tmp / "other"
        (other / ".claude/skills/diagnosing-bugs").mkdir(parents=True)
        (other / ".claude/skills/diagnosing-bugs/SKILL.md").write_text("mine", encoding="utf-8")
        run("install.py", "--tool", "claude", "--project", other, "--skill", "incremental-implementation")
        self.assertTrue((other / ".claude/commands/build.md").exists())

    def test_your_own_note_script_is_not_set_to_run(self):
        (self.tmp / ".agents").mkdir()
        (self.tmp / ".agents/start_note.py").write_text("print('mine')\n", encoding="utf-8")
        self.install("--skill", "pr", "--start-note")
        self.assertFalse((self.tmp / ".claude/settings.json").exists())

    def test_reviewers_work_where_no_persona_is_installed(self):
        for tool, folder, file in (("gemini", ".agents/skills", ".gemini/commands/ship.toml"), ("opencode", ".opencode/skills", ".opencode/commands/ship.md")):
            with self.subTest(tool):
                self.install("--skill", "shipping-and-launch", tool=tool)
                self.assertIn("were not independent", (self.tmp / file).read_text(encoding="utf-8"))
                for persona in ("code-reviewer", "security-auditor", "test-engineer"):
                    self.assertTrue((self.tmp / folder / "shipping-and-launch/references" / f"persona-{persona}.md").is_file(), persona)

    def test_every_command_with_a_reviewer_has_the_fallback(self):
        for command, entry in INDEX["commands"].items():
            text = (ROOT / "commands" / f"{command}.md").read_text(encoding="utf-8")
            for persona in entry["agents"]:
                self.assertIn(f"`persona-{persona}.md`", text, command)
                self.assertTrue((ROOT / "skills" / entry["skill"] / "references" / f"persona-{persona}.md").is_file(), persona)

    def test_a_normal_install_reaches_every_file_it_names(self):
        self.install("--pack", "all", "--protocols")
        missing = []
        for folder in (self.tmp / ".claude/skills", self.tmp / ".agents/protocols"):
            for md in folder.rglob("*.md"):
                text = md.read_text(encoding="utf-8")
                top = folder / md.relative_to(folder).parts[0]
                for link in check.links_outside_code(text):
                    target = link.split("#")[0]
                    if target and not re.match(r"[a-z]+:|/|<|\{|\$", target) and not re.search(r"[<>{}\[\]*]|\.\.\.|^(?:link|url|path|URL)$", target) and not (md.parent / target).exists():
                        missing.append(f"{md.relative_to(self.tmp).as_posix()} -> {link}")
                for ref in set(re.findall(r"`((?:references|scripts|prompts|templates)/[\w./-]+\.\w+)`", text)) - check.EXAMPLE_PATHS:
                    if not any((f / ref).exists() for f in [md.parent, *(p for p in md.parent.parents if p == top or top in p.parents)]):
                        missing.append(f"{md.relative_to(self.tmp).as_posix()} -> {ref}")
        self.assertEqual(missing, [])

    def test_a_manual_skill_keeps_its_name_when_unlocked(self):
        self.install("--skill", "to-tickets", tool="codex")
        skill = self.tmp / ".agents/skills/to-tickets"
        front = (skill / "SKILL.md").read_text(encoding="utf-8").split("\n---\n")[0]
        self.assertFalse(any(line in front for line in build.LOCK))
        yaml = (skill / "agents/openai.yaml").read_text(encoding="utf-8")
        self.assertIn('display_name: "To tickets"', yaml)
        self.assertNotIn("allow_implicit_invocation", yaml)


class StartNote(unittest.TestCase):
    """Off unless asked for, added once, and the user's own settings stay."""
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def install(self, *args, tool="claude"):
        return run("install.py", "--tool", tool, "--project", self.tmp, "--skill", "pr", *args)

    def test_off_by_default_and_in_a_dry_run(self):
        self.install()
        self.install("--start-note", "--dry-run")
        self.assertFalse((self.tmp / ".agents/start_note.py").exists())
        self.assertFalse((self.tmp / ".claude/settings.json").exists())

    def test_added_once_beside_the_users_own_hook(self):
        file = self.tmp / ".claude/settings.json"
        file.parent.mkdir()
        own = {"matcher": "startup", "hooks": [{"type": "command", "command": "mine"}]}
        file.write_text(json.dumps({"hooks": {"SessionStart": [own]}}), encoding="utf-8")
        self.install("--start-note")
        first = file.read_text(encoding="utf-8")
        self.assertIn("OK     .claude/settings.json", self.install("--start-note"))
        self.assertEqual(file.read_text(encoding="utf-8"), first)
        entries = json.loads(first)["hooks"]["SessionStart"]
        self.assertEqual((entries[0], len(entries), entries[1]["matcher"]), (own, 2, "startup|clear|compact"))
        hook = entries[1]["hooks"][0]
        r = subprocess.run([sys.executable, *(a.replace("${CLAUDE_PROJECT_DIR}", str(self.tmp)) for a in hook["args"])], capture_output=True, text=True, encoding="utf-8")
        self.assertIn("check the names and descriptions of the skills", r.stdout, r.stderr)

    def test_codex_gets_it_and_other_apps_are_told_that_they_do_not(self):
        self.install("--start-note", tool="codex")
        self.assertIn("SessionStart", (self.tmp / ".codex/hooks.json").read_text(encoding="utf-8"))
        self.assertIn("NONE   gemini", self.install("--start-note", tool="gemini"))

    def test_not_for_the_user_folder(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), "--tool", "claude", "--scope", "user", "--skill", "pr", "--start-note"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2, r.stdout)


if __name__ == "__main__":
    unittest.main()
