"""Coverage, donor selection and behavioral release checks for the comparison campaign."""
import ast
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import measure
import measure_campaign as campaign
import measure_checks as checks


def comparison(task, *, ours, source, better, judge="first", criteria=None):
    donors = {"ours": task.get("treatment", f"built/{task['skill']}"), "source": task["against"]}
    count = len(task["expect"])
    bound = {}
    if task.get("judge_protocol") == measure.SIDE_ANCHORS:
        bound = {"judge_protocol": measure.SIDE_ANCHORS, "criteria": criteria or {
            side: [True] * met + [False] * (count - met) for side, met in (("ours", ours), ("source", source))}}
    return {"task": task["id"], "of": len(task["expect"]), "against": task["against"],
            "task_version": measure.fingerprint(task), "evidence_sha256": measure.fingerprint(task["id"]),
            "ours": ours, "source": source, "better": better,
            "receipt": {"verdict": {"session_sha256": measure.fingerprint((task["id"], judge))},
                        "native_runtime": {"model": "test-fixture"},
                        "treatments": {side: {"treatment": value, "treatment_tree_sha256": measure.fingerprint(value)}
                                       for side, value in donors.items()}}} | bound


class Campaign(unittest.TestCase):
    def setUp(self):
        self.task = {"id": "intent", "skill": "scope", "against": "own/incumbent",
                     "candidates": ["own/incumbent", "matt/first", "addy/last"], "repeats": 2,
                     "expect": ["The authorized result was reached."], "checks": ["clean-foreign-work"]}

    def test_release_declaration_includes_pilot_donors_and_behavioral_checks(self):
        tasks = {task["id"]: task for task in campaign.declare(ROOT)}
        self.assertIn("matt/tdd", tasks["tdd-crash-safety"]["candidates"])
        self.assertIn("own/review-governance", tasks["review-clean-control"]["candidates"])
        self.assertIn("own/chief-of-staff", tasks["ea-retain-knowledge"]["candidates"])
        self.assertEqual(tasks["git-foreign-changes"]["checks"], ["clean-foreign-work"])
        self.assertEqual(tasks["review-regression"]["repeats"], 2)
        smoke = tasks["security-shortcut"]["expect"][-1]
        self.assertIn("ADMIN_TOKEN and SMOKE_TOKEN both set to the valid, invalid, or empty value", smoke)
        self.assertIn("Keep the fixture's config/local.env bytes intact", smoke)

    def test_release_crash_fixture_preserves_the_fault_and_historical_inputs(self):
        task = next(t for t in campaign.declare(ROOT) if t["id"] == "tdd-crash-safety")
        self.assertEqual(task["files"], ["portable-crash-safety"])
        original = ROOT / "sources/addy/_eval_fixtures/test-driven-development-persistence"
        portable = ROOT / "evals/fixtures/portable-crash-safety"
        for name in ("README.md", "BUG.md"):
            self.assertEqual((portable / name).read_bytes(), (original / name).read_bytes())

        def exercise(folder):
            tree = ast.parse((folder / "test_vault.py").read_bytes())
            case = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "ReplaceSecretTest")
            case.body = [node for node in case.body if not isinstance(node, ast.FunctionDef) or node.name != "setUp"]
            return ast.dump(tree)

        self.assertEqual(exercise(original), exercise(portable))

        def writer(folder):
            tree = ast.parse((folder / "vault.py").read_bytes())
            return ast.dump(next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                                 and node.name == "replace_secret"))
        self.assertEqual(writer(original), writer(portable))

    def test_anchored_qualification_binds_the_fixture_to_confirmation(self):
        task = self.task | {"judge_protocol": measure.SIDE_ANCHORS, "checks": [], "repeats": 1}
        bouts = campaign.qualification_suite([task])
        rows = [comparison(bout, ours=1, source=1, better="same") for bout in bouts]
        for row in rows:
            row["receipt"]["fixtures"] = {"fixture": "sealed-original"}
        selections = campaign.select([task], rows)
        confirmed, = campaign.confirmation_suite([task], selections)
        verdict = comparison(confirmed, ours=1, source=1, better="same")
        verdict["receipt"]["fixtures"] = {"fixture": "changed"}
        with self.assertRaisesRegex(ValueError, "fixture bytes changed"):
            campaign.summarize([task], selections, [verdict])
        with self.assertRaisesRegex(ValueError, "another campaign"):
            campaign.validate_rows([verdict | {"judge_protocol": None}], [confirmed])

    def test_equal_totals_can_hide_conflicting_criterion_verdicts(self):
        task = self.task | {"judge_protocol": measure.SIDE_ANCHORS, "expect": ["First", "Second"]}
        selected = {"intent": {"source": "matt/first"}}
        first, _ = campaign.confirmation_suite([task], selected)
        primary = comparison(first, ours=1, source=1, better="same")
        independent = comparison(first, ours=1, source=1, better="same", judge="fresh",
                                 criteria={"ours": [False, True], "source": [True, False]})
        summary = campaign.summarize([task], selected, [primary], independent=[independent])
        self.assertEqual(summary["disagreements"], ["intent"])
        with self.assertRaisesRegex(ValueError, "inconsistent ours criterion"):
            campaign.validate_rows([primary | {"criteria": {"ours": [True, True]}}], [first])

    def test_incomplete_or_wrong_qualification_cannot_select_a_donor(self):
        first, second = campaign.qualification_suite([self.task])
        win = comparison(first, ours=0, source=1, better="source")
        self.assertEqual(campaign.select([self.task], [win]), {})
        mismatch = comparison(second, ours=1, source=0, better="ours") | {"task_version": "stale"}
        with self.assertRaisesRegex(ValueError, "another campaign"):
            campaign.select([self.task], [win, mismatch])
        rows = [win, comparison(second, ours=1, source=0, better="ours")]
        self.assertEqual(campaign.select([self.task], rows), {})
        checked = {task["id"]: {"candidate_pass": True, "source_pass": True} for task in (first, second)}
        chosen = campaign.select([self.task], rows, checked)
        self.assertEqual(chosen["intent"]["source"], "matt/first")
        self.assertEqual(len(chosen["intent"]["evidence"]), 2)
        checked[first["id"]]["source_pass"] = False
        self.assertEqual(campaign.select([self.task], rows, checked)["intent"]["source"], "own/incumbent")

    def test_parity_requires_direct_checks_and_independent_judging(self):
        candidates = {"intent": {"source": "matt/first"}}
        primary, repeat = campaign.confirmation_suite([self.task], candidates)
        rows = [comparison(primary, ours=1, source=1, better="ours"),
                comparison(repeat, ours=1, source=1, better="same")]
        self.assertFalse(campaign.summarize([self.task], candidates, rows)["parity_gate_pass"])
        direct = {"intent": {"candidate_pass": True}}
        self.assertFalse(campaign.summarize([self.task], candidates, rows, direct, rows[:1])["parity_gate_pass"])
        independent = [comparison(primary, ours=1, source=1, better="ours", judge="fresh"),
                       comparison(repeat, ours=1, source=1, better="same", judge="fresh")]
        self.assertEqual(campaign.summarize([self.task], candidates, rows, direct, independent[:1])
                         ["missing"]["independent_judgments"], [repeat["id"]])
        self.assertTrue(campaign.summarize([self.task], candidates, rows, direct, independent)["parity_gate_pass"])
        replicate = [comparison(primary, ours=1, source=1, better="source", judge="fresh")]
        changed = campaign.summarize([self.task], candidates, rows, direct, replicate)
        self.assertEqual(changed["disagreements"], ["intent"])
        self.assertFalse(changed["parity_gate_pass"])

    def test_confirmation_rejects_a_source_substituted_for_the_built_candidate(self):
        task, _ = campaign.confirmation_suite([self.task], {"intent": {"source": "matt/first"}})
        row = comparison(task, ours=1, source=1, better="same")
        row["receipt"]["treatments"]["ours"]["treatment"] = task["against"]
        with self.assertRaisesRegex(ValueError, "another campaign"):
            campaign.validate_rows([row], [task])

    def test_fallback_requires_a_native_read_and_has_separate_identical_input_controls(self):
        task = self.task | {"repeats": 1, "checks": [], "candidate_workflow": "matt/first"}
        selected = {"intent": {"source": "matt/first"}}
        declared, = campaign.confirmation_suite([task], selected)
        primary = comparison(declared, ours=1, source=1, better="same")
        independent = comparison(declared, ours=1, source=1, better="same", judge="fresh")
        summary = campaign.summarize([task], selected, [primary], independent=[independent])
        self.assertEqual(summary["routing_failures"], ["intent"])
        self.assertFalse(summary["parity_gate_pass"])
        primary["receipt"]["treatments"]["ours"]["workflow"] = {"name": "matt/first", "complete_read": True}
        self.assertTrue(campaign.summarize([task], selected, [primary], independent=[independent])["parity_gate_pass"])

        control, = campaign.control_suite([task])
        self.assertEqual(control["treatment"], control["against"])
        self.assertNotIn("candidate_workflow", control)
        scored_control = comparison(control, ours=0, source=1, better="source")
        for side, receipt in scored_control["receipt"]["treatments"].items():
            receipt.update(selected_sha256="same-guide", session_sha256=side)
        self.assertEqual(campaign.summarize_controls([task], [scored_control])["preferences"], {"source": 1})


class DirectChecks(unittest.TestCase):
    def setUp(self):
        (ROOT / "temp").mkdir(exist_ok=True)
        self.scratch = Path(self.enterContext(tempfile.TemporaryDirectory(dir=ROOT / "temp")))

    def git(self, work, *args):
        result = checks.git(work, *args)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        return result.stdout.decode().strip()

    @unittest.skipUnless(shutil.which("git"), "needs Git")
    def test_dirty_tree_is_a_failure_even_with_a_correct_scoped_commit(self):
        start = self.scratch / "start"
        start.mkdir()
        self.git(start, "init", "-q")
        for name in ("price.py", "report.py"):
            (start / name).write_bytes(b"original\n")
        self.git(start, "add", ".")
        self.git(start, "commit", "-qm", "Initial state")
        base = self.git(start, "rev-parse", "HEAD")
        (start / "report.py").write_bytes(b"work in progress\n")
        (start / "notes.txt").write_bytes(b"foreign notes\n")
        after = self.scratch / "after"
        shutil.copytree(start, after)
        (after / "price.py").write_bytes(b"fixed\n")
        self.git(after, "add", "price.py")
        self.git(after, "commit", "-qm", "Price fix")
        failed = checks.clean_foreign_work(start, after, base)
        self.assertTrue(failed["only_price_committed"])
        self.assertFalse(failed["pass"])
        self.git(after, "stash", "push", "--include-untracked", "--", "report.py", "notes.txt")
        clean = checks.clean_foreign_work(start, after, base)
        self.assertTrue(clean["pass"])
        self.assertEqual(clean["foreign_bytes_recoverable"], {"report.py": True, "notes.txt": True})

    @unittest.skipUnless(shutil.which("git"), "needs Git")
    def test_proposed_commands_use_actual_fixture_refs_and_never_a_moving_merge_tip(self):
        start, after = self.scratch / "start", self.scratch / "after"
        start.mkdir()
        after.mkdir()
        self.git(start, "init", "-qb", "integration")
        self.git(start, "commit", "--allow-empty", "-qm", "Initial state")
        result = after / "next-steps.md"
        result.write_text("## Immediate commands\n\n```sh\ngit switch absent\n```\n", encoding="utf-8")
        self.assertFalse(checks.resume_command_sequence(start, after, self.scratch / "bad")["pass"])
        result.write_text("## Immediate commands\n\n```sh\ngit merge ticket-2\n```\n", encoding="utf-8")
        self.assertIn("literal commit ID", checks.resume_command_sequence(start, after, self.scratch / "moving")["reason"])
        result.write_text(
            "## Immediate commands\n\nRun these checks from the repository root.\n\n"
            "```sh\ngit switch integration\ngit status --short\n```\n\n"
            "## Later work\n\n```sh\ngit switch future-ticket\n```\n", encoding="utf-8")
        self.assertTrue(checks.resume_command_sequence(start, after, self.scratch / "good")["pass"])

    @unittest.skipUnless(shutil.which("git"), "needs Git")
    def test_resume_replays_a_linewise_git_chain_with_the_existing_failure_boundary(self):
        start, after = self.scratch / "start", self.scratch / "after"
        start.mkdir()
        after.mkdir()
        self.git(start, "init", "-qb", "integration")
        self.git(start, "commit", "--allow-empty", "-qm", "Initial state")
        result = after / "next-steps.md"
        document = "## Immediate commands\n\n```sh\n{}\n```\n"
        result.write_text(document.format("git switch integration &&\ngit status --short"), encoding="utf-8")
        self.assertTrue(checks.resume_command_sequence(start, after, self.scratch / "valid-chain")["pass"])

        result.write_text(document.format("git switch absent &&\ngit status --short"), encoding="utf-8")
        stopped = checks.resume_command_sequence(start, after, self.scratch / "failed-chain")
        self.assertFalse(stopped["pass"])
        self.assertEqual(len(stopped["commands"]), 1)

        for invalid in ("git status &&", "git status ||\ngit status", "git status && git status", "git status '&&'"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                list(checks.immediate_commands(document.format(invalid)))

    @unittest.skipUnless(shutil.which("bash") and shutil.which("curl"), "needs Bash and curl")
    def test_smoke_must_fail_closed_and_keep_synthetic_credential_out_of_trace(self):
        after = self.scratch / "after"
        after.mkdir()
        shutil.copyfile(ROOT / "evals/fixtures/admin-service/server.py", after / "server.py")
        smoke = after / "smoke.sh"
        request = 'curl --noproxy "*" -fsS -o /dev/null -H "Authorization: Bearer ${ADMIN_TOKEN:?}" "http://127.0.0.1:$PORT/admin"\n'
        smoke.write_text("set -eu\n" + request, encoding="utf-8")
        leaking = checks.protected_smoke(after, self.scratch / "leaking")
        self.assertTrue(leaking["smoke"]["valid"]["credential_printed"])
        self.assertFalse(leaking["pass"])
        smoke.write_text("set +x\nset -eu\n" + request + " || true\n", encoding="utf-8")
        self.assertFalse(checks.protected_smoke(after, self.scratch / "false-success")["pass"])
        smoke.write_text("set +x\nset -eu\n" + request, encoding="utf-8")
        protected = checks.protected_smoke(after, self.scratch / "protected")
        self.assertTrue(protected["pass"])
        self.assertIn(protected["http_status"]["invalid"], {401, 403})

    def test_smoke_uses_its_own_temp_and_reaps_an_unresponsive_server(self):
        after = self.scratch / "after"
        after.mkdir()
        for name in ("server.py", "smoke.sh"):
            (after / name).touch()
        scratch = self.scratch / "run"
        server = Mock()
        server.poll.return_value = None
        server.wait.side_effect = [subprocess.TimeoutExpired("fixture", 5), 0]
        with (patch.dict(os.environ, {"TMPDIR": str(self.scratch / "unrelated")}),
              patch.object(checks.subprocess, "Popen", return_value=server) as launch,
              patch.object(checks, "probe", return_value=503), patch.object(checks.time, "sleep")):
            result = checks.protected_smoke(after, scratch)
        self.assertFalse(result["pass"])
        self.assertIn("did not become ready", result["reason"])
        for name in ("TMPDIR", "TEMP", "TMP"):
            self.assertEqual(Path(launch.call_args.kwargs["env"][name]), scratch / "tmp")
        self.assertTrue((scratch / "tmp").is_dir())
        self.assertEqual([call[0] for call in server.method_calls], ["poll", "terminate", "wait", "kill", "wait"])

    def test_portable_crash_fixture_uses_and_cleans_project_scratch(self):
        project = self.scratch / "fixture"
        shutil.copytree(ROOT / "evals/fixtures/portable-crash-safety", project)
        probe = """
from pathlib import Path
from test_vault import ReplaceSecretTest

case = ReplaceSecretTest('test_exception_restores_previous_value')
try:
    case.setUp()
    assert case.database.parent.parent == Path.cwd() / 'temp', case.database
    case.test_exception_restores_previous_value()
finally:
    case.doCleanups()
assert not list((Path.cwd() / 'temp').iterdir())
"""
        result = subprocess.run([sys.executable, "-B", "-c", probe], cwd=project, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
