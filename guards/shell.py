"""Reads a Bash or PowerShell command line: which programs run, with which words, and what they read and write.

It is not a full shell. Where something cannot be known beforehand, such as a variable, it keeps the text, so that a
guard can ask. Text that is only printed, searched or written to a file is never mistaken for a command.
"""
import base64, os, re, tempfile
from dataclasses import dataclass, field
from pathlib import Path

SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "ash"}
POWERSHELLS = {"pwsh", "powershell"}
INTERPRETERS = {"python", "python3", "py", "node", "perl", "ruby", "deno", "bun", "php"}
# programs that start another one: name -> options that take a value
WRAPPERS = {"sudo": "-u -g -h -p -C -D -R -T --user --group", "doas": "-u -C", "env": "-u -C -S --unset --chdir", "command": "", "builtin": "", "exec": "-a", "time": "-f -o",
            "nohup": "", "nice": "-n", "ionice": "-c -n", "timeout": "-k -s --signal --kill-after", "stdbuf": "-i -o -e", "setsid": "", "xargs": "-n -P -I -d -L -s -a -E --max-args --max-procs --replace",
            "wsl": "-d -u --distribution --user --cd", "caffeinate": "-t -w", "watch": "-n --interval", "npx": "-p --package", "pnpx": "", "bunx": "", "uvx": "--from --with", "winpty": "", "flock": "-w -E -c", "sshpass": "-p -f -d -P -e", "parallel": "-j"}
RUNNERS = {"uv": "run", "poetry": "run", "pdm": "run", "pipenv": "run", "hatch": "run", "rye": "run", "pnpm": "dlx exec", "npm": "exec x", "yarn": "dlx exec", "bun": "x", "bundle": "exec"}
TOOLS = {"rimraf", "wrangler", "vercel", "netlify", "firebase", "prettier", "eslint", "supabase", "railway"}      # "yarn rimraf x" starts rimraf
DOWNLOADS = re.compile(r"(?i)\b(?:curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod|downloadstring)\b")
UNKNOWN = "<unknown input>"
KEYWORDS = {"if", "then", "elif", "else", "do", "while", "until", "!", "try", "catch", "finally", "return", "elseif", "foreach-object", "%"}


@dataclass
class Word:
    text: str                    # without quotes and escapes
    raw: str                     # backslashes kept: in Git Bash people also type Windows paths
    quoted: bool = False
    bare: str = ""               # the part before the first quote
    ps: bool = False             # read by PowerShell, where a backslash separates folders on every system


@dataclass
class Step:
    """One program call."""
    words: list = field(default_factory=list)
    writes: list = field(default_factory=list)       # targets of > and >>
    reads: list = field(default_factory=list)        # sources of <
    stdin: str = None                                # a heredoc or here-string
    piped: bool = False                              # receives the output of the step before
    cwd: Path = None
    known: bool = True                               # is cwd certain?
    scope: tuple = ()                                # the brackets it stands in
    nested: list = field(default_factory=list)       # the texts of $( ) in its words
    source: str = ""
    from_file: bool = False                          # stands in a script file: its variables are not known here
    parse_error: str = ""

    @property
    def name(self):
        return program(self.words[0].text) if self.words else ""

    @property
    def args(self):
        return [w.text for w in self.words[1:]]


def program(text):
    return re.sub(r"\.(exe|cmd|bat|ps1)$", "", re.split(r"[\\/]", text.strip())[-1].lower())


def closing(text, i, opening="(", close=")"):
    """The position after the bracket that closes the one before position i."""
    depth, quote = 1, None
    while i < len(text) and depth:
        c = text[i]
        if quote:
            if c == "\\" and quote == '"':
                i += 1
            elif c == quote:
                quote = None
        elif c in "\"'":
            quote = c
        elif c == opening:
            depth += 1
        elif c == close:
            depth -= 1
        i += 1
    return i


def lex(text, ps):
    """[Step] with raw words, and the texts of commands inside $( ) and backticks."""
    steps, inner, step = [], [], Step()
    word, raw, quoted, started, bare = [], [], False, False, None
    open_brackets, count = [], 0
    mode, pending, literal, i = "word", [], False, 0        # literal: a quote was never closed, so quotes mean nothing from there on

    def end_word():
        nonlocal word, raw, quoted, started, mode, bare
        if started:
            w = Word("".join(word), "".join(raw), quoted, "".join(word) if bare is None else bare)
            if mode == "write":
                step.writes.append(w)
            elif mode == "read":
                step.reads.append(w)
            elif mode == "herestring":
                step.stdin = w.text
            elif mode == "heredoc":
                pending.append((step, w.text))
            else:
                step.words.append(w)
            mode = "word"
        word, raw, quoted, started, bare = [], [], False, False, None

    def end_step(piped=False):
        nonlocal step
        end_word()
        if step.words or step.writes or step.stdin is not None:
            step.scope = tuple(open_brackets)
            steps.append(step)
        step = Step(piped=piped)

    def hold(text):
        """A command inside a word."""
        inner.append(text)
        step.nested.append(text)
        return os.path.join(tempfile.gettempdir(), "new") if re.match(r"(?i)\s*(?:mktemp|new-temporaryfile)\b", text) else "$()"

    def put(s, r=None):
        nonlocal started
        started = True
        word.append(s)
        raw.append(s if r is None else r)

    n = len(text)
    while i < n:
        c, two = text[i], text[i:i + 2]
        if ps and two == "<#":
            end = text.find("#>", i)
            i = n if end < 0 else end + 2
            continue
        if ps and two in ("@'", '@"') and not started:                      # PowerShell here-string
            end = text.find("\n" + two[1] + "@", i)
            if end > 0:
                bare = ""
                put(text[i + 2:end].lstrip("\r\n"))
                quoted, i = True, end + 3
                continue
        if c in "\"'" and not literal:
            j, part = i + 1, []
            before_quote = "".join(word)
            while j < n and text[j] != c:
                if c == '"' and text[j] == ("`" if ps else "\\") and j + 1 < n:
                    part.append(text[j + 1] if ps or text[j + 1] in '"\\$`\n' else text[j:j + 2])
                    j += 2
                elif c == '"' and text.startswith("$(", j):
                    k = closing(text, j + 2)
                    part.append(hold(text[j + 2:k - 1]))
                    j = k
                elif c == '"' and text[j] == "`" and not ps:
                    k = text.find("`", j + 1)
                    k = n if k < 0 else k
                    part.append(hold(text[j + 1:k]))
                    j = k + 1
                else:
                    part.append(text[j])
                    j += 1
                if ps and text[j:j + 2] == c * 2:                           # a doubled quote is one quote
                    part.append(c)
                    j += 2
            if j >= n:
                literal = True                                              # never closed: read the rest without quotes
                i += 1
                continue
            put("".join(part))
            bare = before_quote if bare is None else bare
            quoted, i = True, j + 1
        elif c == ("`" if ps else "\\"):
            if i + 1 < n:
                following = text[i + 1:i + 3] if text[i + 1] == "\r" else text[i + 1]
                if following.strip("\r\n"):
                    put(following, c + following)
                i += 1 + len(following)
            else:
                i += 1
        elif c == "`":                                                      # Bash: another command
            k = text.find("`", i + 1)
            k = n if k < 0 else k
            put(hold(text[i + 1:k]))
            i = k + 1
        elif two == "$(" and text[i:i + 3] == "$((":
            put("0")
            i = closing(text, i + 2)
        elif two == "$(":
            k = closing(text, i + 2)
            put(hold(text[i + 2:k - 1]))
            i = k
        elif ps and (two == "@(" or c == "(" and (step.words or started)):       # a value in brackets
            k = closing(text, i + (2 if two == "@(" else 1))
            put(hold(text[i + (2 if two == "@(" else 1):k - 1]))
            i = k
        elif two == "${" or ps and two == "@{":
            k = closing(text, i + 2, "{", "}")
            put(text[i:k])
            i = k
        elif c == "#" and not started:
            while i < n and text[i] != "\n":
                i += 1
        elif c == "\n":
            end_step()
            i += 1
            for owner, tag in pending:                                      # the texts of heredocs follow the line
                lines = text[i:].split("\n")
                stop = next((x for x, line in enumerate(lines) if line.strip() == tag), None)
                if stop is not None:                                        # no end: then these lines are commands
                    owner.stdin = "\n".join(lines[:stop])
                    i += sum(len(line) + 1 for line in lines[:stop + 1])
            pending = []
        elif c.isspace():
            end_word()
            i += 1
        elif text.startswith("<<<", i) and not ps:
            end_word()
            mode, i = "herestring", i + 3
        elif two == "<<" and not ps:
            end_word()
            mode, i = "heredoc", i + (3 if text[i + 2:i + 3] == "-" else 2)
        elif two in ("<(", ">("):
            end_word()
            k = closing(text, i + 2)
            hold(text[i + 2:k - 1])
            put(UNKNOWN if DOWNLOADS.search(text[i + 2:k - 1]) else "/dev/fd/9")
            i = k
        elif two in ("&>", ">>", ">|") or c == ">":
            if "".join(word).isdigit() and not quoted:
                word, raw, started = [], [], False
            end_word()
            i += 2 if two in ("&>", ">>", ">|") else 1
            i += text[i:i + 1] == ">"
            if m := re.match(r"&\d|&-", text[i:]):
                i += len(m[0])
            else:
                mode = "write"
        elif c == "<":
            end_word()
            mode, i = "read", i + 1
        elif c == "|":
            more = two in ("||", "|&")
            end_step(piped=two != "||")
            i += 2 if more else 1
        elif c in ";&()":
            end_step()
            if c == "(" and not ps:
                count += 1
                open_brackets.append(count)
            elif c == ")" and open_brackets:
                open_brackets.pop()
            i += 1
        elif c in "{}" and (ps or not started and (i + 1 >= n or text[i + 1] in " \t\r\n;)")):
            end_step(piped=step.piped if c == "{" else False)
            i += 1
        else:
            put(c)
            i += 1
    end_step()
    return steps, inner


def expand(word, values):
    """Put in the values that this command line itself has set, and the folder for temporary files."""
    def value(m):
        return values.get((m[1] or m[2]).lower().removeprefix("env:"), m[0])
    if "$" in word.text:
        word.text, word.raw = (re.sub(r"\$(?:\{((?:env:)?\w+)\}|((?:env:)?\w+))", value, t) for t in (word.text, word.raw))


def unwrap(step, ps, values):
    """Remove sudo, env, timeout and the like, variable assignments and words such as if and do."""
    words = step.words
    while words:
        first = words[0]
        name = program(first.text)
        second = words[1].text if len(words) > 1 else ""
        if m := re.match(r"(\w+)\+?=", first.bare):
            values[m[1].lower()] = first.text[m.end():] if "$" not in first.text else "$" + m[1]
            words = words[1:]
        elif ps and (m := re.fullmatch(r"(?:\[[\w.\[\]]+\])?\$\{?((?:\w+:)?\w+)[}\w.\[\]]*(\+?=)?(.*)", first.text, re.S)) and (m[2] or second in ("=", "+=")):
            rest = ([Word(m[3], m[3])] if m[3] else []) + words[1:] if m[2] else words[2:]
            key = m[1].lower().removeprefix("env:")
            if len(rest) == 1 and (rest[0].quoted or "$" not in rest[0].text):
                values[key] = os.path.join(tempfile.gettempdir(), "new") if rest[0].text.lower() == "new-temporaryfile" else rest[0].text
                if rest[0].quoted:
                    rest = []
            else:
                values.pop(key, None)
            words = rest
        elif name in KEYWORDS:
            words = words[1:]
        elif second in RUNNERS.get(name, "").split():
            rest = words[2:]
            while rest and rest[0].text.startswith("-"):
                rest = rest[2:] if rest[0].text in ("--with", "--python", "-p", "--package", "--group", "--extra", "--directory", "--project", "--from", "-c") else rest[1:]
            if not rest:
                break
            words = rest
        elif name in RUNNERS and program(second) in TOOLS:
            words = words[1:]
        elif re.sub(r"[\d.]+$", "", name) in ("python", "py") and second == "-m" and len(words) > 2:
            words = words[2:]
        elif name in WRAPPERS and len(words) > 1:
            takes, rest = WRAPPERS[name].split(), words[1:]
            while rest and rest[0].text.startswith("-"):
                rest = rest[2:] if rest[0].text in takes else rest[1:]
            if name in ("timeout", "flock") and rest:
                rest = rest[1:]
            if not rest:
                break
            step.piped = step.piped or name == "xargs"
            words = rest
        else:
            break
    step.words = words
    return step


def read(command, ps=False, cwd=None, depth=0, files=None, values=None):
    """(steps, scripts): every program call, also inside other shells, and the source text given to interpreters."""
    if depth > 6:
        raise ValueError("commands inside commands, more than six levels deep")
    cwd, files = Path(cwd or os.getcwd()), {} if files is None else files
    temp = tempfile.gettempdir()
    values = {"tmpdir": temp, "temp": temp, "tmp": temp} if values is None else values
    known, last, stack, saved, scope = True, (cwd, True), [], {}, ()
    found, scripts, before = [], [], None
    steps, inner = lex(command.replace("\r\n", "\n"), ps)

    def more(text, powershell):
        s, x = read(text, powershell, cwd, depth + 1, files, dict(values))
        for step in s:
            step.known = step.known and known
        found.extend(s)
        scripts.extend(x)

    for text in inner:
        more(text, ps)
    for step in steps:
        for bracket in scope:                               # a folder change inside ( ) ends with it
            if bracket not in step.scope:
                cwd, known = saved[bracket]
                break
        for bracket in step.scope:
            saved.setdefault(bracket, (cwd, known))
        scope = step.scope
        values["pwd"], values["oldpwd"] = str(cwd) if known else "$PWD", str(last[0]) if last[1] else "$OLDPWD"
        for w in [*step.words, *step.writes, *step.reads]:
            expand(w, values)
        step = unwrap(step, ps, values)
        for w in [*step.words, *step.writes, *step.reads]:
            w.ps = ps
        step.cwd, step.known, step.source = cwd, known, " ".join(w.text for w in step.words)
        found.append(step)
        name, args = step.name, step.args
        for target in step.writes:
            if step.stdin is not None:
                files[target.text] = step.stdin                 # may be run later in the same line
        if name in ("cd", "pushd", "chdir", "set-location", "sl", "push-location"):
            to = next((a for a in args if (not a.startswith("-") or a == "-") and a.lower() != "/d"), "~")
            if name.startswith("push"):
                stack.append((cwd, known))
            here = (cwd, known)
            if to == "-":
                cwd, known = last
            elif "$" in to or "%" in to:
                known = False
            else:
                to = os.path.expanduser(drive(slashes(to, ps), ps))
                cwd, known = Path(os.path.normpath(cwd / to)), known or os.path.isabs(to)
            last = here
        elif name in ("popd", "pop-location"):
            last = (cwd, known)
            cwd, known = stack.pop() if stack else (cwd, False)
        elif name == "find" and any(a in ("-exec", "-execdir", "-ok", "-okdir") for a in args):
            at = next(n for n, a in enumerate(args) if a in ("-exec", "-execdir", "-ok", "-okdir"))
            names = [args[n + 1] for n, a in enumerate(args[:-1]) if a in ("-name", "-iname", "-path")]
            call = [w for w in step.words[at + 2:] if w.text not in (";", "+")]
            targets = [Word(n, n) for n in names] or [Word("{}", "{}")]
            found.append(Step(words=[x for w in call for x in (targets if w.text == "{}" else [w])], piped=True, cwd=cwd, known=False, source=" ".join(w.text for w in call)))
        elif name == "git" and "foreach" in args:
            more(" ".join(a for a in args[args.index("foreach") + 1:] if a not in ("--recursive", "--quiet")), False)
        elif name in SHELLS or name in POWERSHELLS or name == "cmd":
            power = name in POWERSHELLS
            at = next((n for n, a in enumerate(args) if (re.fullmatch(r"-\w*c", a) if name in SHELLS else a.lower() in ("/c", "//c", "/k") if name == "cmd" else re.fullmatch(r"(?i)-c(o(m(m(a(n(d)?)?)?)?)?)?", a))), None)
            coded = next((args[n + 1] for n, a in enumerate(args[:-1]) if power and re.fullmatch(r"(?i)-e(c|nc?|nco.*)", a)), None)
            script = next((a for a in args if not a.startswith("-") and a not in ("bypass", "Bypass", "unrestricted", "Unrestricted", "RemoteSigned")), None)
            if DOWNLOADS.search(" ".join(step.nested)):
                step.words.append(Word(UNKNOWN, ""))
            if name in SHELLS and any(re.fullmatch(r"-[a-z]*n[a-z]*", a) for a in args):
                pass                                            # only checks the syntax
            elif at is not None:
                more(args[at + 1] if name in SHELLS and at + 1 < len(args) else " ".join(args[at + 1:]), power)
            elif coded is not None:
                try:
                    decoded = base64.b64decode("".join(coded.split()), validate=True).decode("utf-16-le")
                except ValueError:
                    step.parse_error = "The guard could not read the encoded PowerShell command"
                else:
                    more(decoded, True)
            elif step.stdin is not None:
                more(step.stdin, power)
            elif step.piped:
                if before is not None and before.name in ("echo", "printf", "cat", "write-output") and (before.stdin or before.args):
                    more(before.stdin or " ".join(before.args), power)
                else:
                    step.words.append(Word(UNKNOWN, ""))
            elif script:
                start = len(found)
                run_file(script, cwd, files, more, power, ps)
                mark(found[start:])
        elif step.words and re.search(r"\.(sh|ps1|bat|cmd)$|^[^-$]*[\\/][\w-]+$", step.words[0].text, re.I) or name in ("source", ".") and args:
            start = len(found)
            run_file(args[0] if name in ("source", ".") else step.words[0].text, cwd, files, more, step.words[0].text.lower().endswith(".ps1"), ps)
            mark(found[start:])
        elif name in ("eval", "iex", "invoke-expression"):
            if args and not DOWNLOADS.search(" ".join(step.nested)):
                more(" ".join(args), ps)
            else:
                step.words.append(Word(UNKNOWN, ""))
        elif name in ("start-process", "saps", "start"):
            low = [a.lower() for a in args]
            at = next((n for n, a in enumerate(low) if re.fullmatch(r"-a(r\w*)?", a)), len(args))
            what = next((args[n + 1] for n, a in enumerate(low[:-1]) if a == "-filepath"), next((a for a in args[:at] if not a.startswith("-")), ""))
            given = " ".join(args[at + 1:at + 2]).replace(",", " ") if at < len(args) else " ".join(a for a in args if a != what and not a.startswith("-"))
            if what:
                more(quote(what) + " " + given, ps)
        elif (interpreter := re.sub(r"[\d.]+$", "", name)) in INTERPRETERS:
            flags = r"-r|--run" if interpreter == "php" else r"-\w*[ce]|-\w+[pr]|--eval|--print|eval"
            at = next((n for n, a in enumerate(args) if re.fullmatch(flags, a)), None)
            if at is not None and at + 1 < len(args):
                scripts.append(args[at + 1])
            elif step.stdin is not None:
                scripts.append(step.stdin)
            elif step.piped and before is not None and DOWNLOADS.search(before.source) and not [a for a in args if a != "-"]:
                step.words.append(Word(UNKNOWN, ""))
        before = step
    return found, scripts


def mark(steps):
    for step in steps:
        step.from_file = True


def run_file(name, cwd, files, more, power, ps=False):
    """A script of the project is read, so that a push inside it is not missed."""
    text = next((v for k, v in files.items() if slashes(k, True) == slashes(name, True)), None)      # written earlier in the same command
    if text is None:
        path = Path(os.path.normpath(cwd / os.path.expanduser(drive(slashes(name, ps or power), ps))))
        try:
            text = path.read_text(encoding="utf-8", errors="ignore") if path.is_file() and path.stat().st_size < 200_000 else None
        except OSError:
            text = None
    low = name.lower()
    if text and low.endswith((".bat", ".cmd")):
        text = "\n".join(line.lstrip(" \t@") for line in text.splitlines() if not re.match(r"(?i)\s*@?(?:rem\b|::)", line))
    elif text and not re.search(r"\.\w+$", low) and not re.match(r"#!.*\b(?:ba|z|da|k)?sh\b", text):
        text = None                                             # a program, not a script for a shell
    if text:
        more(text, power or low.endswith(".ps1"))


def quote(text):
    return '"' + text + '"' if " " in text else text


def slashes(path, ps):
    """PowerShell takes a backslash as a folder separator also on Linux and macOS; Python does not."""
    return path.replace("\\", "/") if ps else path


def drive(path, ps=False):
    """Paths of Git Bash and WSL, and long or local network names of Windows, in the ordinary form."""
    path = re.sub(r"^file:/+(?=[A-Za-z]:|/)", "", path)
    if os.name == "nt":
        if not ps:          # Git Bash keeps /tmp in the temp folder of Windows; PowerShell reads it as \tmp of the drive
            path = re.sub(r"^/tmp(?=/|$)", lambda _: tempfile.gettempdir().replace("\\", "/"), path)
        path = re.sub(r"^[\\/]{2}[?.][\\/](?=[A-Za-z]:)", "", path)
        path = re.sub(r"^[\\/]{2}(?:localhost|127\.0\.0\.1|\.)[\\/]([A-Za-z])\$", r"\1:", path, flags=re.I)
        path = re.sub(r"^/(?:mnt/)?([a-zA-Z])(?=/|$)", r"\1:", path)
        if re.fullmatch(r"[A-Za-z]:", path):
            path += "\\"
    return path
