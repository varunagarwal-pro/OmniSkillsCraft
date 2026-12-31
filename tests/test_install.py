"""What an install must bring along: requirements, personas, fallbacks and every file that is named."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_repo import ROOT, run  # noqa: E402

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


class InstalledUpdates(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "temp"
        scratch.mkdir(exist_ok=True)
        fixture = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(fixture.cleanup)
        self.tmp = Path(fixture.name)
        self.release = self.tmp / "release"
        self.project = self.tmp / "project"
        self.project.mkdir()
        shutil.copytree(ROOT / "scripts", self.release / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        for folder in ("skills", "commands", "agents", "profiles", "protocols"):
            shutil.copytree(ROOT / folder, self.release / folder, ignore=shutil.ignore_patterns("__pycache__"))

    def cli(self, *args, code=0, env=None):
        result = subprocess.run([sys.executable, "-B", str(self.release / "scripts/install.py"),
                                 "--project", str(self.project), *args], capture_output=True, text=True,
                                encoding="utf-8", env=env)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def supply_change(self, path):
        source = self.release / path
        source.write_bytes(source.read_bytes() + b"\nUpdated release.\n")

    def test_preview_update_and_rollback_keep_the_installed_selection(self):
        folder = self.project / ".agents/skills"
        private = self.tmp / "private"
        (private / "research").mkdir(parents=True)
        (private / "research/SKILL.md").write_bytes(b"My private research\n")
        self.cli("--tool", "codex", "--skill", "research", "--skill", "test-driven-development", "--private", str(private))
        self.cli("--tool", "gemini", "--skill", "performance-optimization")
        self.cli("--tool", "codex", "--skill", "article-writing")
        unmanaged = folder / "my-own-skill"
        unmanaged.mkdir()
        (unmanaged / "SKILL.md").write_bytes(b"Mine\n")
        installed = folder / "test-driven-development/SKILL.md"
        local = folder / "performance-optimization/SKILL.md"
        local.write_bytes(local.read_bytes() + b"\nA local change.\n")
        line_endings = folder / "article-writing/SKILL.md"
        edited_endings = line_endings.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        line_endings.write_bytes(edited_endings)
        before = install.digest(self.project)
        before_bytes = installed.read_bytes()
        selection = install.read_state(folder)["items"]
        for skill in ("research", "test-driven-development", "performance-optimization", "article-writing"):
            self.supply_change(f"skills/{skill}/SKILL.md")

        preview = self.cli("--update", "--dry-run")
        self.assertIn("WOULD UPDATE", preview)
        self.assertIn("locally changed", preview)
        self.assertIn("private", preview)
        self.assertEqual(install.digest(self.project), before)
        self.cli("--update")
        self.assertTrue(installed.read_bytes().endswith(b"Updated release.\n"))
        self.assertTrue(local.read_bytes().endswith(b"A local change.\n"))
        self.assertEqual(line_endings.read_bytes(), edited_endings)
        self.assertEqual((folder / "research/SKILL.md").read_bytes(), b"My private research\n")
        self.assertEqual((unmanaged / "SKILL.md").read_bytes(), b"Mine\n")
        self.assertEqual(install.read_state(folder)["items"], selection)
        updated = install.digest(self.project)
        self.cli("--update")  # a no-op must leave the rollback point intact
        self.assertIn("WOULD RESTORE", self.cli("--rollback", "--dry-run"))
        self.assertEqual(install.digest(self.project), updated)
        self.cli("--rollback")
        self.assertEqual(installed.read_bytes(), before_bytes)
        self.assertTrue(local.read_bytes().endswith(b"A local change.\n"))
        self.assertEqual(install.read_state(folder)["items"], selection)

    def test_legacy_marker_and_command_update_with_safe_rollback(self):
        self.cli("--tool", "claude", "--skill", "spec-driven-development")
        skill = self.project / ".claude/skills/spec-driven-development"
        command = self.project / ".claude/commands/spec.md"
        marker = skill.parent / install.MARKER
        legacy = json.loads(marker.read_text(encoding="utf-8"))
        legacy["digests"][skill.name] = install.digest(skill)
        marker.write_text(json.dumps(legacy), encoding="utf-8")
        before = command.read_bytes(), (skill / "SKILL.md").read_bytes(), marker.read_bytes()
        self.supply_change("skills/spec-driven-development/SKILL.md")
        self.supply_change("commands/spec.md")
        self.cli("--tool", "claude", "--update")
        self.cli("--tool", "claude", "--check", "--strict")
        self.assertTrue(command.read_bytes().endswith(b"Updated release.\n"))
        changed = command.read_bytes()
        command.write_bytes(changed + b"My newer edit\n")
        self.assertIn("changed since the update", self.cli("--rollback", code=1))
        self.assertTrue((skill / "SKILL.md").read_bytes().endswith(b"Updated release.\n"))
        self.assertTrue(command.read_bytes().endswith(b"My newer edit\n"))
        command.write_bytes(changed)
        self.cli("--rollback")
        self.assertEqual((command.read_bytes(), (skill / "SKILL.md").read_bytes(), marker.read_bytes()), before)

    def test_filter_in_shared_folder_and_user_scope_keep_their_own_selection(self):
        home = self.tmp / "home"
        home.mkdir()
        env = os.environ | {"HOME": str(home), "USERPROFILE": str(home)}
        self.cli("--tool", "codex", "--skill", "research")
        self.cli("--tool", "gemini", "--skill", "performance-optimization")
        self.cli("--scope", "user", "--tool", "codex", "--skill", "research", env=env)
        for name in ("research", "performance-optimization"):
            self.supply_change(f"skills/{name}/SKILL.md")
        research = ".agents/skills/research/SKILL.md"
        other = self.project / ".agents/skills/performance-optimization/SKILL.md"
        project_before = (self.project / research).read_bytes(), other.read_bytes()
        self.cli("--tool", "gemini", "--update")
        self.assertTrue(other.read_bytes().endswith(b"Updated release.\n"))
        self.assertEqual((self.project / research).read_bytes(), project_before[0])
        self.cli("--scope", "user", "--update", env=env)
        self.assertTrue((home / research).read_bytes().endswith(b"Updated release.\n"))
        self.cli("--rollback")
        self.assertEqual(other.read_bytes(), project_before[1])
        self.assertTrue((home / research).read_bytes().endswith(b"Updated release.\n"))
        self.cli("--scope", "user", "--rollback", env=env)
        self.assertEqual((home / research).read_bytes(), project_before[0])

    def test_missing_retired_and_new_dependencies_leave_the_selection_intact(self):
        self.cli("--tool", "codex", "--skill", "research", "--skill", "test-driven-development", "--skill", "performance-optimization")
        folder = self.project / ".agents/skills"
        self.supply_change("skills/test-driven-development/SKILL.md")
        path = self.release / "skills/index.json"
        index = json.loads(path.read_text(encoding="utf-8"))
        extra = next(s for s in index["skills"] if s["name"] not in install.read_state(folder)["items"])
        skill = next(s for s in index["skills"] if s["name"] == "test-driven-development")
        skill.setdefault("requires", []).append(extra["name"])
        path.write_text(json.dumps(index), encoding="utf-8")
        shutil.rmtree(self.release / "skills/research")
        shutil.rmtree(folder / "performance-optimization")
        before = install.digest(folder)
        result = self.cli("--update")
        for message in ("absent in this checkout", "missing on disk", f"needs {extra['name']}"):
            self.assertIn(message, result)
        self.assertEqual(install.digest(folder), before)

    def test_interrupted_update_restores_both_content_and_receipts(self):
        self.cli("--tool", "codex", "--skill", "research", "--skill", "test-driven-development")
        folder = self.project / ".agents/skills"
        before = install.digest(folder)
        for name in ("research", "test-driven-development"):
            self.supply_change(f"skills/{name}/SKILL.md")
        crash = """
import os, sys
sys.path.insert(0, sys.argv.pop(1))
import install
original = install.rename
def rename(old, new):
    original(old, new)
    if old.name == 'test-driven-development' and new.name.startswith(install.OLD):
        os._exit(75)
install.rename = rename
install.main()
"""
        result = subprocess.run([sys.executable, "-B", "-c", crash, str(self.release / "scripts"),
                                 "--project", str(self.project), "--update"], capture_output=True)
        self.assertEqual(result.returncode, 75, result.stderr)
        self.assertTrue((folder / "research/SKILL.md").read_bytes().endswith(b"Updated release.\n"))
        self.assertFalse((folder / "test-driven-development").exists())
        self.assertIn("interrupted", self.cli("--update", "--dry-run", code=1))
        self.assertIn("interrupted", self.cli("--tool", "codex", "--uninstall", code=1))
        self.assertIn("Recovered", self.cli("--update"))
        self.assertEqual(install.digest(folder), before)
        self.cli("--check", "--strict")
        self.cli("--update")
        self.cli("--rollback")
        self.assertEqual(install.digest(folder), before)

    def test_update_keeps_saved_activation_settings_and_excludes_a_concurrent_writer(self):
        self.cli("--tool", "codex", "--skill", "handoff", "--skill", "task-tracking",
                 "--lock-manual", "--profile", "phase-cadence", "--protocols")
        folder = self.project / ".agents/skills"
        handoff = folder / "handoff/SKILL.md"
        before = handoff.read_bytes()
        self.assertIn(install.LOCK[0].encode(), before)
        binding = folder / "task-tracking/SKILL.md"
        self.assertIn(b"Binding protocol", binding.read_bytes())
        self.supply_change("skills/handoff/SKILL.md")
        self.supply_change("skills/task-tracking/SKILL.md")
        with install.installer_lock(self.project):
            self.assertIn("installer is running", self.cli("--update", code=1))
        self.assertEqual(handoff.read_bytes(), before)
        self.cli("--update")
        self.assertIn(install.LOCK[0].encode(), handoff.read_bytes())
        self.assertTrue(handoff.read_bytes().endswith(b"Updated release.\n"))
        self.assertIn(b"Binding protocol", binding.read_bytes())
        self.cli("--check", "--strict")
        self.cli("--rollback")
        self.assertEqual(handoff.read_bytes(), before)
        extra = next(s["name"] for s in INDEX["skills"] if not (folder / s["name"]).is_dir())
        profile = self.release / "profiles/phase-cadence.toml"
        text = profile.read_text(encoding="utf-8").replace("[requires]\n", f'[requires]\nhandoff = ["{extra}"]\n')
        profile.write_text(text, encoding="utf-8")
        self.assertIn(f"handoff: needs {extra}", self.cli("--update"))
        self.assertEqual(handoff.read_bytes(), before)


class Installed(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "temp"
        scratch.mkdir(exist_ok=True)
        fixture = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(fixture.cleanup)
        self.tmp = Path(fixture.name)

    def install(self, *args, tool="claude"):
        return run("install.py", "--tool", tool, "--project", self.tmp, *args)

    def command(self, *args, tool="claude", env=None):
        return subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), "--tool", tool,
                               "--project", str(self.tmp), *args], text=True, encoding="utf-8", capture_output=True, env=env)

    def test_shared_uninstall_preserves_opted_in_protocols_and_checks_a_missing_registry(self):
        self.install("--skill", "task-tracking", tool="gemini")
        self.install("--skill", "task-tracking", "--protocols", tool="codex")
        self.install("--uninstall", tool="codex")
        folder = self.tmp / ".agents/protocols"
        self.assertTrue((folder / "task-tracking/PROTOCOL.md").is_file())
        self.assertEqual(self.command("--check", "--strict", tool="gemini").returncode, 0)
        folder.rename(folder.with_name("borrowed-protocols"))
        broken = self.command("--check", "--strict", tool="gemini")
        self.assertEqual(broken.returncode, 1)
        self.assertIn("task-tracking", broken.stdout)
        self.install("--skill", "task-tracking", tool="gemini")
        self.assertEqual(self.command("--check", "--strict", tool="gemini").returncode, 0)

    def test_incomplete_custom_protocol_fails_without_replacing_user_files(self):
        custom = self.tmp / ".agents/protocols/task-tracking/notes.md"
        custom.parent.mkdir(parents=True)
        custom.write_text("user content", encoding="utf-8")
        result = self.command("--skill", "task-tracking", "--protocols", "--force")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("PROTOCOL.md or SKILL.md", result.stdout)
        self.assertEqual(custom.read_text(encoding="utf-8"), "user content")
        self.assertEqual(self.command("--check", "--strict").returncode, 1)

    def test_reinstall_repairs_a_missing_managed_protocol_entry_in_place(self):
        args = ("--skill", "task-tracking", "--protocols")
        self.install(*args, tool="codex")
        directory = self.tmp / ".agents/protocols/task-tracking"
        entry = directory / "PROTOCOL.md"
        expected = entry.read_bytes()
        note = directory / "notes.md"
        note.write_text("local protocol notes", encoding="utf-8")
        entry.unlink()
        broken = self.command("--check", "--strict", tool="codex")
        self.assertEqual(broken.returncode, 1)
        self.assertIn("MISSING task-tracking: run the installer again", broken.stdout)
        self.install(*args, "--dry-run", tool="codex")
        self.assertFalse(entry.exists())
        self.install(*args, tool="codex")
        self.assertEqual(entry.read_bytes(), expected)
        self.assertEqual(note.read_text(encoding="utf-8"), "local protocol notes")
        self.assertEqual(self.command("--check", "--strict", tool="codex").returncode, 0)

    def test_strict_check_distinguishes_an_occupied_managed_protocol_entry(self):
        args = ("--skill", "task-tracking", "--protocols")
        self.install(*args, tool="codex")
        entry = self.tmp / ".agents/protocols/task-tracking/PROTOCOL.md"
        entry.unlink()
        entry.mkdir()
        note = entry / "notes.md"
        note.write_text("local content", encoding="utf-8")

        result = self.command("--check", "--strict", tool="codex")
        self.assertEqual(result.returncode, 1)
        self.assertIn("BLOCKED task-tracking", result.stdout)
        self.assertIn("before reinstalling", result.stdout)
        self.assertNotIn("MISSING task-tracking: run the installer again", result.stdout)
        self.assertEqual(self.command(*args, "--force", tool="codex").returncode, 1)
        self.assertEqual(note.read_text(encoding="utf-8"), "local content")

    def test_protocol_registry_obstructions_get_the_same_check_and_install_diagnostic(self):
        args = ("--skill", "task-tracking", "--protocols")
        self.install(*args)
        for relative in (".agents/protocols", ".agents"):
            with self.subTest(path=relative):
                obstruction = self.tmp / relative
                saved = self.tmp / "saved-protocols"
                obstruction.rename(saved)
                obstruction.write_bytes(b"user-owned file")

                checked = self.command("--check", "--strict")
                install_attempt = self.command(*args, "--force")
                for result in (checked, install_attempt):
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("move the registry obstruction before reinstalling", result.stdout)
                    self.assertIn(str(obstruction), result.stdout)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertNotIn("MISSING", result.stdout)
                self.assertEqual(obstruction.read_bytes(), b"user-owned file")
                obstruction.unlink()
                saved.rename(obstruction)
                self.assertEqual(self.command("--check", "--strict").returncode, 0)

    def test_strict_reports_missing_custom_dependency_of_an_installed_command(self):
        custom = self.tmp / ".claude/skills/code-review-and-quality/SKILL.md"
        custom.parent.mkdir(parents=True)
        custom.write_text("custom review", encoding="utf-8")
        self.install("--skill", "code-simplification")
        self.assertEqual(self.command("--check", "--strict").returncode, 0)
        custom.unlink()
        broken = self.command("--check", "--strict")
        self.assertEqual(broken.returncode, 1)
        self.assertIn("/code-simplify needs code-review-and-quality", broken.stdout)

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

    def test_the_lock_comes_only_on_request_and_only_where_the_author_wants_it(self):
        locked = lambda tool, folder, name: install.LOCK[0] in (self.tmp / folder / name / "SKILL.md").read_text(encoding="utf-8").split("\n---\n")[0]
        env = os.environ | {key: str(self.tmp) for key in ("HOME", "USERPROFILE", "PATH")}
        for tool, folder in (("codex", ".agents/skills"), ("opencode", ".opencode/skills")):
            self.install("--skill", "to-tickets", "--skill", "pr", tool=tool)
            self.assertFalse(locked(tool, folder, "to-tickets"), tool)
            version = ("--opencode-version", "2.7.0") if tool == "opencode" else ()
            result = self.command("--skill", "to-tickets", "--skill", "pr", "--lock-manual", *version, tool=tool, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((locked(tool, folder, "to-tickets"), locked(tool, folder, "pr")), (True, False), tool)
        yaml = (self.tmp / ".agents/skills/to-tickets/agents/openai.yaml").read_text(encoding="utf-8")
        self.assertIn('display_name: "To tickets"', yaml)
        self.assertIn("allow_implicit_invocation: false", yaml)

    def test_opencode_rejects_unsupported_locks_before_writing_and_checks_a_saved_lock(self):
        env = os.environ | {key: str(self.tmp) for key in ("HOME", "USERPROFILE", "PATH")}
        flags = ("--skill", "handoff", "--lock-manual", "--agents-md")
        for extra, expected in (((), "No OpenCode CLI"), (("--opencode-version", "1.19.6"), "Version 1.19.6"),
                                (("--opencode-version", "2.7.0", "--link"), "requires copied skills")):
            result = self.command(*flags, *extra, tool="opencode", env=env)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(expected, result.stderr)
            self.assertEqual(list(self.tmp.iterdir()), [])
        version = ("--opencode-version", "2.7.0")
        result = self.command(*flags, *version, tool="opencode", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("LOCK   OpenCode 2.7.0", result.stdout)
        self.assertEqual(self.command("--check", "--strict", *version, tool="opencode", env=env).returncode, 0)
        check = self.command("--check", tool="opencode", env=env)
        self.assertEqual(check.returncode, 1, check.stdout + check.stderr)
        self.assertIn("UNSUPPORTED", check.stdout)
        marker = self.tmp / ".opencode/skills" / install.MARKER
        before = marker.read_bytes()
        handoff = marker.parent / "handoff/SKILL.md"
        locked = handoff.read_text(encoding="utf-8")
        handoff.write_text(locked.replace(install.LOCK[0], ""), encoding="utf-8")
        check = self.command("--check", *version, tool="opencode", env=env)
        self.assertEqual(check.returncode, 1, check.stdout + check.stderr)
        self.assertIn("INCOMPLETE handoff: OpenCode manual-only metadata", check.stdout)
        handoff.write_text(locked, encoding="utf-8", newline="\n")
        result = self.command("--skill", "pr", tool="opencode", env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(marker.read_bytes(), before)
        result = self.command("--skill", "pr", "--no-profile", tool="opencode", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(install.LOCK[0], (marker.parent / "handoff/SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(self.command("--check", "--strict", tool="opencode", env=env).returncode, 0)

    def test_opencode_lock_uses_the_detected_version_and_rejects_disagreement(self):
        with patch.object(install.shutil, "which", return_value="opencode"), patch.object(install.subprocess, "run") as run_version:
            run_version.return_value.stdout = "1.19.6\n"
            self.assertIn("Version 1.19.6", install.opencode_lock_error(None))
            self.assertIn("disagrees with --opencode-version 2.7.0", install.opencode_lock_error("2.7.0"))
            run_version.return_value.stdout = "2.7.0\n"
            self.assertIsNone(install.opencode_lock_error(None))
            run_version.return_value.stdout = "OpenCode version unknown\n"
            self.assertIn("Could not read the version", install.opencode_lock_error("2.7.0"))

    def test_reviewers_go_where_gemini_and_opencode_look(self):
        self.install("--skill", "shipping-and-launch", tool="gemini")
        self.install("--skill", "shipping-and-launch", tool="opencode")
        self.assertTrue((self.tmp / ".gemini/agents/code-reviewer.md").read_text(encoding="utf-8").startswith("---\nname: code-reviewer\n"))
        self.assertIn("\nmode: subagent\n---\n", (self.tmp / ".opencode/agents/code-reviewer.md").read_text(encoding="utf-8"))

    def test_each_app_gets_its_own_word_for_the_typed_text(self):
        self.assertIn("{{args}}", (ROOT / "commands/build.toml").read_text(encoding="utf-8"))
        self.assertIn("$ARGUMENTS", (ROOT / "commands/build.md").read_text(encoding="utf-8"))
        for file in [*(ROOT / "commands").glob("*.toml"), *(ROOT / ".github/prompts").glob("*.md")]:
            self.assertNotIn("$ARGUMENTS", file.read_text(encoding="utf-8"), file.name)

    def test_check_names_commands_and_reviewers_when_both_directories_disappear(self):
        self.install("--skill", "shipping-and-launch")
        companion_dirs = (self.tmp / ".claude/commands", self.tmp / ".claude/agents")
        for directory in companion_dirs:
            directory.rename(self.tmp / directory.name)
        r = subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), "--tool", "claude",
                            "--project", str(self.tmp), "--check"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("MISSING ship.md", r.stdout)
        self.assertIn("MISSING code-reviewer.md", r.stdout)
        self.install("--skill", "shipping-and-launch")
        self.assertNotIn("MISSING", self.install("--check"))

    def test_check_reports_changed_commands_and_reviewers_without_replacing_them(self):
        self.install("--skill", "shipping-and-launch", "--profile", "phase-cadence")
        command = [sys.executable, str(ROOT / "scripts/install.py"), "--tool", "claude",
                   "--project", str(self.tmp), "--check"]
        run_check = lambda *flags: subprocess.run([*command, *flags], capture_output=True, text=True, encoding="utf-8")
        clean = run_check("--strict")
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
        names = (".claude/skills/shipping-and-launch/SKILL.md", ".claude/commands/ship.md",
                 ".claude/agents/code-reviewer.md")
        for name in names:
            with (self.tmp / name).open("a", encoding="utf-8") as stream:
                stream.write("\nLocal fixture edit.\n")
        result = run_check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for name in ("shipping-and-launch", "ship.md", "code-reviewer.md"):
            self.assertIn(f"CHANGED {name}:", result.stdout)
        self.assertEqual(run_check("--strict").returncode, 1)
        for name in names:
            self.assertIn("Local fixture edit.", (self.tmp / name).read_text(encoding="utf-8"))

    def test_strict_check_requires_a_recorded_checksum_for_existing_accessories(self):
        self.install("--skill", "shipping-and-launch")
        marker = self.tmp / ".claude/agents/.omniskillscraft.json"
        state = json.loads(marker.read_text(encoding="utf-8"))
        state["digests"].pop("code-reviewer.md")
        marker.write_text(json.dumps(state), encoding="utf-8")
        r = subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), "--tool", "claude",
                            "--project", str(self.tmp), "--check", "--strict"], capture_output=True,
                           text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("UNVERIFIED code-reviewer.md:", r.stdout)
        self.assertNotIn("MISSING code-reviewer.md", r.stdout)

    def test_protocols_without_project_instructions_report_the_missing_companion(self):
        out = self.install("--skill", "task-tracking", "--protocols")
        self.assertIn("--agents-md", out)
        self.assertFalse((self.tmp / "AGENTS.md").exists())
        protocol = (self.tmp / ".agents/protocols/task-tracking/PROTOCOL.md").read_text(encoding="utf-8")
        self.assertIn("apply even if the project has no", protocol)

    def test_a_damaged_installation_is_named_and_repaired(self):
        self.install("--skill", "shipping-and-launch", "--skill", "incremental-implementation")
        (self.tmp / ".claude/commands/build.md").unlink()
        (self.tmp / ".claude/agents/code-reviewer.md").unlink()
        shutil.rmtree(self.tmp / ".claude/skills/diagnosing-bugs")
        r = subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), "--tool", "claude", "--project", str(self.tmp), "--check"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1)
        for words in ("MISSING build.md", "MISSING code-reviewer.md", "MISSING diagnosing-bugs"):
            self.assertIn(words, r.stdout)
        self.assertIn("REPAIR diagnosing-bugs", self.install("--skill", "pr"))
        self.assertNotIn("MISSING", self.install("--check"))
        self.install("--uninstall", "--skill", "test-driven-development")
        r = subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), "--tool", "claude", "--project", str(self.tmp), "--check"], capture_output=True, text=True, encoding="utf-8")
        self.assertIn("INCOMPLETE incremental-implementation needs test-driven-development", r.stdout)


class StartNote(unittest.TestCase):
    """Off unless asked for, added once, and the user's own settings stay."""
    def setUp(self):
        scratch = ROOT / "temp"
        scratch.mkdir(exist_ok=True)
        fixture = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(fixture.cleanup)
        self.tmp = Path(fixture.name)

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

    def test_codex_finds_it_from_a_subfolder_and_without_git(self):
        self.install("--start-note", tool="codex")
        hook = json.loads((self.tmp / ".codex/hooks.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"][0]["hooks"][0]
        (self.tmp / "a/b").mkdir(parents=True)
        for folder in (self.tmp, self.tmp / "a/b"):
            r = subprocess.run(hook["commandWindows" if sys.platform == "win32" else "command"], shell=True, cwd=folder, capture_output=True, text=True, encoding="utf-8")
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
