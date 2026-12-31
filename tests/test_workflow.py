"""The scripts behind plans, reviews and cleanup, run in real repositories: what they record must be true."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from tests.scratch import fixture_root

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
BASH = shutil.which("bash")
START, DONE = "executing-plans/scripts/task-start", "executing-plans/scripts/task-done"
SDD = "subagent-driven-development/scripts/"
LOSSES = "finishing-a-development-branch/scripts/worktree-losses"
PLAN = "# {title}\n\nSource spec: {spec}\n\n## Global Constraints\n\nnone\n\n### Task 1: {one}\n\n- [ ] do it\n\n### Task 2: second\n\n- [ ] do that\n\n## After the tasks\n\nrun it\n"


@unittest.skipUnless(BASH and "System32" not in BASH and shutil.which("git"), "needs a POSIX bash and git")
class Repo(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=fixture_root())).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.commit("README.md", "x\n")

    def git(self, *args, cwd=None):
        r = subprocess.run(["git", "-C", str(cwd or self.repo), "-c", "user.name=t", "-c", "user.email=t@t.invalid", "-c", "core.autocrlf=false", *args], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def write(self, name, text):
        (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / name).write_text(text, encoding="utf-8", newline="\n")

    def commit(self, name, text):
        self.write(name, text)
        self.git("add", name)
        self.git("commit", "-qm", name)
        return self.git("rev-parse", "HEAD")

    def plan(self, title="One", spec="SPEC-a.md", one="first job"):
        self.write("tasks/plan.md", PLAN.format(title=title, spec=spec, one=one))
        self.git("add", "tasks/plan.md")
        self.git("commit", "-qm", "plan")

    def sh(self, script, *args, code=0, cwd=None):
        r = subprocess.run([BASH, (SKILLS / script).as_posix(), *map(str, args)], cwd=cwd or self.repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def start(self, task, code=0):
        out = self.sh(START, "tasks/plan.md", task, code=code)
        return out.split("base: ")[1].split()[0] if not code else out

    def ledger(self):
        return next(self.repo.glob(".omniskillscraft/sdd/*/progress.md")).read_text(encoding="utf-8")

    def generation(self):
        return [json.loads(line.removeprefix("Plan approval: "))["generation"]
                for line in self.ledger().splitlines() if line.startswith("Plan approval: ")][-1]


class Progress(Repo):
    def test_explicit_brief_uses_its_own_project_temp_outside_the_checkout(self):
        self.plan()
        plan = self.repo / "tasks/plan.md"
        self.sh(SDD + "task-brief", plan.as_posix(), 1, "-brief.md", cwd=self.tmp)
        self.assertIn("first job", (self.tmp / "-brief.md").read_text(encoding="utf-8"))
        self.assertTrue((self.repo / "temp").is_dir())
        self.assertEqual(list((self.repo / "temp").glob(".omniskillscraft-brief.*")), [])

    def test_shared_plan_constraints_and_local_spec_are_bound(self):
        self.write("SPEC-a.md", "Retention: 90 days\n")
        self.git("add", "SPEC-a.md")
        self.git("commit", "-qm", "spec")
        self.plan()
        base = self.start(1)
        self.commit("work.txt", "old requirement\n")
        self.sh(DONE, "tasks/plan.md", 1, base, "--", "true")
        plan = self.repo / "tasks/plan.md"
        old = plan.read_text(encoding="utf-8")
        for change in (
            old.replace("none", "Retain events for at most 30 days"),
            old.replace("SPEC-a.md", "SPEC-b.md"),
        ):
            self.write("tasks/plan.md", change)
            self.assertIn("context", self.sh(SDD + "plan-status", "tasks/plan.md", code=4))
            self.sh(SDD + "plan-status", "tasks/plan.md", "--accept", 1, code=4)
        self.write("tasks/plan.md", old)
        self.write("SPEC-a.md", "Retention: 30 days\n")
        self.sh(SDD + "plan-status", "tasks/plan.md", code=4)

    def test_an_unbound_parallel_entry_cannot_release_progress(self):
        self.plan()
        self.start(1)
        with open(next(self.repo.glob(".omniskillscraft/sdd/*/progress.md")), "a", encoding="utf-8") as f:
            f.write("Task 2: complete (unbound old record)\n")
        out = self.sh(SDD + "plan-status", "tasks/plan.md", code=4)
        self.assertIn("UNBOUND", out)
        self.sh(SDD + "plan-status", "tasks/plan.md", "--accept", 2, code=4)

    @unittest.skipUnless(os.name == "nt", "native absolute path form on Windows")
    def test_windows_absolute_plan_path_is_accepted(self):
        self.plan()
        path = self.repo / "tasks/plan.md"
        relative = self.sh(SDD + "sdd-workspace", "tasks/plan.md")
        self.assertEqual(self.sh(SDD + "sdd-workspace", str(path)), relative)
        self.sh(SDD + "plan-status", str(path))

    def test_a_new_plan_does_not_inherit_the_old_progress(self):
        self.plan()
        base = self.start(1)
        self.commit("a.txt", "a\n")
        self.sh(DONE, "tasks/plan.md", 1, base, "--", "true")
        self.assertIn("next: Task 2", self.sh(SDD + "plan-status", "tasks/plan.md"))
        self.plan(title="Two", spec="SPEC-b.md", one="a completely different job")
        for script, args in ((SDD + "plan-status", ()), (START, (1,)), (START, (2,))):         # also a task that was never started
            self.assertIn("--archive", self.sh(script, "tasks/plan.md", *args, code=4))
        out = self.sh(SDD + "plan-status", "tasks/plan.md", "--archive")
        self.assertIn("next: Task 1", out)
        self.assertEqual(self.start(1), self.git("rev-parse", "HEAD"))
        self.assertEqual(len(list(self.repo.glob(".omniskillscraft/sdd/*/progress-*.md"))), 1)      # the old record is kept

    def test_archiving_unbound_progress_keeps_exact_bytes_and_previous_receipts(self):
        self.git("switch", "-qc", "greet")
        self.plan()
        self.sh(SDD + "plan-status", "tasks/plan.md")
        workspace = next(self.repo.glob(".omniskillscraft/sdd/*/progress.lock")).parent
        historical = (b"# Old ledger\r\nTask 1: complete (unbound)\r\n"
                      b"Ruling: keep historical bytes \xe9\r\n")
        ledger = workspace / "progress.md"
        ledger.write_bytes(historical.replace(b"\xe9", b"e"))
        self.assertIn("predates approval binding", self.sh(SDD + "plan-status", "tasks/plan.md", code=4))
        ledger.write_bytes(historical)
        receipt = workspace / "receipts" / "old.log"
        receipt.parent.mkdir(exist_ok=True)
        receipt.write_bytes(b"old check\r\n")

        out = self.sh(SDD + "plan-status", "tasks/plan.md", "--archive")
        self.assertIn("next: Task 1", out)
        base = self.start(1)
        self.assertEqual(base, self.git("rev-parse", "HEAD"))
        self.commit("greet.txt", "verified current task\n")
        self.sh(DONE, "tasks/plan.md", 1, base, "--", "grep", "-qx", "verified current task", "greet.txt")
        self.assertIn("next: Task 2", self.sh(SDD + "plan-status", "tasks/plan.md"))
        self.assertEqual(self.git("branch", "--show-current"), "greet")
        self.assertEqual(next(workspace.glob("progress-*.md")).read_bytes(), historical)
        self.assertEqual(receipt.read_bytes(), b"old check\r\n")

    def test_parallel_resume_probe_resolves_recorded_commits_without_helpers(self):
        self.git("switch", "-qc", "integration")
        self.git("switch", "-qc", "ticket-2")
        reviewed = self.commit("stock.txt", "reviewed stock work\n")
        current = self.commit("stock.txt", "unreviewed follow-up\n")
        self.git("switch", "-q", "integration")
        plan = ROOT / "sources/merged/subagent-driven-development/references/parallel-mode.md"
        guidance = plan.read_text(encoding="utf-8")
        commands = re.search(r"```bash\n(git --no-optional-locks status.*?)\n```", guidance, re.S)[1]
        commands = commands.replace("REVIEWED_OBJECT", reviewed[:7]).replace(
            'git merge-base --is-ancestor "$reviewed" "$integration"',
            'git merge-base --is-ancestor "$reviewed" "$integration"; printf "ancestor=%s\\n" "$?"',
        )
        self.assertFalse((self.repo / ".omniskillscraft").exists())
        self.write("ledger.md", f"Task 2 reviewed {reviewed[:7]}\n")
        index = self.repo / ".git/index"
        original_index = index.read_bytes()
        result = subprocess.run([BASH, "-c", commands], cwd=self.repo,
                                capture_output=True, text=True, encoding="utf-8", check=True)
        self.assertIn("ancestor=1", result.stdout)
        self.assertIn(current[:7], result.stdout)
        self.assertEqual(index.read_bytes(), original_index)
        self.assertFalse((self.repo / "stock.txt").exists())
        self.assertFalse((self.repo / ".omniskillscraft").exists())

        self.git("merge", "-q", "--no-ff", "-m", "Integrate reviewed work", reviewed)
        result = subprocess.run([BASH, "-c", commands], cwd=self.repo,
                                capture_output=True, text=True, encoding="utf-8", check=True)
        self.assertIn("ancestor=0", result.stdout)
        self.assertIn(current[:7], result.stdout)
        self.assertEqual((self.repo / "stock.txt").read_bytes(), b"reviewed stock work\n")

    def test_a_reworded_task_keeps_its_progress_when_told_so(self):
        self.plan()
        base = self.start(1)
        self.commit("a.txt", "a\n")
        self.plan(one="first job, better explained")
        self.sh(SDD + "plan-status", "tasks/plan.md", code=4)
        self.sh(SDD + "plan-status", "tasks/plan.md", "--accept", 1)
        self.assertEqual(self.start(1), base)

    def test_ticking_a_box_preserves_approval_but_editing_a_future_task_needs_acceptance(self):
        self.plan()
        base = self.start(1)
        text = (self.repo / "tasks/plan.md").read_text(encoding="utf-8")
        text = text.replace("- [ ] do it", "- [x] do it  ")
        self.write("tasks/plan.md", text)
        self.assertEqual(self.start(1), base)
        self.write("tasks/plan.md", text.replace("do that", "do that well"))
        self.assertIn("Task 2", self.start(2, code=4))
        self.sh(SDD + "plan-status", "tasks/plan.md", "--accept", 2)
        self.assertEqual(self.start(1), base)

    def test_task_numbers_are_compared_as_a_whole(self):
        self.write("tasks/plan.md", "# P\n\n### Task 1a1: x\n\nx\n\n### Task 1.1: y\n\ny\n")
        first = self.start("1a1")
        self.commit("b.txt", "b\n")
        self.assertNotEqual(self.start("1.1"), first)

    def test_numeric_task_strings_do_not_alias(self):
        self.commit("tasks/plan.md", "# P\n\n### Task 1.1: x\n\nx\n\n### Task 1.10: y\n\ny\n")
        base = self.start("1.1")
        tip = self.commit("task-one.txt", "first\n")
        self.sh(DONE, "tasks/plan.md", "1.1", base, "--", "true")
        self.assertEqual(self.start("1.10"), tip)
        self.assertIn("Task 1.10: started", self.ledger())

    def test_a_second_checkout_says_that_it_starts_fresh(self):
        self.plan()
        self.start(1)
        self.git("worktree", "add", "-q", "-b", "f", str(self.tmp / "w"))
        self.assertIn("ledger: none yet", self.sh(SDD + "plan-status", "tasks/plan.md", cwd=self.tmp / "w"))

    def test_unclear_plans_are_refused(self):
        self.write("tasks/plan.md", "# P\n\n### Task 1: x\n\nx\n\n### Task 1: y\n\ny\n")
        self.assertIn("two tasks are called Task 1", self.sh(SDD + "plan-status", "tasks/plan.md", code=2))
        self.write("tasks/plan.md", "# P\n\n### Tarea 1: x\n")
        self.assertIn("no task headings", self.sh(SDD + "plan-status", "tasks/plan.md", code=2))


class Completion(Repo):
    def test_a_task_outside_the_plan_cannot_create_completion_evidence(self):
        self.plan()
        base = self.start(1)
        self.commit("a.txt", "a\n")
        out = self.sh(DONE, "tasks/plan.md", 3, base, "--", "touch", "unapproved-test-ran", code=5)
        self.assertIn("the plan has no Task 3", out)
        self.assertNotIn("Task 3: complete", self.ledger())
        self.assertFalse((self.repo / "unapproved-test-ran").exists())

    def test_complete_needs_a_commit_and_a_clean_tree(self):
        self.plan()
        base = self.start(1)
        self.assertIn("nothing was committed", self.sh(DONE, "tasks/plan.md", 1, base, "--", "true", code=5))
        self.write("work.py", "never committed\n")
        self.assertIn("work.py", self.sh(DONE, "tasks/plan.md", 1, base, "--", "true", code=5))
        self.commit("other.py", "x\n")
        self.sh(DONE, "tasks/plan.md", 1, base, "--", "true", code=5)                 # a commit, but not of everything
        self.assertNotIn("complete", self.ledger())
        self.sh(DONE, "--because", "work.py is the user's own file", "tasks/plan.md", 1, base, "--", "true")
        self.assertIn("although: work.py is the user's own file", self.ledger())

    def test_a_failing_test_records_nothing(self):
        self.plan()
        base = self.start(1)
        self.commit("a.txt", "a\n")
        self.sh(DONE, "tasks/plan.md", 1, base, "--", "false", code=1)
        self.assertNotIn("Task 1: complete", self.ledger())

    def test_uncommitted_work_becomes_complete_with_its_commit(self):
        self.plan()
        base = self.start(1)
        self.write("a.txt", "a\n")
        self.git("add", "a.txt")
        self.write("b.txt", "b\n")
        before = self.git("status", "--porcelain")
        self.sh(DONE, "--uncommitted", "tasks/plan.md", 1, base, "--", "true")
        self.assertEqual(self.git("status", "--porcelain"), before)                   # the user's staging is untouched
        self.assertIn("Task 1: done, uncommitted", self.sh(SDD + "plan-status", "tasks/plan.md"))
        self.sh(DONE, "--committed", "tasks/plan.md", base, code=5)
        self.git("add", "-A")
        self.git("commit", "-qm", "phase")
        self.sh(DONE, "--committed", "tasks/plan.md", base)
        out = self.sh(SDD + "plan-status", "tasks/plan.md")
        self.assertIn("Task 1: complete", out)
        self.assertIn("next: Task 2", out)

    def test_an_unrelated_commit_cannot_certify_the_tested_tree(self):
        self.plan()
        base = self.start(1)
        self.write("README.md", "verified change\n")
        self.sh(DONE, "--uncommitted", "tasks/plan.md", 1, base, "--", "grep", "-q", "verified change", "README.md")
        self.git("restore", "README.md")
        self.commit("unrelated.txt", "different work\n")
        self.assertIn("tested tree", self.sh(DONE, "--committed", "tasks/plan.md", base, code=5))
        self.assertNotIn("Task 1: complete", self.ledger())

    def test_a_failed_integration_after_merge_keeps_dependents_blocked(self):
        self.plan()
        base = self.start(1)
        self.git("switch", "-qc", "ticket")
        reviewed = self.commit("ticket.txt", "reviewed\n")
        self.git("switch", "-q", "main")
        self.sh(SDD + "plan-status", "tasks/plan.md", "--reviewed", 1, base, reviewed, self.generation())
        self.commit("other-ticket.txt", "integration moved\n")
        self.git("merge", "-q", "--no-ff", "-m", "merge reviewed ticket", reviewed)
        merge = self.git("rev-parse", "HEAD")
        args = ("--integrated", "tasks/plan.md", 1, reviewed, "--")
        self.sh(DONE, *args, "false", code=1)
        status = self.sh(SDD + "plan-status", "tasks/plan.md")
        self.assertIn("merged, verification pending", status)
        self.assertNotIn("next: Task 2", status)
        self.sh(DONE, *args, "test", "-e", "other-ticket.txt")
        self.assertIn(f"verified integration {merge}", self.ledger())
        self.assertIn("next: Task 2", self.sh(SDD + "plan-status", "tasks/plan.md"))

    def test_phase_checks_the_combined_candidate_before_promotion(self):
        self.plan()
        base = self.start(1)
        self.start(2)
        self.write("first.txt", "one\n")
        self.sh(DONE, "--uncommitted", "tasks/plan.md", 1, base, "--", "test", "-e", "first.txt")
        self.write("second.txt", "two\n")
        self.sh(DONE, "--uncommitted", "tasks/plan.md", 2, base, "--", "test", "-e", "second.txt")
        self.git("add", "first.txt", "second.txt")
        self.git("commit", "-qm", "publish candidate")
        self.sh(DONE, "--committed", "tasks/plan.md", base, code=5)
        self.assertNotIn("Task 2: complete", self.ledger())
        self.sh(DONE, "--verify-phase", "tasks/plan.md", base, 1, 2, "--", "bash", "-c", "test -f first.txt && test -f second.txt")
        self.sh(DONE, "--committed", "tasks/plan.md", base)
        self.assertIn("Task 1: complete", self.ledger())
        self.assertIn("Task 2: complete", self.ledger())


class Review(Repo):
    def test_installed_phase_review_keeps_staged_and_unstaged_layers_separate(self):
        self.commit(".gitignore", ".agents/\ntemp/\n")
        installer = subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), "--project", str(self.repo),
                                    "--tool", "agents", "--skill", "subagent-driven-development", "--profile", "phase-cadence"],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(installer.returncode, 0, installer.stdout + installer.stderr)
        self.write("README.md", "staged only\n")
        self.git("add", "README.md")
        self.write("README.md", "x\n")
        before = self.git("diff", "--cached")
        script = self.repo / ".agents/skills/subagent-driven-development/scripts/phase-diff"
        r = subprocess.run([BASH, script.as_posix(), "temp/phase.diff", "--staged", "README.md",
                            "--unstaged", "README.md"], cwd=self.repo,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        package = (self.repo / "temp/phase.diff").read_text(encoding="utf-8")
        self.assertIn("+staged only", package.split("## Staged")[1].split("## Not staged")[0])
        self.assertIn("-staged only", package.split("## Not staged")[1].split("## New files")[0])
        self.assertEqual(self.git("diff", "--cached"), before)

    def test_no_plan_review_captures_a_dirty_ticket_on_a_master_repo(self):
        self.commit(".gitignore", "temp/\n")
        self.git("branch", "-m", "master")
        base = self.git("rev-parse", "master")
        self.git("switch", "-qc", "ticket")
        self.write("README.md", "staged only\n")
        self.git("add", "README.md")
        self.write("README.md", "x\n")
        self.write("untracked.txt", "new file\n")
        output = self.repo / "temp/review.diff"
        self.sh(SDD + "review-package", "--no-plan", base, "--uncommitted", output,
                "--staged", "README.md", "--unstaged", "README.md", "--new", "untracked.txt")
        package = output.read_text(encoding="utf-8")
        self.assertIn("+staged only", package)
        self.assertIn("+new file", package)
        self.assertNotIn("temp/review.diff", package)

    def test_staged_export_uses_an_empty_owned_directory(self):
        self.write("temp/staged/manual-review-input.txt", "another session\n")
        self.write("README.md", "staged\n")
        self.git("add", "README.md")
        self.write("README.md", "worktree\n")
        before = self.git("status", "--porcelain")
        self.sh("git-workflow-and-versioning/scripts/verify-staged", "bash", "-c",
                "grep -qx staged README.md && test ! -e manual-review-input.txt")
        self.assertEqual(self.git("status", "--porcelain"), before)
        self.assertTrue((self.repo / "temp/staged/manual-review-input.txt").is_file())
    def test_a_staged_change_that_the_working_tree_takes_back_is_shown(self):
        self.plan()
        base = self.git("rev-parse", "HEAD")
        self.write("README.md", "staged only\n")
        self.git("add", "README.md")
        self.write("README.md", "x\n")
        self.write("new file.txt", "brand new\n")
        before = self.git("status", "--porcelain")
        self.sh(SDD + "review-package", "tasks/plan.md", base, "--uncommitted", self.tmp / "review.diff",
                "--staged", "README.md", "--unstaged", "README.md", "--new", "new file.txt")
        text = (self.tmp / "review.diff").read_text(encoding="utf-8")
        self.assertIn("+staged only", text.split("## Staged")[1].split("## Not staged")[0])
        self.assertIn("+brand new", text.split("## New files")[1])
        self.assertEqual(self.git("status", "--porcelain"), before)

    def test_parallel_tickets_are_merged_as_reviewed(self):
        """The commands of references/parallel-mode.md: a pinned commit, a moved branch, an interrupted merge."""
        self.git("switch", "-qc", "integration")
        self.git("switch", "-qc", "ticket")
        reviewed = self.commit("a.txt", "reviewed\n")
        self.commit("a.txt", "changed after the review\n")
        self.git("switch", "-q", "integration")
        is_merged = lambda: subprocess.run(["git", "-C", str(self.repo), "merge-base", "--is-ancestor", reviewed, "integration"]).returncode == 0
        self.assertFalse(is_merged())
        self.git("merge", "-q", "--no-ff", "-m", "ticket", reviewed)
        self.assertEqual((self.repo / "a.txt").read_text(encoding="utf-8"), "reviewed\n")       # not what came later
        self.assertTrue(is_merged())                                                             # found again without a record
        self.plan()
        base = self.start(1)
        self.git("switch", "-qc", "second-ticket")
        unmerged = self.commit("second.txt", "new review\n")
        self.git("switch", "-q", "integration")
        self.sh(SDD + "plan-status", "tasks/plan.md", "--reviewed", 1, base, unmerged, self.generation())
        out = self.sh(SDD + "plan-status", "tasks/plan.md")
        self.assertIn("Task 1: reviewed, not merged", out)
        self.assertIn("next: Task 1", out)


class Cleanup(Repo):
    def setUp(self):
        super().setUp()
        self.commit(".gitignore", "*.local\nnode_modules/\ndist/\n")
        self.tree = self.tmp / "w"
        self.git("worktree", "add", "-q", "-b", "f", str(self.tree))

    def test_nothing_to_lose(self):
        out = self.sh(LOSSES, self.tree)
        self.assertIn("Nothing would be lost", out)

    def test_new_ignored_file_under_a_build_directory_blocks_removal(self):
        self.sh(LOSSES, self.tree)
        (self.tree / "dist").mkdir()
        original = self.tree / "dist/original-demo-notes.txt"
        original.write_text("only copy\n", encoding="utf-8")
        out = self.sh(LOSSES, self.tree, code=1)
        self.assertIn("dist/original-demo-notes.txt", out)
        self.assertTrue(original.is_file())

    def test_assume_unchanged_does_not_hide_the_only_copy(self):
        self.commit("retained note.txt", "in Git\n")
        self.git("merge", "--ff-only", "main", cwd=self.tree)
        self.git("update-index", "--assume-unchanged", "retained note.txt", cwd=self.tree)
        self.sh(LOSSES, self.tree)
        note = self.tree / "retained note.txt"
        note.write_text("only in the worktree\n", encoding="utf-8")
        self.assertEqual(self.git("status", "--porcelain", cwd=self.tree), "")
        self.assertIn("retained note.txt", self.sh(LOSSES, self.tree, code=1))
        self.assertEqual(note.read_text(encoding="utf-8"), "only in the worktree\n")

    def test_sparse_absence_is_safe_but_a_materialized_sparse_path_is_checked(self):
        self.commit("outside/file.txt", "in Git\n")
        self.commit("inside/file.txt", "retained\n")
        self.git("merge", "--ff-only", "main", cwd=self.tree)
        self.git("sparse-checkout", "set", "--cone", "inside", cwd=self.tree)
        self.assertFalse((self.tree / "outside/file.txt").exists())
        self.sh(LOSSES, self.tree)
        outside = self.tree / "outside/file.txt"
        outside.parent.mkdir()
        outside.write_text("locally materialized\n", encoding="utf-8")
        self.assertIn("outside/file.txt", self.sh(LOSSES, self.tree, code=1))

    @unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), "requires unprivileged POSIX permissions")
    def test_inaccessible_sparse_subtree_is_inconclusive(self):
        self.commit("nested/local.txt", "in Git\n")
        self.git("merge", "--ff-only", "main", cwd=self.tree)
        self.git("update-index", "--skip-worktree", "nested/local.txt", cwd=self.tree)
        hidden = self.tree / "nested"
        (hidden / "local.txt").write_text("only local copy\n", encoding="utf-8")
        hidden.chmod(0)
        try:
            out = self.sh(LOSSES, self.tree, code=2)
            self.assertNotIn("Nothing would be lost", out)
        finally:
            hidden.chmod(0o755)
        self.assertEqual((hidden / "local.txt").read_text(encoding="utf-8"), "only local copy\n")

    def test_ignored_and_new_files_and_loose_commits_are_named(self):
        (self.tree / "keys.local").write_text("exists nowhere else\n", encoding="utf-8")
        (self.tree / ".superpowers/sdd/p").mkdir(parents=True)
        (self.tree / ".superpowers/.gitignore").write_text("*\n", encoding="utf-8")
        (self.tree / ".superpowers/sdd/p/progress.md").write_text("old\n", encoding="utf-8")
        (self.tree / "note.txt").write_text("new\n", encoding="utf-8")
        self.git("switch", "-q", "--detach", cwd=self.tree)
        self.git("commit", "-q", "--allow-empty", "-m", "on no branch", cwd=self.tree)
        out = self.sh(LOSSES, self.tree, code=1)
        for words in ("keys.local", ".superpowers", "note.txt", "on no branch"):
            self.assertIn(words, out)
        subprocess.run([BASH, "-c", f'bash "{(SKILLS / LOSSES).as_posix()}" "{self.tree.as_posix()}" && git worktree remove "{self.tree.as_posix()}"'], cwd=self.repo, capture_output=True)
        self.assertTrue((self.tree / "keys.local").exists())                          # the skill's own command line keeps it

    def test_a_folder_that_cannot_be_checked_is_no_yes(self):
        r = subprocess.run([BASH, (SKILLS / LOSSES).as_posix(), str(self.tmp / "none")], env=os.environ | {"GIT_CEILING_DIRECTORIES": str(self.tmp)}, capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


class EntryPoints(unittest.TestCase):
    def test_all_spec_commands_find_existing_module_specs(self):
        for name, gemini in (("plan", "planning"), ("spec", "spec")):
            with self.subTest(command=name):
                variants = [
                    (ROOT / f"commands/{name}.md").read_text(encoding="utf-8"),
                    (ROOT / f".github/prompts/{name}.prompt.md").read_text(encoding="utf-8"),
                    tomllib.loads((ROOT / f"commands/{gemini}.toml").read_text(encoding="utf-8"))["prompt"],
                ]
                for prompt in variants:
                    self.assertIn("`spec/SPEC-*.md`", prompt)
                    self.assertIn("configured spec location", prompt)


if __name__ == "__main__":
    unittest.main()
