"""Regression checks for the constraints, context and documentation guidance."""
from pathlib import Path
import tempfile
import unittest

from scripts import build
from tests.scratch import fixture_root


class WorkflowGuidance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory(dir=fixture_root())
        cls.addClassCleanup(scratch.cleanup)
        cls.skills = Path(scratch.name)
        config = build.load_config()
        names = {"constraint-driven-development", "context-engineering", "documentation-and-adrs"}
        for recipe in config["skill"]:
            if recipe["name"] in names:
                build.build_skill(recipe, config, cls.skills)

    def skill(self, name, path="WORKFLOW.md"):
        return (self.skills / name / path).read_text(encoding="utf-8")

    def test_single_coverage_change_needs_the_project_and_a_reproducible_baseline(self):
        text = self.skill("constraint-driven-development")
        self.assertRegex(text, r"\| The user asks for one rule[^\n]+only that rule")
        look, thresholds = text.split("## Step 1:", 1)[1].split("## Step 2:", 1)
        self.assertIn("correct checkout", look)
        self.assertIn("reported, not measured", look)
        self.assertIn("stay red until", thresholds)
        self.assertIn("hold today's coverage", thresholds)
        self.assertIn("changed-line", thresholds)

    def test_accessibility_stays_pending_until_a_real_preview_verdict(self):
        text = self.skill("constraint-driven-development")
        install = text.split("## Step 4:", 1)[1].split("## Step 5:", 1)[0]
        self.assertLess(install.index("references/tools.md"), install.index("axe-core"))
        self.assertLess(install.index("write the planned constraint in this turn"),
                        install.index("asking for a reachable URL"))
        for part in ("CONSTRAINTS.md", "install command", "verdict command", "preview deploy",
                     "Mark it as pending", "no scannable web surface"):
            self.assertIn(part, install)
        tools = self.skill("constraint-driven-development", "references/tools.md")
        self.assertIn("npm i -D @axe-core/cli", tools)
        self.assertRegex(tools, r'axe .*PREVIEW_URL.*&& node scripts/quality-gate\.mjs axe')

    def test_checkpoint_comes_before_large_reads_when_the_host_is_near_compaction(self):
        text = self.skill("context-engineering")
        budget = text.split("## Keep room", 1)[1].split("## Between sessions", 1)[0]
        self.assertIn("reported occupancy and compaction boundary", budget)
        self.assertRegex(budget, r"write a short checkpoint[^\n]+before opening source")
        self.assertIn("estimate is uncertain", budget)
        self.assertIn("a reset or restart is outside the authorized scope, continue in the same session", budget)
        self.assertIn("replaced drafts", budget)
        self.assertIn("exact command", budget)

    def test_context_repair_scopes_guides_and_records_a_current_handoff(self):
        text = self.skill("context-engineering")
        repair = text.split("## Repair a session that got worse", 1)[1].split("## Rules files", 1)[0]
        self.assertIn("only the relevant sections", repair)
        self.assertIn("what to load, when and why", repair)
        self.assertIn("record the actual handoff now", repair)
        self.assertIn("what still needs locating or verifying", repair)
        handoff = text.split("## Between sessions", 1)[1].split("## Large files", 1)[0]
        self.assertIn("current task's explicit status", handoff)
        self.assertIn("exact commands that checked it", handoff)
        self.assertIn("relevant sections", handoff)

    def test_changelog_preserves_rationale_and_reports_conflicts_outside_scope(self):
        text = self.skill("documentation-and-adrs")
        edit = text.split("## Editing without losing anything", 1)[1].split("## Has it gone stale?", 1)[0]
        self.assertIn("Append a dated entry", edit)
        self.assertIn("Never shorten, merge or tidy earlier entries", edit)
        self.assertIn("Git keeps the old text", edit)
        conflict = next(line for line in edit.splitlines() if line.startswith("4. "))
        self.assertRegex(conflict, r"Check the rest of the page.+correct those passages in place")
        self.assertIn("within the approved scope", conflict.lower())
        self.assertIn("identify the superseded guidance in the new entry", conflict)
        self.assertIn("exact location and verified correction", conflict)
