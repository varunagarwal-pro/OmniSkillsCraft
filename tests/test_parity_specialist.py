"""Regression checks for the outbound preview, article opening, and resume guidance."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ParitySkillGuidance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (ROOT / "temp").mkdir(exist_ok=True)
        scratch = tempfile.TemporaryDirectory(dir=ROOT / "temp")
        cls.addClassCleanup(scratch.cleanup)
        cls.output = Path(scratch.name)
        subprocess.run(
            [sys.executable, str(ROOT / "scripts/build.py"), "--out", str(cls.output)],
            cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8",
        )

    def skill(self, name, path="SKILL.md"):
        return (self.output / "skills" / name / path).read_text(encoding="utf-8")

    def test_local_policy_fallback_keeps_the_donor_and_checks_the_rejection_path(self):
        name = "test-driven-development"
        route = self.skill(name)
        for condition in ("earlier operation in that same batch", "unsupported-operation exception",
                          "invalid intermediate state", "scoped command"):
            self.assertIn(condition, route)
        copied = self.output / "skills" / name / "references/upstream-fallbacks/addy" / name / "GUIDE.md"
        self.assertEqual(copied.read_bytes(), (ROOT / "sources/addy" / name / "SKILL.md").read_bytes())

    def test_coverage_fallback_preserves_scope_and_gives_a_conditional_floor(self):
        name = "constraint-driven-development"
        route = self.skill(name)
        for condition in ("higher threshold immediately", "reported project-wide baseline once verified",
                          "Preserve the requested coverage scope"):
            self.assertIn(condition, route)
        copied = self.output / "skills" / name / "references/upstream-fallbacks/addy" / name / "GUIDE.md"
        self.assertEqual(copied.read_bytes(), (ROOT / "sources/addy" / name / "SKILL.md").read_bytes())

    def test_remaining_loss_prevention_is_in_the_published_workflows(self):
        for name, path, expected in (
            ("test-driven-development", "WORKFLOW.md", "supported discovery commands"),
            ("test-driven-development", "WORKFLOW.md", "connections opened by setup and readback helpers"),
            ("git-workflow-and-versioning", "SKILL.md", "preserve the total change set"),
            ("executing-plans", "SKILL.md", "starting bytes of any plan files"),
            ("writing-skills", "SKILL.md", "near-miss explicitly in the trigger description"),
            ("article-writing", "SKILL.md", "cite the exact file lines"),
            ("ea", "SKILL.md", "reuse it in the index"),
            ("context-engineering", "SKILL.md", "headroom for each large read"),
            ("context-engineering", "SKILL.md", "active handoff's exact path"),
            ("security-and-hardening", "SKILL.md", "byte cap on decoded data"),
        ):
            with self.subTest(skill=name):
                self.assertIn(expected, self.skill(name, path))

    def test_report_and_draft_boundaries_are_published_at_the_decision_point(self):
        for name, heading, requirement in (
            ("ea", "## Start here", "return both drafts in the reply"),
            ("code-review-and-quality", "## Step 6: Report", "Put a severity label on every finding"),
            ("verification-before-completion", "## What a report contains", "in the delivered sign-off"),
            ("grilling", "## One at a time", "one answerable question"),
            ("using-agent-skills", "## The habit", "quote or paraphrase the matching routing rule"),
            ("executing-plans", "## Step 4: Finish", "report which command ran for each acceptance check"),
        ):
            with self.subTest(skill=name):
                section = self.skill(name).split(heading, 1)[1].split("\n## ", 1)[0]
                self.assertIn(requirement, section)

    def test_context_recovery_reports_the_cause_without_assuming_a_live_loader(self):
        name = "context-engineering"
        route = self.skill(name)
        self.assertIn("name what dropped out of startup context", route)
        self.assertIn("distinguish the documented cause from a hypothesis", route)
        self.assertIn("loader or restart checks still pending", route)
        copied = self.output / "skills" / name / "references/upstream-fallbacks/addy" / name / "GUIDE.md"
        self.assertEqual(copied.read_bytes(), (ROOT / "sources/addy" / name / "SKILL.md").read_bytes())

    def test_final_six_loss_corrections_reach_the_published_workflows(self):
        for skill, path, section, behavior in (
            ("test-driven-development", "WORKFLOW.md", "## Step 2:", "test-owned connection lifecycle"),
            ("git-workflow-and-versioning", "SKILL.md", "### Prepare the original working tree", "full recovery ref name"),
            ("constraint-driven-development", "WORKFLOW.md", "## Step 4:", "write the planned constraint in this turn"),
            ("documentation-and-adrs", "WORKFLOW.md", "## Has it gone stale?", "prior description"),
            ("executing-plans", "SKILL.md", "## Step 1:", "Short sequential execution"),
            ("writing-skills", "SKILL.md", "", "broader excluded intent"),
        ):
            with self.subTest(skill=skill):
                text = self.skill(skill, path)
                if section:
                    text = text.split(section, 1)[1].split("\n## ", 1)[0]
                self.assertIn(behavior, text)
                if skill == "executing-plans":
                    self.assertIn("explicitly authorized whole-plan request", text)
                    self.assertIn("command-specific steps and receipts for `/build step` and `/build auto`", text)

    def test_webhook_preview_keeps_its_contract_and_enforces_bounded_reads(self):
        guide = self.skill("security-and-hardening")
        outbound = guide.split("**Requests that the server makes", 1)[1].split(
            "**Deleting, moving or overwriting", 1,
        )[0]
        for requirement in (
            "`{ status, body }`", "transport argument", "callback signature",
            "Customer-supplied public URLs", "connection time", "Every network-capable path",
            "explicit byte cap", "total response deadline", "cancel or close",
            "original caller contract using mocked I/O",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, outbound)

    def test_article_offers_draft_choices_with_a_reader_baseline(self):
        stage = self.skill("article-writing").split("## Stage 2: shape", 1)[1].split(
            "### Paragraph by paragraph", 1,
        )[0]
        baseline = stage.index("infer a concrete baseline")
        openings = stage.index("In the same reply, draft two or three openings")
        choice = stage.index("ask the user to pick or combine")
        draft = stage.index("save the baseline and candidates")
        selected = stage.index("Write only the selected opening")
        self.assertEqual(sorted((baseline, openings, choice, draft, selected)),
                         [baseline, openings, choice, draft, selected])
        self.assertIn("actual opening text", stage)
        self.assertIn("raw material first", stage)
        self.assertIn("Its file stays unchanged", stage)

    def test_resume_documents_exact_future_actions_without_extra_dependencies(self):
        guide = self.skill("subagent-driven-development", "references/parallel-mode.md")
        recovery = guide.split("## After an interruption", 1)[1].split(
            "## When every ticket is merged", 1,
        )[0]
        for requirement in (
            "explicit project integration gate", "creates no dependency",
            "Do not merge a second time", "merge that exact SHA",
            "builder or report is unavailable", "Immediate commands",
            "candidate SHA in the failed review", "merge the exact newly reviewed SHA",
            "after all declared dependencies are complete",
            "git worktree add -b <ticket-branch> <repo-relative-path> <verified-integration-SHA>",
            "retain its approval, review binding, and verification receipts",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, recovery)

    def test_routed_parallel_resume_preserves_the_reviewed_commit_identity(self):
        name = "subagent-driven-development"
        entry = self.skill(name)
        self.assertIn("name its literal reviewed SHA in any merge command", entry)
        self.assertIn("If the reviewed SHA or integration permission is pending", entry)
        self.assertIn("references to `SKILL.md` in its bundled prompts mean this `GUIDE.md`", entry)
        self.assertIn("use the existing workspace location as evidence", entry)
        self.assertIn("Do not invoke the pinned workspace or review-package helpers", entry)
        self.assertIn("disposable copy under project-local `temp/`", entry)
        self.assertIn("`superpowers:requesting-code-review` points to the bundled reviewer guide", entry)
        installed = self.output / "skills" / name / "references/upstream-fallbacks/superpowers" / name / "GUIDE.md"
        self.assertEqual(installed.read_bytes(), (ROOT / "sources/superpowers" / name / "SKILL.md").read_bytes())
        helper = installed.parent / "scripts/sdd-workspace"
        self.assertEqual(helper.read_bytes(), (ROOT / "sources/superpowers" / name / "scripts/sdd-workspace").read_bytes())
