"""Launch the pinned local Codex CLI and parse its native exec events."""

import json
import os
import re
import subprocess
from datetime import datetime, timezone
from uuid import UUID

PUBLIC_ITEMS = {"agent_message", "command_execution", "file_change", "mcp_tool_call", "tool_call", "todo_list", "web_search"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def invocation(agent, cwd, *, skills=None, scratch=None):
    args = [agent["binary"], "exec", "--ignore-user-config", "--no-read-memories", "--no-subagents",
            "--web-search", "disabled", "--ephemeral", "--skip-git-repo-check", "--disable", "remote_plugin",
            "--model", agent["model"], "--effort", agent["effort"], "--json", "-c", 'approval_policy="never"']
    paths = {":minimal": "read", str(cwd): "read" if scratch else "write"}
    paths.update({p: "read" for p in agent["read_paths"]})
    paths.update({p: "deny" for p in agent["deny_paths"]})
    if skills:
        paths[str(skills)] = "read"
    if scratch:
        paths[str(scratch)] = "write"
    if skills and agent["allow_fixture_git"]:
        paths[str(cwd / ".git")] = "write"
    if os.name == "nt":
        if scratch or agent["read_paths"] or agent["deny_paths"] or agent["allow_fixture_git"]:
            raise ValueError("isolated Codex measurement permissions require a supported POSIX host")
        args += ["-c", 'windows.sandbox="unelevated"']
    rules = ", ".join(f"{json.dumps(path)} = {json.dumps(access)}" for path, access in paths.items())
    return args + ["-c", 'default_permissions="measurement"', "-c", "permissions.measurement.filesystem={" + rules + "}",
                   "-c", "permissions.measurement.network.enabled=false", "--cd", str(cwd), "-"]


def execute(argv, cwd, prompt, timeout, scratch=None):
    """Get native stdout directly from the freshly launched process over a pipe."""
    env = os.environ | {"GIT_OPTIONAL_LOCKS": "0", "PYTHONDONTWRITEBYTECODE": "1"}
    if scratch:
        env["TMPDIR"] = str(scratch)
    started = now()
    with subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as process:
        try:
            stdout, _ = process.communicate(prompt, timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            raise ValueError(f"{cwd}: native Codex session exceeded {timeout} seconds") from None
        if process.returncode:
            raise ValueError(f"{cwd}: native Codex process exited {process.returncode}")
        return stdout, {"pid": process.pid, "started": started, "ended": now(), "exit_code": process.returncode}


def native_record(raw):
    """Validate one successful fresh turn and preserve tool IDs, results and final answers."""
    thread = None
    state = "new"
    started, completed, items = {}, set(), []
    try:
        for line in raw.decode("utf-8").splitlines():
            event = json.loads(line)
            kind = event["type"]
            if kind == "thread.started" and state == "new":
                thread = str(UUID(event["thread_id"]))
                state = "thread"
            elif kind == "turn.started" and state == "thread":
                state = "turn"
            elif kind == "turn.completed" and state == "turn":
                state = "done"
            elif state == "turn" and kind.startswith("item."):
                item = event["item"]
                item_id = item["id"]
                if not isinstance(item_id, str) or not item_id.strip() or item_id in completed:
                    raise ValueError("invalid or reused item ID")
                previous = started.setdefault(item_id, item)
                if previous["type"] != item["type"] or previous.get("command") != item.get("command"):
                    raise ValueError("item identity changed")
                if kind == "item.completed":
                    if item["type"] == "command_execution" and (
                            not isinstance(item["command"], str) or type(item["exit_code"]) is not int
                            or not isinstance(item["aggregated_output"], str)):
                        raise ValueError("command did not report command text, exit status and output")
                    if item["type"] == "agent_message" and not isinstance(item["text"], str):
                        raise ValueError("agent answer is missing its text")
                    completed.add(item_id)
                    items.append(item)
                elif kind not in {"item.started", "item.updated"}:
                    raise ValueError("unsupported item event")
            else:
                raise ValueError(f"unexpected {kind} during {state}")
        if state != "done" or any(i not in completed for i, item in started.items()
                                   if item["type"] != "reasoning"):
            raise ValueError("single completed turn and completed tool records required")
        messages = [item for item in items if item["type"] == "agent_message"]
        if not messages or not isinstance(messages[-1]["text"], str) or not messages[-1]["text"].strip():
            raise ValueError("missing final agent answer")
    except (AttributeError, KeyError, TypeError, UnicodeError, ValueError) as error:
        raise ValueError(f"invalid native Codex JSONL: {error}") from None
    return thread, items, messages[-1]


def retained_events(raw):
    """Keep original public event bytes, excluding private reasoning events."""
    lines = []
    for line in raw.splitlines(keepends=True):
        try:
            event = json.loads(line)
            kind = event["type"]
            if kind.startswith("item.") and event["item"]["type"] not in PUBLIC_ITEMS:
                continue
        except (AttributeError, KeyError, TypeError, UnicodeError, ValueError):
            raise ValueError("invalid native Codex JSONL event") from None
        if kind == "error":
            raise ValueError("Codex stream reported an error")
        lines.append(line)
    return b"".join(lines)


def verdict_bytes(final):
    """Extract exact JSON bytes from the attributable final message, preserving layout."""
    text = final["text"]
    fence = re.fullmatch(r"\s*```(?:json)?[ \t]*\r?\n(.*?)\r?\n```\s*", text, re.DOTALL | re.IGNORECASE)
    return (fence[1] if fence else text).encode("utf-8")
