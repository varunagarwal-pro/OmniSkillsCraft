#!/usr/bin/env python3
"""Stop and ask before an agent does something that needs the user's approval.

An agent app runs this before every tool call:   python guard.py <claude|copilot|antigravity|codex|gemini>
It reads the call as JSON on standard input and answers in the app's own format. Settings: guards.toml beside this file.

For you, the user, in your own terminal:
    python guard.py allow                            # let the command that was refused last run once (for apps that cannot ask)
    python guard.py log                              # the latest decisions
    python guard.py try "git push"                   # what would the guard say? (--powershell for PowerShell)

Git can run it too (guards/pre-commit), so that no key or credential file is committed, whoever makes the commit.

shell.py reads the command line; the rules are here. It stops mistakes and forgotten rules, not somebody who tries to
get around it. If it fails or takes too long, it asks (or refuses) instead of letting the call through.
"""
import glob, hashlib, json, os, re, subprocess, sys, tempfile, threading, time, tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shell  # noqa: E402

ROOT = HERE.parent.parent                       # <project>/.agents/guards/guard.py
STATE = HERE / "state"
CAN_ASK = {"claude", "copilot", "antigravity"}  # the others can only refuse
SECONDS = 10                                    # apps give up after 30, and some then continue
LONGEST = 300_000                               # characters of a command

TOKENS = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----\s+[A-Za-z0-9+/]{40}|\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9_-]{32,}"
                    r"|AIza[A-Za-z0-9_-]{35}|xox[abprs]-[A-Za-z0-9-]{20,}|npm_[A-Za-z0-9]{36}|\d{9,10}:AA[A-Za-z0-9_-]{33})\b")
HIDE = [(re.compile(p, re.I), r) for p, r in (
    (r"\b(bearer|basic)\s+[^\s\"']+", r"\1 <HIDDEN>"),
    (r"([\w-]*(?:passw|pwd|token|secret|api[_-]?key|credential)[\w-]*[\"']?\s*[=:]\s*)(\"[^\"\n]*\"|'[^'\n]*'|[^\s\"']+)", r"\1<HIDDEN>"),
    (r"(--password[= ]\s*)[^\s\"']+", r"\1<HIDDEN>"), (r"(://[^\s:/@]+:)[^\s@/]+@", r"\1<HIDDEN>@"),
    (r"(\bcurl\b[^\n;|&]{0,300}?\s(?:-u|--user)[= ]?\s*[\"']?[^\s:\"']+:)[^\s\"']+", r"\1<HIDDEN>"),
    (r"(\b(?:mysql|mysqldump|mariadb|sshpass|redis-cli)\b[^\n;|&]{0,300}?\s-[pa]\s?)[^\s\"']+", r"\1<HIDDEN>"))]
SHELL_TOOLS = {"bash", "powershell", "shell", "run_command", "run_shell_command", "run_in_terminal", "local_shell", "exec", "terminal"}


def real_tokens(text):
    """Keys that look real. Examples such as sk-your-key-here or AKIA...EXAMPLE are not."""
    return [m[0] for m in TOKENS.finditer(text) if not re.search(r"(?i)example|your|placeholder|dummy|fake|test|x{5}|0{6}|1234567", m[0]) and len(set(m[0][4:].lower())) > 7]


# ---------------------------------------------------------------- reading a call

def flat(value, out, key=""):
    """Every (key, text) of the tool's input, however the app nests it."""
    if isinstance(value, dict):
        for k, v in value.items():
            flat(v, out, str(k))
    elif isinstance(value, list):
        if key.lower() in ("command", "cmd", "argv") and all(isinstance(x, str) for x in value):
            out.append((key, " ".join(value)))
        else:
            for v in value:
                flat(v, out, key)
    elif isinstance(value, str):
        out.append((key, value))


class Call:
    def __init__(self, data):
        inner = data.get("toolCall") if isinstance(data.get("toolCall"), dict) else {}
        self.event = str(data.get("hook_event_name") or data.get("hookEventName") or "PreToolUse")
        self.name = next((x for x in (data.get("tool_name"), data.get("toolName"), inner.get("name")) if x is not None), "")
        if not self.name or not isinstance(self.name, str):
            raise ValueError("the app sent no tool name")
        args = next((x for x in (data.get("tool_input"), data.get("toolArgs"), inner.get("args")) if x is not None), {})
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except ValueError:
                args = {"command" if self.name.lower() in SHELL_TOOLS else "input": args}
        self.args = args if isinstance(args, dict) else {"value": args}
        self.cwd = Path(str(data.get("cwd") or self.args.get("Cwd") or ROOT))
        self.id = str(data.get("tool_use_id") or data.get("toolCallId") or inner.get("id") or "")
        pairs = []
        flat(self.args, pairs)
        low = [(k.lower().replace("_", ""), v) for k, v in pairs]
        command = "\n".join(v for k, v in low if k in ("command", "cmd", "commandline", "script", "argv"))
        shell_tool = self.name.lower() in SHELL_TOOLS or self.name.lower().endswith(("__exec", "__bash", "__run_command", "__execute_command"))
        if shell_tool and not command:
            raise ValueError("the app sent a shell call without its command")
        self.command = command if shell_tool or command and not re.search(r"(?i)read|view|grep|glob|search|list", self.name) else ""
        self.powershell = "powershell" in self.name.lower() or os.name == "nt" and self.name.lower() in ("run_command", "run_in_terminal", "run_shell_command")
        names = ("filepath", "path", "notebookpath", "absolutepath", "targetfile", "file", "filename", "uri", "newpath", "oldpath", "destination", "source", "glob", "include")
        self.paths = [] if self.command else [v for k, v in low if k in names and "\n" not in v and len(v) < 1000]
        self.text = "\n".join(v for k, v in low if k in ("content", "contents", "newstring", "newstr", "newtext", "newsource", "filetext", "codecontent", "replacementcontent", "replacement", "input", "patch"))
        self.paths += re.findall(r"(?m)^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$", self.text)
        self.writes = not self.command and bool(re.search(r"(?i)write|edit|create|replace|patch|insert|delete|rename|move", self.name))
        self.steps, self.scripts = [], []
        if self.command:
            if len(self.command) > LONGEST:
                raise ValueError("the command is too long to check")
            self.steps, self.scripts = shell.read(self.command, self.powershell, self.full("."))

    def full(self, path, cwd=None):
        path = os.path.expandvars(os.path.expanduser(shell.drive(shell.slashes(path.strip().strip("\"'"), self.powershell), self.powershell)))
        return Path(os.path.normpath((cwd or self.cwd) / path))


def resolved_path(path):
    """Follow local links without probing network paths."""
    try:
        return path if str(path).startswith(("\\\\", "//")) else path.resolve()
    except (OSError, RuntimeError):
        return path


def project_name(path):
    for base in (ROOT, Path(os.path.normcase(ROOT))):
        try:
            return path.relative_to(base).as_posix()
        except ValueError:
            continue
    return path.as_posix()


def names_of(path):
    """The path as typed and after following links, relative to the project where possible."""
    return list(dict.fromkeys(project_name(p) for p in (path, resolved_path(path))))


def matches(path, patterns, *, follow=True):
    names = [n.lower() for n in (names_of(path) if follow else [project_name(path)])]
    for pattern in patterns:
        home = pattern.startswith("~")
        pattern = Path(os.path.expanduser(pattern)).as_posix().lower() if home else pattern.lower()
        rx = re.escape(pattern).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*").replace(r"\*", "[^/]*").replace(r"\?", "[^/]")
        if any(re.fullmatch(rx, n) or pattern.endswith("/**") and re.fullmatch(rx.removesuffix("/.*"), n)
               for n in ([path.as_posix().lower()] if home else names)):
            return True
    return False


def protected_rule(path, cfg):
    """An exception to one path identity cannot exempt another identity."""
    return any(matches(candidate, cfg["files"], follow=False)
               and not matches(candidate, cfg.get("except", []), follow=False)
               for candidate in dict.fromkeys((path, resolved_path(path))))


class Files:
    """The files that a word of a command can mean: the word as typed, without escapes, and what its wildcards find."""
    def __init__(self, call):
        self.call = call

    def of(self, word, cwd):
        texts = {word.text, word.raw} if hasattr(word, "text") else {word}
        texts = {shell.slashes(t, self.call.powershell or getattr(word, "ps", False)) for t in texts}
        out = []
        for t in texts:
            if not t or len(t) > 1000 or "\n" in t:
                continue
            f = self.call.full(t, cwd)
            out.append(f)
            if "*" in t or "?" in t:
                hidden_too = re.split(r"[\\/]", t)[-1].startswith(".")            # as in a shell, * does not find .env
                out += [Path(x) for x in glob.glob(str(f), include_hidden=hidden_too)[:500]]
                if bare := re.split(r"[\\/]", t)[-1].replace("*", "").replace("?", ""):
                    out.append(f.with_name(bare))
        return out


def options(args, takes=""):
    """(options, values, words): 'takes' lists the options that need a value."""
    takes, opts, values, words, i = set(takes.split()), [], {}, [], 0
    while i < len(args):
        a = args[i]
        if a == "--":
            words += args[i + 1:]
            break
        if a.startswith("-") and len(a) > 1:
            key, eq, value = a.partition("=")
            opts.append(key)
            if eq:
                values.setdefault(key, []).append(value)
            elif key in takes and i + 1 < len(args):
                i += 1
                values.setdefault(key, []).append(args[i])
        else:
            words.append(a)
        i += 1
    return opts, values, words


def short(opts, letter):
    return any(re.fullmatch(r"-[A-Za-z]*" + letter + r"[A-Za-z]*", o) for o in opts)


# ---------------------------------------------------------------- the guards. Each yields (refuse?, reason)

def git_call(step, call):
    """(subcommand, arguments, folder), after git's own options."""
    args, cwd, i = step.args, step.cwd, 0
    while i < len(args) and args[i].startswith("-"):
        a = args[i]
        if a == "-c" and i + 1 < len(args) and args[i + 1].lower().startswith("alias."):
            return "alias", args, cwd
        if a == "-C" and i + 1 < len(args):
            cwd = call.full(args[i + 1], cwd)
        i += 2 if a in ("-c", "-C", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env") else 1
    return (args[i].lower(), args[i + 1:], cwd) if i < len(args) else ("", [], cwd)


def git_question(sub, args, cwd, call):
    """None, or (refuse?, what it does)."""
    opts, values, words = options(args, "-m -F -C -c --message --file --author --date -o --push-option --repo --sort --format -t --strategy -s -X --onto -b --branch")
    if "--help" in opts or "-h" in opts:
        return None
    dry = "--dry-run" in opts or sub in ("push", "clean", "add", "rm", "mv") and short(opts, "n")
    if sub == "alias":
        return False, "defines a Git alias, which hides the real command"
    if sub == "push" and ("--force" in opts or short(opts, "f") or "--mirror" in opts or any(re.match(r"\+\S", w) for w in words)):
        return None if dry else (True, "")
    if sub in ("commit", "push", "reset", "rebase", "merge", "cherry-pick", "revert", "am", "pull", "clean", "filter-branch", "filter-repo", "update-ref", "replace", "rm", "mv", "apply"):
        if dry or sub == "apply" and {"--check", "--stat", "--numstat", "--summary"} & set(opts):
            return None
        return False, {"push": "sends commits to the server", "commit": "writes to the Git history", "pull": "merges or rebases remote work into this branch",
                       "clean": "deletes files that Git does not know", "apply": "changes files"}.get(sub, "changes the Git history, the index or files")
    if sub == "branch" and (short(opts, "[dDmMfC]") or {"--delete", "--move", "--force", "--copy"} & set(opts)):
        return False, "deletes, renames or moves a branch"
    if sub == "tag" and (short(opts, "[dfasm]") or {"--delete", "--force", "--annotate", "--sign"} & set(opts) or words and not (short(opts, "[ln]") or {"--list", "--contains", "--no-contains", "--merged", "--no-merged", "--points-at", "--sort", "--verify", "-v"} & set(opts))):
        return False, "creates, changes or deletes a tag"
    if sub == "stash" and words[:1] and words[0] in ("drop", "clear", "pop"):
        return False, "removes stashed work"
    if sub in ("subtree", "lfs") and words[:1] and words[0] in ("push", "pull", "merge", "add", "migrate"):
        return False, "sends or rewrites commits"
    if sub == "checkout" and not (short(opts, "b") or "--orphan" in opts):
        if short(opts, "f") or "--force" in opts or short(opts, "B") or "--" in args or "--ours" in opts or "--theirs" in opts or any("*" in w or call.full(w, cwd).exists() for w in words):
            return False, "discards changes in files"
    if sub == "switch" and (short(opts, "[fC]") or {"--force", "--discard-changes", "--force-create"} & set(opts)):
        return False, "discards changes in files"
    if sub == "restore" and (not ("--staged" in opts or short(opts, "S")) or "--worktree" in opts or short(opts, "W")):
        return False, "discards changes in files"
    if sub in ("add", "stage") and not dry and (short(opts, "[Au]") or {"--all", "--update"} & set(opts) or any(w in (".", "./", ":/", "*", "..", ":") for w in words)):
        return False, "stages every file, also ones that do not belong to the task"
    if sub == "fetch" and ("--force" in opts or short(opts, "f") or any(w.startswith("+") or ":" in w and "//" not in w and "@" not in w for w in words[1:])):
        return False, "moves local branches"
    if sub == "config" and words and (len(words) > 1 or {"--unset", "--unset-all", "--remove-section"} & set(opts)) and words[0] not in ("get", "list") and re.match(r"(?i)(?:set\s*)?(core\.hookspath|alias\.|credential|remote\.|url\.|core\.sshcommand|safe\.)", " ".join(words).removeprefix("set ")):
        return False, "changes a setting that protects the repository or its access"
    first = words[0] if words else ""
    if (sub, first) in {("worktree", "remove"), ("submodule", "deinit"), ("reflog", "expire"), ("reflog", "delete"), ("remote", "add"), ("remote", "remove"), ("remote", "rm"), ("remote", "rename"), ("remote", "set-url")} or sub == "gc" and any(o.startswith("--prune") for o in opts):
        return False, "changes the repository's set-up or removes history"
    return None


GH = {"pr": "create merge close edit comment review ready reopen lock", "issue": "create close edit comment delete reopen transfer lock pin", "release": "create delete edit upload", "gist": "create delete edit rename",
      "repo": "create delete edit sync archive unarchive rename fork set-default", "secret": "set delete remove", "variable": "set delete", "workflow": "run disable enable", "run": "rerun cancel delete",
      "label": "create delete edit clone", "ruleset": "", "cache": "delete", "ssh-key": "add delete", "gpg-key": "add delete", "auth": "login logout token refresh"}


def gh_question(args):
    opts, values, words = options(args, "-R --repo -X --method -f -F --field --raw-field --input -q --jq -t --template -H --header --hostname -b --body --title -B --base")
    if len(words) > 1 and words[1] in GH.get(words[0], "").split():
        return f"changes something on GitHub ({words[0]} {words[1]})"
    if words[:1] == ["api"]:
        fields = [v for k in ("-f", "-F", "--field", "--raw-field") for v in values.get(k, [])]
        method = (values.get("-X", []) + values.get("--method", []) + [next((o[2:] for o in opts if re.match(r"-X\w", o)), "")])[0].upper()
        if "graphql" in words:
            return "changes something on GitHub" if re.search(r"\bmutation\b", " ".join(fields)) or "--input" in values else None
        if method and method != "GET" or not method and (fields or "--input" in values):
            return "may change something on GitHub"
    return None


def guard_git(call, cfg):
    asks = []
    for s in call.steps:
        found = None
        if s.name == "git":
            sub, args, cwd = git_call(s, call)
            found = git_question(sub, args, cwd, call)
            if found and found[0]:
                yield True, "A force push can destroy the work of others. If history must be rewritten, use --force-with-lease; the user is then asked"
                continue
        elif s.name == "gh" and (why := gh_question(s.args)):
            found = False, why
        elif s.name in ("npm", "pnpm", "yarn") and s.args[:1] == ["version"] and len(s.args) > 1 and not {"--no-git-tag-version", "--json"} & set(s.args):
            found = False, "commits and sets a tag"
        if found:
            asks.append(f"{s.source[:120]} ({found[1]})")
    if asks:
        yield False, "This command needs your approval: " + "; ".join(dict.fromkeys(asks))[:600]
    for text in call.scripts:
        m = re.search(r"[\"']git[\"']\s*,\s*(?:[\"']-C[\"']\s*,[^,\n]+,\s*)?[\"'](commit|push|reset|rebase|merge|clean|filter-branch)\b", text) \
            or re.search(r"(?:system|run|call|Popen|check_\w+|getoutput|exec\w*|spawn\w*|\$)\s*[(`][^\n]{0,80}?\bgit (?:-C \S+ )?(commit|push|reset|rebase|merge|clean|filter-branch)\b", text)
        if m:
            yield False, f"This script runs git {m[1]}"
            return


DELETE = {"rm", "rmdir", "rd", "del", "erase", "ri", "remove-item", "rimraf", "shred", "trash"}
MOVE = {"mv", "move", "mi", "move-item", "ren", "rename-item", "rni", "rename"}
FILESYSTEM_REMOVE = re.compile(
    r"\b(?:(?:File|Dir)\s*(?:\.|::)\s*(?:delete|unlink)|"
    r"FileUtils\s*(?:\.|::)\s*(?:rm(?:_f|_r|_rf)?|remove(?:_file|_dir|_entry(?:_secure)?)?))\b"
    r"(?:[ \t]*\(|[ \t]+(?=[\w'\"]))"
)
INLINE_FILE_CHANGE = re.compile(
    r"write|open\([^)\n]{0,200}[\"'][wax]|unlink|remove|rename|replace\(|copy|move|rmtree|"
    + FILESYSTEM_REMOVE.pattern
)
PS_TAKES = {"-erroraction", "-ea", "-filter", "-include", "-exclude", "-warningaction", "-stream", "-credential", "-encoding", "-itemtype", "-type", "-value"}


POWER_VERBS = {"remove-item", "ri", "move-item", "mi", "copy-item", "cpi", "set-content", "add-content", "out-file", "new-item", "ni", "get-content", "gc", "clear-content"}


def file_words(step):
    """The words of a step that are files, without options and their values."""
    out, skip = [], False
    power = step.name in POWER_VERBS or any(w.text.lower() in ("-recurse", "-force", "-path", "-literalpath") for w in step.words)
    for w in step.words[1:]:
        if m := re.fullmatch(r"-(?:path|literalpath|filepath|destination):(.+)", w.text, re.I):
            out.append(shell.Word(m[1], m[1], ps=w.ps))
        elif skip:
            skip = False
        elif power and "," in w.text and not w.quoted:
            out += [shell.Word(x, x, ps=w.ps) for x in w.text.split(",") if x]
        elif w.text.lower() in PS_TAKES:
            skip = True
        elif not (w.text.startswith("-") and not w.quoted) and not re.fullmatch(r"/[a-zA-Z]", w.text):
            out.append(w)
    return out


def archive_removes_sources(name, args):
    if name not in {"tar", "gtar", "bsdtar"}:
        return False
    opts, _, _ = options(args, "-f --file -C --directory -T --files-from")
    return "--remove-files" in opts


def guard_delete(call, cfg):
    files = Files(call)
    temp = Path(tempfile.gettempdir()).resolve()

    def free(word, cwd, known=True):
        t = word.text
        if t.startswith(("$", "%", "`", "{}")) or t in ("", "/", "~", ".", ".."):
            return False
        if not known and not os.path.isabs(os.path.expanduser(shell.drive(t))):
            return False
        if t.startswith("/dev/null") and ".." not in t:
            return True
        found = files.of(word, cwd)
        if "\\" in word.raw and not (call.powershell or getattr(word, "ps", False)):      # a Windows path typed in Git Bash
            found = files.of(shell.Word(word.raw, word.raw), cwd)
        first = found[0]
        # Whatever this can reach in the project, or around it, is judged by its real place in the project alone:
        # that the project lives under temp, or is reached by another name, frees nothing in it.
        mine = [r for r in map(resolved_path, found) if r == ROOT or ROOT in r.parents or r in ROOT.parents]
        if mine:
            return all(r != ROOT and r not in ROOT.parents and matches(r, cfg.get("free", [])) for r in mine)
        return matches(first, cfg.get("free", [])) or temp in resolved_path(first).parents or t.startswith(("/tmp/", "/var/tmp/")) and ".." not in t
    if call.powershell and re.search(r"(?i)\[(?:System\.)?IO\.(?:File|Directory)\]::(?:Delete|Move)\(|\)\.Delete\(", call.command):
        yield False, "This command deletes or moves files"
        return
    for s in call.steps:
        name, args, words = s.name, s.args, file_words(s)
        if s.from_file:                 # a script of the project handles its own variables
            words = [w for w in words if "$" not in w.text]
            if not words and (name in DELETE or name in MOVE):
                continue
        low = [a.lower() for a in args]
        if archive_removes_sources(name, args):
            yield False, "This archive operation removes its source files"
            return
        if name in DELETE or name == "unlink" and s.piped:      # unlink takes one file, but find and xargs start it for many
            power = name in ("ri", "remove-item") or call.powershell
            many = name in ("rmdir", "rd", "rimraf") or s.piped or "/s" in low or any(re.fullmatch(r"-r|-re\w*(?::\$true)?", a) for a in low) or "--recursive" in low or not power and short(args, "[rR]") or any("*" in w.text or w.text.endswith(("/", "\\")) or w.text == "$()" or w.text.startswith("$") and not w.quoted for w in words)
            risky = [w.text for w in words if not free(w, s.cwd, s.known)]
            if many and (risky or not words) and not {"-whatif", "--help"} & set(low):
                yield False, f"This deletes: {' '.join(risky)[:150] or 'what an earlier command finds'}"
                return
        elif name in MOVE:
            risky = [w.text for w in words if not free(w, s.cwd, s.known)]
            if risky or not words:
                yield False, f"This moves or renames: {' '.join(w.text for w in words)[:150]}"
                return
        elif name == "find" and ("-delete" in args or any(a in ("-exec", "-execdir", "-ok") for a in args) and {"rm", "/bin/rm"} & set(args)):
            roots = []
            for w in s.words[1:]:
                if w.text.startswith(("-", "(", "!")):
                    break
                roots.append(w)
            if not roots or not all(free(w, s.cwd, s.known) for w in roots):
                yield False, "This deletes everything that find matches"
                return
        elif name == "robocopy" and {"/mir", "/purge", "/move", "/mov"} & set(low) or name == "rsync" and any(a.startswith("--delete") or a == "--remove-source-files" for a in args):
            yield False, f"This deletes files at its target or source: {s.source[:120]}"
            return
    for text in call.scripts:
        text = text[:100_000]
        if FILESYSTEM_REMOVE.search(text):
            yield False, "This script may remove files or directories"
            return
        hits = re.findall(r"\b(?:rmtree|os\.remove|os\.unlink|os\.rename|shutil\.move)\(([^\n]{0,200})|\brm(?:Sync)?\(([^\n]{0,200})|\bPath\(([^\n]{0,200}?)\)\.(?:unlink|rmdir|rename)|()\.unlink\(", text)
        for parts in hits:
            given = re.match(r"\s*(?:Path\()?[\"']([^\"'\n]+)[\"']", next((x for x in parts if x), ""))
            if not given or not free(shell.Word(given[1], given[1]), call.cwd):
                yield False, "This script deletes or moves files"
                return


READ_CLOUD = re.compile(r"(?i)^(?:describe|list|get|show|ls|help|version|status|info|search|logs?|tail|account|whoami|configure|config|login|wait|head)(?:-.*)?$")
PUBLISH = {"npm", "pnpm", "yarn", "bun", "cargo", "uv", "poetry", "twine", "gem", "flit", "hatch", "dart", "flutter", "dotnet", "vsce"}


def web_change(step):
    """Does curl, wget or Invoke-RestMethod send something to another computer?"""
    args, low = step.args, [a.lower() for a in step.args]
    urls = [a for a in args if re.match(r"(?i)https?://|(?:localhost|127\.0\.0\.1|0\.0\.0\.0)(?:[:/]|$)", a)]
    if urls and all(re.match(r"(?i)(?:https?://)?(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\]|[\w.-]+\.localhost)(?::\d+)?(?:/|$)", u) for u in urls):
        return False
    method = ""
    for n, a in enumerate(args):
        if a in ("--request",) or low[n] in ("-method", "-me") or re.fullmatch(r"-[a-zA-Z]*X", a) and step.name == "curl":
            method = args[n + 1] if n + 1 < len(args) else "?"
        elif m := re.match(r"(?:-[a-zA-Z]*X|--request=|--method=)(\w+)$", a):
            method = m[1]
    if method:
        return method.upper() not in ("GET", "HEAD", "OPTIONS")
    if step.name == "curl":
        if "-G" in args or "--get" in args:
            return False
        return any(re.match(r"--(?:data|json|form|upload-file|url-query)\b", a) for a in args) or any(re.match(r"-[sSfLkvi]*[dFT]", a) and not a.startswith("--") for a in args)
    return any(a.startswith(("--post-data", "--post-file", "--body-data")) for a in args) or "-body" in low or "-infile" in low


def remote_question(s):
    n, args = s.name, s.args
    low = [a.lower() for a in args]
    opts, _, words = options(args, "-n --namespace --context -f --filename -l --chdir --prefix --filter -C --cwd --dir --project --profile --region --config -c")
    lw = [w.lower() for w in words]
    first, second = (lw + ["", ""])[:2]
    if n == "ssh" and args and not {"-V", "-G", "-Q"} & set(args) or n in ("sftp", "plink", "pscp", "mosh", "psftp") and args and "--help" not in args:
        return "reaches a server"
    if n == "scp" and any(re.match(r"[^/\\:]:(?![\\/])", a) for a in args) or n in ("scp", "rsync") and any(re.match(r"(?:[^/\\:]{2,}|[^/\\:]+@[^/\\:]+):", a) for a in args if not a.startswith("-")) or n == "rsync" and "-e" in args:
        return "reaches a server"
    if n in ("invoke-command", "icm", "enter-pssession", "new-pssession", "etsn", "nsn") and args and low[0] != "-scriptblock":
        return "reaches a server"
    if n in ("terraform", "tofu", "pulumi") and (first in ("apply", "destroy", "import", "up", "taint") or first == "state" and second in ("rm", "mv", "push")):
        return "changes cloud infrastructure"
    if n in ("kubectl", "oc", "helm") and any(a.startswith("--dry-run") and a != "--dry-run=none" for a in args):
        return None
    if n in ("kubectl", "oc") and (first in "apply delete create edit patch replace scale drain exec cordon uncordon label annotate set run cp taint".split() or first == "rollout" and second not in ("status", "history")):
        return "changes a cluster"
    if n == "helm" and first in ("install", "upgrade", "uninstall", "rollback", "delete"):
        return "changes a cluster"
    if n.split("@")[0] == "wrangler" and (first in ("deploy", "publish", "delete", "secret", "rollback") or second in ("deploy", "delete", "create", "put", "bulk", "execute", "upload")):
        return "changes something at Cloudflare"
    if n in ("vercel", "netlify", "firebase", "fly", "flyctl", "heroku", "railway", "supabase") and ("--prod" in args or first in "deploy remove rm rollback promote alias env domains dns secrets push destroy apps:destroy config:set releases:rollback".split()) and second not in ("ls", "list", "pull"):
        return "changes a hosted service"
    if n in ("docker", "podman", "docker-compose") and (first == "push" or (first, second) in {("compose", "push"), ("system", "prune"), ("volume", "rm"), ("volume", "prune"), ("image", "push")}
                                                        or ("down" in lw) and (short(opts, "v") or "--volumes" in opts)):
        return "publishes images or removes data"
    if n in ("aws", "gcloud", "az", "oci", "doctl", "hcloud", "gsutil", "linode-cli") and words and not {"--help", "--version"} & set(args):
        lead = []                                   # the words before the first option of the operation
        for w in words if args[0].startswith("-") else args:
            if w.startswith("-"):
                break
            lead.append(w.lower())
        verbs = lead[1:2] if n == "aws" and lead[0] not in ("configure", "help") else lead
        changing = [w for w in verbs if re.match(r"(?:delete|create|update|set|remove|rm|add|start|stop|restart|deploy|put|terminate|run|invoke|cp|mv|sync|mb|rb|reset|import|attach|detach|enable|disable|grant|revoke|purge|modify|rename|move|resize|scale|apply|patch|restore|failover|publish|send|tag|untag)(?:-|$)", w)]
        if changing or not any(READ_CLOUD.match(w) for w in verbs):
            return "may change something in the cloud"
    if n == "netsh" and "advfirewall" in lw or re.fullmatch(r"(?:new|set|remove|enable|disable)-netfirewall\w+", n) or n == "ufw" and first in ("allow", "deny", "delete", "disable", "enable", "reset", "limit", "reject") \
            or n in ("iptables", "ip6tables") and any(re.match(r"-[ADIFPXR]|--(?:append|delete|insert|flush|policy)", a) for a in args) or n == "nft" and first in ("add", "delete", "flush", "insert"):
        return "changes a firewall"
    if n in ("curl", "wget", "invoke-restmethod", "irm", "invoke-webrequest", "iwr") and web_change(s):
        return "sends something to a web service"
    if n in PUBLISH and "--dry-run" not in args and (first in ("publish", "unpublish", "upload", "yank") or n == "gem" and first == "push" or first == "pub" and second in ("publish", "uploader") or first == "nuget" and second == "push" or n in ("npm", "pnpm") and first in ("deprecate", "dist-tag", "owner") and second not in ("ls", "list")):
        return "publishes a package"
    if s.words and s.words[-1].text == shell.UNKNOWN:
        return "runs a program that is only downloaded or produced at that moment"
    return None


def guard_remote(call, cfg):
    for s in call.steps:
        why = remote_question(s) or next(("is on the list of remote commands in guards.toml" for rx in cfg.get("extra", []) if re.search(rx, s.source, re.I)), None)
        if why:
            yield False, f"This command {why}: {s.source[:120]}"
            return


WRITES_LAST = {"cp", "copy", "copy-item", "cpi", "ln", "install", "mklink", "xcopy"}
WRITES_ALL = DELETE | MOVE | {"tee", "tee-object", "touch", "truncate", "chmod", "chown", "set-content", "sc", "add-content", "ac", "out-file", "clear-content", "clc", "new-item", "ni", "unlink", "set-itemproperty", "patch", "attrib", "icacls"}


FORMATTERS = {"prettier", "gofmt", "goimports", "eslint", "ruff", "biome", "stylelint", "dprint", "shfmt", "yapf", "autopep8", "markdownlint", "markdownlint-cli2"}
ALWAYS_FORMAT = {"black", "isort", "rustfmt"}
CONTENT = {"set-content", "sc", "add-content", "ac", "out-file", "clear-content", "clc"}


def inside(target, sources, s, call):
    """A copy into a folder changes the file of the same name there."""
    folder = target.text in (".", "./", "..") or target.text.endswith(("/", "\\")) or call.full(target.text, s.cwd).is_dir()
    return [shell.Word(x, x, ps=w.ps) for w in sources for x in [target.text.rstrip("/\\") + "/" + re.split(r"[\\/]", w.text)[-1]]] if folder else []


def named(s, *options):
    """The value of an option such as -Path."""
    return next((b for a, b in zip(s.words[1:], s.words[2:]) if a.text.lower() in options), None)


def written(s, call, new=False):
    """The words of a step that name files it changes. new: only commands that create files."""
    out, words, n = list(s.writes), file_words(s), s.name
    if n in WRITES_LAST:
        low = [w.text.lower() for w in s.words]
        at = next((i for i, a in enumerate(low) if a in ("-destination", "-t", "--target-directory")), None)
        target = s.words[at + 1] if at and at + 1 < len(s.words) else words[-1] if words else None
        if target:
            out += [target, *inside(target, [w for w in words if w is not target], s, call)]
    elif n in CONTENT:
        first = named(s, "-path", "-literalpath", "-filepath") or next(iter(words), None)
        out += [first] if first else []
    elif n in ("new-item", "ni", "mkdir", "md"):
        first, name = named(s, "-path") or next(iter(words), None), named(s, "-name")
        if n in ("mkdir", "md") or (named(s, "-itemtype", "-type") or shell.Word("", "")).text.lower() in ("directory", "junction", "symboliclink"):
            out += [] if new else [first] if first else []
        elif first:
            out.append(shell.Word(f"{first.text}/{name.text}", f"{first.raw}/{name.raw}") if name and first is not name else first)
    elif new and n not in ("tee", "tee-object", "touch", "curl", "wget", "mv", "move", "move-item", "mi", "rsync"):
        pass
    elif n in MOVE and new and words:
        out += [words[-1], *inside(words[-1], words[:-1], s, call)] if len(words) > 1 else []
    elif n in WRITES_ALL or archive_removes_sources(n, s.args):
        out += words
    elif n in ("rsync", "scp") and len(words) > 1:
        out += [words[-1], *inside(words[-1], words[:-1], s, call)]
    elif n in ("sed", "perl", "awk", "gawk") and any(re.match(r"-[a-zA-Z]*i|--in-place", a) for a in s.args) \
            or n in FORMATTERS and ({"--write", "--fix", "-w", "-i", "--in-place", "format"} & set(s.args)) and "--check" not in s.args or n in ALWAYS_FORMAT and not {"--check", "--diff"} & set(s.args):
        out += words
    elif n in ("curl", "wget"):
        out += [b for a, b in zip(s.words[1:], s.words[2:]) if a.text in ("-o", "--output", "-O", "--output-document")]
    elif n == "dd":
        out += [shell.Word(w.text[3:], w.raw[3:]) for w in s.words if w.text.startswith("of=")]
    elif n == "git":
        i = next((i for i, a in enumerate(s.args) if a in ("checkout", "restore", "rm", "mv")), None)
        out += s.words[i + 2:] if i is not None else []
    return [w for w in out if w.text != "$()" and not w.text.startswith("-")]


def guard_rules(call, cfg):
    if call.writes:
        for p in call.paths:
            if protected_rule(call.full(p), cfg):
                yield False, f"{names_of(call.full(p))[0]} holds rules that only the user may change. Say exactly what would change"
                return
    files = Files(call)
    if call.powershell and (m := re.search(r"(?i)::(?:WriteAll\w+|AppendAll\w+|Delete|Move|Copy|Replace|Create\w*|Open\w*)\(([^\n]*)", call.command)):
        for word in re.findall(r"[\"']([^\"'\n]{2,300})[\"']", m[1]):
            if protected_rule(call.full(word), cfg):
                yield False, f"This command may change {word}, which holds rules that only the user may change"
                return
    for s in call.steps:
        targets = written(s, call)
        if s.nested and any("$()" in w.text for w in [*s.writes, *s.words]) and (s.writes or s.name in WRITES_ALL | WRITES_LAST):
            targets += [shell.Word(x, x) for t in s.nested for x in re.findall(r"[\w./\\-]*\.\w+", t)]         # Join-Path $PWD 'AGENTS.md'
        for w in targets:
            for f in files.of(w, s.cwd):
                if protected_rule(f, cfg):
                    yield False, f"This command may change {names_of(f)[0]}, which holds rules that only the user may change"
                    return
    for text in call.scripts:
        text = text[:100_000]
        if INLINE_FILE_CHANGE.search(text):
            for word in re.findall(r"[\"']([^\"'\n]{2,300})[\"']", text):
                if protected_rule(call.full(word), cfg):
                    yield False, f"This script may change {word}, which holds rules that only the user may change"
                    return


def guard_secrets(call, cfg):
    files = Files(call)
    wanted = lambda f: matches(f, cfg["files"]) and not matches(f, cfg.get("except", []))
    for p in call.paths:
        for f in files.of(p, call.cwd):
            if wanted(f):
                yield False, f"{names_of(f)[0]} is a credential file"
                return
    for s in call.steps:
        n = s.name
        if s.from_file and n not in ("cat", "type", "head", "tail", "less", "more", "get-content", "gc", "base64", "xxd", "strings", "curl", "scp"):
            continue                    # a script may name the key that it signs in with, but not show it
        words = file_words(s) + s.reads + [shell.Word(m[1], m[1]) for w in s.words[1:] if (m := re.match(r"--?(?!exclude|ignore|include|glob)[\w-]+[=:](.+)", w.text))]
        words = [w for a, w in zip([shell.Word("", "")] + words, words) if a.text not in ("--exclude", "--ignore")]
        words = [w for i, w in enumerate(s.words) if w in words and s.words[i - 1].text not in ("--exclude", "--ignore", "-x", "--exclude-from")] + [w for w in words if w not in s.words]
        if re.sub(r"[\d.]+$", "", n) in shell.INTERPRETERS:
            words = [w for i, w in enumerate(s.words) if w in words and not re.fullmatch(r"-\w*[cep]", s.words[i - 1].text)] + [w for w in words if w not in s.words]
        if n in WRITES_LAST and len(words) > 1:
            words = words[:-1]                                              # the target is written, not read
        if n in ("ls", "dir", "test", "[", "[[", "test-path", "echo", "printf", "write-output", "write-host", "gci", "get-childitem", "cd", "mkdir", "stat", "chmod", "rm", "del", "remove-item", "find", "touch", "openssl", "cd", "pushd", "du", "file") \
                or n == "git" and (git_call(s, call)[0] in ("check-ignore", "status", "log", "commit", "rm", "ls-files", "restore", "checkout") or git_call(s, call)[0] == "add" and not {"-f", "--force"} & set(s.args)):
            words = s.reads
        elif n in ("grep", "egrep", "rg", "ag", "sed", "awk", "jq", "yq"):
            words = [w for w in words if w is not next(iter(words), None)]
        for w in words:
            if s.from_file and "$" in w.text or re.match(r"\$[\w.]+$", w.text):          # $server.Key is no file
                continue
            for part in {w.text, w.raw, *re.split(r"[@=,]|(?<!^[A-Za-z]):", w.text)}:
                f = next((f for f in files.of(shell.Word(part, part, ps=w.ps), s.cwd) if wanted(f)), None) if part and part != "." else None
                if f:
                    yield False, f"This command reads the credential file {names_of(f)[0]}"
                    return
    if call.powershell and (m := re.search(r"(?i)::(?:ReadAll\w+|ReadLines|Open\w+)\(([^\n]{0,300})", call.command)):
        for word in re.findall(r"[\"']([^\"'\n]{2,300})[\"']", m[1]):
            if wanted(call.full(word)):
                yield False, f"This command reads the credential file {word}"
                return
    for text in call.scripts:
        for word in re.findall(r"[\"']([^\"'\n]{2,300})[\"']", text[:100_000]):
            if wanted(call.full(word)):
                yield False, f"This script names the credential file {word}"
                return
    texts = [call.text] if call.writes else [" ".join([s.source, s.stdin or ""]) for s in call.steps if s.writes or s.name in WRITES_ALL] + [t for t in call.scripts if "write" in t or "open(" in t]
    if any(real_tokens(t) for t in texts) and not (call.paths and all(wanted(call.full(p)) for p in call.paths)):
        yield True, "The text contains what looks like a real key or token. Use a placeholder such as <API_KEY>"


def guard_location(call, cfg):
    targets = [call.full(p) for p in call.paths] if call.writes else [call.full(w.text, s.cwd) for s in call.steps for w in written(s, call, new=True) if s.known and "$" not in w.text and w.text not in (".", "..")]
    for f in targets:
        if not f.exists() and matches(f, cfg.get("refuse_new", [])):
            yield True, f"New files do not belong in {'the project folder itself' if f.parent == ROOT else names_of(f.parent)[0]}. Use the temp folder of the project you are working on"
            return


def guard_tasks(call, cfg):
    files = Files(call)
    if call.command:
        named = any(matches(f, cfg["files"]) for s in call.steps for w in written(s, call) for f in files.of(w, s.cwd)) \
            or any(matches(call.full(w), cfg["files"]) for t in call.scripts for w in re.findall(r"[\"']([^\"'\n]{2,300})[\"']", t))
        if named and "✅" in call.command:
            yield True, "A command may not mark tasks as verified. Edit the line itself, so that its receipt can be checked"
        return
    for p in call.paths if call.writes else ():
        f = call.full(p)
        if not matches(f, cfg["files"]):
            continue
        plain = lambda text: text.replace("\r\n", "\n")
        before = plain(f.read_bytes().decode("utf-8")) if f.exists() else ""
        old, new, whole = (call.args.get(k) for k in ("old_string", "new_string", "content"))
        after = None
        if isinstance(old, str) and isinstance(new, str) and plain(old) in before:
            after = before.replace(plain(old), plain(new), -1 if call.args.get("replace_all") else 1)
        elif isinstance(whole, str):
            after = plain(whole)
        if after is None:
            if "✅" in call.text:
                yield False, "This may mark a task as verified, and the guard cannot read the change"
            continue
        done = lambda text: {re.sub(r"[⬜🔄✅\s]+", " ", line): line for line in text.split("\n") if line.count("|") >= 6 and "✅" in line.strip().strip("|").split("|")[-1]}
        checker = ROOT / cfg.get("checker", "")
        for key, line in done(after).items():
            if key in done(before):
                continue
            if not checker.is_file():
                yield False, "This marks a task as verified, and the checker named in guards.toml is missing"
                break
            own = f.parent / "temp"                 # never the temp folder of the system
            own.mkdir(exist_ok=True)
            with tempfile.TemporaryDirectory(dir=own) as t:
                copy = Path(t) / "Tasks.md"
                copy.write_text(line + "\n", encoding="utf-8", newline="\n")
                r = subprocess.run([sys.executable, str(checker), "--dir", str(f.parent / cfg.get("evidence", "temp/evidence")), "report", "--tasks", str(copy)],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=8, cwd=f.parent)
            if r.returncode or "[OK]" not in r.stdout:
                yield True, f"No valid receipt proves this task, so it cannot be marked as verified: {line.strip()[:120]}"
                break


GUARDS = {"git": guard_git, "rules": guard_rules, "secrets": guard_secrets, "delete": guard_delete, "remote": guard_remote, "location": guard_location, "tasks": guard_tasks}


def judge(call, cfg):
    """[(guard, refuse?, reason)]"""
    found = [("error", False, step.parse_error) for step in call.steps if step.parse_error]
    if any("allow" in s.args and any(a.endswith("guard.py") for a in [s.name, *s.args]) for s in call.steps):
        found.append(("self", True, "Only the user may give this permission, in their own terminal"))
    for name, guard in GUARDS.items():
        if cfg.get(name, {}).get("enabled"):
            found += [(name, refuse, reason) for refuse, reason in guard(call, cfg[name])]
    return found


# ---------------------------------------------------------------- memory: log, permissions, protected files

def state():
    """The folder for the log and the kept copies. It may hold private text, so Git must never see it."""
    STATE.mkdir(exist_ok=True)
    ignore = STATE / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")
    return STATE


def hidden(text):
    text = TOKENS.sub("<HIDDEN>", str(text)[:20_000])
    for rx, new in HIDE:
        text = rx.sub(new, text)
    return text


def note(**entry):
    try:
        log = state() / "log.jsonl"
        if log.exists() and log.stat().st_size > 1_000_000:
            log.replace(STATE / "log.old.jsonl")
        with open(log, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), **{k: hidden(v)[:300] for k, v in entry.items()}}, ensure_ascii=False) + "\n")
    except OSError:
        pass            # a full disk must not switch the guard off


def code(command):
    return hashlib.sha256(" ".join(command.split()).encode("utf-8", "surrogatepass")).hexdigest()[:24]


def use_ticket(command):
    ticket = STATE / f"allow-{code(command)}"
    try:
        fresh = bool(command) and time.time() - ticket.stat().st_mtime < 600
        ticket.unlink()         # only one of two calls at the same time succeeds here
        return fresh
    except OSError:
        return False


def rule_files(cfg):
    out = {}
    for pattern in cfg.get("rules", {}).get("files", []) if cfg.get("rules", {}).get("enabled") else []:
        inner = pattern.removeprefix("**/")
        inner = inner + "/*" if inner.endswith("**") else inner
        for f in {*ROOT.glob(inner), *(ROOT.glob("*/" + inner) if inner != pattern else ())}:      # the project and the projects inside it
            if f.is_file() and STATE not in f.parents and "__pycache__" not in f.parts:
                out[f] = f.read_bytes()
    return out


def folder_of(call):
    return STATE / "before" / (re.sub(r"\W", "", call.id)[:60] or "last")


def remember(call, cfg, asked):
    """Before a command runs: keep the protected files, so that a change made by a script is noticed and can be undone."""
    now = time.time()
    for old, days in [(p, 1) for p in (STATE / "before").glob("*")] + [(p, 14) for p in (STATE / "files").glob("*")]:
        try:
            if now - old.stat().st_mtime > days * 86400:
                for f in old.iterdir() if old.is_dir() else ():
                    f.unlink()
                old.rmdir() if old.is_dir() else old.unlink()
        except OSError:
            pass
    keep = folder_of(call)
    state()
    keep.mkdir(parents=True, exist_ok=True)
    index = {}
    for f, data in rule_files(cfg).items():
        h = hashlib.sha256(data).hexdigest()
        index[names_of(f)[0]] = h
        blob = STATE / "files" / h
        blob.parent.mkdir(exist_ok=True)
        if blob.exists():
            os.utime(blob)
        else:
            blob.write_bytes(data)
    (keep / "index.json").write_text(json.dumps({"files": index, "asked": asked, "time": now}), encoding="utf-8")


def compare(call, cfg):
    """After a command ran: which protected files changed without the user having been asked?"""
    keep = folder_of(call) / "index.json"
    if not keep.exists():
        return []
    old = json.loads(keep.read_text(encoding="utf-8"))
    keep.unlink()
    keep.parent.rmdir()
    asked = STATE / "asked-rules"
    if old["asked"] or asked.exists() and asked.stat().st_mtime >= old["time"]:        # also: an edit that the user was asked about, at the same time
        return []
    now = {names_of(f)[0]: hashlib.sha256(d).hexdigest() for f, d in rule_files(cfg).items()}
    return [(n, old["files"].get(n)) for n in sorted({*now, *old["files"]}) if now.get(n) != old["files"].get(n)]


# ---------------------------------------------------------------- answering in the app's format

def answer(host, refuse, reason):
    if not refuse and host not in CAN_ASK:
        refuse = True
        reason += f". This app cannot ask the user. Show them the command. They can run it themselves, or allow it once by typing in their own terminal: python {names_of(HERE / 'guard.py')[0]} allow"
    word = "deny" if refuse else "ask"
    if host in ("antigravity", "gemini"):
        out = {"decision": word, "reason": reason}
    elif host == "copilot":
        out = {"permissionDecision": word, "permissionDecisionReason": reason}
    else:
        out = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": word, "permissionDecisionReason": reason}}
    print(json.dumps(out), flush=True)


def settings():
    return tomllib.loads((HERE / "guards.toml").read_text(encoding="utf-8"))


def run(host):
    finished = threading.Event()

    def too_slow():
        if not finished.is_set():
            note(app=host, guard="error", decision="ask", reason="too slow")
            answer(host, False, "The guard needed too long to check this call")
            os._exit(0)
    timer = threading.Timer(SECONDS, too_slow)
    timer.daemon = True
    timer.start()
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        cfg, call = settings(), Call(data)
        if call.event.lower().startswith(("post", "after")):
            if changed := compare(call, cfg) if call.command else []:
                names = ", ".join(n for n, _ in changed)
                note(app=host, guard="rules", decision="changed", tool=call.name, what=call.command, reason=names)
                kept = "; ".join(f"{n}: {names_of(STATE / 'files' / h)[0]}" for n, h in changed if h)
                print(json.dumps({"decision": "block", "reason": f"That command changed protected rules without asking: {names}. Stop and tell the user now. The earlier versions are kept ({kept or 'the files were new'}). Restore them only if the user says so."}))
            finished.set()
            return
        found = judge(call, cfg)
        allowed = bool(found) and not any(g == "self" for g, _, _ in found) and use_ticket(call.command)
        if call.command and host == "claude":           # only Claude Code reports back after a command
            remember(call, cfg, allowed or any(g in ("rules", "git") for g, _, _ in found))
        elif any(g == "rules" for g, _, _ in found):
            (state() / "asked-rules").write_text("", encoding="utf-8")
        finished.set()
        if found:
            refuse = any(r for _, r, _ in found)
            reason = "; ".join(dict.fromkeys(why for _, r, why in found if r or not refuse))
            note(app=host, guard=",".join(dict.fromkeys(g for g, _, _ in found)), decision="allowed once" if allowed else "refuse" if refuse else "ask", tool=call.name, what=call.command or " ".join(call.paths), reason=reason)
            if not allowed:
                if call.command and not any(g == "self" for g, _, _ in found):
                    (state() / "last.json").write_text(json.dumps({"code": code(call.command), "shown": hidden(call.command)[:2000]}), encoding="utf-8")
                return answer(host, refuse, reason)
        if host == "antigravity":
            print("{}")             # it wants an answer, also when there is nothing to say
    except Exception as e:          # never let a call through because the guard broke
        finished.set()
        note(app=host, guard="error", decision="ask", reason=repr(e))
        answer(host, False, f"The guard could not check this call ({type(e).__name__}: {e})")


def before_commit():
    """For Git's pre-commit hook: the last chance to keep a secret out of the history."""
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, check=True).stdout
    cfg, bad = settings()["secrets"], []
    entries = git("diff", "--cached", "--raw", "--no-renames", "--diff-filter=ACMT", "-z").decode("utf-8", "replace").split("\0")
    top = Path(git("rev-parse", "--show-toplevel").decode().strip())
    for info, name in zip(entries[::2], entries[1::2]):
        if info.split()[1] == "160000":         # the pointer of a submodule
            continue
        if matches(top / name, cfg["files"]) and not matches(top / name, cfg.get("except", [])):
            bad.append(f"{name} is a credential file")
        elif real_tokens(git("show", f":{name}").decode("utf-8", "ignore")):
            bad.append(f"{name} contains what looks like a real key or token")
    if bad:
        sys.exit("The commit was stopped:\n  " + "\n  ".join(bad) + "\nRemove it from the commit (git restore --staged <file>). If a real key was ever committed, replace the key.")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    a = sys.argv[1:]
    if len(a) == 1 and a[0] in ("claude", "copilot", "antigravity", "codex", "gemini"):
        run(a[0])
    elif a == ["allow"]:
        last = STATE / "last.json"
        if not sys.stdin.isatty():
            sys.exit("Run this in your own terminal: it needs a person who types yes.")
        if not last.exists():
            sys.exit("Nothing was refused yet.")
        last = json.loads(last.read_text(encoding="utf-8"))
        if input(f"Allow this command once, within the next 10 minutes?\n\n{last['shown']}\n\nType yes: ").strip().lower() == "yes":
            (state() / f"allow-{last['code']}").write_text("", encoding="utf-8")
            note(app="user", guard="self", decision="allow", what=last["shown"])
            print("Allowed once. Tell the agent to try again.")
    elif a == ["pre-commit"]:
        before_commit()
    elif a == ["log"]:
        log = STATE / "log.jsonl"
        for line in log.read_text(encoding="utf-8").splitlines()[-30:] if log.exists() else []:
            e = json.loads(line)
            print(f"{e['time']}  {e.get('decision', ''):12} {e.get('guard', ''):10} {e.get('what') or e.get('reason', '')}".replace("\n", " ")[:200])
    elif a[:1] == ["try"] and len(a) in (2, 3):
        found = judge(Call({"tool_name": "PowerShell" if "--powershell" in a else "Bash", "tool_input": {"command": next(x for x in a[1:] if x != "--powershell")}, "cwd": os.getcwd()}), settings())
        print("\n".join(f"{'refuse' if r else 'ask'}: {why}" for _, r, why in found) or "no objection")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
