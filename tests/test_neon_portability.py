"""Regression checks for portable instructions in the rebuilt skills."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")


def read_skill(name, file="SKILL.md"):
    return (ROOT / "skills" / name / file).read_text(encoding="utf-8")


class PortableGuidance(unittest.TestCase):
    def test_worktree_shortcut_agrees_with_the_branch_and_permission_rules(self):
        text = read_skill("using-git-worktrees")
        shortcut = next(line for line in text.splitlines() if line.startswith("| Directory not ignored"))
        self.assertIn(".git/info/exclude", shortcut)
        self.assertIn("new branch", shortcut)
        self.assertIn("authorized", shortcut)

    def test_skill_loading_does_not_depend_on_one_host_or_plugin_path(self):
        for name in ("improve-codebase-architecture", "retro", "triage", "wayfinder"):
            with self.subTest(skill=name):
                self.assertNotIn("Skill tool", read_skill(name))
        hermes = read_skill("using-agent-skills", "references/hermes-tools.md")
        pi = read_skill("using-agent-skills", "references/pi-tools.md")
        self.assertIn("skill_view", hermes)
        self.assertIn("configured skill roots", hermes)
        self.assertNotIn("plugins/superpowers", hermes)
        self.assertNotIn("Superpowers plan files", pi)

    def test_all_review_prompts_name_the_generated_model_heading(self):
        skill = read_skill("subagent-driven-development", "WORKFLOW.md")
        heading = "Choosing models"
        self.assertIn(f"## {heading}", skill)
        for prompt in ("implementer-prompt.md", "task-reviewer-prompt.md", "re-review-prompt.md"):
            with self.subTest(prompt=prompt):
                text = read_skill("subagent-driven-development", prompt)
                self.assertIn(heading, text)
                self.assertIn("owning WORKFLOW.md", text)
                self.assertNotIn("Model Selection", text)

    def test_authoring_examples_point_to_local_commands_and_companions(self):
        testing = read_skill("writing-skills", "references/testing-skills-with-subagents.md")
        self.assertIn("temp/payment-system", testing)
        self.assertNotIn("/tmp/payment-system", testing)
        discovery = read_skill("writing-skills", "references/discovery.md")
        self.assertIn("python scripts/check.py", discovery)
        self.assertNotIn("bash tests/skill-size/test-skill-size.sh", discovery)
        mechanics = read_skill("writing-skills", "references/skill-mechanics.md")
        self.assertIn("[Writing the text](writing-the-text.md)", mechanics.split("## Invocation")[0])
        self.assertNotIn("universal reference in `SKILL.md`", mechanics)
        floor = read_skill("constraint-driven-development", "references/floor-guard.md")
        self.assertIn("[Step 5](../WORKFLOW.md#step-5-put-each-check-where-it-belongs)", floor)
        self.assertNotIn("Escalation Path level 3", floor)

    def test_wayfinder_template_calls_for_the_real_closed_ticket_url(self):
        template = read_skill("wayfinder").split("### The map body", 1)[1].split("### Tickets", 1)[0]
        self.assertNotIn("](link)", template)
        self.assertIn("actual tracker URL", template)
        self.assertIn("one-line gist of the answer", template)


@unittest.skipUnless(shutil.which("node") and BASH and "system32" not in BASH.lower(),
                     "requires Node and Bash")
class ReportScripts(unittest.TestCase):
    def test_scanners_and_quality_gate_share_project_scratch_outputs(self):
        text = read_skill("constraint-driven-development", "references/tools.md")
        commands = json.loads(re.search(r"```json\s+(.*?)```", text, re.DOTALL)[1])["scripts"]
        project_temp = ROOT / "temp"
        project_temp.mkdir(exist_ok=True)
        real_gate = ROOT / "skills/constraint-driven-development/scripts/quality-gate.mjs"

        for entry, scanner, report, payload in (
            ("check:security", "semgrep", "semgrep-results.json",
             {"results": [{"extra": {"severity": "HIGH"}}], "errors": [], "paths": {"scanned": ["index.js"]}}),
            ("check:a11y", "axe", "axe-results.json",
             [{"url": "https://example.com", "violations": [{"impact": "critical"}]}]),
        ):
            with self.subTest(script=entry), tempfile.TemporaryDirectory(dir=project_temp) as path:
                project = Path(path)
                (project / "scripts").mkdir()
                shutil.copyfile(real_gate, project / "scripts/quality-gate.mjs")
                script = (
                    f"{scanner}() {{ printf '%s\\n' \"$NEON_SCANNER_JSON\"; }}\n"
                    + commands[entry]
                )
                env = os.environ | {"NEON_SCANNER_JSON": json.dumps(payload), "PREVIEW_URL": "https://example.com"}
                proc = subprocess.run([BASH, "-c", script], cwd=project, env=env,
                                      capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn(f"{scanner}: 1 findings, 1 blocking", proc.stdout)
                self.assertEqual(json.loads((project / "temp" / report).read_text(encoding="utf-8")), payload)
                self.assertFalse((project / report).exists())
