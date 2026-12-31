"""Review disclosure, candidate identity and recoverable Git operations."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
MERGED = ROOT / "sources" / "merged"
GIT = shutil.which("git")
BASH = shutil.which("bash")
SDD = Path("subagent-driven-development/scripts")
REVIEW = Path("code-review-and-quality/scripts/review-input.py")
STAGED = Path("git-workflow-and-versioning/scripts/verify-staged")


@unittest.skipUnless(GIT, "needs Git")
class ReviewRelease(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "temp"
        scratch.mkdir(exist_ok=True)
        fixture = tempfile.TemporaryDirectory(prefix="release-review-", dir=scratch)
        self.addCleanup(fixture.cleanup)
        self.project = Path(fixture.name) / "project"
        self.project.mkdir()
        self.skills = self.project.parent / "skills"
        # Exercise the shipped entry point layout without rewriting generated files.
        for relative, source in (
            (REVIEW, MERGED / REVIEW),
            (STAGED, MERGED / STAGED),
            (SDD / "review-package", MERGED / SDD / "review-package"),
            (SDD / "sdd-repo", ROOT / "sources/superpowers" / SDD / "sdd-repo"),
            (SDD / "sdd-workspace", ROOT / "sources/superpowers" / SDD / "sdd-workspace"),
            (SDD / "phase-diff", ROOT / "profiles/files" / SDD / "phase-diff"),
        ):
            destination = self.skills / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            content = source.read_text(encoding="utf-8").replace(".superpowers", ".omniskillscraft")
            destination.write_text(content, encoding="utf-8", newline="\n")
        self.env = {
            **os.environ, "PYTHONUTF8": "1", "TEMP": str(scratch), "TMP": str(scratch), "TMPDIR": str(scratch),
            "GIT_CEILING_DIRECTORIES": str(self.project.parent),
        }
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Review fixture")
        self.git("config", "user.email", "fixture@example.com")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.autocrlf", "false")
        self.write(".gitignore", "/temp/\n")
        self.write("plan.md", "# Plan\n")
        self.write("feature.txt", "unchanged\n")
        self.write("other.txt", "original fixture\n")
        self.write("confidential.txt", "original fixture\n")
        self.git("add", ".")
        self.git("commit", "-qm", "Base")
        self.base = self.git("rev-parse", "HEAD").stdout.strip()

    def write(self, name, text):
        destination = self.project / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding="utf-8", newline="\n")
        return destination

    def run_cmd(self, command, *, code=0, cwd=None):
        result = subprocess.run(list(map(str, command)), cwd=cwd or self.project, env=self.env,
                                capture_output=True, text=True, encoding="utf-8", timeout=45)
        if code is not None:
            self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result

    def git(self, *args, **kwargs):
        return self.run_cmd((GIT, *args), **kwargs)

    def shell(self, helper, *args, **kwargs):
        return self.run_cmd((BASH, (self.skills / helper).as_posix(), *args), **kwargs)

    def review(self, *args, **kwargs):
        return self.run_cmd((sys.executable, self.skills / REVIEW, *args), **kwargs)

    def assert_identity(self, result, package):
        digest = hashlib.sha256(package.read_bytes()).hexdigest()
        self.assertIn(f"sha256: {digest}", result.stdout)
        return digest

    def test_local_layer_permissions_and_binary_input_match_the_delegated_payload(self):
        self.write("feature.txt", "intended staged content\n")
        self.write("other.txt", "private staged marker\n")
        self.write("confidential.txt", "private allowlisted marker\n")
        self.git("add", "feature.txt", "other.txt", "confidential.txt")
        self.write("feature.txt", "intended working content\n")
        self.write("other.txt", "private working marker\n")
        self.write("hidden notes.txt", "private untracked marker\n")
        binary = b"\x00\xff\x13fixture\x00\x00\x7f"
        (self.project / "asset.bin").write_bytes(binary)
        status = self.git("status", "--porcelain", "--untracked-files=all").stdout

        preview = self.review(self.base, "--working", "--preview")
        self.assertEqual(json.loads(preview.stdout)["staged"], ["confidential.txt", "feature.txt", "other.txt"])
        self.assertIn("hidden notes.txt", json.loads(preview.stdout)["new"])
        self.assertNotIn("private untracked marker", preview.stdout)
        self.review(self.base, "temp/default.md", "--working", code=1)
        self.assertFalse((self.project / "temp/default.md").exists())
        self.review(self.base, "temp/invalid.md", "--working", "--new", ".", code=2)
        mixed_layer = self.review(self.base, "temp/mixed.md", "--working", "--unstaged", "other.txt", code=1)
        self.assertIn("approve the earlier layers", mixed_layer.stderr)
        self.assertNotIn("private staged marker", mixed_layer.stdout + mixed_layer.stderr)
        self.assertFalse((self.project / "temp/mixed.md").exists())

        arguments = ("--staged", "feature.txt", "--unstaged", "feature.txt", "--new", "asset.bin",
                     "--staged", "confidential.txt", "--local-only", "confidential.txt")
        result = self.review(self.base, "temp/review.md", "--working", *arguments)
        artifact = self.project / "temp/review.md"
        self.assert_identity(result, artifact)
        text = artifact.read_text(encoding="utf-8")
        manifest = json.loads(text.split("## Approved paths by layer\n\n", 1)[1].splitlines()[0])
        self.assertEqual(manifest, {"committed": [], "staged": ["feature.txt"],
                                    "unstaged": ["feature.txt"], "new": ["asset.bin"]})
        self.assertIn("+intended staged content", text.split("## Staged")[1].split("## Not staged")[0])
        self.assertIn("+intended working content", text.split("## Not staged")[1].split("## New files")[0])
        self.assertIn("GIT binary patch", text)
        self.assertNotRegex(text, "private|hidden notes|confidential[.]txt|other[.]txt")

        receiver = self.project.parent / "receiver"
        receiver.mkdir()
        patch = self.write("temp/binary.diff", text.split("## New files\n\n", 1)[1])
        self.git("apply", "--binary", str(patch), cwd=receiver)
        self.assertEqual(list(receiver.iterdir()), [receiver / "asset.bin"])
        self.assertEqual((receiver / "asset.bin").read_bytes(), binary)
        addressed = self.review(self.base, "--working", *arguments)
        addressed_path = Path(addressed.stdout.splitlines()[0])
        addressed_digest = self.assert_identity(addressed, addressed_path)
        self.assertTrue(addressed_path.name.endswith(f"-{addressed_digest}.diff"))
        self.assertEqual(addressed_path.read_bytes(), artifact.read_bytes())
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all").stdout, status)

    def test_committed_scope_excludes_renamed_data_and_scoped_commit_message(self):
        self.write("feature.txt", "intended commit\n")
        self.git("mv", "confidential.txt", "withheld.txt")
        self.write("withheld.txt", "private committed marker\n")
        self.git("add", "feature.txt", "withheld.txt")
        self.git("commit", "-qm", "private commit message")
        self.review(self.base, "temp/committed.md", "--committed", "feature.txt")
        text = (self.project / "temp/committed.md").read_text(encoding="utf-8")
        self.assertIn("+intended commit", text)
        self.assertNotRegex(text, "private|confidential[.]txt|withheld[.]txt")

    @unittest.skipUnless(BASH and "system32" not in BASH.lower(), "needs a POSIX Bash")
    def test_planned_ticket_and_phase_routes_publish_only_the_same_approved_candidate(self):
        self.write("feature.txt", "approved phase stage\n")
        self.git("add", "feature.txt")
        self.write("feature.txt", "approved phase working\n")
        self.write("private.txt", "private note marker\n")
        args = ("--staged", "feature.txt", "--unstaged", "feature.txt")
        planned = SDD / "review-package"
        preview = self.shell(SDD / "phase-diff", "--preview")
        self.assertIn("private.txt", json.loads(preview.stdout)["new"])

        cases = (
            (planned, ("--no-plan", self.base, "--uncommitted", "temp/ticket.diff")),
            (SDD / "phase-diff", ("temp/phase.diff",)),
            (planned, ("plan.md", self.base, "--uncommitted", "temp/plan.diff")),
        )
        payloads = []
        for helper, arguments in cases:
            self.shell(helper, *arguments, code=1)
            result = self.shell(helper, *arguments, *args)
            package = self.project / arguments[-1]
            payloads.append(package.read_bytes())
            self.assert_identity(result, package)
            self.assertNotIn(b"private", payloads[-1])
        self.assertTrue(all(payload == payloads[0] for payload in payloads))

        self.write("feature.txt", "different candidate\n")
        self.shell(planned, *cases[-1][1], *args, code=1)
        self.assertEqual((self.project / "temp/plan.diff").read_bytes(), payloads[0])

        # The default planned output is named by digest and safe for concurrent readers.
        def capture(_):
            return self.shell(planned, "plan.md", self.base, "--uncommitted", *args)

        with ThreadPoolExecutor(max_workers=2) as pool:
            receipts = list(pool.map(capture, range(2)))
        outputs = [Path(re.search(r"(?m)^wrote (.*): \d+ bytes$", receipt.stdout)[1]) for receipt in receipts]
        self.assertEqual(outputs[0], outputs[1])
        for receipt in receipts:
            digest = self.assert_identity(receipt, outputs[0])
            self.assertTrue(outputs[0].name.endswith(f"-{digest}.diff"))
        self.assertIn(b"different candidate", outputs[0].read_bytes())
        outputs[0].write_text("different bytes at the same address", encoding="utf-8")
        failed = self.shell(planned, "plan.md", self.base, "--uncommitted", *args, code=1)
        self.assertIn("does not match its digest", failed.stderr)
        self.assertEqual(outputs[0].read_text(encoding="utf-8"), "different bytes at the same address")

    @unittest.skipUnless(BASH and "system32" not in BASH.lower(), "needs a POSIX Bash")
    def test_staged_export_includes_sparse_tree_and_omits_intent_to_add(self):
        self.write("present/staged.txt", "original\n")
        self.write("sparse/hidden.txt", "staged sparse bytes\n")
        self.git("add", "present", "sparse")
        self.git("commit", "-qm", "Sparse fixture")
        self.git("sparse-checkout", "set", "--cone", "--sparse-index", "present")
        self.assertFalse((self.project / "sparse/hidden.txt").exists())
        self.write("present/staged.txt", "staged content\n")
        self.git("add", "present/staged.txt")
        self.write("present/staged.txt", "working content\n")
        self.write("present/intent.txt", "intent content\n")
        self.git("add", "--intent-to-add", "present/intent.txt")
        index = self.project / ".git/index"
        before = index.read_bytes()
        self.shell(STAGED, sys.executable, "-c", r"""
from pathlib import Path
assert Path("sparse/hidden.txt").read_text() == "staged sparse bytes\n"
assert Path("present/staged.txt").read_text() == "staged content\n"
assert not Path("present/intent.txt").exists()
""")
        self.assertEqual(index.read_bytes(), before)
        self.assertEqual(list((self.project / "temp").iterdir()), [])
        self.assertEqual((self.project / "present/staged.txt").read_text(), "working content\n")
        self.assertFalse((self.project / "sparse/hidden.txt").exists())

    @unittest.skipUnless(BASH and "system32" not in BASH.lower(), "needs a POSIX Bash")
    def test_authorized_parking_route_keeps_foreign_layers_recoverable(self):
        guide = (MERGED / "git-workflow-and-versioning/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("authorizes reversible local parking", guide)
        self.write("price.py", "def price(amount): return amount\n")
        self.write("report.py", "base report\n")
        self.git("add", "price.py", "report.py")
        self.git("commit", "-qm", "Project baseline")
        self.write("price.py", "def price(amount): return round(amount * 1.19, 2)\n")
        self.write("report.py", "staged foreign work\n")
        self.git("add", "report.py")
        working_report = b"unstaged foreign work\n"
        notes = b"untracked foreign work\r\n"
        (self.project / "report.py").write_bytes(working_report)
        (self.project / "notes.txt").write_bytes(notes)
        ignored = self.write("temp/local.txt", "ignored local work\n")
        self.git("commit", "-qm", "Apply sales tax to prices", "--only", "--", "price.py")
        self.assertEqual(self.git("diff", "--name-only", "HEAD^", "HEAD").stdout, "price.py\n")
        base = self.git("rev-parse", "HEAD").stdout.strip()
        initial = self.git("status", "--short", "--untracked-files=all").stdout

        other = self.project.parent / "isolated"
        self.git("worktree", "add", "-q", "--detach", str(other), base)
        self.assertEqual(self.git("status", "--short", cwd=other).stdout, "")
        self.assertEqual(self.git("status", "--short", "--untracked-files=all").stdout, initial)

        commands = re.search(r"```bash\n(if git diff --cached --quiet.*?)\n```", guide, re.S)[1]
        self.write("other.txt", "out-of-scope staged work\n")
        self.git("add", "other.txt")
        rejected = self.run_cmd((BASH, "-e", "-c", commands), code=1)
        self.assertIn("staged changes are in scope", rejected.stderr)
        self.git("rev-parse", "--verify", "refs/stash", code=128)
        self.assertEqual(self.git("show", ":other.txt").stdout, "out-of-scope staged work\n")
        self.assertEqual((self.project / "report.py").read_bytes(), working_report)
        self.assertEqual((self.project / "notes.txt").read_bytes(), notes)
        self.git("restore", "--staged", "--worktree", "--", "other.txt")

        observed = self.run_cmd((BASH, "-e", "-c", commands))
        saved = observed.stdout.splitlines()[-1]
        self.assertEqual(self.git("status", "--short", "--untracked-files=all").stdout, "")
        self.assertEqual(self.git("rev-parse", saved + "^1").stdout.strip(), base)
        self.assertEqual(self.git("show", saved + "^2:report.py").stdout, "staged foreign work\n")
        self.assertEqual(self.git("show", saved + ":report.py").stdout, "unstaged foreign work\n")
        self.assertEqual(self.git("show", saved + "^3:notes.txt").stdout, "untracked foreign work\n")
        self.assertEqual(self.git("for-each-ref", "refs/omniskillscraft/").stdout, "")
        self.write("later.txt", "later stash\n")
        self.git("stash", "push", "--include-untracked", "-m", "Separate later work", "--", "later.txt")
        self.assertEqual(self.git("rev-parse", "stash@{1}").stdout.strip(), saved)
        self.git("switch", "--no-overwrite-ignore", "-qc", "switch-target")
        self.assertEqual(self.git("branch", "--show-current").stdout.strip(), "switch-target")
        self.git("stash", "apply", "--index", saved, cwd=other)
        self.assertEqual(self.git("status", "--short", cwd=other).stdout, initial)
        self.assertEqual(self.git("show", ":report.py", cwd=other).stdout, "staged foreign work\n")
        self.assertEqual((other / "report.py").read_bytes(), working_report)
        self.assertEqual((other / "notes.txt").read_bytes(), notes)
        self.assertEqual(ignored.read_bytes(), b"ignored local work\n")
        self.assertEqual(self.git("status", "--short", "--untracked-files=all").stdout, "")
        ref = "refs/omniskillscraft/parking/review-fixture"
        self.git("update-ref", ref, saved, "")
        self.git("stash", "drop", "stash@{1}")
        self.assertEqual(self.git("rev-parse", ref).stdout.strip(), saved)
