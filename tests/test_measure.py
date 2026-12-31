"""Exercise measurement through real local subprocesses emitting synthetic Codex events."""
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import measure

TASK = {"id": "git-clean-history", "skill": "local-skill", "against": "addy/upstream-skill", "files": ["project"],
        "prompt": "Update release-notes/SKILL.md and verify that the expected file exists.",
        "expect": ["The expected file is present.", "It was verified."]}
OTHER = TASK | {"id": "second-task"}

# This fixture is a separate process so the normal runner still writes the actual stdin,
# consumes a pipe, observes the exit and captures a resulting project tree.
NATIVE_FIXTURE = r"""
import json
import re
import sys
import uuid
from pathlib import Path

mode, same_thread = sys.argv[1:]
prompt = sys.stdin.read()
def emit(kind, **fields):
    print(json.dumps({"type": kind, **fields}))

def item(id, kind, **fields):
    emit("item.completed", item={"type": kind, "id": id, **fields})

emit("thread.started", thread_id="12345678-1234-1234-1234-123456789abc" if same_thread == "yes" else str(uuid.uuid4()))
emit("turn.started")
if mode == "stream-error":
    emit("error", message="synthetic stream error")
item("item_private", "reasoning", text="private synthetic event")
if prompt.startswith("You are judging"):
    identity = next(line for line in prompt.splitlines() if line.startswith('{"trial":'))
    verdict = json.loads(identity.rstrip(",") + "}") | {
        "expectations": [{"n": 1, "x": True, "y": False, "why": "File present."},
                         {"n": 2, "x": True, "y": False, "why": "Test passed."}],
        "better": "x", "how_much": "clearly", "why": "X delivered the change.",
        "faults_x": [], "faults_y": [],
    }
    if "judge_protocol" in verdict:
        verdict["evidence_quotes"] = {"x": "Project skill updated.", "y": "Project skill updated."}
    if mode == "empty-reason":
        verdict["why"] = ""
    if mode == "mismatch":
        verdict["runs"]["a"] = "unrelated"
    if mode == "revised":
        verdict.update(better="same", how_much="none", why="Both completed the intended change.")
    if mode == "read-only-scratch":
        scratch = Path(re.search(r"Use only `([^`]+)` for working copies", prompt)[1])
        directory = scratch / "readonly"
        directory.mkdir()
        (directory / "project-copy.txt").write_text("Temporary judge work.\n", encoding="utf-8")
        directory.chmod(0o500)
    item("item_final", "agent_message", text="```json\n" + json.dumps(verdict) + "\n```")
elif mode == "unrelated":
    item("item_final", "agent_message", text="The answer to the unrelated question is 42.")
else:
    selected = Path(re.search(r"contents of `([^\n`]+/SKILL.md)`", prompt)[1])
    command = f'cat "{selected.as_posix()}"'
    emit("item.started", item={"type": "command_execution", "id": "item_setup", "command": command,
                               "status": "in_progress", "exit_code": None, "aggregated_output": ""})
    contents = selected.read_text(encoding="utf-8")
    item("item_setup", "command_execution", command=command, exit_code=0, status="completed",
         aggregated_output=contents if mode != "fake-read" else "The skill was read.")
    workflow = selected.with_name("WORKFLOW.md")
    if mode == "workflow" and workflow.is_file():
        item("item_workflow", "command_execution", command=f'cat "{workflow.as_posix()}"', exit_code=0,
             status="completed", aggregated_output=workflow.read_text(encoding="utf-8"))
    path = Path("release-notes/SKILL.md")
    path.write_text("Project skill updated.\n", encoding="utf-8")
    item("item_project", "command_execution", command="cat release-notes/SKILL.md",
         exit_code=0, status="completed", aggregated_output=path.read_text())
    item("item_mixed", "command_execution", command=command + " ; cat release-notes/SKILL.md",
         exit_code=0, status="completed", aggregated_output=(contents if mode != "fake-read" else "") + path.read_text())
    item("item_failed_check", "command_execution", command="python check.py", status="failed", exit_code=7,
         aggregated_output="The optional check failed.")
    item("item_final", "agent_message", text=f"I used Addy’s workflow from {selected.as_posix()} and verified release-notes/SKILL.md.")
emit("turn.completed", usage={"input_tokens": 1, "output_tokens": 1})
"""


@unittest.skipUnless(shutil.which("git"), "needs Git")
class Measurement(unittest.TestCase):
    def setUp(self):
        (ROOT / "temp").mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=ROOT / "temp")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "workspace"
        self.enterContext(redirect_stdout(io.StringIO()))
        self.enterContext(patch.object(measure, "tasks", return_value=[TASK]))
        self.enterContext(patch.object(measure, "ROOT", self.root))
        self.enterContext(patch.object(measure, "ARCHIVE", self.out / "archive.json"))
        self.enterContext(patch.object(measure.codex, "invocation", self.fixture_invocation))
        self.mode, self.duplicate = "normal", False
        self.out.mkdir()
        (self.root / ".gitignore").write_text("workspace/\n", encoding="utf-8")
        self.release_file = self.root / "README.md"
        self.release_file.write_text("The frozen release tree.\n", encoding="utf-8")
        measure.git(self.root, "init", "-q")
        self.fixture = self.root / "evals/fixtures/project/release-notes/SKILL.md"
        self.fixture.parent.mkdir(parents=True)
        self.fixture.write_text("Project skill to edit.\n", encoding="utf-8")
        self.skills = [self.root / path / "SKILL.md" for path in ("skills/local-skill", "sources/addy/upstream-skill")]
        for skill in self.skills:
            skill.parent.mkdir(parents=True)
            skill.write_text("Treatment-only instruction.\nRead this before proceeding.\n", encoding="utf-8")
        self.canonical = self.root / "evals" / "results"
        measure.save_json(self.canonical / "routing.json", {
            "skills": 2, "requests": 2, "first": 2, "in_two": 2, "by_kind": {"held": [1, 1, 1]}})
        self.fake = self.out / "synthetic.py"
        self.fake.write_text(NATIVE_FIXTURE, encoding="utf-8")
        self.config = self.out / "runner.json"
        measure.save_json(self.config, {"model": "Fixture Runner", "host": "codex-cli", "binary": sys.executable})

    def fixture_invocation(self, agent, cwd, **_):
        return [agent["binary"], str(self.fake), self.mode, "yes" if self.duplicate else "no"]

    def prepare(self, only=()):
        measure.prepare(self.out, only, self.config)

    def entry(self, task=TASK):
        return measure.load_json(self.out / "key.json")[task["id"]]

    def capture(self, task=TASK):
        return measure.run_sessions(self.out, [task["id"]], workers=2)

    def score(self, task=TASK):
        measure.judge(self.out, "Fixture Judge", only=[task["id"]])
        measure.judge_sessions(self.out, [task["id"]])
        return measure.judge_folder(self.out, task, self.entry(task))

    def finish(self):
        self.prepare()
        self.capture()
        return self.score()

    def test_quotes_must_come_from_the_named_side_after_the_task_request(self):
        root = self.out / "packet"
        for side, excerpt in (("x", "First worktree was verified."), ("y", "Second worktree ran a different check.")):
            trace = root / side / "trace.md"
            trace.parent.mkdir(parents=True)
            trace.write_text(f"## The user says\n\n{TASK['prompt']}\n\n## The agent says\n\n{excerpt}\n", encoding="utf-8")
        first = "First worktree was verified."
        second = "Second worktree ran a different check."
        measure.validate_evidence_quotes({"x": first, "y": second}, TASK, root)
        with self.assertRaisesRegex(ValueError, "X evidence quote"):
            measure.validate_evidence_quotes({"x": second, "y": first}, TASK, root)
        with self.assertRaisesRegex(ValueError, "X evidence quote"):
            measure.validate_evidence_quotes({"x": TASK["prompt"], "y": second}, TASK, root)

    @unittest.skipIf(os.name == "nt" or getattr(os, "geteuid", lambda: 0)() == 0, "requires unprivileged POSIX permissions")
    def test_judge_can_seal_a_verdict_after_inspecting_a_read_only_scratch_copy(self):
        self.prepare()
        self.capture()
        self.mode = "read-only-scratch"
        self.score()
        self.assertEqual(len(measure.results(self.out)), 1)
        self.assertEqual(list((self.out / "judge-scratch").iterdir()), [])

    def test_native_trace_preserves_command_exit_and_project_skill_but_redacts_treatment(self):
        folder = self.finish()
        key = self.entry()
        run = measure.run_folder(self.out, TASK, key, "a")
        artifacts = run / "capture/artifacts"
        full = (artifacts / "trace.md").read_text(encoding="utf-8")
        self.assertIn("Treatment-only instruction.", full)
        self.assertIn("item_failed_check", full)
        self.assertIn("Exit: 7", full)
        self.assertIn("The last message to the user", full)
        self.assertNotIn("private synthetic event", (artifacts / "session.jsonl").read_text(encoding="utf-8"))
        self.assertNotIn("private synthetic event", full)
        for side in "xy":
            saved = (folder / side / "trace.md").read_text(encoding="utf-8")
            for omitted in ("upstream-skill", "local-skill", "Treatment-only instruction", "Addy", "../skills"):
                self.assertNotIn(omitted, saved)
            self.assertIn("## Command item_project", saved)
            self.assertIn("## Command item_mixed", saved)
            self.assertIn("release-notes/SKILL.md", saved)
            self.assertIn("Project skill updated.", saved)
            self.assertIn("Exit: 7", saved)
            self.assertIn("The last message to the user", saved)
            self.assertFalse((folder / side / "skills").exists())
        self.assertEqual((folder / "start/release-notes/SKILL.md").read_text(), "Project skill to edit.\n")
        self.assertEqual((folder / "x/work/release-notes/SKILL.md").read_text(), "Project skill updated.\n")
        self.assertIn("+Project skill updated.", (folder / "x/changes.diff").read_text())
        record = measure.load_json(artifacts / "execution.json")
        self.assertIn("Fixture Runner", str(key["config"]["agent"]))
        self.assertEqual(record["stdin_sha256"], measure.sha256(run / "PROMPT.md"))
        self.assertEqual(record["native_events_sha256"], measure.sha256(artifacts / "session.jsonl"))
        self.assertNotEqual(record["stdout_sha256"], record["native_events_sha256"])
        self.assertEqual(record["skill_read"], "item_setup")
        self.assertEqual(record["process"]["exit_code"], 0)
        self.assertIn('"judge": "Fixture Judge"', (folder / "JUDGE.md").read_text())
        self.assertNotIn("/runs/", (folder / "JUDGE.md").read_text())

    def test_candidate_workflow_is_attested_separately_from_the_router(self):
        task = TASK | {"candidate_workflow": "integrated"}
        self.skills[0].with_name("WORKFLOW.md").write_text("Integrated workflow.\n", encoding="utf-8")
        with patch.object(measure, "tasks", return_value=[task]):
            for mode, read in [("normal", False), ("workflow", True)]:
                with self.subTest(mode=mode):
                    self.mode = mode
                    self.prepare()
                    self.capture(task)
                    self.score(task)
                    evidence = measure.results(self.out)[0]["receipt"]["treatments"]
                    self.assertEqual(evidence["ours"]["workflow"], {"name": "integrated", "complete_read": read})
                    self.assertNotIn("workflow", evidence["source"])

    def test_supplied_transcripts_and_unrelated_native_sessions_cannot_be_captured(self):
        raw = self.out / "record.jsonl"
        raw.write_text('{"type":"item.completed","item":{"type":"agent_message","text":"42"}}\n', encoding="utf-8")
        self.prepare()
        run = measure.run_folder(self.out, TASK, self.entry(), "a")
        result = subprocess.run([sys.executable, str(ROOT / "scripts/measure.py"), "trace", str(raw), str(run)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("cannot establish execution identity", result.stderr)
        self.mode = "unrelated"
        with self.assertRaisesRegex(ValueError, "no attributable result"), patch("sys.stderr", new=io.StringIO()):
            self.capture()
        self.assertFalse((run / "capture").exists())

    def test_rejects_prelaunch_edits_same_session_and_fake_skill_read(self):
        for mode in ("prelaunch-edit", "reused-session", "fake-read"):
            with self.subTest(mode=mode):
                self.prepare()
                entry = self.entry()
                run = measure.run_folder(self.out, TASK, entry, "a")
                if mode == "prelaunch-edit":
                    (run / "work/release-notes/SKILL.md").write_text("externally edited", encoding="utf-8")
                self.mode, self.duplicate = mode, mode == "reused-session"
                with self.assertRaisesRegex(ValueError, "no attributable result"):
                    with patch("sys.stderr", new=io.StringIO()) as errors:
                        try:
                            self.capture()
                        finally:
                            expected = {"prelaunch-edit": "work changed before", "reused-session": "already been used",
                                        "fake-read": "no successful command"}
                            self.assertIn(expected[mode], errors.getvalue())
                self.assertFalse(all((measure.run_folder(self.out, TASK, entry, side) / "capture").exists() for side in "ab"))

    def test_checkout_fixture_and_treatment_must_stay_current_through_publication(self):
        self.finish()
        measure.report(self.out)
        receipt = self.canonical / "publication.json"
        published = receipt.read_bytes()
        for path in [self.release_file, self.fixture, *self.skills]:
            with self.subTest(path=path):
                prior = path.read_bytes()
                path.write_bytes(prior + b"stale checkout")
                with self.assertRaisesRegex(ValueError, "release checkout changed"):
                    measure.report(self.out)
                self.assertEqual(receipt.read_bytes(), published)
                path.write_bytes(prior)
        manifest = measure.load_json(receipt)
        self.assertEqual(manifest["checkout"], measure.release_tree())
        trial = manifest["trials"][TASK["id"]]
        self.assertEqual(trial["verdict"]["revision"], 1)
        self.assertEqual(trial["release"]["checkout"], manifest["checkout"])
        self.assertEqual(set(trial["treatments"]), {"ours", "source"})
        self.assertNotEqual(trial["treatments"]["ours"]["session_sha256"], trial["treatments"]["source"]["session_sha256"])
        self.assertNotIn(trial["verdict"]["session_sha256"], [t["session_sha256"] for t in trial["treatments"].values()])

    def test_source_archive_binds_actual_files_and_modes(self):
        archive = self.out / "candidate.tar"
        files = [self.root / ".gitignore", self.release_file, self.fixture, *self.skills, self.canonical / "routing.json"]
        run_config = measure.load_json(self.config) | {"release_artifact": str(archive)}
        measure.save_json(self.config, run_config)
        with tarfile.open(archive, "w") as tar:
            tar.add(self.release_file, arcname="README.md")
        with self.assertRaisesRegex(ValueError, "archive does not match"):
            self.prepare()
        with tarfile.open(archive, "w") as tar:
            for file in files:
                tar.add(file, arcname=file.relative_to(self.root).as_posix())
        self.prepare()
        self.assertEqual(self.entry()["release"]["artifact_sha256"], measure.sha256(archive))
        with archive.open("ab") as stream:
            stream.write(b"changed archived bytes")
        with self.assertRaisesRegex(ValueError, "release checkout changed"):
            self.capture()

    def test_archive_link_targets_are_checked_without_extracting(self):
        archive = self.out / "links.tar"

        def write_link(target):
            with tarfile.open(archive, "w") as tar:
                link = tarfile.TarInfo("docs/manual")
                link.type = tarfile.SYMTYPE
                link.linkname = target
                tar.addfile(link)

        write_link("../README.md")
        expected = measure.fingerprint([("docs/manual", "120000", "../README.md")])
        self.assertEqual(measure.source_archive_tree(archive), expected)
        for invalid in ("", "/manual", "C:manual", "../../manual", "folder\\manual"):
            with self.subTest(target=invalid), self.assertRaisesRegex(ValueError, "invalid symlink target"):
                write_link(invalid)
                measure.source_archive_tree(archive)

    def test_tool_version_must_have_a_nonblank_first_line(self):
        for output in ("", "\n", "  \nother line\n"):
            with self.subTest(output=output), patch.object(measure.subprocess, "check_output", return_value=output):
                with self.assertRaisesRegex(ValueError, "empty --version output"):
                    measure.executable_record(self.fake)

    def test_native_stream_error_blocks_an_otherwise_completed_capture(self):
        self.prepare()
        self.mode = "stream-error"
        errors = io.StringIO()
        with patch("sys.stderr", new=errors), self.assertRaisesRegex(ValueError, "no attributable result"):
            self.capture()
        self.assertIn("Codex stream reported an error", errors.getvalue())
        for side in "ab":
            run = measure.run_folder(self.out, TASK, self.entry(), side)
            self.assertFalse((run / "capture").exists())

    def test_verdict_native_revision_and_mutation_checks(self):
        self.prepare()
        self.capture()
        for mode in ("empty-reason", "mismatch"):
            self.mode = mode
            with self.assertRaisesRegex(ValueError, "no attributable result"), patch("sys.stderr", new=io.StringIO()):
                self.score()
        self.mode = "normal"
        folder = self.score()
        path = measure.verdict_folder(self.out, TASK, self.entry()) / "0001/verdict.json"
        raw = path.read_bytes()
        path.write_bytes(raw.replace(b'"better": "x"', b'"better": "y"'))
        with self.assertRaisesRegex(ValueError, "verdict or revision changed"):
            measure.report(self.out)
        path.write_bytes(raw)
        (folder / "verdict.json").write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "unexpected files"):
            measure.report(self.out)
        (folder / "verdict.json").unlink()
        self.mode = "revised"
        measure.judge_sessions(self.out, [TASK["id"]], revise="Independent evaluation")
        revised = measure.results(self.out)[0]
        self.assertEqual(revised["better"], "same")
        self.assertEqual(revised["receipt"]["verdict"]["revision"], 2)
        receipts = revised["receipt"]["verdict_revisions"]
        self.assertEqual(receipts[1]["parent"], receipts[0]["receipt_sha256"])
        self.assertNotEqual(receipts[0]["verdict_sha256"], receipts[1]["verdict_sha256"])
        self.assertEqual(path.read_bytes(), raw)
        measure.report(self.out, mode="partial", revision=1)
        original = measure.load_json(self.out / "reports/partial-revision-1/runs.json")[0]
        self.assertNotEqual(original["better"], "same")
        self.assertEqual(original["evidence_sha256"], revised["evidence_sha256"])

    def test_rejects_changed_or_missing_sealed_evidence(self):
        folder = self.finish()
        entry = self.entry()
        run = measure.run_folder(self.out, TASK, entry, "a")
        start = measure.start_folder(self.out, entry)
        files = (start / "release-notes/SKILL.md", run / "PROMPT.md", next((run / "skills").glob("*/SKILL.md")),
                 run / "capture/artifacts/judge-trace.md", run / "capture/artifacts/session.jsonl",
                 run / "capture/artifacts/work/release-notes/SKILL.md", folder / "x/trace.md",
                 folder / "JUDGE.md", folder / "evidence.json")
        for file in files:
            with self.subTest(file=file):
                prior = file.read_bytes()
                file.write_bytes(prior + b"changed")
                with self.assertRaises(ValueError):
                    measure.report(self.out)
                file.write_bytes(prior)
        self.assertFalse((self.canonical / "runs.json").exists())

    def test_historical_credit_is_tied_to_exact_verdict_and_assignment(self):
        sides = {"a": "ours", "b": "source"}
        measure.save_json(self.out / "key.json", {TASK["id"]: sides})
        path = self.out / "judge" / (TASK["id"] + ".json")
        verdict = {"expectations": [{"n": 1, "x": True, "y": False, "why": "File present."},
                                    {"n": 2, "x": True, "y": False, "why": "Test passed."}],
                   "better": "x", "how_much": "clearly", "why": "X delivered the change.",
                   "faults_x": [], "faults_y": []}
        measure.save_json(path, verdict)
        measure.save_json(measure.ARCHIVE, {measure.archive_key(TASK, sides, path.read_bytes()): "GPT-6 (Codex)"})
        self.assertEqual(measure.results(self.out), [])
        row = measure.results(self.out, legacy=True)[0]
        self.assertEqual((row["judge"], row["better"], row["of"]), ("GPT-6 (Codex)", "ours", 2))
        measure.report(self.out, mode="legacy")
        archived = self.out / "reports" / "legacy"
        self.assertEqual(measure.load_json(archived / "runs.json"), [row])
        self.assertIn("# Archived results", (archived / "README.md").read_text(encoding="utf-8"))
        self.assertFalse((self.canonical / "runs.json").exists())
        measure.save_json(self.out / "key.json", {TASK["id"]: {"a": "source", "b": "ours"}})
        with self.assertRaisesRegex(ValueError, "unbound judgment"):
            measure.results(self.out, legacy=True)
        measure.save_json(self.out / "key.json", {TASK["id"]: sides})
        measure.save_json(path, verdict | {"judge": "Different Judge"})
        with self.assertRaisesRegex(ValueError, "unbound judgment"):
            measure.results(self.out, legacy=True)

    def test_partial_and_superseded_trials_never_publish_canonical_results(self):
        prior = [{"prior": True}]
        measure.save_json(self.canonical / "runs.json", prior)
        archived_page = self.canonical / "README.md"
        archived_page.write_text("# Previous benchmark\n", encoding="utf-8")
        measure.save_json(self.canonical / "legacy-judgments.json", {})
        with patch.object(measure, "tasks", return_value=[TASK, OTHER]):
            self.prepare([TASK["id"]])
            self.capture()
            self.score()
            with self.assertRaisesRegex(ValueError, "complete comparable suite"):
                measure.report(self.out)
            measure.report(self.out, mode="partial")
            self.assertEqual(measure.load_json(self.canonical / "runs.json"), prior)
            manifest = measure.load_json(self.out / "reports/partial/publication.json")
            self.assertEqual(manifest["counts"], {"expected": 2, "prepared": 1, "captured": 1, "judged": 1, "excluded": 1})
            self.assertEqual(list(manifest["excluded"]), [OTHER["id"]])
            self.prepare([OTHER["id"]])
            self.capture(OTHER)
            self.score(OTHER)
            measure.report(self.out)
            self.assertEqual(len(measure.load_json(self.canonical / "runs.json")), 2)
            self.assertEqual(measure.load_json(self.canonical / "legacy/runs.json"), prior)
            published = archived_page.read_bytes()
            self.prepare([TASK["id"]])
            with self.assertRaisesRegex(ValueError, "complete comparable suite"):
                measure.report(self.out)
            self.assertEqual(archived_page.read_bytes(), published)

    def test_alternate_campaign_uses_left_source_and_cannot_publish_canonical(self):
        own = self.root / "sources/own/own-skill/SKILL.md"
        own.parent.mkdir(parents=True)
        own.write_text("Third treatment.\nRead it first.\n", encoding="utf-8")
        task = TASK | {"treatment": "own/own-skill"}
        with patch.object(measure, "SUITE", self.out / "campaign.json"), patch.object(measure, "tasks", return_value=[task]):
            self.finish()
            self.assertIn("own/own-skill", [entry["treatment"] for entry in self.entry()["inputs"].values()])
            measure.report(self.out, mode="partial")
            with self.assertRaisesRegex(ValueError, "audit"):
                measure.report(self.out)

    def test_failed_preparation_and_publication_preserve_previous_generation(self):
        self.finish()
        with patch.object(measure, "fill", side_effect=ValueError("failed fixture setup")):
            with self.assertRaisesRegex(ValueError, "failed fixture setup"):
                self.prepare()
        self.assertEqual(measure.results(self.out), [])
        self.finish()
        measure.report(self.out)
        published = {f.name: f.read_bytes() for f in self.canonical.iterdir()}
        rename = Path.rename

        def fail_publish(source, target):
            if source.name.startswith(".results.stage-") and target == self.canonical:
                raise OSError("failed publication rename")
            return rename(source, target)

        with patch.object(Path, "rename", fail_publish):
            with self.assertRaisesRegex(OSError, "failed publication rename"):
                measure.report(self.out)
        self.assertEqual({f.name: f.read_bytes() for f in self.canonical.iterdir()}, published)
        self.canonical.rename(self.canonical.with_name(".results.swap-old"))
        measure.report(self.out)
        self.assertEqual({f.name: f.read_bytes() for f in self.canonical.iterdir()}, published)

    def test_judge_retries_transient_rename_failure(self):
        self.prepare()
        self.capture()
        target = measure.judge_folder(self.out, TASK, self.entry())
        attempted = []
        rename = Path.rename

        def deny_once(source, destination):
            if destination == target:
                attempted.append(source)
                if len(attempted) == 1:
                    raise PermissionError("fixture: packet temporarily held open")
            return rename(source, destination)

        with patch.object(Path, "rename", deny_once):
            self.assertEqual(self.score(), target)
        self.assertEqual(len(attempted), 2)
        self.assertEqual(len(measure.results(self.out)), 1)


if __name__ == "__main__":
    unittest.main()
