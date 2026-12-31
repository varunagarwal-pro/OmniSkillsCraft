"""Bind plan approval and verify isolated Git candidates for the SDD ledger."""

import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid
from collections import deque
from contextlib import contextmanager
from urllib.parse import unquote


HERE = Path(__file__).resolve().parent
BASH = sys.argv[1]
TASK = re.compile(r"^(#+)[ \t]+Task[ \t]+([A-Za-z0-9]+(?:\.[A-Za-z0-9]+)*)")
ID = r"[A-Za-z0-9]+(?:\.[A-Za-z0-9]+)*"


class Stop(Exception):
    def __init__(self, message, code=5):
        super().__init__(message)
        self.code = code


def run(args, cwd=None, *, env=None, check=True, data=None):
    result = subprocess.run(args, cwd=cwd, env=env, input=data, stdout=subprocess.PIPE)
    if check and result.returncode:
        raise Stop(f"{Path(args[0]).name} {args[1]} exited {result.returncode}", result.returncode)
    return result


def helper(name, *args):
    # Git Bash can pass a drive-letter PWD to native Python. Let the next
    # Bash process derive PWD from its actual working directory.
    env = dict(os.environ)
    env.pop("PWD", None)
    result = run([BASH, str(HERE / name), *args], env=env, check=False)
    if result.returncode:
        raise Stop("", result.returncode)
    return result.stdout.decode().strip()


def path_arg(path):
    if os.name == "nt" and path.startswith("/"):
        path = run(["cygpath", "-m", path]).stdout.decode().strip()
    return Path(path)


def git(repo, *args, **kwargs):
    return run(["git", "--no-replace-objects", *args], cwd=repo, **kwargs)


def rev(repo, expression, *, required=True):
    result = git(repo, "rev-parse", "--verify", "--quiet", expression, check=False)
    if result.returncode and required:
        raise Stop(f"invalid commit or tree: {expression}", 2)
    return result.stdout.decode().strip()


def ancestor(repo, base, tip):
    return git(repo, "merge-base", "--is-ancestor", base, tip, check=False).returncode == 0


def position(repo):
    head = rev(repo, "HEAD^{commit}", required=False)
    ref = git(repo, "symbolic-ref", "--quiet", "HEAD", check=False).stdout.decode().strip()
    return head, ref or "detached"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


def file_digest(path):
    with path.open("rb") as stream:
        result = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def write_new(path, content):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def replace(path, content):
    staged = path.with_name(f".{path.name}.{uuid.uuid4().hex}")
    try:
        write_new(staged, content)
        os.replace(staged, path)
    finally:
        staged.unlink(missing_ok=True)


@contextmanager
def ledger_lock(workspace):
    # An OS lock is released if the workflow process exits during publication.
    with (workspace / "progress.lock").open("a+b", buffering=0) as stream:
        if os.name == "nt":
            import msvcrt

            if stream.seek(0, os.SEEK_END) == 0:
                stream.write(b"\0")
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def source_spec(plan, repo, context):
    for line in context:
        declaration = re.match(r"^[ \t]*(?:Source spec:|\*\*Spec:\*\*)[ \t]*(.*)", line)
        if declaration:
            spec = declaration[1].strip().strip("`")
            break
    else:
        return None
    link = re.fullmatch(r"\[[^\]]*\]\((?:<(.+)>|(.+))\)", spec)
    if link:
        spec = unquote((link[1] or link[2]).partition("#")[0])
    if not spec or re.match(r"^(?:https?|[^:]+)://", spec) or not (link or ".md" in spec.lower()):
        return {"declaration": spec}
    target = path_arg(spec)
    declared = (plan.parent / target).resolve()
    rooted = (repo / target).resolve()
    if not link and declared != rooted:
        if declared.is_file() and rooted.is_file():
            raise Stop(f"ambiguous bare source spec {spec!r}; use a Markdown link relative to the plan", 4)
        if rooted.is_file():
            declared = rooted
    return {"path": declared.as_posix(), "sha256": file_digest(declared) if declared.is_file() else None}


def manifest(plan, repo):
    """Use task boundaries compatible with task-brief, and bind all plan text."""
    context, sections, current = [], {}, None
    fence, depth = "", 0
    ordered_tasks = []
    for line in plan.read_text(encoding="utf-8").splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        in_fence = bool(fence)
        if marker:
            if fence:
                if marker[1].startswith(fence) and not marker[2].strip():
                    fence = ""
            elif marker[1][0] == "~" or "`" not in marker[2]:
                fence = marker[1]
        heading = TASK.match(line) if not (in_fence or fence) else None
        if heading and any(ch.isdigit() for ch in heading[2]):
            level, task = len(heading[1]), heading[2]
            child = (current and level > depth and task.startswith(current) and
                     re.match(r"[A-Za-z.]", task[len(current):]))
            if not child:
                if task in sections:
                    raise Stop(f"two tasks are called Task {task}. Give each its own number", 2)
                current, depth = task, level
                sections[task] = []
                ordered_tasks.append(task)
                # Bind grouping, relative position and also order within the plan.
                context.append(f"Task section: {task}")
        elif not (in_fence or fence):
            section = re.match(r"^(#+)[ \t]+\S", line)
            if section and len(section[1]) <= depth:
                current = None
        if not (in_fence or fence):
            line = re.sub(r"^([ \t]*[-*] )\[[xX ]\](.*)$", r"\1[ ]\2", line)
            if re.match(r"^[ \t]*[-*] \[ \]", line):
                line = line.rstrip(" \t")
        if current:
            sections[current].append(line)
        else:
            context.append(line)
    if not sections:
        raise Stop(f'no task headings in {plan}. They must look like "### Task 1: ...", with the English word Task', 2)
    spec = source_spec(plan, repo, context)
    return {
        "context": digest(encoded([context, spec]).encode()),
        "spec": spec,
        "tasks": [[task, digest("\n".join(sections[task]).encode())] for task in ordered_tasks],
    }


class Ledger:
    def __init__(self, workspace, plan):
        self.workspace = workspace
        self.path = workspace / "progress.md"
        self.plan = plan
        self.content = self.path.read_text(encoding="utf-8") if self.path.is_file() else ""
        self.approvals, self.events = {}, {}
        self.approval = None
        for line in self.content.splitlines():
            if line.startswith("Plan approval: "):
                self.approval = json.loads(line[len("Plan approval: "):])
                self.approvals[self.approval["generation"]] = self.approval
            elif line.startswith("Workflow event: "):
                event = json.loads(line[len("Workflow event: "):])
                self.events.setdefault(event["task"], {})[event["type"]] = event
            else:
                manual = re.fullmatch(fr"Task ({ID}): (.*)", line)
                if manual and not (sample := manual[2]).startswith("text "):
                    task = manual[1]
                    if sample == "ready, unverified" or sample.startswith("fix round "):
                        self.events.setdefault(task, {})["manual"] = sample
                    elif sample.startswith(("complete", "done, uncommitted", "reviewed", "merged,")):
                        # Ledger prose is for readers. Only machine events can release progress.
                        self.events.setdefault(task, {}).setdefault("legacy", True)

    def append(self, *lines):
        content = self.content or f"# SDD ledger — plan: {self.plan}\n"
        content = content.rstrip("\n") + "\n"
        replace(self.path, content + "\n".join(lines) + "\n")

    def approve(self, current, accept=None):
        new = {"generation": uuid.uuid4().hex, **current}
        if accept:
            self.append(f"Plan approval: {encoded(new)}", f"Task {accept}: wording change approved, progress kept")
        else:
            self.append(f"Plan approval: {encoded(new)}")
        return Ledger(self.workspace, self.plan)

    def validate(self, current, *, accept=None):
        if self.approval is None:
            if self.events or "Plan context: " in self.content or re.search(r"^Task ", self.content, re.M):
                raise Stop("the ledger predates approval binding; reconcile its evidence and use --archive", 4)
            return
        if self.approval["context"] != current["context"]:
            raise Stop("shared plan context or its source spec changed; reconcile it, obtain approval and use --archive", 4)
        previous = dict(self.approval["tasks"])
        edited = dict(current["tasks"])
        if list(previous) != list(edited):
            raise Stop("the plan's task list changed; obtain approval and use --archive", 4)
        changed = [task for task in previous if previous[task] != edited[task]]
        if changed and changed != ([accept] if accept else []):
            raise Stop(f"approved task text changed (Task {', Task '.join(changed)}); obtain approval before --accept TASK or --archive", 4)
        for task, events in self.events.items():
            if "legacy" in events and not any(kind in events for kind in ("review", "evidence")):
                raise Stop(f"Task {task}: UNBOUND progress; reconcile its historical evidence and use --archive", 4)

    def event_lines(self, task, kind, message=None, **details):
        event = {"task": task, "type": kind, "generation": self.approval["generation"], **details}
        lines = [f"Workflow event: {encoded(event)}"]
        if message:
            lines.append(f"Task {task}: {message}")
        return lines

    def task(self, task):
        return self.events.get(task, {})

    def receipt(self, evidence, task):
        relative = evidence["receipt"]
        if not re.fullmatch(r"receipts/[0-9a-f]{32}", relative):
            return None
        root = self.workspace / relative
        try:
            receipt_path = root / "receipt.json"
            data = receipt_path.read_bytes()
            receipt = json.loads(data)
            approval = self.approvals.get(receipt["generation"], {})
            valid = (digest(data) == evidence["sha256"] and receipt["result"] == 0 and
                     receipt["generation"] in self.approvals and task in receipt["tasks"] and
                     receipt["tasks"][task] == dict(approval["tasks"]).get(task) and
                     receipt["request_sha256"] == file_digest(root / "request.json") and
                     receipt["log_sha256"] == file_digest(root / "output.log"))
            return receipt if valid else None
        except (OSError, ValueError, KeyError):
            return None


def changed_paths(repo, before, after):
    return git(repo, "diff-tree", "-r", "--no-renames", "--no-commit-id", "--name-only", "-z",
               before, after).stdout.split(b"\0")[:-1]


def retains(repo, before, expected, actual):
    if expected == actual:
        return True
    changed = set(changed_paths(repo, before, expected))
    return changed.isdisjoint(changed_paths(repo, expected, actual))


def state_at(repo, ledger, task, head, ref, current_work=None):
    events = ledger.task(task)
    review = events.get("review")
    evidence = events.get("evidence")
    if evidence:
        receipt = ledger.receipt(evidence, task)
        if receipt is None:
            return "verification pending (missing or modified receipt)"
        if evidence["state"] == "done, uncommitted":
            if receipt["branch"] == ref and ancestor(repo, receipt["head"], head):
                return ("done, uncommitted" if current_work in (None, receipt["tree"])
                        else "verification pending (candidate changed)")
        elif not review or receipt["reviewed"] == review["head"]:
            if (receipt["branch"] == ref and ancestor(repo, evidence["head"], head)
                    and retains(repo, receipt["base"], receipt["scope_tree"], rev(repo, f"{head}^{{tree}}"))):
                return "complete"
        if not review or receipt["reviewed"] == review["head"]:
            return "verification pending (historical pass)"
    if review:
        return "merged, verification pending" if ancestor(repo, review["head"], head) else "reviewed, not merged"
    if events.get("manual"):
        manual = events["manual"]
        return "fix round" if manual.startswith("fix round ") else manual
    return "started" if "start" in events else "open"


def workspace_for(plan, *, with_commit=False):
    repo_args = ["--with-commit"] if with_commit else []
    repo = Path(helper("sdd-repo", *repo_args)).resolve()
    workspace = Path(helper("sdd-workspace", plan.as_posix()))
    return repo, workspace


def checked(ledger, plan, repo, *, bind=False):
    current = manifest(plan, repo)
    ledger.validate(current)
    return ledger.approve(current) if bind and ledger.approval is None else ledger


def report_status(plan, args):
    repo, workspace = workspace_for(plan)
    mode = args[0] if args else "show"
    count = {"show": 0, "--archive": 1, "--accept": 2, "--porcelain": 1, "--bind": 1, "--reviewed": 5}
    if mode not in count or len(args) != count[mode]:
        raise Stop("expected PLAN_FILE [--archive | --accept TASK | --porcelain | --reviewed TASK BASE SHA GENERATION]", 2)
    with ledger_lock(workspace):
        current = manifest(plan, repo)
        head, ref = position(repo)
        if mode == "--archive":
            path = workspace / "progress.md"
            if path.is_file():
                old = workspace / f"progress-{uuid.uuid4().hex}.md"
                with path.open("rb") as source, old.open("xb") as archive:
                    shutil.copyfileobj(source, archive)
                    archive.flush()
                    os.fsync(archive.fileno())
                print(f"the old ledger is now {old.as_posix()}")
            header = f"# SDD ledger — plan: {plan}\nPlan approval: "
            replace(path, header + encoded({"generation": uuid.uuid4().hex, **current}) + "\n")
            ledger = Ledger(workspace, plan)
        else:
            ledger = Ledger(workspace, plan)
            accepted = args[1] if mode == "--accept" else None
            if accepted and accepted not in dict(current["tasks"]):
                raise Stop(f"the plan has no Task {accepted}", 2)
            ledger.validate(current, accept=accepted)
            if accepted and ledger.approval is None:
                raise Stop("there is no approved plan yet", 4)
            if ((accepted and ledger.approval["tasks"] != current["tasks"]) or
                    (mode == "--bind" and ledger.approval is None)):
                ledger = ledger.approve(current, accept=accepted)
        if mode == "--reviewed":
            record_review(repo, ledger, ref, *args[1:])
            return
        if mode not in ("--porcelain", "--bind"):
            print(f"workspace: {workspace.as_posix()}")
            print(f"ledger: {ledger.path.as_posix() if ledger.content else 'none yet'}")
        states = []
        current_work = None
        if head and any(event.get("evidence", {}).get("state") == "done, uncommitted"
                        for event in ledger.events.values()):
            with tempfile.TemporaryDirectory(prefix="status-", dir=workspace) as tmp:
                current_work = tree_snapshot(repo, head, Path(tmp))
        for task, fingerprint in current["tasks"]:
            started = ledger.task(task).get("start")
            base = started["base"] if started else "-"
            state = state_at(repo, ledger, task, head, ref, current_work)
            states.append((task, state))
            if mode in ("--porcelain", "--bind"):
                print(task, state, base, fingerprint, "known" if started else "new", sep="\t")
            else:
                base_text = f", base {base}" if base != "-" and state != "complete" else ""
                print(f"Task {task}: {state}{base_text}")
        if mode not in ("--porcelain", "--bind"):
            next_task = next((task for task, state in states
                              if state not in ("complete", "done, uncommitted", "ready, unverified")), None)
            print(f"next: Task {next_task}" if next_task else
                  "next: none, every task is complete or waiting for phase verification or commit")


def record_review(repo, ledger, ref, task, base, sha, generation):
    started = ledger.task(task).get("start")
    if ledger.approval is None or ledger.approval["generation"] != generation:
        raise Stop("approval generation changed; reconcile the review before recording it", 4)
    if not started or task not in dict(ledger.approval["tasks"]):
        raise Stop(f"Task {task} was not started under this approval")
    base, sha = rev(repo, f"{base}^{{commit}}"), rev(repo, f"{sha}^{{commit}}")
    if (started["branch"] != ref or not ancestor(repo, started["base"], base) or
            not ancestor(repo, base, sha) or not ancestor(repo, base, position(repo)[0])):
        raise Stop("review does not match the task's original branch and base")
    if not changed_paths(repo, base, sha):
        raise Stop("the reviewed range contains no project changes")
    ledger.append(*ledger.event_lines(task, "review", f"reviewed (commits {base}..{sha}, clean)", base=base, head=sha))


def start_task(plan, task):
    repo, workspace = workspace_for(plan, with_commit=True)
    with ledger_lock(workspace):
        ledger = Ledger(workspace, plan)
        head, ref = position(repo)
        exists = plan.is_file()
        if exists:
            ledger = checked(ledger, plan, repo, bind=True)
            if task not in dict(ledger.approval["tasks"]):
                raise Stop(f"the plan has no Task {task}", 2)
        started = ledger.task(task).get("start")
        if started and (started["branch"] != ref or not ancestor(repo, started["base"], head)):
            raise Stop("the task's original branch or base diverged; reconcile the historical evidence before restarting")
        if not started and not exists:
            raise Stop("restore the bound plan before starting a new task")
        brief = helper("task-brief", plan.as_posix(), task)
        match = re.search(r"^wrote (.+): [0-9]+ lines$", brief, re.M)
        if not match:
            raise Stop(f"task-brief did not report a path: {brief}")
        if exists:
            checked(ledger, plan, repo)
            if position(repo) != (head, ref):
                raise Stop("HEAD or branch changed while preparing the brief")
            fingerprint = dict(ledger.approval["tasks"])[task]
            lines = ledger.event_lines(task, "brief", sha256=file_digest(path_arg(match[1])), fingerprint=fingerprint)
            if not started:
                lines += ledger.event_lines(task, "start", f"started (base {head})", base=head, branch=ref)
            ledger.append(*lines)
        else:
            verify_cached_task(ledger, task)
        if started and state_at(repo, ledger, task, head, ref) == "complete":
            print(f"note: the ledger says that Task {task} is already complete", file=sys.stderr)
        print(f"brief: {match[1]}\nbase: {started['base'] if started else head}\ngeneration: {ledger.approval['generation']}")


def verify_cached_task(ledger, task):
    brief = ledger.task(task).get("brief")
    path = ledger.workspace / f"task-{task}-brief.md"
    spec = ledger.approval["spec"]
    fingerprint = dict(ledger.approval["tasks"]).get(task)
    if (not brief or brief["fingerprint"] != fingerprint or not path.is_file()
            or file_digest(path) != brief["sha256"]):
        raise Stop("the cached brief has no matching approval; restore the bound plan")
    if spec and "path" in spec:
        source = Path(spec["path"])
        current = file_digest(source) if source.is_file() else None
        if current != spec["sha256"]:
            raise Stop("the bound plan's source spec changed", 4)


def tree_snapshot(repo, head, scratch):
    env = dict(os.environ, GIT_INDEX_FILE=str(scratch / "index"))
    # Some index flags hide tracked modifications in the normal checkout.
    # A fresh index starts with every path visible.
    git(repo, "read-tree", head, env=env)
    git(repo, "-c", "core.sparseCheckout=false", "-c", "index.sparse=false", "add",
        "--all", "--", ".", env=env)
    return git(repo, "write-tree", env=env).stdout.decode().strip()


def candidate(repo, head, scratch, kind, reason):
    tree = rev(repo, f"{head}^{{tree}}")
    if rev(repo, "MERGE_HEAD", required=False):
        raise Stop("finish the merge before verification")
    if kind == "complete" and reason:
        return tree
    # Snapshot independently of git status and compare the real index too.
    working = tree_snapshot(repo, head, scratch)
    if kind in ("phase", "uncommitted"):
        return working
    indexed = git(repo, "write-tree").stdout.decode().strip()
    if working != tree or indexed != tree:
        dirty = git(repo, "status", "--porcelain", "--untracked-files=all").stdout.decode(errors="replace").strip()
        raise Stop("files are not committed; commit the exact work or verify it with --uncommitted" +
                   (f":\n{dirty}" if dirty else " (tracked bytes or index differ from HEAD)"))
    return tree


def pinned_files(repo, tree):
    for row in git(repo, "ls-tree", "-rz", tree).stdout.split(b"\0")[:-1]:
        header, path = row.split(b"\t", 1)
        mode, kind, oid = header.split()
        if kind != b"blob":
            raise Stop(f"verification cannot materialize a submodule: {os.fsdecode(path)}")
        yield mode, oid.decode(), os.fsdecode(path)


def verify_materialized(folder, files, algorithm):
    for mode, oid, relative in files:
        path = folder / relative
        if mode == b"120000":
            if not path.is_symlink():
                raise Stop(f"candidate symlink cannot be verified on this host: {relative}")
            name = os.readlink(path)
            if Path(name).is_absolute() or not (path.parent / name).resolve().is_relative_to(folder):
                raise Stop(f"candidate symlink escapes verification: {relative}")
            data = os.fsencode(name)
            value = hashlib.new(algorithm, f"blob {len(data)}\0".encode() + data)
        else:
            if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(folder):
                raise Stop(f"candidate path changed or cannot be verified: {relative}")
            metadata = path.stat()
            executable = bool(metadata.st_mode & stat.S_IXUSR)
            if os.name != "nt" and executable != (mode == b"100755"):
                raise Stop(f"candidate executable mode changed: {relative}")
            value = hashlib.new(algorithm, f"blob {metadata.st_size}\0".encode())
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    value.update(block)
        if value.hexdigest() != oid:
            raise Stop(f"candidate bytes changed or checkout filters altered them: {relative}")


def verify(repo, scratch, head, tree, relative_cwd, argv, log):
    folder = scratch / "candidate"
    git(repo, "clone", "--quiet", "--shared", "--no-checkout", "--no-tags", "--template=",
        "--", str(repo), str(folder))
    git(folder, "update-ref", "--no-deref", "HEAD", head)
    git(folder, "-c", "core.autocrlf=false", "read-tree", "--reset", "-u", tree)
    algorithm = git(repo, "rev-parse", "--show-object-format").stdout.decode().strip()
    files = list(pinned_files(repo, tree))
    verify_materialized(folder, files, algorithm)
    cwd = (folder / relative_cwd).resolve()
    if not cwd.is_dir() or not cwd.is_relative_to(folder):
        raise Stop("the test command's working directory is absent from the candidate")
    runner = scratch / "run-verification.sh"
    write_new(runner, "command -- " + shlex.join(argv) + "\n")
    with log.open("xb") as stream:
        result = subprocess.run([BASH, "--noprofile", "--norc", str(runner)], cwd=cwd,
                                stdout=stream, stderr=subprocess.STDOUT)
        stream.flush()
        os.fsync(stream.fileno())
    verify_materialized(folder, files, algorithm)
    if position(folder) != (head, "detached") or git(folder, "write-tree").stdout.decode().strip() != tree:
        raise Stop("test command changed the pinned checkout or its index")
    return result.returncode


def assert_task_base(events, branch, base, task):
    started = events.get("start")
    if started and (started["base"] != base or started["branch"] != branch):
        raise Stop(f"Task {task} has a different approved branch or base")


def promote(repo, ledger, base, head, ref, scratch):
    tree = candidate(repo, head, scratch, "committed", "")
    if base == head:
        raise Stop(f"there is no commit after {base}")
    updates = []
    for task, events in ledger.events.items():
        evidence = events.get("evidence")
        if not evidence or evidence["state"] != "done, uncommitted":
            continue
        receipt = ledger.receipt(evidence, task)
        if (not receipt or receipt["base"] != base or receipt["tree"] != tree or
                receipt["branch"] != ref or not ancestor(repo, receipt["head"], head)):
            raise Stop(f"Task {task} tested tree, receipt or base differs from this commit; verify the exact candidate again")
        updates += ledger.event_lines(task, "evidence", f"complete (commits {base}..{head}, verified tree {tree})",
                                      state="complete", head=head, receipt=evidence["receipt"], sha256=evidence["sha256"])
    if updates:
        if position(repo) != (head, ref) or candidate(repo, head, scratch, "committed", "") != tree:
            raise Stop("HEAD or worktree changed during promotion")
        checked(Ledger(ledger.workspace, ledger.plan), ledger.plan, repo)
        ledger.append(*updates)
    else:
        print("no task is waiting for a commit")


def completion(plan, kind, base_arg, tasks, argv, reason):
    repo, workspace = workspace_for(plan, with_commit=True)
    relative_cwd = Path.cwd().resolve().relative_to(repo)
    with tempfile.TemporaryDirectory(prefix="candidate-", dir=workspace) as tmp:
        scratch = Path(tmp).resolve()
        with ledger_lock(workspace):
            ledger = Ledger(workspace, plan)
            head, ref = position(repo)
            base = rev(repo, f"{base_arg}^{{commit}}")
            if not ancestor(repo, base, head):
                raise Stop(f"HEAD is not a descendant of {base}")
            exists = plan.is_file()
            if exists:
                ledger = checked(ledger, plan, repo, bind=kind in ("complete", "uncommitted"))
            elif not (kind == "complete" and ledger.approval and
                      ledger.task(tasks[0]).get("start")):
                raise Stop("restore the bound plan before recording verification")
            if kind == "committed":
                promote(repo, ledger, base, head, ref, scratch)
                return
            if ledger.approval is None:
                raise Stop("start the task under an approved plan first")
            fingerprints = dict(ledger.approval["tasks"])
            for task in tasks:
                if task not in fingerprints:
                    raise Stop(f"the plan has no Task {task}")
            generation = ledger.approval["generation"]
            tree = candidate(repo, head, scratch, kind, reason)
            if not exists:
                verify_cached_task(ledger, tasks[0])
                try:
                    tracked = plan.resolve().relative_to(repo).as_posix()
                except ValueError:
                    raise Stop("the missing plan was outside the verified checkout") from None
                if not rev(repo, f"{base}:{tracked}", required=False) or rev(repo, f"{tree}:{tracked}", required=False):
                    raise Stop("restore the bound plan before recording verification")
            review = None
            instructions = {task: ledger.task(task).get("start") for task in tasks}
            for task in tasks:
                events = ledger.task(task)
                if kind == "integrated":
                    review = events.get("review")
                    if not review or review["head"] != base:
                        raise Stop(f"Task {task} has no passing review at {base}")
                    assert_task_base(events, ref, instructions[task]["base"], task)
                    if not retains(repo, review["base"], rev(repo, f"{base}^{{tree}}"), tree):
                        raise Stop("integration content differs from the reviewed task; reconcile the merge and review the actual integration result")
                elif kind != "phase":
                    assert_task_base(events, ref, base, task)
                    if kind == "complete" and (review := events.get("review")) and review["head"] != head:
                        raise Stop("HEAD differs from the reviewed commit; review the actual candidate")
                if kind == "phase" and not (events.get("start") and
                        events["start"]["branch"] == ref and ancestor(repo, base, events["start"]["base"]) and
                        ancestor(repo, events["start"]["base"], head)):
                    raise Stop(f"Task {task} is not a waiting phase task on this branch and base")
            if kind in ("complete", "uncommitted") and not instructions[tasks[0]]:
                task = tasks[0]
                ledger.append(*ledger.event_lines(task, "start", f"started (base {base})", base=base, branch=ref))
                ledger = Ledger(workspace, plan)
                instructions[task] = ledger.task(task)["start"]
            receipt_dir = workspace / "receipts" / uuid.uuid4().hex
            receipt_dir.mkdir(parents=True)
            request = {
                "generation": generation, "tasks": {task: fingerprints[task] for task in tasks},
                "branch": ref, "base": review["base"] if review else base, "head": head, "tree": tree,
                "scope_tree": rev(repo, f"{review['head']}^{{tree}}") if review else tree,
                "reviewed": review["head"] if review else None,
                "argv": argv, "cwd": relative_cwd.as_posix(), "kind": kind,
            }
            request_bytes = encoded(request) + "\n"
            write_new(receipt_dir / "request.json", request_bytes)
        log = receipt_dir / "output.log"
        error = None
        rc = None
        try:
            rc = verify(repo, scratch, head, tree, relative_cwd, argv, log)
        except (Stop, OSError) as exc:
            error = str(exc)
        if not log.exists():
            log.touch(exist_ok=False)
        summary = deque(maxlen=5)
        result = ""
        with log.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                line = line.rstrip("\n")
                summary.append(line)
                if line.strip():
                    result = line
        for line in summary:
            print(line)
        receipt = {**request, "result": rc, "error": error, "request_sha256": digest(request_bytes.encode()),
                   "log_sha256": file_digest(log)}
        record = encoded(receipt) + "\n"
        write_new(receipt_dir / "receipt.json", record)
        print(f"receipt: {(receipt_dir / 'receipt.json').as_posix()}")
        if error:
            raise Stop(f"{error} (output: {log.as_posix()})")
        if rc:
            raise Stop(f"test command exited {rc}; no completion recorded (output: {log.as_posix()})", rc)
        if kind == "complete" and base == head and not reason:
            raise Stop(f"nothing was committed after {base}")
        with ledger_lock(workspace):
            ledger = Ledger(workspace, plan)
            if not ledger.approval or ledger.approval["generation"] != generation or plan.is_file() != exists:
                raise Stop("plan approval changed during verification; keep the receipt and verify the current candidate", 4)
            if exists:
                checked(ledger, plan, repo)
            else:
                verify_cached_task(ledger, tasks[0])
            if (any(ledger.task(task).get("start") != instructions[task] for task in tasks) or
                    (kind in ("complete", "integrated") and ledger.task(tasks[0]).get("review") != review)):
                raise Stop("task instructions or review changed during verification")
            if position(repo) != (head, ref) or candidate(repo, head, scratch, kind, reason) != tree:
                raise Stop("HEAD, branch or candidate files changed during verification")
            updates, messages = [], []
            details = f"tests: {shlex.join(argv)} → exit 0"
            if result:
                details += f" — {result}"
            relative = receipt_dir.relative_to(workspace).as_posix()
            details = " ".join(details.splitlines()) + f" (log: {relative}/output.log)"
            for task in tasks:
                state = "done, uncommitted" if kind in ("uncommitted", "phase") else "complete"
                if state == "done, uncommitted":
                    message = f"{state} (base {base}, files {tree}, {details})"
                elif kind == "integrated":
                    message = f"complete (verified integration {head}, reviewed {base}, {details})"
                else:
                    message = f"complete (commits {base[:7]}..{head[:7]}, {details})"
                    if reason:
                        message += f" although: {' '.join(reason.splitlines())}"
                updates += ledger.event_lines(task, "evidence", message, state=state, head=head,
                                              receipt=relative, sha256=digest(record.encode()))
                messages.append(f"ledger: Task {task}: {message}")
            ledger.append(*updates)
            print("\n".join(messages))


def main(tool, args):
    if tool == "plan-status":
        if args[:1] == ["-C"] and len(args) >= 3:
            os.chdir(path_arg(args[1]))
            args = args[2:]
        if not args:
            raise Stop("expected PLAN_FILE", 2)
        report_status(path_arg(args[0]), args[1:])
    elif tool == "task-start":
        if len(args) != 2 or not re.fullmatch(ID, args[1]):
            raise Stop("usage: task-start PLAN_FILE TASK_NUMBER", 2)
        start_task(path_arg(args[0]), args[1])
    else:
        modes = {"--uncommitted": "uncommitted", "--verify-phase": "phase",
                 "--committed": "committed", "--integrated": "integrated"}
        reason = ""
        kind = modes[args.pop(0)] if args and args[0] in modes else "complete"
        if kind == "complete" and args[:1] == ["--because"] and len(args) > 2:
            reason, args = args[1], args[2:]
        if kind == "committed" and len(args) == 2:
            completion(path_arg(args[0]), kind, args[1], [], [], "")
            return
        if "--" in args:
            delimiter = args.index("--")
            fields, argv = args[:delimiter], args[delimiter + 1:]
            if len(fields) >= 3 and argv:
                base, tasks = (fields[1], fields[2:]) if kind == "phase" else (fields[2], [fields[1]])
                if ((kind == "phase" or len(fields) == 3) and kind != "committed" and
                        len(set(tasks)) == len(tasks) and all(re.fullmatch(ID, task) for task in tasks)):
                    completion(path_arg(fields[0]), kind, base, tasks, argv, reason)
                    return
        raise Stop("usage: task-done [mode] PLAN_FILE TASK BASE -- TEST_COMMAND [ARGS...]", 2)


if __name__ == "__main__":
    try:
        if sys.version_info < (3, 9):
            raise Stop("plan workflow requires Python 3.9 or newer", 2)
        main(sys.argv[2], sys.argv[3:])
    except (Stop, OSError, ValueError) as error:
        message = str(error)
        if message:
            print(f"{sys.argv[2]}: {message}", file=sys.stderr)
        sys.exit(error.code if isinstance(error, Stop) else 5)
