"""Release regressions for approval scope and candidate verification (F01/F11)."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from tests import test_workflow as workflow


class ReleaseExecution(workflow.Repo):
    def task_repo(self):
        self.plan()
        return self.start(1)

    def status(self, *, code=0):
        return self.sh(workflow.SDD + "plan-status", "tasks/plan.md", code=code)

    def done(self, base, *command, code=0):
        return self.sh(workflow.DONE, "tasks/plan.md", 1, base, "--", *command, code=code)

    def receipts(self):
        return sorted(self.repo.glob(".omniskillscraft/sdd/*/receipts/*/receipt.json"))

    def test_F01_dirty_input_cannot_be_cleaned_up_into_a_green_commit(self):
        base = self.task_repo()
        self.commit("unrelated.txt", "a different change\n")
        self.write("README.md", "uncommitted feature\n")
        command = (
            "from pathlib import Path; p = Path('README.md'); "
            "assert p.read_text() == 'uncommitted feature\\n'; p.write_text('x\\n')"
        )
        out = self.done(base, sys.executable, "-c", command, code=5)
        self.assertIn("files are not committed", out)
        self.assertEqual((self.repo / "README.md").read_text(), "uncommitted feature\n")
        self.assertNotIn("Task 1: complete", self.ledger())
        self.assertEqual(self.receipts(), [])

    def test_F01_archiving_during_verification_cannot_close_the_replacement(self):
        base = self.task_repo()
        self.commit("README.md", "verified feature\n")
        generation = self.generation()
        started, release = self.tmp / "entered-verifier", self.tmp / "finish-verifier"
        command = (
            "from pathlib import Path\n"
            "import sys, time\n"
            "assert Path('README.md').read_text() == 'verified feature\\n'\n"
            "Path(sys.argv[1]).touch()\n"
            "end = time.monotonic() + 120\n"
            "while not Path(sys.argv[2]).exists() and time.monotonic() < end:\n"
            "    time.sleep(.025)\n"
            "assert Path(sys.argv[2]).exists()\n"
        )
        proc = subprocess.Popen(
            [workflow.BASH, (workflow.SKILLS / workflow.DONE).as_posix(), "tasks/plan.md",
             "1", base, "--", sys.executable, "-c", command, started.as_posix(), release.as_posix()],
            cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
        )
        try:
            deadline = time.monotonic() + 90
            while not started.exists() and proc.poll() is None and time.monotonic() < deadline:
                time.sleep(.025)
            self.assertTrue(started.exists(), "the pinned verifier never reached its barrier")
            request, = self.repo.glob(".omniskillscraft/sdd/*/receipts/*/request.json")
            self.assertEqual(json.loads(request.read_text())["generation"], generation)
            self.plan(title="Replacement", one="new work")
            self.sh(workflow.SDD + "plan-status", "tasks/plan.md", "--archive")
            self.start(1)
            release.touch()
            output, _ = proc.communicate(timeout=60)
            self.assertEqual(proc.returncode, 4, output)
            self.assertIn("plan approval changed during verification", output)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.communicate()
        self.assertNotEqual(self.generation(), generation)
        self.assertIn("next: Task 1", self.status())
        self.assertNotIn("Task 1: complete", self.ledger())
        receipt, = self.receipts()
        self.assertEqual(json.loads(receipt.read_text())["generation"], generation)

    def test_F01_passing_receipt_survives_failed_retry_and_later_corruption_blocks(self):
        base = self.task_repo()
        head = self.commit("README.md", "feature\n")
        command = ["bash", "-c", "grep -qx feature README.md && printf 'verified\\n'"]
        self.done(base, *command)
        passed, = self.receipts()
        original = passed.read_bytes()
        details = json.loads(original)
        self.assertEqual(details["head"], head)
        self.assertEqual(details["base"], base)
        self.assertEqual(details["tree"], self.git("rev-parse", "HEAD^{tree}"))
        self.assertEqual(details["argv"], command)
        self.assertEqual(details["generation"], self.generation())
        self.assertEqual(set(details["tasks"]), {"1"})
        log = passed.with_name("output.log")
        output = log.read_bytes()
        self.assertEqual(details["request_sha256"], hashlib.sha256(passed.with_name("request.json").read_bytes()).hexdigest())
        self.assertEqual(details["log_sha256"], hashlib.sha256(output).hexdigest())
        self.done(base, "bash", "-c", "printf 'failed\\n'; exit 7", code=7)
        self.assertEqual(len(self.receipts()), 2)
        self.assertEqual(passed.read_bytes(), original)
        self.assertEqual(log.read_bytes(), output)
        self.assertIn("Task 1: complete", self.status())
        log.write_text("broken receipt evidence")
        self.assertIn("missing or modified receipt", self.status())
        self.assertNotIn("next: Task 2", self.status())

    def test_F01_reverted_and_divergent_heads_keep_the_pass_as_history(self):
        base = self.task_repo()
        changed = self.commit("README.md", "feature\n")
        self.done(base, "grep", "-qx", "feature", "README.md")
        self.commit("unrelated.txt", "unrelated\n")
        self.assertIn("next: Task 2", self.status())
        self.git("revert", "--no-edit", changed)
        self.assertIn("Task 1: verification pending (historical pass)", self.status())
        self.assertIn("next: Task 1", self.status())
        self.git("reset", "--hard", base)
        self.commit("README.md", "different history\n")
        self.assertIn("verification pending (historical pass)", self.status())
        self.assertIn("Task 1: complete", self.ledger())
        self.assertEqual(len(self.receipts()), 1)

    def test_F01_merge_ancestry_cannot_replace_reviewed_contents(self):
        base = self.task_repo()
        self.git("switch", "-qc", "ticket")
        reviewed = self.commit("README.md", "reviewed feature\n")
        self.git("switch", "-q", "main")
        self.sh(workflow.SDD + "plan-status", "tasks/plan.md", "--reviewed", 1,
                base, reviewed, self.generation())
        self.git("merge", "-q", "--no-ff", "-s", "ours", "-m", "omit reviewed changes", reviewed)
        args = ("--integrated", "tasks/plan.md", 1, reviewed, "--")
        out = self.sh(workflow.DONE, *args, "echo", "unrelated check", code=5)
        self.assertIn("content differs from the reviewed task", out)
        self.assertEqual(self.receipts(), [])
        self.assertIn("merged, verification pending", self.status())
        resolved = self.commit("README.md", "freshly resolved feature\n")
        self.sh(workflow.SDD + "plan-status", "tasks/plan.md", "--reviewed", 1,
                base, resolved, self.generation())
        self.sh(workflow.DONE, "--integrated", "tasks/plan.md", 1, resolved,
                "--", "grep", "-qx", "freshly resolved feature", "README.md")
        self.assertIn("next: Task 2", self.status())

    def test_F01_hidden_tracked_bytes_are_refused_before_completed_verification(self):
        base = self.task_repo()
        self.commit("task.txt", "feature\n")
        self.git("update-index", "--assume-unchanged", "README.md")
        self.write("README.md", "hidden uncommitted work\n")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertIn("tracked bytes or index differ from HEAD", self.done(base, "true", code=5))
        self.assertNotIn("Task 1: complete", self.ledger())

    def test_F01_commands_keep_their_repository_relative_working_directory(self):
        base = self.task_repo()
        self.commit("module/check.txt", "pinned subdirectory\n")
        self.sh(workflow.DONE, "../tasks/plan.md", 1, base, "--", "grep", "-qx",
                "pinned subdirectory", "check.txt", cwd=self.repo / "module")
        self.assertIn("Task 1: complete", self.status())
        receipt, = self.receipts()
        self.assertEqual(json.loads(receipt.read_text())["cwd"], "module")

    def test_F11_spec_links_resolve_from_the_plan_and_preserve_the_exact_identity(self):
        self.write("SPEC copy.md", "root requirements\n")
        self.write("tasks/SPEC copy.md", "declared requirements\n")
        self.plan(spec="[Specification](<SPEC copy.md>)")
        self.start(1)
        approval = next(line for line in self.ledger().splitlines() if line.startswith("Plan approval: "))
        spec = json.loads(approval.removeprefix("Plan approval: "))["spec"]
        self.assertEqual(Path(spec["path"]), self.repo / "tasks" / "SPEC copy.md")
        self.write("SPEC copy.md", "changed unrelated requirements\n")
        self.assertIn("Task 1: started", self.status())
        self.write("tasks/SPEC copy.md", "changed declared requirements\n")
        self.assertIn("source spec changed", self.status(code=4))

    def test_F11_ambiguous_bare_specs_fail_and_two_same_named_plans_bind_independently(self):
        self.write("SPEC.md", "root\n")
        self.write("tasks/SPEC.md", "nested\n")
        self.plan(spec="SPEC.md")
        self.assertIn("ambiguous bare source spec", self.start(1, code=4))
        self.plan(spec="[module](SPEC.md)")
        self.start(1)
        first = self.generation()
        self.write("specs/plan.md", "# Separate plan\nSource spec: [root](../SPEC.md)\n\n### Task 1: Review\n")
        second = self.sh(workflow.START, "specs/plan.md", 1).split("generation: ")[1].strip()
        self.assertNotEqual(first, second)
        self.write("SPEC.md", "new root\n")
        self.assertIn("Task 1: started", self.status())
        self.sh(workflow.SDD + "plan-status", "specs/plan.md", code=4)
