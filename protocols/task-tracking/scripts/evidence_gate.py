#!/usr/bin/env python3
"""
evidence_gate.py - proof-of-work tool (AGENTS.md, "Evidence").

Why this exists: an AI agent can TYPE "tests passed" or paste "output" that it
made up. This tool makes the proof come from the computer instead of from the
agent's typing.

Commands
  run     Run a real command and save a RECEIPT (exit code, full output, time,
          SHA-256 fingerprint) under <dir>/ (default: temp/evidence/).
  report  Compare completed bullet and table rows in Tasks.md against receipts.
          A done line with no passing receipt is flagged.
  verify  Re-check that a receipt's saved output was not edited afterwards.
  rerun   Run the exact command from a receipt again (for YOU to double-check).
  scan    Look through code for typical fabrication patterns: stub functions,
          hard-coded result numbers, random data, swallowed errors, fake markers.

Limits (honest): this is tamper-EVIDENT, not tamper-PROOF. An agent determined
to cheat could still hand-write a receipt file. The protection is that cheating
now needs deliberate forgery instead of a casual made-up sentence, and that
YOU can run `rerun <id>` yourself in one line to confirm any claim.

Plain-English terms
  receipt     a small JSON file + an output text file written by this tool
  SHA-256     a fingerprint of the output; if the output changes, it changes
  exit code   the number a program returns; 0 normally means success
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tokenize
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

DONE_GLYPH = "\u2705"  # the green check used in Tasks.md
DEFAULT_DIR = Path("temp") / "evidence"
INDEX_NAME = "index.jsonl"

# Commands that cannot prove anything on their own.
WEAK_COMMANDS = {
    "echo", "printf", "true", "false", ":", "exit", "sleep",
    "write-host", "write-output", "type",
}
WEAK_FLAGS = {"--version", "-v", "--help", "-h", "-version"}
VERBOSE_RUNNERS = {"pytest", "py.test", "tox", "nox"}  # here -v means verbose, not version
INLINE_FLAGS = {("python", "-c"), ("python3", "-c"), ("py", "-c"), ("node", "-e")}


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def _norm(text: str) -> str:
    # status glyphs change while a task is worked on, so they are not part of its text
    text = re.sub("[`*_~\u2705\u2b1c\U0001f504\U0001f6ab]", "", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def _receipt_task_text(task: str) -> str:
    if task.lstrip().startswith("|"):
        cells = [cell.strip() for cell in task.strip().strip("|").split("|")]
        while cells and cells[-1] in {DONE_GLYPH, "\u2b1c", "\U0001f504", "\U0001f6ab"}:
            cells.pop()
        task = " ".join(cells)
    return _norm(task)


def _weak_reason(argv):
    first = os.path.basename(argv[0]).lower()
    first = re.sub(r"\.(exe|cmd|bat)$", "", first)
    if first in WEAK_COMMANDS:
        return "command '%s' cannot prove anything by itself" % first
    if len(argv) > 1 and (first, argv[1]) in INLINE_FLAGS:
        return "inline one-liner code is not a real test run"
    if first in VERBOSE_RUNNERS:
        weak_flag = any(a in (WEAK_FLAGS - {"-v"}) | {"-V"} for a in argv[1:])
    else:
        weak_flag = len(argv) > 1 and argv[1].lower() in WEAK_FLAGS
    if weak_flag:
        return "a version/help call proves nothing about the work"
    if len(argv) > 2 and argv[1] == "-m" and argv[2] in ("py_compile", "compileall"):
        return "compiling only proves the file parses, not that it works"
    return ""


def _read_index(evidence_dir: Path):
    path = evidence_dir / INDEX_NAME
    rows, bad = [], 0
    if path.exists():
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    bad += 1
    return rows, bad


def _receipt_intact(evidence_dir: Path, row) -> str:
    """Return '' when intact, otherwise a short reason."""
    out_path = evidence_dir / row.get("output_file", "")
    if not out_path.is_file():
        return "output file missing"
    if _sha256(out_path.read_bytes()) != row.get("sha256"):
        return "output file was changed after the run (fingerprint mismatch)"
    return ""


# --------------------------------------------------------------------------- #
# run / verify / rerun
# --------------------------------------------------------------------------- #
def _execute(argv, timeout):
    exe = shutil.which(argv[0]) or argv[0]
    cmd = [exe] + list(argv[1:])
    try:
        proc = subprocess.run(
            cmd, capture_output=True, stdin=subprocess.DEVNULL, timeout=timeout
        )
        return proc.returncode, proc.stdout, proc.stderr
    except FileNotFoundError:
        return 127, b"", ("command not found: %s" % argv[0]).encode("utf-8")
    except subprocess.TimeoutExpired as exc:
        err = (exc.stderr or b"") + ("\n[TIMEOUT after %ss]" % timeout).encode("utf-8")
        return 124, exc.stdout or b"", err


def cmd_run(args) -> int:
    argv = list(args.command)
    if argv and argv[0] == "--":
        argv = argv[1:]
    if not argv:
        print("ERROR: no command given. Usage: run --task \"<task text>\" -- <command ...>")
        return 2
    evidence_dir = Path(args.dir)
    ev_id = args.id or "ev-%s-%s" % (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"), secrets.token_hex(2))
    if (evidence_dir / (ev_id + ".json")).exists():
        print("ERROR: receipt id '%s' already exists; ids are never reused." % ev_id)
        return 2

    started = datetime.now(timezone.utc)
    code, out, err = _execute(argv, args.timeout)
    seconds = round((datetime.now(timezone.utc) - started).total_seconds(), 2)

    body = ("$ %s\n[cwd] %s\n[stdout]\n%s\n[stderr]\n%s\n[exit code] %d\n" % (
        " ".join(argv), os.getcwd(),
        out.decode("utf-8", errors="replace"),
        err.decode("utf-8", errors="replace"), code)).encode("utf-8")
    out_name = ev_id + ".out.txt"
    out_path = evidence_dir / out_name
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(body)

    weak = _weak_reason(argv)
    row = {
        "id": ev_id, "task": args.task or "", "utc": _utc_now(),
        "cwd": os.getcwd(), "argv": argv, "exit_code": code,
        "seconds": seconds, "output_file": out_name,
        "sha256": _sha256(body), "bytes": len(body), "weak": weak,
    }
    _write_text(evidence_dir / (ev_id + ".json"), json.dumps(row, indent=2) + "\n")
    with open(evidence_dir / INDEX_NAME, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, separators=(",", ":")) + "\n")

    tail = body.decode("utf-8", errors="replace").splitlines()[-25:]
    print("\n".join(tail))
    print("")
    print("RECEIPT id=%s exit=%d sha256=%s file=%s" % (
        ev_id, code, row["sha256"][:12], out_path.as_posix()))
    if weak:
        print("WARNING: WEAK receipt - %s. It will NOT count as evidence." % weak)
    if not args.task:
        print("NOTE: no --task given, so this receipt cannot be matched to a Tasks.md line.")
    return 0 if code == 0 else code


def cmd_verify(args) -> int:
    evidence_dir = Path(args.dir)
    rows, _ = _read_index(evidence_dir)
    row = next((r for r in rows if r.get("id") == args.id), None)
    if not row:
        print("NOT FOUND: no receipt '%s' in %s" % (args.id, evidence_dir.as_posix()))
        return 1
    problem = _receipt_intact(evidence_dir, row)
    if problem:
        print("TAMPERED/BROKEN: %s - %s" % (args.id, problem))
        return 1
    print("INTACT: %s | exit=%s | task=%r | %s" % (
        args.id, row.get("exit_code"), row.get("task"), row.get("utc")))
    return 0


def cmd_rerun(args) -> int:
    evidence_dir = Path(args.dir)
    rows, _ = _read_index(evidence_dir)
    row = next((r for r in rows if r.get("id") == args.id), None)
    if not row:
        print("NOT FOUND: no receipt '%s'" % args.id)
        return 1
    print("Re-running: %s  (in %s)" % (" ".join(row["argv"]), row["cwd"]))
    here = os.getcwd()
    try:
        os.chdir(row["cwd"])
        code, out, err = _execute(row["argv"], args.timeout)
    finally:
        os.chdir(here)
    tail = (out + b"\n" + err).decode("utf-8", errors="replace").splitlines()[-25:]
    print("\n".join(tail))
    same = code == row["exit_code"]
    print("\nORIGINAL exit=%s | NOW exit=%s | %s" % (
        row["exit_code"], code, "SAME RESULT" if same else "DIFFERENT RESULT"))
    return 0 if same else 1


# --------------------------------------------------------------------------- #
# report
# --------------------------------------------------------------------------- #
def cmd_report(args) -> int:
    evidence_dir = Path(args.dir)
    tasks_path = Path(args.tasks)
    if not tasks_path.is_file():
        print("ERROR: %s not found" % tasks_path)
        return 2
    rows, bad = _read_index(evidence_dir)
    lines = tasks_path.read_text(encoding="utf-8", errors="replace").splitlines()
    glyphs = (DONE_GLYPH, "\u2b1c") if args.include_pending else (DONE_GLYPH,)
    pattern = re.compile(r"^\s*[-*]\s*[" + "".join(glyphs) + r"]\s*(.*)$")
    match_filter = _norm(args.match) if args.match else ""

    problems = checked = 0
    status_glyphs = {DONE_GLYPH, "\u2b1c", "\U0001f504", "\U0001f6ab"}
    for number, line in enumerate(lines, 1):
        found = pattern.match(line)
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        incomplete_code = False
        if found:
            task_text = found.group(1)
        elif line.lstrip().startswith("|") and len(cells) > 1 and cells[-1] in glyphs:
            two_statuses = len(cells) > 2 and cells[-2] in status_glyphs
            incomplete_code = two_statuses and cells[-1] == DONE_GLYPH and cells[-2] != DONE_GLYPH
            task_text = " ".join(cells[:-2] if two_statuses else cells[:-1])
        else:
            continue
        text = _norm(task_text)
        if match_filter and match_filter not in text:
            continue
        checked += 1
        related = [r for r in rows if r.get("task") and _receipt_task_text(r["task"])
                   and _receipt_task_text(r["task"]) in text]
        status, detail = "NO-EVIDENCE", "no receipt is linked to this line"
        if incomplete_code:
            status, detail = "CODE-INCOMPLETE", "tests are marked complete but code/acceptance is not"
        elif related:
            real = [r for r in related if not r.get("weak")]
            if not real:
                status, detail = "WEAK-ONLY", "only trivial commands were run"
            else:
                latest = real[-1]
                broken = _receipt_intact(evidence_dir, latest)
                if broken:
                    status, detail = "TAMPERED", "%s: %s" % (latest["id"], broken)
                elif latest.get("exit_code") != 0:
                    status = "LATEST-FAILED"
                    detail = "%s exited %s" % (latest["id"], latest.get("exit_code"))
                else:
                    status, detail = "OK", latest["id"]
        if status != "OK":
            problems += 1
        print("[%s] line %d: %s -> %s" % (status, number, task_text[:90], detail))

    print("")
    label = "task" if args.include_pending else "done"
    print("checked %d %s line(s): %d OK, %d need attention" % (
        checked, label, checked - problems, problems))
    if bad:
        print("WARNING: %d unreadable line(s) in %s" % (bad, INDEX_NAME))
    if checked == 0:
        print("NOTE: no %s lines matched; nothing was verified." % label)
    return 1 if (problems or bad or not checked) else 0


# --------------------------------------------------------------------------- #
# scan
# --------------------------------------------------------------------------- #
METRIC = re.compile(
    r"(sharpe|sortino|calmar|win_?rate|hit_?rate|pnl|profit|cagr|drawdown|accuracy|"
    r"precision|recall|\bf1\b|\bauc\b|rmse|p_?value|expectancy|\broi\b|latency|"
    r"throughput|total_?return|annual_?return|pass_?rate|coverage)", re.I)
CONFIG_WORDS = re.compile(
    r"(max_|min_|_max|_min|target|threshold|limit|budget|default|initial|tolerance|cap\b)", re.I)
FAKE_MARKER = re.compile(
    r"\b(dummy|placeholder|hard-?coded|fake|mock(ed)?|simulated|sample data|"
    r"made[- ]up|for now|temporary|temp fix|todo|fixme|xxx)\b", re.I)
SUPPRESS = "evidence-gate: ok"
SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", "temp",
             "build", "dist", ".dart_tool", ".idea", ".vs", "tests", "test",
             "__tests__"}
TEXT_EXT = {".js", ".ts", ".tsx", ".jsx", ".kt", ".dart", ".java", ".go", ".rs",
            ".cs", ".sh", ".ps1"}
LINE_METRIC = re.compile(
    r"\b([A-Za-z_]*(?:sharpe|sortino|calmar|win_?rate|hit_?rate|pnl|profit|cagr|"
    r"drawdown|accuracy|precision|recall|rmse|p_?value|expectancy|roi|latency|"
    r"throughput|total_?return|annual_?return|pass_?rate|coverage)[A-Za-z_]*)"
    r"\s*[:=]\s*(-?\d+(?:\.\d+)?)\b", re.I)


def _num(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
            and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        inner = _num(node.operand)
        if inner is None:
            return None
        return -inner if isinstance(node.op, ast.USub) else inner
    return None


def _is_test_file(path: Path) -> bool:
    name = path.name.lower()
    return (name.startswith("test_") or name.endswith("_test.py")
            or name == "conftest.py" or ".test." in name or ".spec." in name)


def _metric_name(name: str) -> bool:
    return bool(name) and name.upper() != name and bool(METRIC.search(name)) \
        and not CONFIG_WORDS.search(name)


def _dotted(node) -> str:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts))


def _body_is_stub(body) -> bool:
    meaningful = [n for n in body if not (
        isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
        and isinstance(n.value.value, str))]
    if not meaningful:
        return True
    if len(meaningful) != 1:
        return False
    node = meaningful[0]
    if isinstance(node, ast.Pass):
        return True
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) \
            and node.value.value is Ellipsis:
        return True
    if isinstance(node, ast.Return) and (node.value is None or (
            isinstance(node.value, ast.Constant) and node.value.value is None)):
        return True
    if isinstance(node, ast.Raise) and node.exc is not None:
        target = node.exc.func if isinstance(node.exc, ast.Call) else node.exc
        return isinstance(target, ast.Name) and target.id == "NotImplementedError"
    return False


def _scan_python(path: Path, source: str):
    findings = []
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [(exc.lineno or 1, "ERROR", "SYNTAX", "file does not parse: %s" % exc.msg)]

    protocol_methods = {
        member
        for cls in ast.walk(tree)
        if isinstance(cls, ast.ClassDef)
        and any(_dotted(base.value if isinstance(base, ast.Subscript) else base)
                in ("Protocol", "typing.Protocol", "typing_extensions.Protocol")
                for base in cls.bases)
        for member in cls.body
        if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            decos = " ".join(_dotted(d.func if isinstance(d, ast.Call) else d)
                             for d in node.decorator_list).lower()
            body = [item for item in node.body if not (
                isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant)
                and isinstance(item.value.value, str))]
            declaration = (node in protocol_methods and len(body) == 1
                           and isinstance(body[0], ast.Expr)
                           and isinstance(body[0].value, ast.Constant)
                           and body[0].value.value is Ellipsis)
            if (not declaration and "abstract" not in decos
                    and "overload" not in decos and _body_is_stub(node.body)):
                findings.append((node.lineno, "ERROR", "STUB",
                                 "function '%s' has an empty/placeholder body" % node.name))
            if _metric_name(node.name):
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Return) and sub.value is not None:
                        value = _num(sub.value)
                        if value not in (None, 0):
                            findings.append((sub.lineno, "ERROR", "CONST-RESULT",
                                             "'%s' returns the fixed number %s instead of computing it"
                                             % (node.name, value)))
        elif isinstance(node, ast.Assign):
            value = _num(node.value)
            if value not in (None, 0):
                for target in node.targets:
                    name = target.id if isinstance(target, ast.Name) else (
                        target.attr if isinstance(target, ast.Attribute) else "")
                    if _metric_name(name):
                        findings.append((node.lineno, "ERROR", "CONST-RESULT",
                                         "'%s' is set to the fixed number %s" % (name, value)))
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            value = _num(node.value)
            name = node.target.id if isinstance(node.target, ast.Name) else ""
            if value not in (None, 0) and _metric_name(name):
                findings.append((node.lineno, "ERROR", "CONST-RESULT",
                                 "'%s' is set to the fixed number %s" % (name, value)))
        elif isinstance(node, ast.Dict):
            for key, val in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and isinstance(key.value, str):
                    value = _num(val)
                    if value not in (None, 0) and _metric_name(key.value):
                        findings.append((key.lineno, "ERROR", "CONST-RESULT",
                                         "result key '%s' holds the fixed number %s" % (key.value, value)))
        elif isinstance(node, ast.Call):
            for kw in node.keywords:
                value = _num(kw.value)
                if kw.arg and value not in (None, 0) and _metric_name(kw.arg):
                    findings.append((kw.value.lineno, "ERROR", "CONST-RESULT",
                                     "argument '%s' is passed the fixed number %s" % (kw.arg, value)))
            dotted = _dotted(node.func)
            if dotted.startswith(("random.", "np.random.", "numpy.random.")):
                findings.append((node.lineno, "WARN", "RANDOM-DATA",
                                 "'%s' in non-test code: confirm it is not generating fake results" % dotted))
        elif isinstance(node, ast.ExceptHandler):
            broad = node.type is None or (
                isinstance(node.type, ast.Name) and node.type.id in ("Exception", "BaseException"))
            only_silent = all(isinstance(n, (ast.Pass, ast.Continue)) or (
                isinstance(n, ast.Return) and (n.value is None or _num(n.value) is not None
                                               or isinstance(n.value, ast.Constant)))
                for n in node.body)
            if broad and only_silent:
                findings.append((node.lineno, "WARN", "SWALLOWED-ERROR",
                                 "broad except hides failures; a hidden failure can look like success"))

    try:
        with open(path, "rb") as fh:
            for tok in tokenize.tokenize(fh.readline):
                if tok.type == tokenize.COMMENT and FAKE_MARKER.search(tok.string):
                    findings.append((tok.start[0], "WARN", "FAKE-MARKER",
                                     "comment suggests unfinished or fake work: %s" % tok.string.strip()[:70]))
    except (tokenize.TokenError, IndentationError):
        pass
    return findings


def _scan_text(source: str):
    findings = []
    for number, line in enumerate(source.splitlines(), 1):
        hit = LINE_METRIC.search(line)
        if hit:
            value = float(hit.group(2))
            name = hit.group(1)
            if value != 0 and not CONFIG_WORDS.search(name) and name.upper() != name:
                findings.append((number, "ERROR", "CONST-RESULT",
                                 "'%s' is set to the fixed number %s" % (name, hit.group(2))))
        stripped = line.strip()
        if stripped.startswith(("//", "#", "/*", "*")) and FAKE_MARKER.search(stripped):
            findings.append((number, "WARN", "FAKE-MARKER",
                             "comment suggests unfinished or fake work: %s" % stripped[:70]))
    return findings


def _scan_file(path: Path):
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return path, [(1, "ERROR", "UNREADABLE", str(exc))], []
    raw = _scan_python(path, source) if path.suffix == ".py" else _scan_text(source)
    lines = source.splitlines()
    kept, suppressed = [], []
    for item in raw:
        text = lines[item[0] - 1] if 0 < item[0] <= len(lines) else ""
        (suppressed if SUPPRESS in text else kept).append(item)
    return path, kept, suppressed


def _collect(paths):
    files = []
    for raw in paths:
        p = Path(raw)
        if p.is_file():
            files.append(p)
        elif p.is_dir():
            for root, dirs, names in os.walk(p):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                for name in names:
                    candidate = Path(root) / name
                    if candidate.suffix == ".py" or candidate.suffix in TEXT_EXT:
                        files.append(candidate)
    return [f for f in files if not _is_test_file(f)
            and (f.suffix == ".py" or f.suffix in TEXT_EXT)]


def _git_changed() -> list[str] | None:
    def git(repo: Path, *args: str) -> bytes:
        proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                              stdin=subprocess.DEVNULL)
        if proc.returncode:
            raise RuntimeError("git %s in %s failed: %s" % (
                " ".join(args), repo, proc.stderr.decode("utf-8", errors="replace").strip()))
        return proc.stdout

    def entries(output: bytes) -> list[str]:
        return [os.fsdecode(item) for item in output.split(b"\0") if item]

    def collect(repo: Path, prefix: Path, base: str | None) -> list[str]:
        tracked = git(repo, "ls-files", "--stage", "-z")
        submodules = {}
        for entry in entries(tracked):
            metadata, name = entry.split("\t", 1)
            if metadata.split()[0] == "160000":
                submodules[name] = metadata.split()[1]
        diff = (git(repo, "diff", "--name-only", "-z", "--ignore-submodules=none", base)
                if base else git(repo, "ls-files", "-z"))
        names = set(entries(diff))
        names.update(entries(git(repo, "ls-files", "-o", "--exclude-standard", "-z")))
        result = []
        for name in sorted(names):
            relative = prefix / name
            if any(part in SKIP_DIRS for part in relative.parts[:-1]):
                continue
            if name in submodules:
                child = repo / name
                if not (child / ".git").exists():
                    raise RuntimeError("changed submodule is not checked out: %s" % child)
                old = entries(git(repo, "ls-tree", "-z", base, "--", name)) if base else []
                old_sha = old[0].split("\t", 1)[0].split()[2] if old else None
                result.extend(collect(child, relative, old_sha))
            elif (repo / name).is_file():
                result.append(str(relative))
        return result

    try:
        cwd = Path.cwd()
        root = Path(os.fsdecode(git(cwd, "rev-parse", "--show-toplevel")).strip())
        return collect(root, Path(os.path.relpath(root, cwd)), "HEAD")
    except (OSError, RuntimeError) as exc:
        print("ERROR: cannot enumerate changed files: %s" % exc)
        return None


def cmd_scan(args) -> int:
    targets = list(args.paths)
    if args.git_changed:
        changed = _git_changed()
        if changed is None:
            return 2
        targets += changed
    if not targets and not args.git_changed:
        print("ERROR: give paths to scan, or --git-changed")
        return 2
    files = _collect(targets)
    errors = warns = hidden = 0
    suppressed_where = []
    with ThreadPoolExecutor(max_workers=min(16, (os.cpu_count() or 4) * 2)) as pool:
        for path, kept, suppressed in pool.map(_scan_file, files):
            for line, level, code, message in sorted(kept):
                print("%s:%d: [%s] %s - %s" % (path.as_posix(), line, level, code, message))
                if level == "ERROR":
                    errors += 1
                else:
                    warns += 1
            for line, _level, code, _message in suppressed:
                hidden += 1
                suppressed_where.append("%s:%d (%s)" % (path.as_posix(), line, code))
    print("")
    print("scanned %d file(s): %d ERROR, %d WARN, %d suppressed" % (
        len(files), errors, warns, hidden))
    if suppressed_where:
        print("SUPPRESSED findings (an agent must never add these without your approval):")
        for item in suppressed_where:
            print("  - " + item)
    return 1 if (errors or (args.strict and warns)) else 0


# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser(prog="evidence_gate.py", description=__doc__.split("\n")[1])
    parser.add_argument("--dir", default=str(DEFAULT_DIR),
                        help="receipt folder (default: temp/evidence)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run", help="run a command and write a receipt")
    p_run.add_argument("--task", default="", help="text from the Tasks.md line this proves")
    p_run.add_argument("--id", default="", help="optional receipt id")
    p_run.add_argument("--timeout", type=int, default=1800)
    p_run.add_argument("command", nargs=argparse.REMAINDER, help="-- <command ...>")
    p_run.set_defaults(func=cmd_run)

    p_rep = sub.add_parser("report", help="check task lines in Tasks.md against receipts")
    p_rep.add_argument("--tasks", default="Tasks.md")
    p_rep.add_argument("--match", default="", help="only check task lines containing this text")
    p_rep.add_argument("--include-pending", action="store_true",
                       help="also check pending tasks without changing their status")
    p_rep.set_defaults(func=cmd_report)

    p_ver = sub.add_parser("verify", help="check a receipt was not edited")
    p_ver.add_argument("id")
    p_ver.set_defaults(func=cmd_verify)

    p_re = sub.add_parser("rerun", help="run a receipt's command again")
    p_re.add_argument("id")
    p_re.add_argument("--timeout", type=int, default=1800)
    p_re.set_defaults(func=cmd_rerun)

    p_scan = sub.add_parser("scan", help="scan code for fabrication patterns")
    p_scan.add_argument("paths", nargs="*")
    p_scan.add_argument("--git-changed", action="store_true",
                        help="also scan files changed or new in the working tree")
    p_scan.add_argument("--strict", action="store_true", help="treat WARN as failure")
    p_scan.set_defaults(func=cmd_scan)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
