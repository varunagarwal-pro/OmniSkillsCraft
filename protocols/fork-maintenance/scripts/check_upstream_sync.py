#!/usr/bin/env python3
"""Read-only verifier for the upstream-sync process, shared by every repo (Python standard library only).

Optional ledger header lines (each value in backticks) tune it per repo:
  Source extensions: `.py`            file types whose added/removed files count as structural changes
  Structural files: `a/b.py, c/d.kt`  edits to these always require a docs update
  Docs to update: `ARCHITECTURE.md`   extra doc file names that satisfy the docs rule
  Test count pattern: `(\\d+) tests completed`   regex, group 1 = tests run (for non-pytest runners)
  Enforce LF: `yes` or `no`

Run from anywhere inside the git repo. Files are located by name, so folder layout does not matter.

The ratchet (features and security only move forward). Checked on the uncommitted change in every mode except audit/run-tests:
  - a source file was deleted;
  - lines for auth, owner scoping, CSRF/rate limits, encryption/TLS, secrets, input validation, audit logging, safety switches,
    HTTP routes, CLI commands or Android components were removed without at least as many added in the same file;
  - an insecure setting was added (TLS verification off, wildcard CORS, DEBUG on, nosec markers, cleartext traffic ...);
  - a dependency or setting version in a manifest was lowered or the entry removed.
  It also verifies the needles in the divergence map's '## ... Ratchet needles' section on every run: `has:<path>::<needle>` must
  still be true, `absent:<needle>` must still be absent, and a needle that existed at HEAD may not be deleted from the map (changing its path after a move is fine).
  The checks are heuristics; a human can pass --allow-downgrade after reading the finding.

Modes:
  gate       (default) per-commit checks: ledger rows, evidence, local commits, docs/ledger updated, anti-weakening, the no-downgrade
             ratchet (see below), LF.
  plan       gate + every upstream commit in range has a row and none is PENDING.
  done       plan + every row DONE + a valid test receipt + no uncommitted code changes.
  run-tests  run the project's test command itself and write a receipt (needs a clean tree). Agents cannot hand-write a pass.
  audit      print a random sample of DONE rows with commands for a human or a different model to spot-check.

Examples:
  python .agents/protocols/fork-maintenance/scripts/check_upstream_sync.py
  python .agents/protocols/fork-maintenance/scripts/check_upstream_sync.py --mode plan --upstream-ref upstream/main
  python .agents/protocols/fork-maintenance/scripts/check_upstream_sync.py --mode run-tests --cmd "pytest -q"
  python .agents/protocols/fork-maintenance/scripts/check_upstream_sync.py --mode audit --sample 5
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

LEDGER_GLOB = "UPSTREAM_SYNC_LEDGER*.md"
RECEIPT_DIR = Path("temp/test_receipts")
KEYS = ["n", "sha", "purpose", "outcome", "status", "local_commit", "files", "evidence", "docs"]
OUTCOMES = {"PORT", "REIMPLEMENT", "LEARNING", "ALREADY_PRESENT", "NOT_APPLICABLE", "NEEDS_DECISION"}
STATUSES = {"PENDING", "PLANNED", "DONE"}
NEEDS_FILES = {"PORT", "REIMPLEMENT", "LEARNING"}
DOC_NAMES = {"architecture.md", "upstream_divergence_map.md"}
CFG: dict = {"src_ext": {".py"}, "structural": (), "docs": set(DOC_NAMES), "enforce_lf": True, "count_pat": ""}
PROTECTED = ("check_upstream_sync.py", "fork-maintenance/PROTOCOL.md", "fork-maintenance/SKILL.md")
TEXT_SUFFIXES = {".py", ".md", ".json", ".yml", ".yaml", ".ts", ".tsx", ".toml", ".sh", ".txt", ".kt", ".kts", ".java", ".xml", ".gradle", ".properties"}
HEX = re.compile(r"^[0-9a-f]{7,40}$")
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__)/|(^|/)test_[^/]*\.py$|_test\.py$|\.(test|spec)\.[jt]sx?$|/src/(test|androidTest)/|Tests?\.(kt|java)$")
TEST_WEAK = re.compile(r"pytest\.mark\.(skip|xfail)|@(unittest\.)?skip|\bxfail\b|pytest\.skip\(|self\.skipTest|assert\s+True\b|assert\s+1\s*==\s*1|\b(it|test|describe)\.skip\(|\bxit\(|@Ignore\b|@Disabled\b|assertTrue\(\s*true\s*\)")
STUB = re.compile(r"raise\s+NotImplementedError|\bTODO\(|(#|//)\s*(STUB|PLACEHOLDER)\b|\bpass\s*#\s*(stub|todo)", re.I)
ASSERTISH = re.compile(r"\bassert|\bexpect\(")
MAP_GLOB = "UPSTREAM_DIVERGENCE_MAP*.md"
COMMENT_START = ("#", "//", "*", "/*", "<!--", '"""', "'''")
RATCHET_SECURITY = {
    "authentication/authorization": r"login_required|requires?_auth|permission_required|has_permission|authenticat|authoriz|@PreAuthorize|\[Authorize|Depends\(\s*\w*(auth|user|token|principal)",
    "owner/tenant scoping": r"owner_user_id|principal_id|tenant_id",
    "CSRF/rate limiting": r"csrf|rate_?limit|throttl",
    "encryption/TLS/signatures": r"encrypt|decrypt|\bhmac\b|signature|check_hostname|SSLContext|CertificatePinner|bcrypt|argon2|pbkdf2",
    "secrets/vault": r"\bvault\b|keyring|get_secret|secret_key",
    "input validation/escaping": r"sanitiz|html\.escape|validate_|\.validate\(",
    "audit logging": r"audit_log|AuditLog|\baudit\(",
    "safety switches": r"kill_switch|circuit_breaker",
}
RATCHET_FEATURE = {
    "HTTP route": r"@(\w+\.)?(get|post|put|delete|patch|route|api_route)\(|@(Get|Post|Put|Delete|Patch|Request)Mapping|\b(router|app)\.(get|post|put|delete|patch)\(\s*[\"'`]/",
    "CLI command": r"@click\.command|@\w+\.command\(|add_parser\(|add_argument\(",
    "Android component": r"<(activity|service|receiver|provider)\b",
}
RATCHET_WEAKEN = re.compile(
    r"verify\s*=\s*False|check_hostname\s*=\s*False|CERT_NONE|_create_unverified_context|rejectUnauthorized\s*:\s*false|"
    r"NODE_TLS_REJECT_UNAUTHORIZED|--insecure|allow_origins\s*=\s*\[\s*[\"']\*|Access-Control-Allow-Origin[\"']?\s*[:,=]\s*[\"']\*|"
    r"\bDEBUG\s*=\s*True|chmod\s+(-R\s+)?777|#\s*nosec|nosemgrep|usesCleartextTraffic\s*=\s*[\"']?true|"
    r"cleartextTrafficPermitted\s*=\s*[\"']?true|TrustAllCerts|android:debuggable\s*=\s*[\"']true", re.I)
RATCHET_SEC_RX = {k: re.compile(v, re.I) for k, v in RATCHET_SECURITY.items()}
RATCHET_FEAT_RX = {k: re.compile(v, re.I) for k, v in RATCHET_FEATURE.items()}
DEP_FILE = re.compile(r"(^|/)(requirements[^/]*\.txt|constraints[^/]*\.txt|package\.json|pyproject\.toml|Cargo\.toml|go\.mod|build\.gradle(\.kts)?|libs\.versions\.toml)$")
DEP_LINE = re.compile(r"^\s*(?:-\s*)?[\"']?(?P<name>[A-Za-z0-9_.@/\-]+)[\"']?(?:\[[^\]]*\])?\s*(?:[:=]\s*[\"']?\s*)?(?:==|>=|~=|<=|\^|~|>|<)?\s*v?(?P<ver>\d+(?:\.\d+)+)")
DEP_GRADLE = re.compile(r"[\"'](?P<name>[\w.\-]+:[\w.\-]+):v?(?P<ver>\d+(?:\.\d+)+)")

FILES: list[str] = []
_UP: dict[str, str | None] = {}


def run(cmd: list[str] | str, timeout: int | None = None, shell: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, shell=shell)


def git(*args: str, repo: str = "", check: bool = True) -> str:
    cmd = ["git", *(["-C", repo] if repo else []), *args]
    r = run(cmd)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed: {r.stderr.strip()}")
    return r.stdout


def resolve_path(p: str) -> str | None:
    p = p.replace("\\", "/").strip("`' ")
    if p and Path(p).exists():
        return p
    hits = [f for f in FILES if f.endswith("/" + p)]
    return hits[0] if hits else None


def split_paths(cell: str) -> list[str]:
    return [p for p in re.split(r"[,\s]+", cell.replace("`", "")) if p and p != "-"]


def parse_ledger(text: str) -> tuple[str, str, str, list[dict[str, str]]]:
    def header(label: str) -> str:
        m = re.search(label + r":\s*`([^`]*)`", text)
        return m.group(1).strip() if m else ""

    rows: list[dict[str, str]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        body = line[1:-1] if line.endswith("|") else line[1:]
        cells = [c.strip() for c in body.split("|")]
        if len(cells) != len(KEYS):
            continue
        row = dict(zip(KEYS, cells))
        sha = row["sha"].lower().strip("`")
        if HEX.match(sha):
            row["sha"] = sha
            rows.append(row)
    return header("Last synced upstream SHA"), header("Upstream repo path"), header("Test command"), rows


def parse_evidence(text: str) -> list[tuple[str, ...]]:
    checks: list[tuple[str, ...]] = []
    for part in text.replace("`", "").split(";"):
        part = part.strip()
        if part.startswith("has:"):
            body = part[4:]
            if "::" in body:
                path, needle = body.split("::", 1)
                checks.append(("has", path.strip(), needle.strip()))
            else:
                checks.append(("bad", part))
        elif part.startswith("absent:"):
            checks.append(("absent", part[7:].strip()))
    return checks


def upstream_diff(sha: str, repo: str) -> str | None:
    if sha not in _UP:
        r = run(["git", *(["-C", repo] if repo else []), "show", "--format=", "-p", sha])
        _UP[sha] = r.stdout if r.returncode == 0 else None
    return _UP[sha]


def find_in_code(needle: str) -> subprocess.CompletedProcess[str]:
    """git grep in tracked files, then also in new files that Git does not know yet (temp/ is scratch, not code)."""
    grep = ["git", "grep", "-F", "-q"]
    r = run([*grep, "-e", needle, "--", ".", ":(exclude)*.md"])
    return r if r.returncode != 1 else run([*grep, "--untracked", "-e", needle, "--", ".", ":(exclude)*.md", ":(exclude)temp/*"])


def verify_evidence(row: dict[str, str], outcome: str, repo: str, errors: list[str]) -> None:
    tag = f"row {row['sha']}"
    checks = parse_evidence(row["evidence"])
    for c in checks:
        if c[0] == "bad":
            errors.append(f"{tag}: malformed evidence '{c[1]}' (use has:<path>::<needle>)")
    good = [c for c in checks if c[0] in {"has", "absent"}]
    if outcome == "ALREADY_PRESENT" and not any(c[0] == "has" for c in good):
        errors.append(f"{tag}: ALREADY_PRESENT needs evidence 'has:<local path>::<needle from the upstream diff>'")
    if outcome == "NOT_APPLICABLE" and not any(c[0] == "absent" for c in good):
        errors.append(f"{tag}: NOT_APPLICABLE needs evidence 'absent:<needle from the upstream diff>'")
    if not good:
        return
    diff = upstream_diff(row["sha"], repo)
    if diff is None:
        errors.append(f"{tag}: upstream commit not found (git fetch upstream, or pass --upstream-repo)")
        return
    for c in good:
        needle = c[-1]
        if len(needle) < 6:
            errors.append(f"{tag}: evidence needle too short (6+ chars): '{needle}'")
        elif needle not in diff:
            errors.append(f"{tag}: needle '{needle}' is not in the upstream diff, so it proves nothing about this commit")
        elif c[0] == "has":
            p = resolve_path(c[1])
            if not p:
                errors.append(f"{tag}: evidence file does not exist: {c[1]}")
            elif needle not in Path(p).read_text(encoding="utf-8", errors="replace"):
                errors.append(f"{tag}: '{needle}' not found in {p}")
        else:
            r = find_in_code(needle)
            if r.returncode == 0:
                errors.append(f"{tag}: claimed absent, but '{needle}' exists in local code")
            elif r.returncode > 1:
                errors.append(f"{tag}: git grep failed: {r.stderr.strip()}")


def verify_local_commit(row: dict[str, str], errors: list[str]) -> None:
    tag = f"row {row['sha']}"
    c = row["local_commit"].lower().strip("` ")
    if not HEX.match(c):
        errors.append(f"{tag}: DONE needs a real local commit SHA in the commit column")
        return
    if run(["git", "cat-file", "-e", f"{c}^{{commit}}"]).returncode != 0:
        errors.append(f"{tag}: local commit {c} does not exist")
        return
    if row["sha"][:7] not in git("log", "-1", "--format=%B", c).lower():
        errors.append(f"{tag}: local commit message does not mention upstream {row['sha'][:7]}")
    changed = git("show", "--name-only", "--format=", c).splitlines()
    for p in split_paths(row["files"]):
        pn = p.replace("\\", "/")
        if not any(f == pn or f.endswith("/" + pn) for f in changed):
            errors.append(f"{tag}: {p} was not changed in local commit {c[:7]}")


def check_rows(rows: list[dict[str, str]], repo: str, errors: list[str]) -> None:
    for row in rows:
        tag = f"row {row['sha']}"
        outcome, status = row["outcome"].upper(), row["status"].upper()
        if status not in STATUSES:
            errors.append(f"{tag}: invalid Status '{row['status']}'")
            continue
        if status == "PENDING":
            continue
        if outcome not in OUTCOMES:
            errors.append(f"{tag}: invalid Outcome '{row['outcome']}'")
            continue
        if len(row["purpose"]) < 10:
            errors.append(f"{tag}: Purpose missing or too short")
        verify_evidence(row, outcome, repo, errors)
        if status != "DONE":
            continue
        if outcome == "NEEDS_DECISION":
            errors.append(f"{tag}: NEEDS_DECISION cannot be DONE")
        if outcome in NEEDS_FILES:
            paths = split_paths(row["files"])
            if not paths:
                errors.append(f"{tag}: DONE {outcome} lists no local files")
            for p in paths:
                if not resolve_path(p):
                    errors.append(f"{tag}: listed file does not exist: {p}")
            verify_local_commit(row, errors)
        docs = row["docs"].strip()
        if not docs or docs == "-":
            errors.append(f"{tag}: DONE but Docs column empty (path, or 'none: reason')")
        elif docs.lower().startswith("none:"):
            if len(docs) < 14:
                errors.append(f"{tag}: 'none:' needs a real reason")
        else:
            for p in split_paths(docs):
                if not resolve_path(p):
                    errors.append(f"{tag}: docs file does not exist: {p}")


def check_ledger_history(ledger_rel: str, rows: list[dict[str, str]], errors: list[str]) -> None:
    r = run(["git", "show", f"HEAD:{ledger_rel}"])
    if r.returncode != 0:
        return
    old = parse_ledger(r.stdout)[3]
    now = {x["sha"]: x for x in rows}
    for o in old:
        if o["status"].upper() != "DONE":
            continue
        n = now.get(o["sha"])
        if n is None:
            errors.append(f"row {o['sha']}: committed DONE row was deleted (--allow-ledger-edit is human-only)")
        elif (n["status"].upper(), n["outcome"].upper(), n["local_commit"].lower()) != ("DONE", o["outcome"].upper(), o["local_commit"].lower()):
            errors.append(f"row {o['sha']}: committed DONE row was altered (--allow-ledger-edit is human-only)")


def changed_files() -> tuple[dict[str, str], set[str]]:
    changes: dict[str, str] = {}
    untracked: set[str] = set()
    if run(["git", "rev-parse", "--verify", "HEAD"]).returncode == 0:
        for line in git("diff", "--name-status", "HEAD").splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                changes[parts[-1].replace("\\", "/")] = parts[0][0]
    for p in git("ls-files", "--others", "--exclude-standard").splitlines():
        p = p.replace("\\", "/")
        changes[p] = "A"
        untracked.add(p)
    return changes, untracked


def diff_lines(changes: dict[str, str], untracked: set[str]) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    added: list[tuple[str, str]] = []
    removed: list[tuple[str, str]] = []
    cur_new = cur_old = ""
    if run(["git", "rev-parse", "--verify", "HEAD"]).returncode == 0:
        for line in git("diff", "HEAD", "-U0").splitlines():
            if line.startswith("+++ "):
                cur_new = line[6:] if line.startswith("+++ b/") else ""
            elif line.startswith("--- "):
                cur_old = line[6:] if line.startswith("--- a/") else ""
            elif line.startswith("+") and cur_new:
                added.append((cur_new, line[1:]))
            elif line.startswith("-") and cur_old:
                removed.append((cur_new or cur_old, line[1:]))
    for p in untracked:
        path = Path(p)
        if path.suffix.lower() in TEXT_SUFFIXES and path.is_file():
            for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
                added.append((p, ln))
    return added, removed


def dep_versions(lines: list[str]) -> dict[str, tuple[int, ...]]:
    out: dict[str, tuple[int, ...]] = {}
    for line in lines:
        m = DEP_GRADLE.search(line) or DEP_LINE.match(line)
        if m and m.group("name").lower() != "version":
            ver = tuple(int(x) for x in m.group("ver").split("."))
            out[m.group("name").lower()] = max(ver, out.get(m.group("name").lower(), ()))
    return out


def check_ratchet(changes: dict[str, str], added: list[tuple[str, str]], removed: list[tuple[str, str]], skip, errors: list[str]) -> None:
    """Features and security only move forward: flag deletions, removed controls, added insecure settings, lowered versions."""
    moved_to = {Path(p).name for p, s in changes.items() if s in {"A", "R"}}
    for p, s in changes.items():
        if s == "D" and Path(p).suffix.lower() in CFG["src_ext"] and not skip(p) and Path(p).name not in moved_to:
            errors.append(f"ratchet: source file deleted: {p} (relocate it and cite the new path, or mark the row NEEDS_DECISION; --allow-downgrade is human-only)")
    code = lambda l: l.strip() and not l.strip().startswith(COMMENT_START)
    files = {f for f, _ in added + removed if not skip(f)}
    for f in sorted(files):
        add = [l for g, l in added if g == f and code(l)]
        rem = [l for g, l in removed if g == f and code(l)]
        for label, rx in {**RATCHET_SEC_RX, **RATCHET_FEAT_RX}.items():
            a, r = sum(bool(rx.search(l)) for l in add), sum(bool(rx.search(l)) for l in rem)
            if r > a:
                errors.append(f"ratchet: {label} lines removed in {f}: {r} removed vs {a} added (relocate or strengthen, or mark NEEDS_DECISION)")
        for l in add:
            if RATCHET_WEAKEN.search(l):
                errors.append(f"ratchet: insecure setting added in {f}: {l.strip()[:70]}")
    manifests: dict[str, tuple[list[str], list[str]]] = {}
    for f, l in removed:
        if DEP_FILE.search(f):
            manifests.setdefault(f, ([], []))[0].append(l)
    for f, l in added:
        if DEP_FILE.search(f):
            manifests.setdefault(f, ([], []))[1].append(l)
    for f, (old, new) in manifests.items():
        o, n = dep_versions(old), dep_versions(new)
        for name, v in o.items():
            if name not in n:
                errors.append(f"ratchet: dependency/setting removed in {f}: {name} {'.'.join(map(str, v))}")
            elif n[name] < v:
                errors.append(f"ratchet: version lowered in {f}: {name} {'.'.join(map(str, v))} -> {'.'.join(map(str, n[name]))}")


def parse_needles(text: str) -> list[tuple[str, ...]]:
    out: list[tuple[str, ...]] = []
    on = False
    for line in text.splitlines():
        if line.startswith("## "):
            on = "ratchet" in line.lower()
            continue
        if not on:
            continue
        s = line.strip().lstrip("-*").strip().replace("`", "")
        if s.startswith("has:") and "::" in s:
            path, needle = s[4:].split("::", 1)
            out.append(("has", path.strip(), needle.strip()))
        elif s.startswith("absent:"):
            out.append(("absent", s[7:].strip()))
    return out


def check_ratchet_needles(args: argparse.Namespace, errors: list[str]) -> int:
    total = 0
    for m in [f for f in FILES if fnmatch.fnmatch(Path(f).name, MAP_GLOB) and Path(f).is_file()]:
        now = parse_needles(Path(m).read_text(encoding="utf-8", errors="replace"))
        total += len(now)
        for c in now:
            needle = c[-1]
            if len(needle) < 6:
                errors.append(f"ratchet needle too short (6+ chars) in {m}: '{needle}'")
            elif c[0] == "has":
                p = resolve_path(c[1])
                if not p:
                    errors.append(f"ratchet: protected file is gone: {c[1]} (needle '{needle}')")
                elif needle not in Path(p).read_text(encoding="utf-8", errors="replace"):
                    errors.append(f"ratchet: '{needle}' no longer found in {p}")
            else:
                r = find_in_code(needle)
                if r.returncode == 0:
                    errors.append(f"ratchet: forbidden '{needle}' now exists in local code")
                elif r.returncode > 1:
                    errors.append(f"ratchet: git grep failed: {r.stderr.strip()}")
        if not args.allow_downgrade:
            old = run(["git", "show", f"HEAD:{m}"])
            if old.returncode == 0:
                kept = {(c[0], c[-1]) for c in now}
                for c in parse_needles(old.stdout):
                    if (c[0], c[-1]) not in kept:
                        errors.append(f"ratchet needle removed from {m}: {' :: '.join(c[1:] if c[0] == 'has' else c)} (--allow-downgrade is human-only)")
    return total


def check_diff(ledger_rel: str, mode: str, args: argparse.Namespace, errors: list[str]) -> None:
    changes, untracked = changed_files()
    if mode == "done":
        code = [p for p in changes if Path(p).suffix.lower() != ".md" and not p.startswith("temp/")]
        if code:
            errors.append(f"uncommitted code changes (commit them, then re-run): {', '.join(code[:5])}")
    if not changes:
        return
    if not args.allow_protected:
        for p in changes:
            if any(p.endswith(s) for s in PROTECTED):
                errors.append(f"protected file modified: {p} (only the human may change the checker or the skill)")
    exempt = lambda p: Path(p).suffix.lower() == ".md" or any(p.endswith(s) for s in PROTECTED) or p.startswith(("temp/", ".agents/", ".github/"))
    source = [p for p in changes if not exempt(p)]
    if source and ledger_rel not in changes:
        errors.append(f"{len(source)} source file(s) changed but {ledger_rel} was not updated (e.g. {source[0]})")
    structural = [
        p for p, s in changes.items()
        if any(p == x or p.endswith("/" + x) for x in CFG["structural"])
        or (Path(p).suffix.lower() in CFG["src_ext"] and s in {"A", "D", "R"} and not TEST_FILE.search(p) and not exempt(p))
    ]
    if structural and not any(Path(p).name.lower() in CFG["docs"] for p in changes):
        errors.append("structural change without updating ARCHITECTURE.md or UPSTREAM_DIVERGENCE_MAP.md: " + ", ".join(structural[:5]))
    for p, s in changes.items():
        path = Path(p)
        if CFG["enforce_lf"] and s != "D" and path.suffix.lower() in TEXT_SUFFIXES and path.is_file() and b"\r\n" in path.read_bytes():
            errors.append(f"CRLF line endings (must be LF): {p}")
    added, removed = diff_lines(changes, untracked)
    hits = [f"{f}: {l.strip()[:70]}" for f, l in added if not exempt(f) and (STUB.search(l) or (TEST_FILE.search(f) and TEST_WEAK.search(l)))]
    for h in hits[:10]:
        errors.append(f"stub/skip/placeholder added: {h}")
    if not args.allow_downgrade:
        check_ratchet(changes, added, removed, lambda f: exempt(f) or bool(TEST_FILE.search(f)), errors)
    if not args.allow_weakening:
        per: dict[str, int] = {}
        for f, l in added:
            if TEST_FILE.search(f) and ASSERTISH.search(l):
                per[f] = per.get(f, 0) + 1
        for f, l in removed:
            if TEST_FILE.search(f) and ASSERTISH.search(l):
                per[f] = per.get(f, 0) - 1
        for f, net in per.items():
            if net < 0:
                errors.append(f"test weakened: {f} has {-net} fewer assertion(s) than before (--allow-weakening is human-only)")


def check_coverage(last: str, ref: str, rows: list[dict[str, str]], since: str, repo: str, mode: str, errors: list[str]) -> None:
    base = since or last
    if not base or base.upper() == "UNSET":
        errors.append("Last synced upstream SHA is UNSET; set it in the ledger or pass --since <sha>")
        return
    shas = git("rev-list", "--reverse", f"{base}..{ref}", repo=repo).split()
    by_short = {r["sha"][:7]: r for r in rows}
    for sha in shas:
        row = by_short.get(sha[:7])
        if row is None:
            errors.append(f"upstream commit {sha[:7]} has no ledger row (skipped?)")
        elif row["status"].upper() == "PENDING":
            errors.append(f"upstream commit {sha[:7]} is still PENDING")
        elif mode == "done" and row["status"].upper() != "DONE":
            errors.append(f"upstream commit {sha[:7]} is not DONE")
    print(f"upstream commits in range: {len(shas)}; ledger rows: {len(rows)}")


def dirty_lines() -> list[str]:
    return [l for l in git("status", "--porcelain").splitlines() if "temp/" not in l]


def run_tests(cmd: str, timeout: int) -> int:
    if not cmd or cmd.upper() == "UNSET":
        print("FAIL: no test command. Set 'Test command:' in the ledger header or pass --cmd.")
        return 1
    dirty = dirty_lines()
    if dirty:
        print("FAIL: working tree not clean. Commit first so the receipt is tied to a commit:")
        for l in dirty[:8]:
            print("  " + l)
        return 1
    head = git("rev-parse", "HEAD").strip()
    try:
        r = run(cmd, timeout=timeout, shell=True)
    except subprocess.TimeoutExpired:
        print(f"FAIL: test command exceeded {timeout}s")
        return 1
    output = (r.stdout or "") + "\n" + (r.stderr or "")
    counts = {}
    for key, pat in {"passed": r"(\d+) passed", "failed": r"(\d+) failed", "errors": r"(\d+) errors?", "skipped": r"(\d+) skipped"}.items():
        m = re.search(pat, output)
        counts[key] = int(m.group(1)) if m else 0
    if CFG["count_pat"]:
        m = re.search(CFG["count_pat"], output)
        counts["passed"] = max(int(m.group(1)) - counts["failed"] - counts["errors"], 0) if m else 0
    elif not counts["passed"] and r.returncode == 0:
        m = re.search(r"Ran (\d+) tests?", output)
        counts["passed"] = int(m.group(1)) if m else 0
    RECEIPT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    log = RECEIPT_DIR / f"{stamp}.log"
    log.write_text(output, encoding="utf-8", newline="\n")
    receipt = {
        "head": head, "cmd": cmd, "exit_code": r.returncode, "log": log.as_posix(),
        "log_sha256": hashlib.sha256(output.encode("utf-8")).hexdigest(), "counts": counts,
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    (RECEIPT_DIR / f"{stamp}.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(output.strip().splitlines()[-25:]))
    print(f"\nreceipt: {RECEIPT_DIR / (stamp + '.json')}  exit={r.returncode}  counts={counts}")
    if r.returncode != 0 or counts["passed"] < 1 or counts["failed"] or counts["errors"]:
        print("FAIL: tests did not pass (or zero tests were collected)")
        return 1
    print("PASS: tests passed; receipt written")
    return 0


def verify_receipt(errors: list[str]) -> None:
    files = sorted(RECEIPT_DIR.glob("*.json"))
    if not files:
        errors.append("no test receipt; run this checker with --mode run-tests")
        return
    rec = json.loads(files[-1].read_text(encoding="utf-8"))
    log = Path(rec.get("log", ""))
    if not log.is_file():
        errors.append("test receipt log file is missing")
    elif hashlib.sha256(log.read_text(encoding="utf-8").encode("utf-8")).hexdigest() != rec.get("log_sha256"):
        errors.append("test receipt log was modified after the run")
    c = rec.get("counts", {})
    if rec.get("exit_code") != 0 or c.get("passed", 0) < 1 or c.get("failed", 0) or c.get("errors", 0):
        errors.append(f"latest test receipt is not a pass: exit={rec.get('exit_code')} counts={c}")
    head = rec.get("head", "")
    if run(["git", "cat-file", "-e", f"{head}^{{commit}}"]).returncode != 0:
        errors.append("test receipt refers to an unknown commit")
    elif head != git("rev-parse", "HEAD").strip():
        later = [p for p in git("diff", "--name-only", f"{head}..HEAD").splitlines() if not p.endswith(".md")]
        if later:
            errors.append(f"code changed after the tests ran (re-run tests): {', '.join(later[:5])}")


def audit(rows: list[dict[str, str]], sample: int, repo: str, seed: int | None) -> None:
    done = [r for r in rows if r["status"].upper() == "DONE"]
    pick = random.Random(seed).sample(done, min(sample, len(done)))
    print(f"AUDIT SAMPLE: {len(pick)} of {len(done)} DONE rows. Check each yourself, or give this list to a different model.")
    prefix = f"-C {repo} " if repo else ""
    for r in pick:
        print(f"\n[{r['sha'][:7]}] {r['outcome']}: {r['purpose']}")
        print(f"  claimed local commit: {r['local_commit']}   files: {r['files']}")
        print(f"  evidence: {r['evidence']}")
        print(f"  upstream : git {prefix}show --stat {r['sha']}")
        print(f"  ours     : git show --stat {r['local_commit']}")


def apply_headers(text: str) -> None:
    def h(label: str) -> str:
        m = re.search(label + r":\s*`([^`]*)`", text)
        return m.group(1).strip() if m else ""

    skip = {"", "NONE", "UNSET"}
    exts = h("Source extensions")
    if exts.upper() not in skip:
        CFG["src_ext"] = {("." + e.strip().lstrip(".")).lower() for e in exts.split(",") if e.strip()}
    structural = h("Structural files")
    if structural.upper() not in skip:
        CFG["structural"] = tuple(x.strip().replace("\\", "/") for x in structural.split(",") if x.strip())
    docs = h("Docs to update")
    if docs.upper() not in skip:
        CFG["docs"] |= {x.strip().lower() for x in docs.split(",") if x.strip()}
    if h("Enforce LF").lower() in {"no", "false"}:
        CFG["enforce_lf"] = False
    pat = h("Test count pattern")
    CFG["count_pat"] = "" if pat.upper() in skip else pat


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["gate", "plan", "done", "run-tests", "audit"], default="gate")
    ap.add_argument("--ledger", default="")
    ap.add_argument("--upstream-ref", default="")
    ap.add_argument("--upstream-repo", default="", help="path of a separate clone of the upstream project, if upstream is not a remote of this repo")
    ap.add_argument("--since", default="")
    ap.add_argument("--cmd", default="")
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--sample", type=int, default=5)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--no-diff", action="store_true", help="HUMAN ONLY")
    ap.add_argument("--allow-protected", action="store_true", help="HUMAN ONLY")
    ap.add_argument("--allow-ledger-edit", action="store_true", help="HUMAN ONLY")
    ap.add_argument("--allow-weakening", action="store_true", help="HUMAN ONLY")
    ap.add_argument("--allow-downgrade", action="store_true", help="HUMAN ONLY")
    ap.add_argument("--skip-test-receipt", action="store_true", help="HUMAN ONLY")
    args = ap.parse_args()

    top = run(["git", "rev-parse", "--show-toplevel"])
    if top.returncode != 0:
        print("FAIL: not inside a git repository")
        return 1
    os.chdir(top.stdout.strip())
    FILES[:] = git("ls-files", "--cached", "--others", "--exclude-standard").splitlines()

    ledger_rel = args.ledger.replace("\\", "/")
    if not ledger_rel:
        hits = [f for f in FILES if fnmatch.fnmatch(Path(f).name, LEDGER_GLOB)]
        if len(hits) != 1:
            print(f"FAIL: expected exactly one {LEDGER_GLOB}, found {len(hits)}: {hits}. Use --ledger <path>.")
            return 1
        ledger_rel = hits[0]
    if not Path(ledger_rel).is_file():
        print(f"FAIL: ledger not found: {ledger_rel}")
        return 1
    ledger_text = Path(ledger_rel).read_text(encoding="utf-8")
    apply_headers(ledger_text)
    last, hdr_repo, hdr_cmd, rows = parse_ledger(ledger_text)
    repo = args.upstream_repo or (hdr_repo if hdr_repo.upper() not in {"", "UNSET", "NONE"} else "")

    if args.mode == "run-tests":
        return run_tests(args.cmd or hdr_cmd, args.timeout)
    if args.mode == "audit":
        audit(rows, args.sample, repo, args.seed)
        return 0

    errors: list[str] = []
    if not last:
        errors.append("ledger header 'Last synced upstream SHA: `...`' not found")
    check_rows(rows, repo, errors)
    if not args.allow_ledger_edit:
        check_ledger_history(ledger_rel, rows, errors)
    if args.mode in {"plan", "done"}:
        if not args.upstream_ref:
            errors.append("--upstream-ref is required for plan/done modes")
        else:
            check_coverage(last, args.upstream_ref, rows, args.since, repo, args.mode, errors)
    if args.mode == "done" and not args.skip_test_receipt:
        verify_receipt(errors)
    needles = check_ratchet_needles(args, errors)
    if needles == 0 and args.mode in {"plan", "done"}:
        print("note: the divergence map has no ratchet needles; add has:/absent: lines under its Ratchet needles section.")
    if not args.no_diff:
        check_diff(ledger_rel, args.mode, args, errors)

    if errors:
        print(f"FAIL ({len(errors)} problem(s)):")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"PASS: mode={args.mode}, rows={len(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
