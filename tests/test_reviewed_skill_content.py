"""Pressure cases at the generated skill and shipped command boundaries."""
import os
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
BASH = shutil.which("bash")
NODE = shutil.which("node")
GIT = shutil.which("git")
if BASH and GIT and "system32" in BASH.lower():
    git_bash = Path(GIT).resolve().parents[1] / "bin" / "bash.exe"
    if git_bash.is_file():
        BASH = str(git_bash)


def skill(name, path="SKILL.md"):
    return (SKILLS / name / path).read_text(encoding="utf-8")


class GeneratedInstructions(unittest.TestCase):
    def test_handoff_starts_with_timestamp_and_keeps_the_spec_authoritative(self):
        guide = skill("handoff")
        example = guide.split("```markdown\n", 1)[1].split("\n```", 1)[0]
        self.assertRegex(example.splitlines()[0], r"^Written <date, time and time zone>\.")
        self.assertLess(example.index("Recheck the relevant checkout"), example.index("# Handoff:"))
        self.assertIn("Link the relevant section of the spec", guide)
        self.assertIn("Do not recite an existing spec's acceptance criteria or test matrix under Goal, Next or Checks", guide)
        self.assertIn("make recovery the first step", guide)
        self.assertIn("exact command to run once the work is recovered", guide)

    def test_crash_regression_keeps_the_exception_pass_as_a_control(self):
        guide = skill("test-driven-development", "WORKFLOW.md")
        self.assertRegex(guide, r"Before editing production code, run the existing exception test as a passing control"
                                r" alongside the single failing process-exit regression")
        self.assertIn("Name one plausible wrong fix that could pass the reported regression", guide)
        self.assertIn("already passes on the original code as a passing control", guide)
        self.assertIn("Verify that the authorized test command exits successfully", guide)

    def test_child_process_working_directory_does_not_override_fixture_storage(self):
        guide = skill("test-driven-development", "WORKFLOW.md")
        child = guide.split("For a child-process regression", 1)[1].split("\n\n", 1)[0]
        self.assertIn("set its temporary directory in the test command's environment", child)
        self.assertIn("inherit an external writable location when the checkout is read-only", child)
        self.assertIn("Use the source directory for imports", child)

    def test_authentication_smoke_handoff_explains_unrun_checks(self):
        guide = skill("security-and-hardening")
        smoke = guide.split("**An authenticated smoke test**", 1)[1].split("\n\n", 1)[0]
        self.assertIn("name the check that actually ran", smoke)
        self.assertIn("explain why any live or requested check could not run", smoke)
        self.assertIn("kept the original check and why", smoke)

    def test_parallel_handoff_reports_git_and_ledger_state_separately(self):
        guide = skill("subagent-driven-development", "references/parallel-mode.md")
        handoff = guide.split("For a recovery handoff", 1)[1].split("\n\n", 1)[0]
        self.assertIn("If Git confirms a merge the ledger does not record, state both facts next to the ticket", handoff)
        self.assertIn("Cite the Git evidence and the last ledger entry", handoff)
        self.assertIn("report-only request permits inspecting and writing the handoff", handoff)
        dispatcher = skill("subagent-driven-development").split("For a read-only report", 1)[1].split("\n\n", 1)[0]
        self.assertIn("If Git confirms a merge the ledger does not record, state both facts next to the ticket", dispatcher)
        self.assertIn("record-only reconciliation without altering the ledger", dispatcher)
        self.assertIn("git rev-parse --verify '<ref>^{commit}'", dispatcher)
        self.assertIn("Replay the complete block in order on a disposable copy", dispatcher)
        self.assertIn("Replay the block in order on a disposable copy", handoff)

    def test_report_only_session_discovery_does_not_leak_or_write_a_case(self):
        diagnosis = skill("diagnosing-sessions")
        lookup = skill("diagnosing-sessions", "references/session-discovery.md")
        case = skill("diagnosing-sessions", "templates/case.md")
        helper = skill("diagnosing-sessions", "prompts/analyst-common.md")
        self.assertNotIn("quoting its first request", diagnosis)
        self.assertNotIn("First prompt (first 120 chars)", case)
        for text in (diagnosis, lookup, helper):
            self.assertRegex(text, r"(?i)redact")
        self.assertIn("before sharing or writing", lookup)
        self.assertIn("in-message brief", diagnosis)
        self.assertIn("in-message brief", helper)
        self.assertIn("temp/diagnosing-sessions/", diagnosis)
        self.assertIn("explicitly requested exports", diagnosis)

    def test_bundle_workflow_redacts_before_any_export_write(self):
        diagnosis = skill("diagnosing-sessions")
        bundle = skill("diagnosing-sessions", "templates/bundle-README.md")
        scrub = skill("diagnosing-sessions", "prompts/scrub.md")
        self.assertIn("before the first write", diagnosis)
        self.assertIn("Never save a raw export", diagnosis)
        self.assertIn("An interruption leaves an incomplete bundle, which is never packed", bundle)
        self.assertIn("Write each output from its sanitized representation only", scrub)
        self.assertIn("separate audit", scrub)
        self.assertNotIn("raw analyst findings", bundle)

    def test_detached_codex_worktree_respects_prior_commit_authority(self):
        tools = skill("using-agent-skills", "references/codex-tools.md")
        finishing = tools.split("## Codex App Finishing", 1)[1]
        self.assertNotIn("commits all work", finishing)
        self.assertIn("Hand off to local", finishing)
        self.assertIn("already authorized", finishing)
        self.assertIn("other staged changes", finishing)

    def test_hardening_pointers_reach_installed_checklists(self):
        path = SKILLS / "security-and-hardening" / "references" / "hardening-patterns.md"
        patterns = path.read_text(encoding="utf-8")
        links = re.findall(r"\]\((security-checklist\.md)(?:#([a-z0-9-]+))?\)", patterns)
        self.assertEqual(len(links), 3)
        for name, heading in links:
            target = path.with_name(name).read_text(encoding="utf-8")
            if heading:
                anchors = [h.lower().replace(" ", "-") for h in re.findall(r"(?m)^#{1,6} (.+)$", target)]
                self.assertIn(heading, anchors)
        security = skill("security-and-hardening")
        self.assertIn("git check-ignore --quiet --", security)
        for check in ("credential-file presence", "tracked status", "proxy", "firewall"):
            self.assertIn(check, security)

    def test_grilling_and_glossary_delegate_adr_placement(self):
        for owner in ("grilling", "domain-modeling"):
            self.assertIn("documentation-and-adrs", skill(owner))
        canonical = skill("documentation-and-adrs", "WORKFLOW.md")
        self.assertIn(".adr-dir", canonical)
        domain = skill("domain-modeling").split("### Offer ADRs sparingly", 1)[1]
        self.assertNotIn("ADR-FORMAT.md", domain)

    def test_brainstorming_reserves_a_free_path_and_commits_after_approval(self):
        step = skill("brainstorming").split("## Step 6: Write the design down", 1)[1].split("## Red flags", 1)[0]
        self.assertIn("both names are occupied", step)
        self.assertLess(step.index("let a builder check"), step.index("ask for approval"))
        self.assertLess(step.index("ask for approval"), step.index("Commit the approved revision"))
        self.assertIn("no commit", step.split("ask for approval", 1)[0])
        guide = skill("brainstorming", "visual-companion.md")
        invocations = re.findall(r"(?m)^bash (.+scripts/(?:start|stop)-server\.sh.+)$", guide)
        self.assertGreater(len(invocations), 3)
        self.assertTrue(all(line.startswith('"$SKILL_DIR/') for line in invocations))

    def test_compaction_and_first_beat_preserve_the_indicted_branch_order(self):
        context = skill("context-engineering", "WORKFLOW.md")
        self.assertIn("phase-boundaries.md", context)
        self.assertIn("verbatim", context)
        self.assertNotIn("Compact before a large next step", context)
        article = skill("article-writing")
        self.assertLess(article.index("Write only the selected opening"), article.index("### Beats"))
        self.assertIn("what it unlocks", article.split("### Paragraph by paragraph", 1)[0])

    def test_fresh_standalone_authoring_route_and_split_pointer(self):
        text = skill("writing-skills")
        self.assertIn("fresh standalone session", text)
        self.assertIn("Without any authorized fresh context", text)
        mechanics = skill("writing-skills", "references/skill-mechanics.md")
        self.assertIn("(writing-the-text.md#when-to-split)", mechanics)

    def test_reviewers_share_the_same_immutable_artifact(self):
        review = skill("code-review-and-quality")
        self.assertIn("scripts/review-input.py", review)
        self.assertIn("dry run by default", review)
        self.assertIn("changes a live system", review)
        self.assertIn(".scratch/<feature>/spec.md", review)
        self.assertIn("list the candidates", review)
        one = skill("code-review-and-quality", "code-reviewer.md")
        two = skill("code-review-and-quality", "references/two-reviewers.md")
        self.assertIn("[PACKAGE]", one)
        self.assertIn("[PACKAGE_SHA256]", one)
        self.assertIn("dry run by default", one)
        self.assertIn("optional dry-run flag", one)
        self.assertNotIn("git diff [BASE_SHA]..[HEAD_SHA]", one)
        self.assertIn("same package", two)
        self.assertNotIn("two diff commands", two)
        final = skill("subagent-driven-development", "references/final-review.md")
        self.assertIn("defaults to a dry run", final)


class CommandFixtures(unittest.TestCase):
    def setUp(self):
        (ROOT / "temp").mkdir(exist_ok=True)
        directory = tempfile.TemporaryDirectory(dir=ROOT / "temp", ignore_cleanup_errors=True)
        self.addCleanup(directory.cleanup)
        self.project = Path(directory.name)

    def run_process(self, args, env=None):
        return subprocess.run(args, cwd=self.project, env=env, capture_output=True,
                              text=True, encoding="utf-8", errors="replace")

    def git(self, *args):
        result = self.run_process([GIT, "-c", "user.name=Fixture", "-c",
                                   "user.email=fixture@example.com", *args])
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    @unittest.skipUnless(GIT, "needs Git")
    def test_review_package_uses_the_fork_and_captures_separate_dirty_layers(self):
        self.git("init", "-q", "-b", "main")
        (self.project / ".gitignore").write_text("temp/\n", encoding="utf-8")
        (self.project / "shared.txt").write_text("base\n", encoding="utf-8")
        self.git("add", ".gitignore", "shared.txt")
        self.git("commit", "-qm", "base")
        self.git("switch", "-qc", "topic")
        (self.project / "topic.txt").write_text("topic only\n", encoding="utf-8")
        self.git("add", "topic.txt")
        self.git("commit", "-qm", "topic")
        self.git("switch", "-q", "main")
        (self.project / "main.txt").write_text("main only\n", encoding="utf-8")
        self.git("add", "main.txt")
        self.git("commit", "-qm", "main")
        self.git("switch", "-q", "topic")
        (self.project / "shared.txt").write_text("in the index\n", encoding="utf-8")
        self.git("add", "shared.txt")
        (self.project / "shared.txt").write_text("in the worktree\n", encoding="utf-8")
        (self.project / "new name.txt").write_text("untracked proof\n", encoding="utf-8")

        script = SKILLS / "code-review-and-quality" / "scripts" / "review-input.py"
        before = self.git("status", "--porcelain")
        selection = ["--working", "--staged", "shared.txt", "--unstaged", "shared.txt", "--new", "new name.txt"]
        result = self.run_process([sys.executable, str(script), "main", "temp/review.md", *selection])
        self.assertEqual(result.returncode, 0, result.stderr)
        package = self.project / "temp" / "review.md"
        text = package.read_text(encoding="utf-8")
        self.assertIn("+topic only", text)
        self.assertNotIn("main only", text)
        self.assertIn("+in the index", text.split("## Staged", 1)[1].split("## Not staged", 1)[0])
        self.assertIn("+in the worktree", text.split("## Not staged", 1)[1])
        self.assertIn("+untracked proof", text.split("## New files", 1)[1])
        self.assertEqual(self.git("status", "--porcelain"), before)

        (self.project / "shared.txt").write_text("changed after dispatch\n", encoding="utf-8")
        second = self.run_process([sys.executable, str(script), "main", "temp/review.md", *selection])
        self.assertNotEqual(second.returncode, 0)
        self.assertEqual(package.read_text(encoding="utf-8"), text)

    def test_interrupted_bundle_input_leaves_no_export_and_only_safe_output_can_be_published(self):
        script = SKILLS / "diagnosing-sessions/scripts/bundle-write.py"
        bundle = self.project / "bundle"
        bundle.mkdir()
        marker = "synthetic private marker"
        withheld = self.project / "existing-withheld.json"
        withheld.write_text(json.dumps([marker]), encoding="utf-8")
        args = [sys.executable, str(script), str(bundle), "transcripts/session.md", "--withheld", str(withheld)]
        with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
            process.stdin.write(marker.encode())
            process.stdin.flush()
            process.terminate()
            process.communicate(timeout=15)
        self.assertEqual(list(bundle.iterdir()), [])

        denied = subprocess.run(args, input=marker, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(denied.returncode, 1)
        self.assertNotIn(marker, denied.stdout + denied.stderr)
        self.assertEqual(list(bundle.iterdir()), [])

        safe = "Observed <PROPRIETARY-1> in the approved excerpt.\n"
        allowed = subprocess.run(args, input=safe, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        result = bundle / "transcripts/session.md"
        self.assertEqual(result.read_text(encoding="utf-8"), safe)
        duplicate = subprocess.run(args, input="later output", capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(duplicate.returncode, 1)
        self.assertEqual(list(result.parent.iterdir()), [result])
        self.assertEqual(result.read_text(encoding="utf-8"), safe)

    @unittest.skipUnless(BASH and "system32" not in BASH.lower(), "needs Git Bash or POSIX bash")
    def test_handoff_missing_or_empty_file_cannot_launch_an_agent(self):
        guide = skill("handoff")
        command = re.search(r"```bash\n([\s\S]+?)```", guide)[1]
        command = command.replace("<short name>", "fixture").replace("<file>", "handoff.md")
        (self.project / "runner.sh").write_text(
            'claude() { printf "%s" "${@: -1}" > launched; }\n' + command, encoding="utf-8", newline="\n"
        )
        invocation = [BASH, "runner.sh"]
        handoff = self.project / "handoff.md"
        self.assertNotEqual(self.run_process(invocation).returncode, 0)
        self.assertFalse((self.project / "launched").exists())
        handoff.write_text("", encoding="utf-8")
        self.assertNotEqual(self.run_process(invocation).returncode, 0)
        self.assertFalse((self.project / "launched").exists())
        handoff.write_text(" \t\n  \n", encoding="utf-8")
        self.assertNotEqual(self.run_process(invocation).returncode, 0)
        self.assertFalse((self.project / "launched").exists())
        handoff.write_text("A readable handoff", encoding="utf-8")
        self.assertEqual(self.run_process(invocation).returncode, 0)
        self.assertEqual((self.project / "launched").read_text(encoding="utf-8"), "A readable handoff")

    @unittest.skipUnless(GIT, "needs Git")
    def test_negated_credential_ignore_rule_refuses_file_creation(self):
        self.git("init", "-q")
        (self.project / ".gitignore").write_text("*.env\n!local.env\n", encoding="utf-8")
        documented = skill("security-and-hardening")
        quiet_command = re.search(r"`git (check-ignore --quiet --) <file>`", documented)[1].split()
        tracked_command = re.search(r"`git (ls-files --) <file>`", documented)[1].split()
        self.assertEqual(self.run_process([GIT, "check-ignore", "-v", "local.env"]).returncode, 0)
        self.assertEqual(self.run_process([GIT, *quiet_command, "local.env"]).returncode, 1)
        self.assertEqual(self.run_process([GIT, *quiet_command, "private.env"]).returncode, 0)
        (self.project / "private.env").write_text("fixture value", encoding="utf-8")
        self.git("add", "-f", "private.env")
        self.assertIn("private.env", self.run_process([GIT, *tracked_command, "private.env"]).stdout)

    @unittest.skipUnless(BASH and "system32" not in BASH.lower(), "needs Git Bash or POSIX bash")
    def test_visual_guide_resolves_the_installed_launcher_from_project(self):
        installed = self.project / "installed skill"
        scripts = installed / "scripts"
        scripts.mkdir(parents=True)
        (scripts / "start-server.sh").write_text(
            'printf "%s" "$2" > installed-launcher-ran\n', encoding="utf-8", newline="\n"
        )
        guide = skill("brainstorming", "visual-companion.md")
        invocation = re.search(r'(?m)^bash .+start-server\.sh"? --project-dir .+$', guide)[0]
        invocation = invocation.replace("/path/to/project", '"$PWD"')
        (self.project / "call-install.sh").write_text(invocation + "\n", encoding="utf-8", newline="\n")
        result = self.run_process([BASH, "call-install.sh"], env={**os.environ, "SKILL_DIR": installed.as_posix()})
        self.assertEqual(result.returncode, 0, result.stderr)
        launched = (self.project / "installed-launcher-ran").read_text(encoding="utf-8")
        self.assertTrue(launched.replace("\\", "/").endswith("/" + self.project.name))

    @unittest.skipUnless(BASH and "system32" not in BASH.lower() and GIT, "needs Git and Bash")
    def test_visual_launcher_checks_ignore_rules_before_writing_state(self):
        self.git("init", "-q", "--template=")
        ignore = self.project / "empty-excludes"
        ignore.touch()
        self.git("config", "core.excludesFile", ignore.as_posix())
        bin_dir = self.project / "bin"
        bin_dir.mkdir()
        node = bin_dir / "node"
        node.write_text('#!/usr/bin/env bash\n'
                        'if [ -n "${BRAINSTORM_TOKEN_FILE:-}" ]; then printf "fixture" > "$BRAINSTORM_TOKEN_FILE"; fi\n'
                        'if [ -n "${BRAINSTORM_PORT_FILE:-}" ]; then printf "0" > "$BRAINSTORM_PORT_FILE"; fi\n',
                        encoding="utf-8", newline="\n")
        node.chmod(0o755)
        launcher = (SKILLS / "brainstorming/scripts/start-server.sh").as_posix()
        invocation = [BASH, "-c", 'export PATH="$PWD/bin:$PATH"; exec bash "$1" --project-dir "$2" --foreground',
                      "fixture", launcher, self.project.as_posix()]
        result = self.run_process(invocation)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ignored, untracked directory", result.stderr)
        self.assertFalse((self.project / ".omniskillscraft").exists())

        (self.project / ".gitignore").write_text(".omniskillscraft/brainstorm/\n", encoding="utf-8", newline="\n")
        result = self.run_process(invocation)
        self.assertEqual(result.returncode, 0, result.stderr)
        token = self.project / ".omniskillscraft/brainstorm/.last-token"
        self.assertEqual(token.read_text(encoding="utf-8"), "fixture")
        self.assertNotIn(".last-token", self.git("status", "--porcelain", "--untracked-files=all"))
        self.git("add", ".gitignore")
        self.git("commit", "-qm", "fixture ignore")
        linked = self.project / "linked folder"
        self.git("worktree", "add", "--detach", linked.as_posix(), "HEAD")
        result = self.run_process([*invocation[:-1], linked.as_posix()])
        self.assertEqual(result.returncode, 0, result.stderr)
        linked_token = linked / ".omniskillscraft/brainstorm/.last-token"
        self.assertEqual(linked_token.read_text(encoding="utf-8"), "fixture")
        self.assertEqual(self.git("-C", linked.as_posix(), "status", "--porcelain", "--untracked-files=all"), "")

        (self.project / ".gitignore").write_text(".omniskillscraft/brainstorm/\ntemp/\n", encoding="utf-8", newline="\n")
        outside = self.project / "would-be-trackable-token"
        port = self.project / "would-be-trackable-port"
        result = self.run_process([BASH, "-c", 'export PATH="$PWD/bin:$PATH"; exec bash "$1" --foreground', "fixture", launcher],
                                  env={**os.environ, "BRAINSTORM_TOKEN_FILE": outside.as_posix(), "BRAINSTORM_PORT_FILE": port.as_posix()})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(outside.exists())
        self.assertFalse(port.exists())

    @unittest.skipUnless(NODE, "needs Node")
    def test_same_graph_id_keeps_both_renderings(self):
        # Stand in for Graphviz at the process boundary. The renderer still
        # parses the real Markdown, derives names and writes every output.
        stub = self.project / "dot-stub.cjs"
        stub.write_text(
            "const cp = require('node:child_process');\n"
            "const run = cp.execFileSync;\n"
            "cp.execFileSync = function (name, args, opts) {\n"
            "  if (name !== 'dot') return run(name, args, opts);\n"
            "  return args[0] === '-V' ? '' : opts.input;\n"
            "};\n",
            encoding="utf-8",
        )
        (self.project / "SKILL.md").write_text(
            "```dot\ndigraph example { a -> b; }\n```\n"
            "```dot\ndigraph EXAMPLE { c -> d; }\n```\n"
            "```dot\ndigraph example_2 { e -> f; }\n```\n"
            "```dot\ndigraph example { g -> h; }\n```\n",
            encoding="utf-8",
        )
        script = SKILLS / "writing-skills" / "render-graphs.js"
        result = self.run_process([NODE, "-r", str(stub), str(script), str(self.project)])
        self.assertEqual(result.returncode, 0, result.stderr)
        svgs = list((self.project / "diagrams").glob("*.svg"))
        self.assertEqual(len(svgs), 4)
        self.assertEqual(len({path.name.lower() for path in svgs}), 4)
        self.assertEqual(len({path.read_text(encoding="utf-8") for path in svgs}), 4)

        (self.project / "SKILL.md").write_text(
            '```dot\n// digraph decoy { ignored }\nstrict digraph "quoted name" { first -> second;\n'
            'first [label=<<TABLE><TR><TD>\nrankdir=LR\n</TD></TR></TABLE>>];\n'
            'second [label="text }# heading https://example.test/a"]; /* interior } */\n'
            '} /* trailing } */\n# 1\n```\n'
            '```dot\ndigraph { third -> fourth; } // trailing }\n```\n', encoding="utf-8",
        )
        combined = self.run_process([NODE, "-r", str(stub), str(script), str(self.project), "--combine"])
        self.assertEqual(combined.returncode, 0, combined.stderr)
        dot = next((self.project / "diagrams").glob("*_combined.dot")).read_text(encoding="utf-8")
        self.assertIn("first -> second", dot)
        self.assertIn("third -> fourth", dot)
        self.assertIn("rankdir=LR", dot)
        self.assertIn('label="text }# heading https://example.test/a"', dot)
        self.assertIn("/* interior } */", dot)
        self.assertNotIn("trailing", dot)
        self.assertNotIn("decoy", dot)

    @unittest.skipUnless(BASH and "system32" not in BASH.lower(), "needs Git Bash or POSIX bash")
    def test_edge_audit_denial_check_rejects_an_unexpected_success(self):
        guide = skill("security-and-hardening")
        audit = guide.split("**Asked for an audit?**", 1)[1].split("**Ask before you**", 1)[0]
        snippet = re.search(r"```bash\n([\s\S]+?)```", audit)[1]
        runner = self.project / "edge-check.sh"
        runner.write_text('curl() { printf "%s" "$FIXTURE_STATUS"; return "$CURL_CODE"; }\n' + snippet, encoding="utf-8", newline="\n")
        for status, curl_code, expected in [("401", "0", 0), ("403", "0", 0), ("200", "0", 1), ("000", "1", 1)]:
            with self.subTest(status=status, curl_code=curl_code):
                result = self.run_process([BASH, str(runner)], env={**os.environ, "FIXTURE_STATUS": status, "CURL_CODE": curl_code})
                self.assertEqual(result.returncode, expected, result.stderr)


if __name__ == "__main__":
    unittest.main()
