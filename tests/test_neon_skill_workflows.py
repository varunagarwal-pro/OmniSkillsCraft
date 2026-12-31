"""Regression coverage for the spec, review and decision workflows we ship."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
GIT = shutil.which("git")


def skill(name, path="SKILL.md"):
    return (SKILLS / name / path).read_text(encoding="utf-8")


class WorkflowInstructions(unittest.TestCase):
    def test_both_review_routes_use_the_same_spec_discovery_rule(self):
        review = skill("code-review-and-quality")
        discovery = review.split("### Identify the acceptance source", 1)[1].split("\n## ", 1)[0]
        reviewer_pair = skill("code-review-and-quality", "references/two-reviewers.md")
        self.assertIn("../SKILL.md#identify-the-acceptance-source", reviewer_pair)
        self.assertLess(discovery.index("Source spec:"), discovery.index("configured"))
        self.assertLess(discovery.index("configured"), discovery.index("spec/SPEC-*.md"))
        for path in ("SPEC.md", "SPEC-*.md", "spec/SPEC-*.md", ".scratch/<feature>/spec.md", "docs/", "specs/"):
            self.assertIn(f"`{path}`", discovery)
        self.assertIn("ask", discovery)

    def test_spec_approval_routes_written_plans_to_plan_executors(self):
        spec = skill("spec-driven-development")
        handoff = spec.split("## Step 5: Stop for approval", 1)[1].split("\n## ", 1)[0]
        self.assertLess(handoff.index("writing-plans"), handoff.index("approved plan"))
        self.assertIn("`executing-plans`", handoff)
        self.assertIn("`subagent-driven-development`", handoff)
        self.assertRegex(handoff, r"bounded[^\n]*without a written plan[^\n]*`incremental-implementation`")

    def test_outbound_guidance_distinguishes_fixed_and_public_destinations(self):
        for path in ("SKILL.md", "references/hardening-patterns.md"):
            with self.subTest(path=path):
                whole = skill("security-and-hardening", path)
                start = whole.index("Fixed destinations")
                guidance = whole[start:start + 3500]
                self.assertIn("allowlist", guidance)
                self.assertIn("Customer-supplied public URLs", guidance)
                self.assertIn("private", guidance)
                self.assertIn("connection", guidance)
                self.assertIn("redirect", guidance)
                self.assertIn("TLS", guidance)

    def test_review_templates_point_to_the_installed_reviewer_and_worktree_helper(self):
        self.assertIn("../code-review-and-quality/code-reviewer.md", skill("executing-plans"))
        self.assertIn(
            "../../code-review-and-quality/code-reviewer.md",
            skill("subagent-driven-development", "references/final-review.md"),
        )
        self.assertIn("scripts/review-worktree.py", skill("code-review-and-quality", "code-reviewer.md"))

    def test_domain_modeling_defers_creation_and_eligibility_to_canonical_adr_guidance(self):
        domain = skill("domain-modeling")
        intro = domain.split("## File structure", 1)[1].split("## During the session", 1)[0]
        self.assertIn("illustrative", intro)
        self.assertNotIn("If no `docs/adr/` exists", intro)
        offer = domain.split("### Offer ADRs sparingly", 1)[1]
        self.assertIn("Decision records", offer)
        self.assertIn("`documentation-and-adrs`", offer)
        self.assertNotIn("Only offer to create an ADR when all three are true", offer)


@unittest.skipUnless(GIT, "needs Git")
class ReviewWorktree(unittest.TestCase):
    def setUp(self):
        project_temp = ROOT / "temp"
        project_temp.mkdir(exist_ok=True)
        scratch = tempfile.TemporaryDirectory(dir=project_temp)
        self.addCleanup(scratch.cleanup)
        self.repo = Path(scratch.name) / "repo"
        self.repo.mkdir()
        self.git("init", "--quiet", "--template=")
        self.git("config", "--local", "user.name", "Fixture")
        self.git("config", "--local", "user.email", "fixture@example.invalid")
        self.git("config", "--local", "commit.gpgsign", "false")
        empty_ignore = self.repo.parent / "empty-ignore"
        empty_ignore.touch()
        self.git("config", "--local", "core.excludesFile", str(empty_ignore))
        empty_hooks = self.repo.parent / "empty-hooks"
        empty_hooks.mkdir()
        self.git("config", "--local", "core.hooksPath", str(empty_hooks))
        (self.repo / "test.txt").write_text("first\n", encoding="utf-8")
        self.git("add", "test.txt")
        self.git("commit", "--quiet", "-m", "Fixture")
        self.revision = self.git("rev-parse", "HEAD").strip()

    def git(self, *args, cwd=None):
        result = subprocess.run([GIT, *args], cwd=cwd or self.repo, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def review_worktree(self, target):
        helper = SKILLS / "code-review-and-quality/scripts/review-worktree.py"
        return subprocess.run(
            [sys.executable, "-B", str(helper), self.revision, target],
            cwd=self.repo, check=False, capture_output=True, text=True,
        )

    def test_unignored_destination_is_refused_without_changing_git_configuration(self):
        git_dir = self.repo / ".git"
        config = (git_dir / "config").read_bytes()
        result = self.review_worktree("temp/review-change")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("ignore", result.stderr)
        self.assertFalse((self.repo / "temp").exists())
        self.assertFalse((git_dir / "info/exclude").exists())
        self.assertEqual((git_dir / "config").read_bytes(), config)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_ignored_destination_checks_out_the_pinned_revision(self):
        exclude = self.repo / ".git/info/exclude"
        exclude.parent.mkdir(exist_ok=True)
        exclude.write_text("/temp/\n", encoding="utf-8")
        (self.repo / "test.txt").write_text("second\n", encoding="utf-8")
        self.git("add", "test.txt")
        self.git("commit", "--quiet", "-m", "Advance branch")
        main_revision = self.git("rev-parse", "HEAD").strip()
        config = (self.repo / ".git/config").read_bytes()
        target = self.repo / "temp/review-change"
        result = self.review_worktree("temp/review-change")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=target).strip(), self.revision)
        self.assertEqual((target / "test.txt").read_text(encoding="utf-8"), "first\n")
        self.assertEqual(self.git("rev-parse", "HEAD").strip(), main_revision)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(exclude.read_text(encoding="utf-8"), "/temp/\n")
        self.assertEqual((self.repo / ".git/config").read_bytes(), config)
        self.assertNotEqual(self.review_worktree("temp/review-change").returncode, 0)
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=target).strip(), self.revision)

    def test_destination_must_stay_under_project_temp(self):
        for target in ("temp", "review-change", "temp/../review-change"):
            with self.subTest(target=target):
                self.assertNotEqual(self.review_worktree(target).returncode, 0)
                self.assertFalse((self.repo / target).exists())


if __name__ == "__main__":
    unittest.main()
