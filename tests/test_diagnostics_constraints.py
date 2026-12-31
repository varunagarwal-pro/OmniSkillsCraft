"""Regression cases against the shipped diagnostic helpers and policy templates."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
CONSTRAINTS = SKILLS / "constraint-driven-development"
DIAGNOSTICS = SKILLS / "diagnosing-bugs"
NODE = shutil.which("node")
BASH = shutil.which("bash")
BASH_AVAILABLE = BASH and "System32" not in BASH


class Fixture(unittest.TestCase):
    def setUp(self):
        top = ROOT / "temp"
        top.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix="diagnostics-", dir=top, ignore_cleanup_errors=True)
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        shell_temp = str(top) if os.name == "nt" else self.temp.name
        self.env = os.environ | {"TEMP": shell_temp, "TMP": shell_temp, "TMPDIR": shell_temp}

    def write(self, name, text):
        target = self.repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        return target

    def command(self, *args, stdin=None, env=None):
        return subprocess.run(args, cwd=self.repo, input=stdin, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=self.env | (env or {}))

    def assert_exit(self, result, code, message=None):
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        if message is not None:
            self.assertIn(message, result.stdout + result.stderr)


@unittest.skipUnless(NODE and shutil.which("git"), "requires Node and Git")
class FloorGuard(Fixture):
    def setUp(self):
        super().setUp()
        skill = (CONSTRAINTS / "WORKFLOW.md").read_text("utf-8")
        self.template = re.search(r"```markdown\n(# Constraints\n[\s\S]*?)\n```", skill)[1] + "\n"
        reference = (CONSTRAINTS / "references/floor-guard.md").read_text("utf-8")
        source = re.search(r"```js\n([\s\S]*?)\n```", reference)[1]
        self.guard = self.write("floor-guard.mjs", source)
        # Keep the checker outside the fixture worktree so it does not scan its own patterns.
        self.repo = self.repo / "project"
        self.repo.mkdir()
        self.git("init", "-q")
        self.write("app.js", "export const answer = 42;\n")

    def git(self, *args):
        self.assert_exit(self.command("git", "-c", "user.name=Fixture", "-c",
                                     "user.email=fixture@example.invalid", *args), 0)

    def baseline(self, text):
        if text is not None:
            self.write("CONSTRAINTS.md", text)
        self.git("add", "-A")
        self.git("commit", "-qm", "constraint baseline")

    def run_guard(self):
        return self.command(NODE, str(self.guard), "--base", "HEAD")

    def test_publishing_the_template_does_not_flag_its_own_policy_examples(self):
        self.baseline(None)
        self.write("CONSTRAINTS.md", self.template)
        self.write("docs/examples.md", "A suppression such as `@ts-ignore` is forbidden.\n")
        self.assert_exit(self.run_guard(), 0, "clean")
        self.write("app.js", "// @ts-ignore\nexport const answer = 42;\n")
        self.assert_exit(self.run_guard(), 1, "[silenced-checker] app.js:")

    def test_changes_to_the_documented_command_and_cadence_require_review(self):
        self.assertIn("changed lines ≥ agreed target", self.template)
        policy = self.template.replace("changed lines ≥ agreed target", "changed lines ≥ 80%")
        self.baseline(policy)
        changes = [
            ("end of task, CI", "end of task", "[enforcement-changed]"),
            ("`vitest run --coverage` and the diff", "`npm run smoke`", "[enforcement-changed]"),
            ("changed lines ≥ 80%", "changed lines ≥ 70%", "[threshold-loosened]"),
        ]
        for old, new, label in changes:
            with self.subTest(change=new):
                self.assertIn(old, policy)
                self.write("CONSTRAINTS.md", policy.replace(old, new))
                self.assert_exit(self.run_guard(), 1, label)
        self.write("CONSTRAINTS.md", policy.replace("changed lines ≥ 80%", "changed lines ≥ 85%"))
        self.assert_exit(self.run_guard(), 0, "clean")

    def test_named_exception_from_the_published_table_requires_review(self):
        exception = "| Coverage | src/legacy | migration | @owner | 2027-01-01 |\n"
        self.baseline(self.template)
        self.write("CONSTRAINTS.md", self.template + exception)
        self.assert_exit(self.run_guard(), 1, "[new-exception]")
        self.baseline(self.template + exception)
        self.write("CONSTRAINTS.md", self.template)
        self.assert_exit(self.run_guard(), 0, "clean")

    def test_an_enforcement_change_staged_but_reverted_in_the_worktree_is_detected(self):
        self.baseline(self.template)
        self.write("CONSTRAINTS.md", self.template.replace("end of task, CI", "end of task"))
        self.git("add", "CONSTRAINTS.md")
        self.write("CONSTRAINTS.md", self.template)
        self.assert_exit(self.run_guard(), 1, "[enforcement-changed]")

    def test_production_pagination_does_not_count_as_a_skipped_test(self):
        self.baseline(self.template)
        self.write("list-products.js", "export const page = offset => collection.find({}).skip(offset).limit(20);\n")
        self.assert_exit(self.run_guard(), 0, "clean")
        self.write("products.test.js", "test.skip('covers pagination', () => {});\n")
        self.assert_exit(self.run_guard(), 1, "[test-made-easier] products.test.js")


@unittest.skipUnless(NODE, "requires Node")
class QualityGate(Fixture):
    def test_clean_scan_needs_at_least_one_real_path(self):
        gate = CONSTRAINTS / "scripts/quality-gate.mjs"
        for paths, expected in (([None], 2), ([" "], 2), (["app.js"], 0)):
            with self.subTest(paths=paths):
                report = self.write("semgrep.json", json.dumps({"results": [], "errors": [], "paths": {"scanned": paths}}))
                self.assert_exit(self.command(NODE, str(gate), "semgrep", str(report)), expected)


@unittest.skipUnless(BASH_AVAILABLE, "requires POSIX-compatible Bash")
class DiagnosticHelpers(Fixture):
    def call_polluter(self, runner_exit, pattern="src/**/*.test.ts", marker=False, creates=False):
        self.write("src/first case.test.ts", "// fixture\n")
        runner = self.write("bin/npm", """#!/usr/bin/env bash
while [ "$#" -gt 0 ] && [ "${1#./}" = "$1" ]; do shift; done
printf '%s\\0' "$@" >> calls
if [ "$CREATE_MARKER" = 1 ]; then touch pollution.marker; fi
exit "$RUNNER_EXIT"
""")
        runner.chmod(0o755)
        if marker:
            self.write("pollution.marker", "pre-existing\n")
        return self.command(BASH, "-c", 'PATH="$PWD/bin:$PATH" exec bash "$@"', "test",
                            str(DIAGNOSTICS / "references/find-polluter.sh"), "pollution.marker", pattern,
                            env={"RUNNER_EXIT": str(runner_exit), "CREATE_MARKER": str(int(creates))})

    def test_runner_failure_is_inconclusive_and_preserves_filename_with_spaces(self):
        self.assert_exit(self.call_polluter(23), 2, "exit 23")
        self.assertEqual((self.repo / "calls").read_bytes(), b"./src/first case.test.ts\0")

    def test_existing_marker_does_not_let_skipped_tests_pass(self):
        self.assert_exit(self.call_polluter(0, marker=True), 2, "before running any test")
        self.assertFalse((self.repo / "calls").exists())

    def test_no_matched_tests_is_inconclusive(self):
        self.assert_exit(self.call_polluter(0, pattern="missing/*.test.ts"), 2, "no tests matched")
        self.assertFalse((self.repo / "calls").exists())

    def test_failed_discovery_never_runs_a_partial_list(self):
        find = self.write("bin/find", "#!/usr/bin/env bash\nprintf './src/first case.test.ts\\0'\nexit 42\n")
        find.chmod(0o755)
        self.assert_exit(self.call_polluter(0), 2, "could not list test files")
        self.assertFalse((self.repo / "calls").exists())
        self.assertEqual(list((self.repo / "temp").glob("find-polluter.*")), [])

    def test_real_pollution_and_verified_clean_run_are_distinct(self):
        self.assert_exit(self.call_polluter(0), 0, "all matched tests ran cleanly")
        self.assert_exit(self.call_polluter(0, creates=True), 1, "FOUND POLLUTER")

    def test_human_observation_has_reproduced_absent_and_inconclusive_statuses(self):
        script = str(DIAGNOSTICS / "scripts/hitl-loop.template.sh")
        for observation, code, status in (
            ("\ny\nExport failed\n", 1, "STATUS=reproduced"),
            ("\nn\nnone\n", 0, "STATUS=absent"),
            ("\nmaybe\n", 2, "STATUS=inconclusive"),
            ("\ny\n", 2, "STATUS=inconclusive"),
        ):
            with self.subTest(observation=observation):
                self.assert_exit(self.command(BASH, script, stdin=observation), code, status)


@unittest.skipUnless(NODE, "requires Node")
class ScratchContainment(Fixture):
    def test_documented_guard_accepts_only_the_supplied_projects_scratch(self):
        reference = (DIAGNOSTICS / "references/defense-in-depth.md").read_text("utf-8")
        source = re.search(r"```js\n([\s\S]*?)\n```", reference)
        self.assertIsNotNone(source, "The path-validation example must be directly executable.")
        module = self.write("guard.mjs", source[1])
        actual = self.write("project/temp/case/.fixture", "")
        outside = self.write("os-temp/case/.fixture", "")
        sibling = self.write("project/temp-other/case/.fixture", "")
        probe = self.write("probe.mjs", """import assert from 'node:assert/strict';
import { requireProjectScratch } from './guard.mjs';
const [project, actual, outside, sibling] = process.argv.slice(2);
requireProjectScratch(actual, project);
assert.throws(() => requireProjectScratch(outside, project));
assert.throws(() => requireProjectScratch(sibling, project));
""")
        self.assertTrue(module.is_file())
        self.assert_exit(self.command(NODE, str(probe), str(self.repo / "project"), str(actual.parent),
                                      str(outside.parent), str(sibling.parent)), 0)


@unittest.skipUnless(NODE and BASH_AVAILABLE and shutil.which("npm") and shutil.which("git"),
                     "requires Node, npm, Git, and POSIX-compatible Bash")
class HookSetup(Fixture):
    def test_existing_manager_retains_hook_ownership(self):
        guide = (CONSTRAINTS / "references/pre-commit.md").read_text("utf-8")
        intro = guide.split("### 2.", 1)[1].split("### 3.", 1)[0]
        self.assertIn("Before any installation or package preparation", intro)
        self.assertIn("Avoid Husky initialization", intro)
        self.assertIn("git rev-parse --git-path hooks/pre-commit", intro)
        hook = re.search(r"### 4\.[\s\S]*?\n```\n([\s\S]*?)\n```", guide)[1]
        self.assert_exit(self.command("git", "init", "-q"), 0)
        self.assert_exit(self.command("git", "config", "core.hooksPath", "manager"), 0)
        gate = self.write("manager/pre-commit", '#!/usr/bin/env bash\nprintf "kept" > manager-ran.txt\n' + hook + "\n")
        gate.chmod(0o755)
        formatter = self.write("bin/npx", '#!/usr/bin/env bash\ntest ! -e reject\n')
        formatter.chmod(0o755)
        package = {"scripts": {"typecheck": "node --version"}}
        self.write("package.json", json.dumps(package))
        self.write("staged.js", "export {};\n")
        self.assert_exit(self.command("git", "add", "staged.js"), 0)
        args = (BASH, "-c", 'PATH="$PWD/bin:$PATH" exec git hook run pre-commit')
        self.assert_exit(self.command(*args), 0)
        self.assertTrue((self.repo / "manager-ran.txt").is_file())
        self.assert_exit(self.command("git", "config", "--get", "core.hooksPath"), 0, "manager")
        self.assertFalse((self.repo / ".husky").exists())
        self.write("reject", "fixture failure")
        self.assertNotEqual(self.command(*args).returncode, 0)

    def test_default_git_hook_is_resolved_without_a_hooks_path_override(self):
        self.assert_exit(self.command("git", "init", "-q"), 0)
        hook = self.write(".git/hooks/pre-commit", "#!/bin/sh\nprintf 'existing hook ran'\nexit 47\n")
        hook.chmod(0o755)
        self.assertEqual(self.command("git", "config", "--get", "core.hooksPath").returncode, 1)
        resolved = self.command("git", "rev-parse", "--git-path", "hooks/pre-commit")
        self.assert_exit(resolved, 0)
        self.assertEqual((self.repo / resolved.stdout.strip()).resolve(), hook.resolve())
        self.assert_exit(self.command("git", "hook", "run", "pre-commit"), 47, "existing hook ran")

    def test_custom_prepare_still_generates_and_git_runs_the_new_hook(self):
        guide = (CONSTRAINTS / "references/pre-commit.md").read_text("utf-8")
        prepare = re.search(r'"prepare": "([^"]+)"', guide)[1]
        hook = re.search(r"### 4\.[\s\S]*?\n```\n([\s\S]*?)\n```", guide)[1]
        setup = {
            "scripts": {"generate": "node generate.cjs", "prepare": prepare,
                        "typecheck": "node typecheck.cjs"},
        }
        self.write("package.json", json.dumps(setup))
        self.write("generate.cjs", "require('node:fs').writeFileSync('generated.txt', 'kept');\n")
        self.write("typecheck.cjs", "if (require('node:fs').existsSync('failing-type')) process.exit(7);\n")
        # Offline stand-ins cover package-manager composition and real Git hook dispatch.
        self.write("husky.cjs", r"""const fs = require('node:fs');
const { execFileSync } = require('node:child_process');
execFileSync('git', ['config', 'core.hooksPath', '.husky/_']);
fs.mkdirSync('.husky/_', { recursive: true });
fs.writeFileSync('.husky/_/pre-commit', '#!/bin/sh\nexec sh .husky/pre-commit\n', { mode: 0o755 });
""")
        husky = self.write("node_modules/.bin/husky", '#!/bin/sh\nexec node "$PWD/husky.cjs"\n')
        husky.chmod(0o755)
        self.write("node_modules/.bin/husky.cmd", '@node "%CD%\\husky.cjs"\n')
        npx = self.write("bin/npx", """#!/bin/sh
git diff --cached --name-only > ran-lint-staged.txt
test ! -e failing-lint
""")
        npx.chmod(0o755)
        self.assert_exit(self.command("git", "init", "-q"), 0)
        self.assert_exit(self.command(BASH, "-c", "npm run prepare",
                                      env={"npm_config_offline": "true",
                                           "npm_config_cache": str(self.repo / "temp/npm-cache"),
                                           "npm_config_userconfig": str(self.repo / "temp/user.npmrc"),
                                           "npm_config_globalconfig": str(self.repo / "temp/global.npmrc")}), 0)
        self.assertEqual((self.repo / "generated.txt").read_text("utf-8"), "kept")
        self.assertFalse((self.repo / ".husky/pre-commit").exists())
        self.write(".husky/pre-commit", hook + "\n")
        self.write("new.js", "export const value = 1;\n")
        self.assert_exit(self.command("git", "add", "new.js"), 0)
        args = (BASH, "-c", 'PATH="$PWD/bin:$PATH" exec git hook run pre-commit')
        self.assert_exit(self.command(*args), 0)
        self.assertEqual((self.repo / "ran-lint-staged.txt").read_text("utf-8").strip(), "new.js")
        self.write("failing-lint", "a formatter failure")
        lint_failure = self.command(*args)
        self.assertNotEqual(lint_failure.returncode, 0, lint_failure.stdout + lint_failure.stderr)
        self.assertNotIn("typecheck.cjs", lint_failure.stdout + lint_failure.stderr)
        (self.repo / "failing-lint").unlink()
        self.write("failing-type", "a deliberate error")
        result = self.command(*args)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("typecheck.cjs", result.stdout + result.stderr)


class WorkflowGuidance(unittest.TestCase):
    def test_hooks_branch_handles_a_project_prepare_script_without_an_existing_hook(self):
        guide = (CONSTRAINTS / "references/pre-commit.md").read_text("utf-8")
        setup = guide.split("### 3. Initialize Husky", 1)[1].split("### 4.", 1)[0]
        self.assertIn('"prepare": "npm run generate && husky"', setup)
        self.assertIn("continue to step 4", setup)
        self.assertIn("git hook run pre-commit", guide)
        self.assertIn("repository’s test policy", guide)

    def test_human_loop_and_ci_handoffs_are_accessible_from_the_workflow(self):
        diagnosing = (DIAGNOSTICS / "SKILL.md").read_text("utf-8")
        self.assertIn("recorded human-assisted reproduction", diagnosing)
        self.assertIn("before considering a fix", diagnosing)
        self.assertIn("references/agent-first-clis.md", diagnosing)
        self.assertIn("treat a command error as inconclusive", diagnosing)
        enforcing = (CONSTRAINTS / "WORKFLOW.md").read_text("utf-8")
        self.assertIn("wire the actual CI job with `ci-cd-and-automation`", enforcing)


del Fixture
