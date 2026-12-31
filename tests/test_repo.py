import hashlib, json, os, shutil, stat, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path

from tests.scratch import fixture_root

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402


def run(script, *args, ok=True):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    if ok and r.returncode:
        raise AssertionError(r.stdout + r.stderr)
    return r.stdout + r.stderr


def clone(case):
    """A copy of the repository, for tests that change it."""
    tmp = Path(tempfile.mkdtemp(dir=fixture_root()))
    case.addCleanup(shutil.rmtree, tmp, True)
    skip = ("temp", "private-skills", ".git", ".local-leak-patterns.txt")
    shutil.copytree(ROOT, tmp / "repo", ignore=lambda d, names: [n for n in names if n == "__pycache__" or (Path(d) == ROOT and n in skip)])
    return tmp / "repo"


def tool(repo, script, *args):
    r = subprocess.run([sys.executable, str(repo / "scripts" / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8", env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"})
    return r.returncode, r.stdout + r.stderr


class Install(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=fixture_root()))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_all_tools_then_uninstall(self):
        run("install.py", "--tool", "all", "--project", self.tmp, "--pack", "all")
        total = len(json.loads((ROOT / "skills" / "index.json").read_text(encoding="utf-8"))["skills"])
        for folder in (".claude/skills", ".agents/skills", ".github/skills", ".cursor/skills", ".opencode/skills"):
            self.assertEqual(len(list((self.tmp / folder).glob("*/SKILL.md"))), total, folder)
        run("install.py", "--tool", "all", "--project", self.tmp, "--uninstall")
        self.assertEqual(list(self.tmp.rglob("SKILL.md")), [])

    def test_never_replaces_a_folder_it_did_not_create(self):
        mine = self.tmp / ".claude" / "skills" / "test-driven-development"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("mine", encoding="utf-8")
        self.assertIn("SKIP", run("install.py", "--tool", "claude", "--project", self.tmp))
        self.assertEqual((mine / "SKILL.md").read_text(encoding="utf-8"), "mine")
        run("install.py", "--tool", "claude", "--project", self.tmp, "--uninstall")
        self.assertTrue(mine.exists())

    def test_profile_and_lock(self):
        run("install.py", "--tool", "claude", "--project", self.tmp, "--pack", "core,extras", "--profile", "phase-cadence", "--lock-manual")
        text = (self.tmp / ".claude/skills/test-driven-development/SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        self.assertIn("once per phase", text)
        self.assertIn("once per phase", (self.tmp / ".claude/commands/build.md").read_text(encoding="utf-8"))
        self.assertIn("disable-model-invocation: true", (self.tmp / ".claude/skills/to-tickets/SKILL.md").read_text(encoding="utf-8"))

    def test_single_skill_brings_its_siblings(self):
        run("install.py", "--tool", "agents", "--project", self.tmp, "--skill", "executing-plans")
        self.assertTrue((self.tmp / ".agents/skills/code-review-and-quality/code-reviewer.md").exists())

    def test_private_folder(self):
        private = self.tmp / "private" / "my-secret-skill"
        private.mkdir(parents=True)
        (private / "SKILL.md").write_text("---\nname: my-secret-skill\ndescription: x\n---\n", encoding="utf-8")
        run("install.py", "--tool", "claude", "--project", self.tmp, "--private", private.parent)
        self.assertTrue((self.tmp / ".claude/skills/my-secret-skill/SKILL.md").exists())


class Protocols(unittest.TestCase):
    """Binding rules: only on request, never replaced, and always ahead of the skill."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=fixture_root()))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.rules = self.tmp / ".agents/protocols"
        self.names = {p.parent.name for p in (ROOT / "protocols").glob("*/PROTOCOL.md")}

    def install(self, *args, tool="claude", ok=True):
        return run("install.py", "--tool", tool, "--project", self.tmp, *args, ok=ok)

    def text(self, skill, folder=".claude/skills"):
        return (self.tmp / folder / skill / "SKILL.md").read_text(encoding="utf-8")

    def test_only_on_request_and_kept_by_later_runs(self):
        self.install("--pack", "all")
        self.assertFalse(self.rules.exists())
        self.assertNotIn("Binding protocol", self.text("task-tracking"))
        self.assertIn("FILL IN", self.install("--skill", "pr", "--protocols"))
        self.assertEqual({p.parent.name for p in self.rules.glob("*/PROTOCOL.md")}, self.names)
        self.install("--skill", "task-tracking")
        for skill in (self.tmp / ".claude/skills").iterdir():
            if skill.is_dir() and "Binding protocol" in self.text(skill.name):
                line = next(l for l in self.text(skill.name).splitlines() if "Binding protocol" in l)
                for link in line.split("](")[1:]:
                    self.assertTrue((skill / link.split(")")[0]).is_file(), link)
        self.assertIn("Binding protocol", self.text("task-tracking"))
        self.assertIn("11 protocols", self.install("--check"))

    def test_an_existing_protocol_is_never_replaced(self):
        mine = self.rules / "task-tracking/SKILL.md"
        mine.parent.mkdir(parents=True)
        mine.write_text("my rule", encoding="utf-8")
        for extra in ([], ["--force"], ["--link"]):
            self.assertIn("KEEP", self.install("--pack", "infra", "--protocols", *extra))
            self.assertEqual([p.name for p in mine.parent.iterdir()], ["SKILL.md"])
            self.assertEqual(mine.read_text(encoding="utf-8"), "my rule")
        self.assertIn("protocols/task-tracking/SKILL.md", self.text("task-tracking"))
        self.assertFalse([p for p in self.rules.iterdir() if p.is_symlink()])
        self.install("--no-protocols")
        self.assertEqual([p.name for p in self.rules.iterdir()], ["task-tracking"])
        self.assertEqual(mine.read_text(encoding="utf-8"), "my rule")

    def test_removal_keeps_what_the_user_changed_and_what_others_use(self):
        self.install("--pack", "infra", "--protocols")
        self.install("--pack", "infra", "--protocols", tool="cursor")
        (self.rules / "task-tracking/PROTOCOL.md").write_text("changed", encoding="utf-8")
        self.install("--no-protocols", "--pack", "infra")
        self.assertNotIn("Binding protocol", self.text("task-tracking"))
        self.assertIn("Binding protocol", self.text("task-tracking", ".cursor/skills"))
        self.assertEqual(len(list(self.rules.glob("*/PROTOCOL.md"))), 11)
        self.install("--uninstall", tool="cursor")
        self.assertEqual(list(self.rules.glob("*/PROTOCOL.md")), [])
        self.assertEqual(len(list((self.tmp / ".agents/omniskillscraft-backup").glob("task-tracking-*/PROTOCOL.md"))), 1)

    def test_starter_rules(self):
        self.install("--skill", "pr", "--protocols", "--agents-md")
        self.assertIn("## Protocols", (self.tmp / "AGENTS.md").read_text(encoding="utf-8"))
        (self.tmp / "AGENTS.md").write_text("mine", encoding="utf-8")
        self.assertIn("protocol-rules.md", self.install("--skill", "pr", "--protocols", "--agents-md"))
        self.assertEqual((self.tmp / "AGENTS.md").read_text(encoding="utf-8"), "mine")

    def test_dry_run_and_profile(self):
        self.install("--pack", "core,infra", "--protocols", "--dry-run")
        self.assertEqual(list(self.tmp.iterdir()), [])
        self.install("--pack", "infra", "--protocols", "--profile", "phase-cadence")
        self.assertTrue(self.text("task-tracking").startswith("---\n"))

    def test_named_rules_exist(self):
        rules = (ROOT / "templates/protocol-rules.md").read_text(encoding="utf-8")
        import re
        for p in (ROOT / "protocols").glob("*/PROTOCOL.md"):
            for name in re.findall(r'AGENTS\.md`?,? (?:and )?"([A-Z][^"]+)"', p.read_text(encoding="utf-8")):
                self.assertIn(f"**{name}:**", rules, p.parent.name)

    def test_check_rejects_private_data(self):
        repo = clone(self)
        good = (repo / "protocols/task-tracking/PROTOCOL.md").read_text(encoding="utf-8")
        parts = ["my-real-server" + ".pro", "Z:" + "\\work\\x", "0123456789abcdef" * 2, "someone" + "@mail-host.com", "Confiden" + "tial/Keys", "198.51.100" + ".7 and 52.1.2" + ".3"]
        (repo / "protocols/task-tracking/PROTOCOL.md").write_text(good + "\n".join(parts), encoding="utf-8", newline="\n")
        code, out = tool(repo, "check.py")
        self.assertEqual(code, 1)
        for word in ("a real domain", "a path on", "an identifier", "of a person", "credential folder", "public IP address"):
            self.assertIn(word, out)


class Safety(unittest.TestCase):
    """The installer must never lose or expose anything that belongs to the user."""

    def setUp(self):
        self.top = Path(tempfile.mkdtemp(dir=fixture_root()))
        self.addCleanup(shutil.rmtree, self.top, True)
        self.tmp = self.top / "my project"
        self.skills = self.tmp / ".claude/skills"
        self.tmp.mkdir()

    def install(self, *args, ok=True, tool="claude"):
        return run("install.py", "--tool", tool, "--project", self.tmp, *args, ok=ok)

    def marker(self, data):
        self.skills.mkdir(parents=True)
        (self.skills / ".omniskillscraft.json").write_text(json.dumps(data), encoding="utf-8")

    def backups(self, folder=".claude"):
        return sorted(p.name.rsplit("-", 1)[0] for p in (self.tmp / folder / "omniskillscraft-backup").glob("*"))

    def private(self, name, text="mine"):
        d = self.top / "private" / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: x\n---\n{text}\n", encoding="utf-8")
        return d

    def test_marker_cannot_reach_outside_the_folder(self):
        outside = self.tmp / "precious"
        outside.mkdir()
        (outside / "f").write_text("x", encoding="utf-8")
        self.marker({"items": {"../../precious": ["claude"], str(outside): ["claude"], "..": ["claude"]}})
        self.install("--uninstall")
        self.install("--skill", "fork-maintenance", "--prune")
        self.assertTrue((outside / "f").exists())

    def test_marker_cannot_copy_a_private_folder_into_the_project(self):
        secret = self.top / "secret"
        secret.mkdir()
        (secret / "id_rsa").write_text("key", encoding="utf-8")
        self.marker({"items": {"n": ["claude"]}, "private": {"n": str(secret)}})
        self.install("--skill", "fork-maintenance", "--lock-manual")
        self.assertEqual(list(self.tmp.rglob("id_rsa")), [])

    def test_user_edits_are_backed_up(self):
        for action in (["--skill", "fork-maintenance"], ["--uninstall"], ["--skill", "pr", "--prune"]):
            with self.subTest(action):
                shutil.rmtree(self.tmp / ".claude", True)
                self.install("--skill", "fork-maintenance")
                (self.skills / "fork-maintenance/my-notes.md").write_text("notes", encoding="utf-8")
                self.install(*action)
                self.assertEqual(self.backups(), ["fork-maintenance"])
                self.assertEqual(len(list(self.tmp.rglob("my-notes.md"))), 1)

    def test_running_twice_makes_no_backup(self):
        self.install("--pack", "core", "--profile", "phase-cadence", "--lock-manual")
        self.install("--pack", "core")
        self.assertEqual(self.backups(), [])

    def test_prune_keeps_private_skills(self):
        self.private("secret")
        self.install("--skill", "pr", "--private", str(self.top / "private"))
        self.install("--skill", "fork-maintenance", "--prune")
        self.assertTrue((self.skills / "secret/SKILL.md").is_file())
        self.assertFalse((self.skills / "pr").exists())

    def test_force_backs_up(self):
        mine = self.skills / "fork-maintenance"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("mine", encoding="utf-8")
        self.install("--skill", "fork-maintenance", "--force")
        self.assertEqual(self.backups(), ["fork-maintenance"])

    def test_dry_run_changes_nothing(self):
        self.install("--pack", "core", "--dry-run", "--agents-md")
        self.assertEqual(list(self.tmp.iterdir()), [])
        self.install("--skill", "pr")
        before = sorted(self.tmp.rglob("*"))
        self.install("--uninstall", "--dry-run")
        self.assertEqual(sorted(self.tmp.rglob("*")), before)

    def test_failure_of_one_skill_keeps_the_others_managed(self):
        bad = self.private("aaa-broken")
        try:
            (bad / "link").symlink_to(bad / "missing")
        except OSError:
            self.skipTest("symlinks need extra rights here")
        out = self.install("--pack", "core", "--private", bad.parent, ok=False)
        self.assertIn("ERROR", out)
        self.install("--uninstall")
        self.assertEqual(list(self.tmp.rglob("SKILL.md")), [])

    def test_private_version_is_kept_and_never_edited_by_a_profile(self):
        self.private("subagent-driven-development")
        self.install("--pack", "core", "--private", self.top / "private", "--profile", "phase-cadence")
        self.assertIn("KEEP", self.install("--pack", "core"))
        text = (self.skills / "subagent-driven-development/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("mine", text)
        self.assertNotIn("once per phase", text)

    def test_private_folder_may_not_be_the_destination(self):
        self.install("--skill", "fork-maintenance")
        self.assertIn("same folder", self.install("--skill", "fork-maintenance", "--private", self.skills, ok=False))
        self.assertTrue((self.skills / "fork-maintenance/SKILL.md").exists())

    def test_read_only_files_can_be_updated_and_removed(self):
        d = self.private("my-skill")
        (d / "ro.txt").write_text("1", encoding="utf-8")
        os.chmod(d / "ro.txt", stat.S_IREAD)
        self.install("--skill", "pr", "--private", d.parent)
        (d / "SKILL.md").write_text("---\nname: my-skill\ndescription: y\n---\n", encoding="utf-8")
        self.install("--skill", "pr", "--private", d.parent)
        self.install("--uninstall")
        self.assertFalse((self.skills / "my-skill").exists())
        os.chmod(d / "ro.txt", stat.S_IWRITE)

    def test_lock_survives_another_tool(self):
        self.install("--skill", "to-tickets", "--lock-manual", tool="codex")
        self.install("--skill", "to-tickets", tool="gemini")
        d = self.tmp / ".agents/skills/to-tickets"
        self.assertIn("disable-model-invocation: true", (d / "SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("allow_implicit_invocation: false", (d / "agents/openai.yaml").read_text(encoding="utf-8"))

    def test_git_line_endings_are_not_an_edit(self):
        self.install("--pack", "core")
        for p in self.skills.rglob("*.md"):
            p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
        (self.skills / "pr/.DS_Store").write_text("x", encoding="utf-8")
        self.assertNotIn("CHANGED", self.install("--check"))
        self.install("--uninstall")
        self.assertEqual(self.backups(), [])

    def test_fingerprint_does_not_depend_on_the_system(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import install
        d = self.top / "d"
        for name in ("b/x", "B/x", "a.md", "SKILL.md", "Z"):
            (d / name).parent.mkdir(parents=True, exist_ok=True)
            (d / name).write_text("x", encoding="utf-8")
        h = hashlib.sha256()
        for rel in sorted({p.relative_to(d).as_posix() for p in d.rglob("*")}):      # the byte order of the names
            h.update(rel.encode() + b"\0")
            if (d / rel).is_file():
                h.update(hashlib.sha256(b"x").digest())
        self.assertEqual(install.digest(d), h.hexdigest())

    @unittest.skipUnless(sys.platform == "win32", "only Windows refuses to move open files")
    def test_open_file_leaves_the_skill_whole(self):
        self.install("--skill", "brainstorming", "--profile", "phase-cadence")
        before = sorted((self.skills / "brainstorming").rglob("*"))         # what it requires may go, this one stays whole
        with open(self.skills / "brainstorming/scripts/server.cjs", encoding="utf-8"):
            self.assertIn("ERROR", self.install("--uninstall", ok=False))
        self.assertEqual(sorted((self.skills / "brainstorming").rglob("*")), before)
        self.install("--uninstall")
        self.assertEqual((list(self.tmp.rglob("SKILL.md")), self.backups()), ([], []))

    def test_a_blocked_rename_keeps_the_installed_skill(self):
        self.install("--skill", "pr")
        skill = self.skills / "pr/SKILL.md"
        text = skill.read_bytes()
        code = ("import os,sys,runpy;real=os.replace\n"
                "def replace(a,b):\n"
                "    if '-new-' in str(a): raise PermissionError(13,'in use',str(a))\n"
                "    return real(a,b)\n"
                f"os.replace=replace;sys.argv=['install.py','--tool','claude','--project',{str(self.tmp)!r},'--skill','pr','--profile','phase-cadence','--protocols'];runpy.run_path({str(ROOT / 'scripts/install.py')!r},run_name='__main__')")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertIn("ERROR", r.stdout)
        self.assertEqual(skill.read_bytes(), text)
        self.assertEqual([p.name for p in self.skills.iterdir() if p.name.startswith(".omniskillscraft-")], [])

    def test_interrupted_run_is_repaired(self):
        self.install("--skill", "pr")
        marker = self.skills / ".omniskillscraft.json"
        shutil.copytree(ROOT / "skills/research", self.skills / "research")            # moved in, but not recorded yet
        shutil.copytree(ROOT / "skills/research", self.skills / ".omniskillscraft-new-teach")
        self.assertNotIn("SKIP", self.install("--skill", "research"))
        self.assertIn("research", json.loads(marker.read_text(encoding="utf-8"))["items"])
        self.assertFalse((self.skills / ".omniskillscraft-new-teach").exists())
        marker.write_text("{", encoding="utf-8")
        self.assertIn("damaged", self.install("--skill", "pr", ok=False))
        marker.unlink()
        self.assertNotIn("SKIP", self.install("--skill", "pr"))

    def test_unknown_fingerprint_means_backup(self):
        mine = self.skills / "my-own"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("mine", encoding="utf-8")
        (self.skills / ".omniskillscraft.json").write_text(json.dumps({"items": {"my-own": ["claude"]}}), encoding="utf-8")
        self.install("--uninstall")
        self.assertEqual(self.backups(), ["my-own"])

    def test_private_names(self):
        self.private("c++ (2)")
        self.assertIn("rename the folder", self.install("--private", self.top / "private", ok=False))
        shutil.rmtree(self.top / "private")
        self.private("PR")
        self.assertIn("rename the folder", self.install("--private", self.top / "private", ok=False))
        shutil.rmtree(self.top / "private")
        self.private("mine")
        self.install("--skill", "pr", "--private", self.top / "private")
        self.assertIn("--uninstall takes", self.install("--uninstall", "--private", self.top / "private", ok=False))
        self.install("--uninstall", "--skill", "mine")
        self.assertEqual([p.parent.name for p in self.skills.glob("*/SKILL.md")], ["pr"])

    def test_uninstall_only_removes(self):
        self.install("--pack", "core,knowledge")
        spec, test = self.tmp / ".claude/commands/spec.md", self.tmp / ".claude/commands/test.md"
        spec.write_text("edited", encoding="utf-8")
        test.unlink()
        self.install("--uninstall", "--skill", "research")
        self.assertEqual(spec.read_text(encoding="utf-8"), "edited")
        self.assertFalse(test.exists())

    def test_own_command_is_not_replaced(self):
        mine = self.tmp / ".claude/commands/plan.md"
        mine.parent.mkdir(parents=True)
        mine.write_text("mine", encoding="utf-8")
        self.assertIn("SKIP", self.install("--pack", "core"))
        self.install("--uninstall")
        self.assertEqual(mine.read_text(encoding="utf-8"), "mine")

    def test_no_profile_drops_lock_and_profile(self):
        self.install("--skill", "to-tickets", "--skill", "executing-plans", "--lock-manual", "--profile", "phase-cadence")
        self.assertTrue((self.skills / "subagent-driven-development").exists())          # the profile requires it
        self.install("--skill", "to-tickets", "--no-profile")
        self.assertNotIn("disable-model-invocation", (self.skills / "to-tickets/SKILL.md").read_text(encoding="utf-8"))
        self.assertNotIn("## Override:", (self.skills / "executing-plans/SKILL.md").read_text(encoding="utf-8"))

    def test_shared_folder_updates_the_commands_too(self):
        self.install("--pack", "core", tool="gemini")
        self.install("--pack", "core", "--profile", "phase-cadence", tool="codex")
        self.assertIn("once per phase", (self.tmp / ".gemini/commands/build.toml").read_text(encoding="utf-8"))

    def test_check_reports(self):
        self.assertIn("Nothing installed", self.install("--check", ok=False))
        self.install("--skill", "pr", "--skill", "research")
        (self.skills / "pr/SKILL.md").write_text("x", encoding="utf-8")
        shutil.rmtree(self.skills / "research")
        r = subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), "--check", "--tool", "claude", "--project", str(self.tmp)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("CHANGED pr", r.stdout)
        self.assertIn("MISSING research", r.stdout)

    def test_user_scope_uses_the_home_folder(self):
        home = self.top / "home"
        home.mkdir()
        env = os.environ | {"HOME": str(home), "USERPROFILE": str(home)}
        subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), "--tool", "claude", "--scope", "user", "--skill", "pr"], cwd=self.tmp, env=env, check=True, capture_output=True)
        self.assertTrue((home / ".claude/skills/pr/SKILL.md").exists())
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_output_survives_any_name(self):
        self.tmp = self.top / "\u043f\u0440\u043e\u0435\u043a\u0442"
        self.tmp.mkdir()
        r = subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), "--tool", "claude", "--skill", "pr", "--project", str(self.tmp)],
                           capture_output=True, env=os.environ | {"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"})
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_removed_skill_and_profile(self):
        repo = clone(self)
        args = ("--tool", "claude", "--project", self.tmp)
        self.assertEqual(tool(repo, "install.py", *args, "--skill", "teach", "--skill", "pr", "--profile", "phase-cadence")[0], 0)
        data = json.loads((repo / "skills/index.json").read_text(encoding="utf-8"))
        data["skills"] = [s for s in data["skills"] if s["name"] != "teach"]
        (repo / "skills/index.json").write_text(json.dumps(data), encoding="utf-8")
        shutil.rmtree(repo / "skills/teach")
        self.assertIn("OLD    teach", tool(repo, "install.py", *args, "--skill", "pr")[1])
        self.assertEqual(tool(repo, "install.py", *args, "--uninstall", "--skill", "teach")[0], 0)
        (repo / "profiles/phase-cadence.toml").unlink()
        self.assertIn("--no-profile", tool(repo, "install.py", *args, "--skill", "pr")[1])
        self.assertEqual(tool(repo, "install.py", *args, "--uninstall")[0], 0)
        self.assertEqual(list(self.tmp.rglob("*.md")), [])

    def test_links(self):
        try:
            (self.top / "probe").symlink_to(self.top)
        except OSError:
            self.skipTest("symlinks need extra rights here")
        self.install("--pack", "core", "--link", "--profile", "phase-cadence")
        self.assertTrue((self.skills / "brainstorming").is_symlink())
        self.assertFalse((self.skills / "test-driven-development").is_symlink())      # the profile edits it
        self.install("--uninstall")
        self.assertTrue((ROOT / "skills/brainstorming/SKILL.md").exists())

    def test_commands_follow_the_installed_skills(self):
        self.install("--pack", "core")
        self.assertFalse((self.tmp / ".claude/commands/ship.md").exists())
        self.install("--pack", "ops")
        self.assertTrue((self.tmp / ".claude/commands/ship.md").exists())
        self.assertTrue((self.tmp / ".claude/agents/security-auditor.md").exists())
        self.install("--uninstall", "--skill", "shipping-and-launch")
        self.assertFalse((self.tmp / ".claude/commands/ship.md").exists())
        self.assertFalse((self.tmp / ".claude/agents/security-auditor.md").exists())
        self.install("--pack", "ops", tool="copilot")
        self.assertTrue((self.tmp / ".github/agents/code-reviewer.agent.md").exists())

    def test_every_tool_name_works(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import install
        for name in [*install.TOOLS, *install.ALIASES]:
            with self.subTest(name):
                self.install("--skill", "pr", tool=name)
                place = self.tmp / install.TOOLS[install.ALIASES.get(name, name)][0]
                self.assertTrue((place / "pr/SKILL.md").exists())
                self.assertIn("1 from OmniSkillsCraft", self.install("--check", tool=name))
                self.install("--uninstall", tool=name)
                self.assertEqual(list(self.tmp.rglob("SKILL.md")), [])

    def test_opencode_gets_its_commands(self):
        self.install("--pack", "core", tool="opencode")
        self.assertTrue((self.tmp / ".opencode/commands/spec.md").exists())
        self.assertFalse((self.tmp / ".opencode/commands/ship.md").exists())
        self.install("--uninstall", tool="opencode")
        self.assertEqual(list(self.tmp.rglob("*.md")), [])

    def test_gemini_commands_get_the_profile(self):
        self.install("--pack", "core", "--profile", "phase-cadence", tool="gemini")
        self.assertIn("once per phase", (self.tmp / ".gemini/commands/build.toml").read_text(encoding="utf-8"))
        self.assertTrue((self.tmp / ".gemini/commands/planning.toml").exists())

    def test_mistakes_are_refused(self):
        for args in (["--uninstall", "--skill", "no-such-skill"], ["--private", self.top / "none"], ["--profile", "../x"]):
            self.assertNotIn("Traceback", self.install(*args, ok=False))
        for project in (ROOT, self.top / "typo"):
            r = subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), "--tool", "claude", "--project", str(project)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2, r.stdout)
        self.assertFalse((self.top / "typo").exists())


class Plugins(unittest.TestCase):
    """The plugin code runs against a stand-in for the agent."""
    COUNT = len(json.loads((ROOT / "skills/index.json").read_text(encoding="utf-8"))["skills"])

    def test_hermes_registers_every_skill(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("hermes_plugin", ROOT / ".hermes-plugin/__init__.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        seen = {}

        class Agent:
            def register_skill(self, name, path, description=""):
                assert isinstance(path, Path) and path.is_file()
                seen[name] = description
        module.register(Agent())
        self.assertEqual(len(seen), self.COUNT)
        self.assertTrue(all(len(d) > 20 and not d.startswith('"') for d in seen.values()))

    @unittest.skipUnless(shutil.which("node"), "needs Node.js")
    def test_opencode_registers_every_skill(self):
        code = """
import plugin, { OmniSkillsCraft } from './index.js';
import fs from 'node:fs';
const config = {}; await (await OmniSkillsCraft({})).config(config); await (await OmniSkillsCraft({})).config(config);
const seen = []; await plugin.setup({ skill: { transform: async (f) => f({ add: (s) => { if (s.id === 'pr') throw new Error('refused'); seen.push(s); } }) } });
await plugin.setup({});
console.log(JSON.stringify([config.skills.paths.length, fs.existsSync(config.skills.paths[0] + '/pr/SKILL.md'), seen.length, seen.every((s) => s.description.length > 20 && s.content && fs.existsSync(s.path))]));"""
        r = subprocess.run(["node", "--input-type=module", "-e", code], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.stdout.strip(), json.dumps([1, True, self.COUNT - 1, True]).replace(" ", ""), r.stderr[-500:])

    def test_muse_lists_every_skill(self):
        skills = json.loads((ROOT / ".muse-plugin/plugin.json").read_text(encoding="utf-8"))["capabilities"]["skills"]
        self.assertEqual(len(skills), self.COUNT)
        self.assertTrue(all((ROOT / s["path"]).is_file() for s in skills))


class Checks(unittest.TestCase):
    """check.py must notice real mistakes."""

    def test_check_finds_planted_faults(self):
        repo = clone(self)

        def add(rel, text):
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            with open(repo / rel, "a", encoding="utf-8", newline="\n") as f:
                f.write(text)

        def swap(rel, old, new):
            text = (repo / rel).read_text(encoding="utf-8")
            self.assertIn(old, text, rel)
            (repo / rel).write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")
        ips = ["192.168." + "7.9", "10.1." + "2.3", "172.16." + "5.6", "100.64." + "5.6", "fd12:3456:" + "789a::1"]
        add("skills/pr/SKILL.md", "hand edit 192.168." + "3.4\n")
        add("CONTRIBUTING.md", "\n" + "\n".join(f"The box is {ip}." for ip in ips) + "\nThe other is 2a01:4f8:" + "c0c:1234::1.\n[x](nope.md \"title\")\n")
        add("docs/temp/a.md", "gh" + "p_" + "a1B2" * 9 + "\n")
        add("docs/key.txt", "    -----BEGIN RSA PRIVATE" + " KEY-----\n    " + "Ab1+" * 12 + "\n")
        add("docs/bad.json", "{")
        add("docs/README.template.md", "`no-such-skill`\n")
        add(".local-leak-patterns.txt", "secret-project\n(\n")
        add("docs/name.md", "about secret-project\n")
        (repo / "docs/wide.md").write_text("x", encoding="utf-16")
        version = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))["version"]
        swap("plugin.json", f'"{version}",\n  "desc', '"9.9.9",\n  "desc')
        swap(".claude-plugin/plugin.json", '"name"', '"version": "1.0.0",\n  "name"')
        swap("profiles/phase-cadence.toml", "test-driven-development", "no-such-thing")
        swap(".gitignore", "/private-skills/\n", "")
        (repo / "skills/old-skill").mkdir()
        add("private-skills/a.md", "x")
        for args in (["init", "-q"], ["add", "-f", "private-skills/a.md"]):
            subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
        code, out = tool(repo, "check.py")
        self.assertEqual(code, 1)
        for fault in ("skills is out of date or hand-edited", *(f"private IP address {ip}" for ip in [*ips, "192.168." + "3.4"]), "public IP address 2a01:", "broken link nope.md", "different versions",
                      "private file is tracked", "private-skills is missing from .gitignore", "possible access token", "possible private key", "possible local pattern 1", "not a valid regular expression",
                      "bad.json", "UTF-16", "stops Claude Code users", "unknown skill no-such-thing", "old-skill has no SKILL.md", "names the skill no-such-skill"):
            self.assertIn(fault, out)

    def test_nothing_gets_lost_unnoticed(self):
        repo = clone(self)
        (repo / "skills/domain-modeling/GLOSSARY-FORMAT.md").write_text("short\n", encoding="utf-8")
        f = repo / "skills/android-service-reliability/SKILL.md"
        f.write_text(f.read_text(encoding="utf-8").replace("oom_score_adj", "x"), encoding="utf-8", newline="\n")
        code, out = tool(repo, "check.py")
        self.assertEqual(code, 1)
        self.assertIn("in no built skill", out)
        self.assertIn("no longer mentions 'oom_score_adj'", out)

    def test_a_written_skill_takes_no_stacked_parts(self):
        repo = clone(self)
        f = repo / "recipes/skills.toml"
        text = f.read_text(encoding="utf-8")
        f.write_text(text.replace('name = "grilling"\nwritten = true\n', 'name = "grilling"\nwritten = true\nrules = "- x"\n', 1), encoding="utf-8", newline="\n")
        self.assertIn("belongs into its text", tool(repo, "build.py")[1])

    def test_licence_follows_the_origin(self):
        repo = clone(self)
        recipes = repo / "recipes/skills.toml"
        text = recipes.read_text(encoding="utf-8")
        recipes.write_text(text.replace("[origin]\n", '[origin]\n"own/task-tracking" = { source = "superpowers", text = "test" }\n'), encoding="utf-8")
        self.assertEqual(tool(repo, "build.py")[0], 0)
        self.assertIn("Jesse Vincent", (repo / "skills/task-tracking/NOTICE.md").read_text(encoding="utf-8"))
        recipes.write_text(text.replace("[origin]\n", '[origin]\n"own/task-tracking" = "Somebody"\n'), encoding="utf-8")
        before = sorted((repo / "skills").rglob("*"))
        self.assertIn("needs a source", tool(repo, "build.py")[1])
        self.assertEqual(sorted((repo / "skills").rglob("*")), before)          # a failed build changes nothing

    @unittest.skipUnless(sys.platform == "win32", "only Windows refuses to move open files")
    def test_build_is_all_or_nothing(self):
        repo = clone(self)
        before = {p: p.stat().st_size for p in repo.rglob("*") if p.is_file()}
        with open(repo / "skills/pr/SKILL.md", encoding="utf-8"):
            self.assertIn("nothing was changed", tool(repo, "build.py")[1])
        self.assertEqual({p: p.stat().st_size for p in repo.rglob("*") if p.is_file()}, before)

    def test_build_refuses_a_folder_in_use(self):
        tmp = Path(tempfile.mkdtemp(dir=fixture_root()))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "skills").mkdir()
        self.assertIn("not empty", run("build.py", "--out", tmp, ok=False))
        self.assertTrue((tmp / "skills").exists())

    def test_half_a_block_stops_the_build(self):
        with self.assertRaisesRegex(build.BuildError, "in half"):
            build.sections("## A\n<my-template>\n## B\n</my-template>\n", ["A"], "x")


class Regressions(unittest.TestCase):
    """One test for each fault found in review."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=fixture_root()))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def count(self, folder):
        return len(list((self.tmp / folder).glob("*/SKILL.md")))

    def install(self, tool, *args):
        return run("install.py", "--tool", tool, "--project", self.tmp, *args)

    def test_adding_one_skill_keeps_the_rest(self):
        self.install("claude", "--pack", "core")
        before = self.count(".claude/skills")
        self.install("claude", "--skill", "fork-maintenance")
        self.assertEqual(self.count(".claude/skills"), before + 1)
        self.install("claude", "--skill", "fork-maintenance", "--prune")
        self.assertEqual(self.count(".claude/skills"), 1)

    def test_shared_folder_keeps_each_tools_skills(self):
        self.install("codex", "--pack", "core")
        core = self.count(".agents/skills")
        self.install("gemini", "--pack", "web", "--prune")
        self.assertGreater(self.count(".agents/skills"), core)
        self.install("gemini", "--uninstall")
        self.assertEqual(self.count(".agents/skills"), core)

    def test_removing_one_skill_removes_only_that_one(self):
        self.install("claude", "--pack", "core")
        before = self.count(".claude/skills")
        self.install("claude", "--uninstall", "--skill", "executing-plans")
        self.assertEqual(self.count(".claude/skills"), before - 1)

    def test_option_refresh_does_not_take_over_another_tools_skills(self):
        self.install("codex", "--pack", "core")
        core = self.count(".agents/skills")
        self.install("gemini", "--pack", "web", "--profile", "phase-cadence")
        self.install("codex", "--uninstall")
        self.assertLess(self.count(".agents/skills"), core)

    def test_profile_reaches_helpers_and_survives_updates(self):
        self.install("claude", "--pack", "core")
        self.install("claude", "--skill", "fork-maintenance", "--profile", "phase-cadence")
        base = self.tmp / ".claude/skills"
        read = lambda p: (base / p).read_text(encoding="utf-8")
        helper = "subagent-driven-development/implementer-prompt.md"
        self.assertNotIn("Commit your work", read(helper))
        self.assertNotIn("git commit", read("writing-plans/SKILL.md"))
        self.assertTrue((base / "subagent-driven-development/scripts/phase-diff").exists())
        self.install("claude", "--pack", "core")              # no --profile: it is remembered
        self.assertNotIn("Commit your work", read(helper))
        self.assertEqual(read("executing-plans/SKILL.md").count("## Override:"), 1)
        self.install("claude", "--pack", "core", "--no-profile")
        self.assertIn("Commit your work", read(helper))

    @unittest.skipIf(sys.platform == "win32" or not shutil.which("bash") or not shutil.which("git"), "needs bash and git")
    def test_phase_diff_includes_new_files_and_leaves_index_alone(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.tmp), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True, text=True).stdout
        git("init", "-q")
        (self.tmp / "a.txt").write_text("old\n")
        (self.tmp / ".gitignore").write_text("/temp/\n")
        git("add", "a.txt", ".gitignore")
        git("commit", "-qm", "base")
        self.install("claude", "--skill", "subagent-driven-development", "--profile", "phase-cadence")
        (self.tmp / "a.txt").write_text("staged only\n")
        git("add", "a.txt")
        (self.tmp / "a.txt").write_text("old\n")
        (self.tmp / "new file.txt").write_text("brand new\n")
        script = self.tmp / ".claude/skills/subagent-driven-development/scripts/phase-diff"
        subprocess.run(["bash", str(script), "temp/review.diff", "--staged", "a.txt",
                        "--unstaged", "a.txt", "--new", "new file.txt"],
                       cwd=self.tmp, check=True, capture_output=True)
        out = (self.tmp / "temp/review.diff").read_text()
        self.assertIn("+staged only", out.split("## Staged")[1].split("## Not staged")[0])
        self.assertIn("+brand new", out)
        self.assertEqual(git("diff", "--cached", "--name-only").strip(), "a.txt")

    def test_remote_logo_is_off_by_default(self):
        js = (ROOT / "skills/brainstorming/scripts/server.cjs").read_text(encoding="utf-8")
        self.assertIn("!isTruthyEnv(process.env.SUPERPOWERS_ENABLE_LOGO)", js)


class Documents(unittest.TestCase):
    def test_every_skill_and_source_is_documented(self):
        read = lambda p: (ROOT / p).read_text(encoding="utf-8")
        guide, readme, upstream = read("SKILLS_GUIDE.md"), read("README.md"), read("docs/UPSTREAM_MAP.md")
        router = read("skills/using-agent-skills/SKILL.md")
        for s in json.loads(read("skills/index.json"))["skills"]:
            for text in (guide, readme, upstream, router):
                self.assertIn(f"`{s['name']}`", text)
        for src in ("addy", "matt", "superpowers"):
            for md in (ROOT / "sources" / src).glob("*/SKILL.md"):
                self.assertIn(f"| `{md.parent.name}` |", upstream)

    def test_no_placeholder_left(self):
        for name in ("SKILLS_GUIDE.md", "README.md"):
            self.assertNotIn("{{", (ROOT / name).read_text(encoding="utf-8"))

    def test_every_skill_carries_its_licences(self):
        for d in (ROOT / "skills").iterdir():
            if d.is_dir():
                self.assertIn("Copyright", (d / "NOTICE.md").read_text(encoding="utf-8"), d.name)


class AgentsFile(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=fixture_root()))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_created_when_missing(self):
        run("install.py", "--tool", "claude", "--project", self.tmp, "--agents-md")
        self.assertIn("Project rules", (self.tmp / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual((self.tmp / "CLAUDE.md").read_text(encoding="utf-8"), "@AGENTS.md\n")
        (self.tmp / "CLAUDE.md").unlink()
        run("install.py", "--tool", "all", "--project", self.tmp, "--agents-md")
        self.assertTrue((self.tmp / "CLAUDE.md").exists())

    def test_existing_file_is_never_touched(self):
        (self.tmp / "AGENTS.md").write_text("my rules", encoding="utf-8")
        for args in ((), ("--force",), ("--uninstall",)):
            run("install.py", "--tool", "claude", "--project", self.tmp, "--agents-md", *args)
            self.assertEqual((self.tmp / "AGENTS.md").read_text(encoding="utf-8"), "my rules")


class SkillScripts(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=fixture_root()))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def script(self, path, *args):
        r = subprocess.run([sys.executable, str(ROOT / "skills" / path), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
        return r.returncode, r.stdout + r.stderr

    def test_text_repair(self):
        good = "Caf\u00e9 \u2014 \U0001f600 na\u00efve 4\u00d7\u20136\u00d7\n"
        bad = "".join(bytes([b]).decode("cp1252") if b not in (0x81, 0x8d, 0x8f, 0x90, 0x9d) else chr(b) for b in good.encode("utf-8"))
        f = self.tmp / "a.md"
        f.write_bytes(good.encode("utf-8"))
        self.assertEqual(self.script("text-encoding-repair/scripts/scan_text.py", f)[0], 0)
        f.write_bytes(("\ufeff" + bad).encode("utf-8"))
        before = f.read_bytes()
        self.assertEqual(self.script("text-encoding-repair/scripts/scan_text.py", f, "--fix")[0], 1)
        self.assertEqual(f.read_bytes(), before)
        self.script("text-encoding-repair/scripts/scan_text.py", f, "--fix", "--apply")
        self.assertEqual(f.read_bytes().decode("utf-8"), good)

    def test_android_release_scripts(self):
        folder = "android-release-engineering/scripts/"
        (self.tmp / "app").mkdir()
        gradle = self.tmp / "app" / "build.gradle.kts"
        gradle.write_text('versionCode = 57\nversionName = "2.3.9"\n', encoding="utf-8")
        bump = lambda code, *a: self.script(folder + "bump_version.py", "--project", self.tmp, "--name", "2.4.0", "--code", code, *a)
        self.assertEqual(bump(58, "--dry-run")[0], 0)
        self.assertIn("57", gradle.read_text(encoding="utf-8"))
        self.assertNotEqual(bump(57)[0], 0)
        self.assertEqual(bump(58)[0], 0)
        self.assertEqual(gradle.read_text(encoding="utf-8"), 'versionCode = 58\nversionName = "2.4.0"\n')

        (self.tmp / "gradle.properties").write_text("VERSION_CODE=58\n", encoding="utf-8")
        gradle.unlink()
        groovy, manifest, readme = self.tmp / "app" / "build.gradle", self.tmp / "app/src/main/AndroidManifest.xml", self.tmp / "README.md"
        manifest.parent.mkdir(parents=True)
        groovy.write_text('def baseVersion = "2.3.9"\n', encoding="utf-8")
        manifest.write_text('android:versionCode="58" android:versionName="v2.3.9"', encoding="utf-8")
        readme.write_text("v2.3.9, 12.3.9, 2.3.91 and 2.3.9.", encoding="utf-8")
        self.assertEqual(bump(59, "--also", "README.md")[0], 0)
        self.assertEqual(groovy.read_text(encoding="utf-8"), 'def baseVersion = "2.4.0"\n')
        self.assertEqual(manifest.read_text(encoding="utf-8"), 'android:versionCode="59" android:versionName="v2.4.0"')
        self.assertEqual(readme.read_text(encoding="utf-8"), "v2.4.0, 12.3.9, 2.3.91 and 2.4.0.")

        apk = self.tmp / "a.apk"
        with zipfile.ZipFile(apk, "w") as z:
            for name in ("lib/arm64-v8a/a.so", "lib/arm64-v8a/b.so", "lib/armeabi-v7a/a.so"):
                z.writestr(name, "x")
        code, out = self.script(folder + "inspect_apk.py", apk)
        self.assertEqual((code, "MISSING b.so" in out), (1, True))
        self.assertEqual(self.script(folder + "make_manifest.py", apk, "--name", "2.4.0", "--code", 58, "--url", "https://example.com/a.apk", "--out", self.tmp / "u.json")[0], 0)
        self.assertEqual(json.loads((self.tmp / "u.json").read_text(encoding="utf-8"))["sha256"], hashlib.sha256(apk.read_bytes()).hexdigest())

    def test_correct_text_is_never_changed(self):
        f = self.tmp / "a.md"
        good = "\u201eSpa\u00df\u201c \u201cCAF\u00c9\u201d \u00bbMEN\u00dc\u00ab\n\u00ab\u00c9T\u00c9\u00bb \u00abcaf\u00e9\u2026\u00bb Spa\u00df\u2026\nFu\u00df\u2013Ball 3\u00d7\u2026\u00bb IRM\u00c3\u201d VOIL\u00c0\u00b9\n"
        f.write_bytes(good.encode("utf-8"))
        code, out = self.script("text-encoding-repair/scripts/scan_text.py", f, "--fix", "--apply")
        self.assertEqual((code, f.read_bytes().decode("utf-8")), (0, good), out)
        f.write_bytes("a\ufffdb\n".encode("utf-8"))
        self.assertEqual(self.script("text-encoding-repair/scripts/scan_text.py", f, "--fix", "--apply")[0], 1)

    def test_bump_version_updates_kotlin_setters_and_refuses_computed_values(self):
        app = self.tmp / "app"
        app.mkdir()
        gradle = app / "build.gradle.kts"
        old = 'versionCode.set(57)\nversionName.set("2.3.9")\n'
        script = "android-release-engineering/scripts/bump_version.py"
        args = ("--project", self.tmp, "--name", "2.4.0", "--code", 58)
        gradle.write_text(old, encoding="utf-8")
        code, output = self.script(script, *args, "--dry-run")
        self.assertEqual(code, 0, output)
        self.assertEqual(gradle.read_text(encoding="utf-8"), old)
        code, output = self.script(script, *args)
        self.assertEqual(code, 0, output)
        self.assertEqual(gradle.read_text(encoding="utf-8"), 'versionCode.set(58)\nversionName.set("2.4.0")\n')
        for key, literal, expression in (("versionCode", "57", "57 + offset"), ("versionName", '"2.3.9"', '"2.3.9" + suffix')):
            with self.subTest(key=key):
                computed = old.replace(f"{key}.set({literal})", f"{key}.set({expression})")
                gradle.write_text(computed, encoding="utf-8")
                code, output = self.script(script, *args)
                self.assertNotEqual(code, 0, output)
                self.assertEqual(gradle.read_text(encoding="utf-8"), computed)

    GOOD = ["\u201eSpa\u00df\u201c \u201eCAF\u00c9\u201c", "\u00abCAF\u00c9\u00bb", "\u201cAV\u00d3\u201d", "\u201ePR\u0158\u00cd\u201c", "\u201eT\u00d3\u201c", "\u201cC\u00d4\u201d", "\u201cB\u00dcY\u00dc\u201d",
            "\u00d7\u2026\u00d7\u2026\u00d7\u2026", "IRM\u00c3\u00a0e", "\u00abol\u00e1\u00bb\u2026", "\u00abTom\u00e1\u0161\u00bb", "IRM\u00c3\u2013disse", "CAF\u00c9\u2019s", "4\u00d7\u20136\u00d7", "\u00abcaf\u00e9\u2026\u00bb"]
    REAL = ["\u00d6sterreich", "\u00c4gypten", "\u00c7a va", "FRAN\u00c7AIS", "\u010de\u0161tina", "dzi\u0119kuj\u0119", "\u015broda", "\u015feker", "\u0130stanbul", "Vi\u1ec7t", "Ph\u1edf", "\u20ac5", "\u0153uvre",
            "\u4e2d\u6587", "\u043d\u0435", "\u0434\u0430", "voil\u00e0", "a \u2014 b", "\u2705 ok", "\U0001f600", "\u2192", "\u041f\u0440\u0438\u0432\u0435\u0442", "\u0395\u03bb\u03bb\u03ac\u03b4\u03b1"]

    def test_every_sequence_is_judged_by_itself(self):
        sys.path.insert(0, str(ROOT / "skills/text-encoding-repair/scripts"))
        import scan_text

        def garble(s, latin1=False):
            return "".join(chr(b) if latin1 or b in (0x81, 0x8d, 0x8f, 0x90, 0x9d) else bytes([b]).decode("cp1252") for b in s.encode("utf-8"))
        dash = garble("\u2014")
        for text in self.GOOD:
            self.assertEqual(scan_text.repair(text), text, ascii(text))
            self.assertEqual(scan_text.repair(f"{text} {dash} {text}"), f"{text} \u2014 {text}", ascii(text))
        for text in self.REAL:
            self.assertEqual(scan_text.repair(garble(text)), text, ascii(text))
            self.assertEqual(scan_text.repair(garble(text, True)), text, ascii(text))
            self.assertEqual(scan_text.repair(garble(garble(text))), text, ascii(text))

    def test_scan_reports_what_it_cannot_repair(self):
        f = self.tmp / "a.md"
        for data in (b"caf\xe9 latin", b"C:\x0build\n", "a\ufffdb".encode()):
            f.write_bytes(data)
            self.assertEqual(self.script("text-encoding-repair/scripts/scan_text.py", f)[0], 1, data)
            self.assertEqual(self.script("text-encoding-repair/scripts/scan_text.py", f, "--fix", "--apply")[0], 1, data)

    def test_other_alphabets_are_repaired(self):
        good = "\u041f\u0440\u0438\u0432\u0435\u0442\n"
        bad = "".join(bytes([b]).decode("cp1252") if b not in (0x81, 0x8d, 0x8f, 0x90, 0x9d) else chr(b) for b in good.encode("utf-8"))
        f = self.tmp / "a.md"
        f.write_bytes(bad.encode("utf-8"))
        self.script("text-encoding-repair/scripts/scan_text.py", f, "--fix", "--apply")
        self.assertEqual(f.read_bytes().decode("utf-8"), good)

    def test_bump_version_stops_at_flavours_and_skips_comments(self):
        (self.tmp / "app").mkdir()
        f = self.tmp / "app/build.gradle"
        script = "android-release-engineering/scripts/bump_version.py"
        bump = lambda *a: self.script(script, "--project", self.tmp, "--name", "2.0.0", "--code", 58, *a)
        f.write_text("versionCode 57\nversionCode 1057\n", encoding="utf-8")
        self.assertIn("different version codes", bump()[1])
        self.assertIn("1057", f.read_text(encoding="utf-8"))
        for text in ("versionCode = 1_057\n", "versionCode = 5 * 10 + 7\n"):
            f.write_text(text, encoding="utf-8")
            self.assertIn("calculates", bump()[1])
            self.assertEqual(f.read_text(encoding="utf-8"), text)
        f.write_text('versionCode 57\nversionName "1.0-free"\nversionName "1.0-paid"\n', encoding="utf-8")
        self.assertIn("different version names", bump()[1])
        f.write_text('// versionCode 3 was first\nversionCode 57\nversionName "1.0.0"\n', encoding="utf-8")
        self.assertEqual(bump("--also", "app/build.gradle")[0], 0)
        self.assertEqual(f.read_text(encoding="utf-8"), '// versionCode 3 was first\nversionCode 58\nversionName "2.0.0"\n')

    @unittest.skipIf(not shutil.which("bash") or sys.platform == "win32", "needs a POSIX bash")
    def test_run_remote_runs_the_whole_script(self):
        fake = self.tmp / "ssh"                       # stands in for the server
        fake.write_text('#!/usr/bin/env bash\nexec sh -c "${@: -1}"\n', encoding="utf-8")
        fake.chmod(0o755)
        script = self.tmp / "s.sh"
        script.write_bytes(b"\xef\xbb\xbfecho start\r\ncat >/dev/null\r\necho end\r\nexit 7\r\n")
        r = subprocess.run([sys.executable, str(ROOT / "skills/remote-server-administration/scripts/run_remote.py"), str(script), "--host", "h"],
                           capture_output=True, text=True, env=os.environ | {"PATH": f"{self.tmp}{os.pathsep}{os.environ['PATH']}"})
        self.assertIn("end", r.stdout)
        self.assertIn("FAIL  h  (7)", r.stdout)

    @unittest.skipIf(not shutil.which("bash") or "System32" in (shutil.which("bash") or ""), "needs a POSIX bash")
    def test_run_remote_cleans_up_in_a_folder_with_a_space(self):
        sys.path.insert(0, str(ROOT / "skills/remote-server-administration/scripts"))
        import run_remote
        folder = self.tmp / "with space"
        folder.mkdir()
        script = b"echo done\n"
        r = subprocess.run(["bash", "-c", run_remote.REMOTE % len(script)], input=script, capture_output=True, env=os.environ | {"TMPDIR": folder.as_posix()})
        self.assertEqual(r.stdout.strip(), b"done", r.stderr)
        self.assertEqual(list(folder.iterdir()), [])

    def test_a_lost_backslash_is_found_and_a_backup_kept(self):
        f = self.tmp / "a.md"
        f.write_text("see D:" + "\temp/x\n\tindented code\na\tb = 1\n".replace("a\tb", "| a |\tB"), encoding="utf-8")
        code, out = self.script("text-encoding-repair/scripts/scan_text.py", f)
        self.assertEqual((code, out.count(": tab:")), (1, 1), out)
        f.write_text("caf\u00c3\u00a9\n", encoding="utf-8")
        self.script("text-encoding-repair/scripts/scan_text.py", f, "--fix", "--apply", "--backup")
        self.assertEqual((f.read_text(encoding="utf-8"), (self.tmp / "a.md.bak").read_text(encoding="utf-8")), ("caf\u00e9\n", "caf\u00c3\u00a9\n"))

    def test_capture_recognises_player_errors(self):
        sys.path.insert(0, str(ROOT / "skills/fire-tv-diagnostics/scripts"))
        import capture_logs
        for line in ("W MediaPlayer: Error (1,-1001)", "I Player: playback error: 1001", "E/AndroidRuntime: FATAL EXCEPTION"):
            self.assertTrue(capture_logs.ERRORS.search(line), line)
        self.assertFalse(capture_logs.ERRORS.search("I Player: errorless start"))

    def test_capture_stops_a_hanging_adb(self):
        sys.path.insert(0, str(ROOT / "skills/fire-tv-diagnostics/scripts"))
        import capture_logs

        class Hanging:
            calls = []

            def terminate(self):
                self.calls.append("terminate")

            def kill(self):
                self.calls.append("kill")

            def wait(self, timeout=None):
                if "kill" not in self.calls:
                    raise subprocess.TimeoutExpired("adb", timeout) if timeout else AssertionError("waits for ever")
        capture_logs.stop(Hanging())
        self.assertEqual(Hanging.calls, ["terminate", "kill"])

    def test_run_remote_reports_a_failed_host(self):
        script = self.tmp / "s.sh"
        script.write_text("true\n", encoding="utf-8")
        code, out = self.script("remote-server-administration/scripts/run_remote.py", script, "--host", "nobody@127.0.0.1", "--port", 1, "--timeout", 20)
        self.assertEqual((code, "FAIL  nobody@127.0.0.1" in out), (1, True))

    def test_dns_lists(self):
        block, allow = self.tmp / "b.txt", self.tmp / "a.txt"
        block.write_text("# note\nads.example.com\n0.0.0.0 t.example.net\n||x.example.org^\n", encoding="utf-8")
        allow.write_text("ok.example.com\n", encoding="utf-8")
        script = "dns-filter-management/scripts/check_lists.py"
        self.assertEqual(self.script(script, "--block", block, "--allow", allow)[0], 0)
        allow.write_text("ads.example.com\nads.example.com\nhttps://bad.example.com/x\n", encoding="utf-8")
        code, out = self.script(script, "--block", block, "--allow", allow)
        self.assertEqual(code, 1)
        for word in ("duplicate", "also allowed", "not a plain hostname"):
            self.assertIn(word, out)
        block.write_text("ads.example.com\n@@||ok.example.com^\n255.255.255.255 broadcasthost\nfe80::1%lo0 localhost\n", encoding="utf-8")
        allow.write_text("fine.example.com\n", encoding="utf-8")
        code, out = self.script(script, "--block", block, "--allow", allow)
        self.assertEqual((code, "1 blocked, 2 allowed" in out), (0, True), out)


class Sync(unittest.TestCase):
    def fake_upstream(self):
        tmp = Path(tempfile.mkdtemp(dir=fixture_root()))
        self.addCleanup(shutil.rmtree, tmp, True)
        for d in (ROOT / "sources" / "superpowers").iterdir():
            shutil.copytree(d, tmp / "skills" / d.name)
        return tmp

    def test_identical_upstream_is_up_to_date(self):
        self.assertIn("Already up to date", run("sync.py", "--superpowers", self.fake_upstream()))

    def test_change_is_reported_and_not_written(self):
        up = self.fake_upstream()
        f = up / "skills" / "systematic-debugging" / "SKILL.md"
        f.write_text(f.read_text(encoding="utf-8") + "\nnew line\n", encoding="utf-8")
        repo = clone(self)
        before = (repo / "sources/superpowers/systematic-debugging/SKILL.md").read_bytes()
        out = tool(repo, "sync.py", "--superpowers", up)[1]
        self.assertIn("CHANGED  systematic-debugging  -> diagnosing-bugs", out)
        self.assertEqual(before, (repo / "sources/superpowers/systematic-debugging/SKILL.md").read_bytes())

    def test_a_shared_file_names_every_skill_that_uses_it(self):
        up = self.fake_upstream()
        with open(up / "skills/brainstorming/builder-check-prompt.md", "a", encoding="utf-8") as f:
            f.write("\nnew\n")
        self.assertRegex(tool(clone(self), "sync.py", "--superpowers", up)[1], r"CHANGED  brainstorming  -> .*spec-driven-development")

    def test_broken_upstream_changes_nothing(self):
        repo = clone(self)
        record = repo / "sources/UPSTREAM.json"
        before = {p.relative_to(repo): p.read_bytes() for p in (repo / "sources").rglob("*") if p.is_file()}
        same = lambda: self.assertEqual({p.relative_to(repo): p.read_bytes() for p in (repo / "sources").rglob("*") if p.is_file()}, before)
        up = self.fake_upstream()
        code, out = tool(repo, "sync.py", "--superpowers", up, "--apply")           # identical: the recorded commit stays
        self.assertEqual(code, 0, out)
        same()
        (up / "skills/more/tdd").mkdir(parents=True)
        for d in (up / "skills").iterdir():
            if d.name != "brainstorming":
                shutil.rmtree(d)
        self.assertIn("more than half", tool(repo, "sync.py", "--superpowers", up, "--apply")[1])
        shutil.rmtree(up / "skills")
        (up / "skills").mkdir()
        self.assertIn("no skills found", tool(repo, "sync.py", "--superpowers", up, "--apply")[1])
        self.assertIn("not found", tool(repo, "sync.py", "--superpowers", up / "none", "--apply")[1])
        evil = up / "evil.ZIP"
        with zipfile.ZipFile(evil, "w") as z:
            z.writestr("../../out.txt", "x")
        self.assertIn("unsafe path", tool(repo, "sync.py", "--superpowers", evil, "--apply")[1])
        same()

    def test_apply_takes_the_change(self):
        repo, up = clone(self), self.fake_upstream()
        for name in ("brainstorming", "receiving-code-review"):               # one of several sources, and one kept as it is
            with open(up / f"skills/{name}/SKILL.md", "a", encoding="utf-8", newline="\n") as f:
                f.write("\nbrand new line\n")
        code, out = tool(repo, "sync.py", "--superpowers", up)
        self.assertIn("--no-index", out)
        self.assertIn("BY HAND  our own text needs a look: brainstorming", out)
        self.assertIn("brand new line", (repo / "temp/upstream/superpowers/brainstorming/SKILL.md").read_text(encoding="utf-8"))
        code, out = tool(repo, "sync.py", "--superpowers", up, "--apply")
        self.assertEqual(code, 0, out)
        for rel in ("sources/superpowers/brainstorming/SKILL.md", "sources/superpowers/receiving-code-review/SKILL.md", "skills/receiving-code-review/SKILL.md"):
            self.assertIn("brand new line", (repo / rel).read_text(encoding="utf-8"))
        self.assertEqual(json.loads((repo / "sources/UPSTREAM.json").read_text(encoding="utf-8"))["superpowers"]["commit"], "unknown")
        self.assertEqual(list(repo.rglob("*.swap-*")), [])

    def test_symbolic_links_and_double_names_are_refused(self):
        up = self.fake_upstream()
        shutil.copytree(up / "skills/brainstorming", up / "skills/other/brainstorming")
        self.assertIn("both called", run("sync.py", "--superpowers", up, ok=False))
        shutil.rmtree(up / "skills/other")
        try:
            (up / "skills/brainstorming/link.md").symlink_to(ROOT / "LICENSE")
        except OSError:
            self.skipTest("symlinks need extra rights here")
        self.assertIn("refusing the symbolic link", run("sync.py", "--superpowers", up, ok=False))

    def test_missing_heading_fails_loudly(self):
        with self.assertRaisesRegex(build.BuildError, "DRIFT"):
            build.sections("# A\n```\n## Gone\n```\n", ["Gone"], "x")


if __name__ == "__main__":
    unittest.main()
