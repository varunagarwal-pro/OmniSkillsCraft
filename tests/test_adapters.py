"""The small programs around the skills: agent adapters and the phase review script, when something is wrong."""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.scratch import fixture_root

ROOT = Path(__file__).resolve().parent.parent
BASH = shutil.which("bash")


def skill(folder, name, front):
    (folder / name).mkdir(parents=True)
    (folder / name / "SKILL.md").write_text(f"---\n{front}\n---\n\n# {name}\n\ndescription: a line in the body\n", encoding="utf-8", newline="\n")


class Adapters(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=fixture_root()))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        skills = self.tmp / "skills"
        skill(skills, "using-agent-skills", 'name: using-agent-skills\ndescription: "Routes a request to a skill."')
        skill(skills, "broken", 'name: broken\ndescription: "a quote that never closes')
        skill(skills, "bare", "name: bare")

    def test_hermes_skips_a_broken_skill_and_reads_the_front_matter_only(self):
        (self.tmp / ".hermes-plugin").mkdir()
        shutil.copy(ROOT / ".hermes-plugin/__init__.py", self.tmp / ".hermes-plugin")
        spec = importlib.util.spec_from_file_location("hermes_broken", self.tmp / ".hermes-plugin/__init__.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        seen = {}

        class Agent:
            def register_skill(self, name, path, description=""):
                seen[name] = description
        module.register(Agent())
        self.assertEqual(seen, {"using-agent-skills": "Routes a request to a skill.", "bare": ""})

        class Picky(Agent):
            def register_skill(self, name, path, description=""):
                if name == "bare":
                    raise RuntimeError("refused")
                seen[name] = description
        seen.clear()
        shutil.rmtree(self.tmp / "skills/using-agent-skills")        # not even a missing router may stop the others
        skill(self.tmp / "skills", "zebra", "name: zebra\ndescription: z")
        module.register(Picky())
        self.assertEqual(seen, {"zebra": "z"})

    @unittest.skipUnless(shutil.which("node"), "needs Node.js")
    def test_opencode_skips_a_broken_skill(self):
        place = self.tmp / ".opencode/plugins"
        place.mkdir(parents=True)
        shutil.copy(ROOT / ".opencode/plugins/omniskillscraft.js", place / "plugin.mjs")
        code = """
import plugin from './.opencode/plugins/plugin.mjs';
const seen = [];
await plugin.setup({ skill: { transform: async (f) => f({ add: (s) => seen.push(s.id) }) } });
console.log(JSON.stringify(seen.sort()));"""
        r = subprocess.run(["node", "--input-type=module", "-e", code], cwd=self.tmp, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(json.loads(r.stdout), ["bare", "using-agent-skills"], r.stderr[-500:])

    @unittest.skipUnless(shutil.which("node"), "needs Node.js")
    def test_opencode_legacy_transform_leaves_registration_to_the_config_hook(self):
        place = self.tmp / ".opencode/plugins"
        place.mkdir(parents=True)
        shutil.copy(ROOT / ".opencode/plugins/omniskillscraft.js", place / "plugin.mjs")
        code = """
import assert from 'node:assert/strict';
import path from 'node:path';
import plugin from './.opencode/plugins/plugin.mjs';
await plugin.setup({ skill: { transform: async (f) => f([]) } });
const config = {};
const hooks = await plugin.server();
await hooks.config(config);
await hooks.config(config);
assert.deepEqual(config.skills.paths, [path.resolve('skills')]);"""
        r = subprocess.run(["node", "--input-type=module", "-e", code], cwd=self.tmp, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual((r.returncode, r.stderr), (0, ""))


class PhaseDiff(unittest.TestCase):
    @unittest.skipUnless(BASH and "System32" not in BASH and shutil.which("git"), "needs a POSIX bash and git")
    def test_outside_a_repository_nothing_is_touched(self):
        tmp = Path(tempfile.mkdtemp(dir=fixture_root()))
        self.addCleanup(shutil.rmtree, tmp, True)
        out = tmp / "review.diff"
        out.write_text("an earlier review\n", encoding="utf-8")
        script = tmp / "phase-diff"
        shutil.copyfile(ROOT / "profiles/files/subagent-driven-development/scripts/phase-diff", script)
        for name in ("review-package", "sdd-repo"):
            shutil.copyfile(ROOT / "skills/subagent-driven-development/scripts" / name, tmp / name)
        env = os.environ | {"GIT_CEILING_DIRECTORIES": tmp.parent.as_posix()}
        r = subprocess.run([BASH, script.as_posix(), "review.diff"], cwd=tmp, env=env, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("inside the git working tree", r.stderr.lower())
        self.assertEqual(out.read_text(encoding="utf-8"), "an earlier review\n")



class Ledger(unittest.TestCase):
    """A task that is taken up again keeps the commit that its review starts from."""
    @unittest.skipUnless(BASH and "System32" not in BASH and shutil.which("git"), "needs a POSIX bash and git")
    def test_task_start_reuses_the_first_base(self):
        tmp = Path(tempfile.mkdtemp(dir=fixture_root()))
        self.addCleanup(shutil.rmtree, tmp, True)
        git = lambda *a: subprocess.run(["git", "-C", str(tmp), "-c", "user.name=t", "-c", "user.email=t@t.invalid", *a], check=True, capture_output=True, text=True).stdout.strip()
        git("init", "-q")
        (tmp / "plan.md").write_text("# Plan\n\n### Task 1: one\n\ndo it\n\n### Task 2: two\n\ndo that\n", encoding="utf-8", newline="\n")
        git("add", "plan.md")
        git("commit", "-qm", "plan")
        script = (ROOT / "skills/executing-plans/scripts/task-start").as_posix()

        def start(task):
            r = subprocess.run([BASH, script, "plan.md", task], cwd=tmp, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr)
            return r.stdout.split("base: ")[1].strip()
        first = start("1")
        (tmp / "work.txt").write_text("half done\n", encoding="utf-8")
        git("add", "work.txt")
        git("commit", "-qm", "half")
        self.assertEqual(start("1"), first)                  # resumed: the review still covers the first commit
        self.assertNotEqual(start("2"), first)
        ledger = next(tmp.glob(".omniskillscraft/sdd/*/progress.md")).read_text(encoding="utf-8")
        self.assertEqual((ledger.count("Task 1: started"), ledger.count("Task 2: started")), (1, 1))
        self.assertTrue(ledger.startswith("# SDD ledger"))


class EncodingReport(unittest.TestCase):
    def test_json_lists_every_finding(self):
        tmp = Path(tempfile.mkdtemp(dir=fixture_root()))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "a.md").write_bytes("\ufeffcaf\u00c3\u00a9\n".encode("utf-8"))
        scanner = ROOT / "skills/text-encoding-repair/scripts/scan_text.py"
        r = subprocess.run([sys.executable, str(scanner), str(tmp), "--json"], capture_output=True, text=True, encoding="utf-8")
        report = json.loads(r.stdout)
        self.assertEqual((r.returncode, report["files"]), (1, 1), r.stderr)
        self.assertEqual(sorted(f["kind"] for f in report["findings"]), ["bom", "mojibake"])


if __name__ == "__main__":
    unittest.main()
