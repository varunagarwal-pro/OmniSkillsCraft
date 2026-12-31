"""The sources' own tests for the scripts that we carry on, run against our version. scripts/sync.py keeps them current."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEIRS = ROOT / "tests" / "upstream"
BASH = shutil.which("bash")
POSIX_BASH = BASH and "System32" not in BASH
# On Windows these fail for the original scripts too: symbolic links, the owner of a folder, a backslash in a file name.
NOT_ON_WINDOWS = {"test-sdd-workspace.sh", "test-render-graphs.sh", "audit-a11y-test.js"}


class Upstream(unittest.TestCase):
    def setUp(self):
        top = ROOT / "temp"
        top.mkdir(exist_ok=True)
        fixture = tempfile.TemporaryDirectory(prefix="upstream-", dir=top)
        self.addCleanup(fixture.cleanup)
        self.tmp = Path(fixture.name)
        shutil.copytree(ROOT / "skills", self.tmp / "skills")

    def env(self):
        scratch = self.tmp / "scratch"
        scratch.mkdir(exist_ok=True)
        # Git Bash can share its /tmp mount across concurrent processes.
        # Keep that mount alive for sibling tests when one fixture is removed.
        system_mapping = str(ROOT / "temp" if os.name == "nt" else scratch)
        return os.environ | {"TEMP": system_mapping, "TMP": system_mapping, "TMPDIR": system_mapping,
                             "OMNISKILLSCRAFT_TEST_TMP": scratch.as_posix(), "GIT_CEILING_DIRECTORIES": str(self.tmp)}

    def run_checked(self, args, cwd, **extra_env):
        r = subprocess.run(args, cwd=cwd, env=self.env() | extra_env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, 0, "\n".join(l for l in (r.stdout + r.stderr).splitlines() if "[PASS]" not in l)[-3000:])

    def check_finishing(self):
        installed = self.tmp / "installed"
        installed.mkdir()
        self.run_checked([sys.executable, str(ROOT / "scripts/install.py"), "--tool", "agents",
                          "--project", str(installed), "--skill", "finishing-a-development-branch"], self.tmp)
        skill = installed / ".agents/skills/finishing-a-development-branch"
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        before, cleanup = text.split("## Step 6: Cleanup Workspace", 1)
        probe = next(body for body in re.findall(r"```bash\n(.*?)\n```", before, re.S) if "worktree-losses" in body)
        remove = next(body for body in re.findall(r"```bash\n(.*?)\n```", cleanup, re.S) if "worktree-losses" in body)
        repo = self.tmp / "main"
        tree = self.tmp / "worktree"
        repo.mkdir()
        self.run_checked(["git", "init", "-q", "-b", "main"], repo)
        self.run_checked(["git", "config", "status.showUntrackedFiles", "no"], repo)
        (repo / ".gitignore").write_text("dist/\n.superpowers/\n", encoding="utf-8", newline="\n")
        self.run_checked(["git", "add", ".gitignore"], repo)
        self.run_checked(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                          "-c", "commit.gpgsign=false", "commit", "-qm", "Worktree fixture"], repo)

        refs = {"WORKTREE_PATH": tree.as_posix(), "FINISHING_SKILL_DIR": skill.as_posix()}
        self.run_checked(["git", "worktree", "add", "-q", "--detach", str(tree)], repo)
        self.run_checked([BASH, "-c", probe], tree, **refs)
        files = {tree / n: "only copy" for n in ("dist/original-notes.txt", ".superpowers/legacy/plan.md", "note.md")}
        for file, words in files.items():
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(words, encoding="utf-8")
        review = subprocess.run([BASH, "-c", probe], cwd=tree, env=self.env() | refs, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(review.returncode, 1, review.stdout + review.stderr)
        for file in files:
            self.assertIn(file.relative_to(tree).as_posix(), review.stdout)
        declined = subprocess.run([BASH, "-c", remove], cwd=repo, env=self.env() | refs, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(declined.returncode, 1, declined.stdout + declined.stderr)
        for file, words in files.items():
            self.assertEqual(file.read_text(encoding="utf-8"), words)

        clean = self.tmp / "clean"
        self.run_checked(["git", "worktree", "add", "-q", "--detach", str(clean)], repo)
        self.run_checked([BASH, "-c", remove], repo, **(refs | {"WORKTREE_PATH": clean.as_posix()}))
        self.assertFalse(clean.exists())
        self.assertTrue(tree.exists())

    def run_shell(self, name):
        if not POSIX_BASH:
            self.skipTest("needs a POSIX bash")
        if sys.platform == "win32" and name in NOT_ON_WINDOWS:
            self.skipTest("fails on Windows for the original too")
        source = next((THEIRS / "superpowers").rglob(name))
        target = self.tmp / source.relative_to(THEIRS / "superpowers")
        target.parent.mkdir(parents=True)
        text = source.read_text(encoding="utf-8")                                       # our names for the same places
        text = text.replace(".superpowers", ".omniskillscraft").replace("skills/systematic-debugging/", "skills/diagnosing-bugs/references/")
        # PATH entries constructed by the shell fixtures need a POSIX path
        # under Git Bash. A drive-letter path would split at its colon.
        text = text.replace("$(mktemp -d)", '$(mktemp -d "$(cd "$OMNISKILLSCRAFT_TEST_TMP" && pwd -P)/upstream.XXXXXX")')
        if name == "test-executing-plans-scripts.sh":
            # The upstream output-format case closes Task 3 but its plan
            # declares only two tasks. Keep the assertion with a valid plan.
            fixture_end = "Do the second thing.\nPLAN"
            self.assertIn(fixture_end, text)
            text = text.replace(fixture_end, "Do the second thing.\n\n## Task 3: Third thing\n\nDo the third thing.\nPLAN", 1)
            # Completion output now names the individual immutable attempt.
            expected = {
                "expected": r"Task 1: complete \(commits ${base:0:7}\.\.${head:0:7}, tests: .*exit 0 — OK",
                "expected2": r"Task 2: complete \(commits ${head:0:7}\.\.${head2:0:7}, tests: true → exit 0 ",
                "expected3": r"Task 3: complete \(commits ${head2:0:7}\.\.${head3:0:7}, tests: .*exit 0 — # duration_ms 12.3",
                "noexec_expected": r"Task 1: complete \(commits ${noexec_base:0:7}\.\.${noexec_head:0:7}, tests: echo noexec-ok → exit 0 — noexec-ok",
                "del_expected": r"Task 1: complete \(commits ${del_base:0:7}\.\.${del_head:0:7}, tests: echo gone-ok → exit 0 — gone-ok",
            }
            for variable, pattern in expected.items():
                text, count = re.subn(rf"local {variable}=.*",
                                      lambda m: f'local {variable}="{pattern}.*log: receipts/[0-9a-f]{{32}}/output.log"',
                                      text)
                self.assertEqual(count, 1)
                text = text.replace(f'grep -qF "${variable}"', f'grep -qE "${variable}"')
            text = text.replace('[[ -s "$repo/.omniskillscraft/sdd/plan/task-1-tests.log" ]]',
                                'grep -q "^OK$" "$repo/.omniskillscraft/sdd/plan/receipts/"*/output.log')
            if os.name == "nt":
                # A nested Git Bash may print this before the script starts.
                # The exact product error and exit status still must match.
                observed = r'''"$(printf '%s\n' "$out" | sed -E '/^bash\.exe: warning: could not find \/tmp, please create!\r?$/d')"'''
                text = text.replace('"$out" == "$msg"', f'{observed} == "$msg"')
        finishing = name == "test-worktree-finishing-mechanics.sh"
        if finishing:
            # The worktree creation cases still apply unchanged. The three
            # cleanup cases assumed two old checks and an unguarded removal.
            start = text.index("# The two Step 2 checks in finishing-a-development-branch")
            end = text.index('echo "=== Test: worktree and finishing mechanics ==="', start)
            text = text[:start] + text[end:]
            for case in ("step2_checks_untracked_and_superpowers_dirs", "removal_deletes_superpowers_without_gate", "removal_refuses_untracked"):
                line = f"run_case {case}\n"
                self.assertIn(line, text)
                text = text.replace(line, "", 1)
        target.write_text(text, encoding="utf-8", newline="\n")
        self.run_checked([BASH, target.relative_to(self.tmp).as_posix()], self.tmp)
        if finishing:
            self.check_finishing()

    def run_node(self, name):
        if not shutil.which("node"):
            self.skipTest("needs Node.js")
        if sys.platform == "win32" and name in NOT_ON_WINDOWS:
            self.skipTest("fails on Windows for the original too")
        # Most upstream scripts are CommonJS, even if the fixture lives under our ESM package.
        (self.tmp / "package.json").write_text('{"type": "commonjs"}\n', encoding="utf-8")
        shutil.copytree(ROOT / "sources/addy/_references", self.tmp / "references")
        shutil.copytree(THEIRS / "addy" / "scripts", self.tmp / "scripts")
        if name == "staged-secret-scan-test.js":
            # The upstream test uses the bundle layout for this one shared
            # document. Supply what OmniSkillsCraft actually ships instead.
            shutil.copyfile(self.tmp / "skills/security-and-hardening/references/security-checklist.md",
                            self.tmp / "references/security-checklist.md")
        self.run_checked(["node", "--test", f"scripts/{name}"], self.tmp, NO_COLOR="1")


def add(method, file):
    setattr(Upstream, "test_" + re.sub(r"\W+", "_", file.stem.removeprefix("test-")), lambda self: getattr(self, method)(file.name))


for _file in sorted((THEIRS / "superpowers").rglob("*.sh")):
    add("run_shell", _file)
for _file in sorted((THEIRS / "addy").rglob("*-test.js")):
    add("run_node", _file)


if __name__ == "__main__":
    unittest.main()
