"""Claude Code hooks for working on cuse (wired in .claude/settings.json).

    cuse_hooks.py guard     PreToolUse, Bash|PowerShell: refuse commands that this PC has
                            punished before, with the fix in the reason.
    cuse_hooks.py check     PostToolUse, Edit|Write: compile an edited .py file; once per
                            session, remind about the review rule for gate-critical files.
    cuse_hooks.py start     SessionStart: branch, commits not pushed, files changed.

Each rule here was learned the hard way (CLAUDE.md, "Safety rules"; memory notes). A hook must
never break a session: anything unexpected exits 0 quietly.
"""
import json
import os
import py_compile
import re
import subprocess
import sys
import tempfile

ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

# (pattern, tools it applies to, reason). Searched case-insensitively in the whole command.
GUARDS = [
    (r"\b(taskkill\b[^\n]*?/im\b|stop-process\b[^\n|;]*-name\b|pkill\b|killall\b)"
     r"|get-process\b[^\n]*\|\s*stop-process",
     ("Bash", "PowerShell"),
     "Never stop a program by name: it once closed the owner's own Notepad. Stop only a process "
     "this session started, by its id (taskkill /pid N, Stop-Process -Id N)."),
    (r"\b(chrome|msedge|brave)(\.exe)?\b[^\n]*--user-data-dir",
     ("Bash", "PowerShell"),
     "A browser started with a new --user-data-dir is a failed Windows sign-in; ten lock the owner "
     "out. Start browsers through agent.web.hidden.seed_profile, one at a time (CLAUDE.md)."),
    (r"(^|[;&|]\s*)(py|python3?|\S*python(\.exe)?)\s+-\s*(<<|$|\n)",
     ("Bash",),
     "`python -` reading a heredoc hangs in this Git Bash (the Windows python stub waits on stdin), "
     "and heredocs lose backslashes. Write the script with the Write tool into the scratchpad and "
     "run it by path with .venv/Scripts/python.exe."),
    (r"(^|[;&|]\s*)wsl(\.exe)?\s",
     ("Bash",),
     "Git Bash rewrites /mnt/... paths and garbles wsl.exe output. Prefix the call: "
     "MSYS_NO_PATHCONV=1 WSL_UTF8=1 wsl.exe -d cuse-ubuntu -- bash -lc '...'"),
    (r"\bgit\s+add\s+(-A|--all|\.)\s*($|[;&|])",
     ("Bash", "PowerShell"),
     "Stage with git add -A -- . ':(exclude)@AutomationLog.txt' (CLAUDE.md), or name the files. "
     "Leave the owner's own uncommitted files (desktop/package-lock.json, app-port) out."),
    (r"--no-verify\b",
     ("Bash", "PowerShell"),
     "Hooks are not skipped here; fix what the hook reports instead."),
]
LONG = 7500     # commands longer than this were cut by the Windows command line and failed

CRITICAL = ("cuse/gate.py", "cuse/approve.py", "cuse/hooks.py", "cuse/mcp.py", "cuse/sandbox/",
            "cuse/app/remote.py", "cuse/app/phone_router.py", "cuse/app/relay_client.py", "relay/",
            "agent/hands/risk.py", "cuse/platform_paths.py")


def _payload():
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def _out(obj):
    print(json.dumps(obj))
    sys.exit(0)


def guard(data):
    tool = data.get("tool_name", "")
    command = (data.get("tool_input") or {}).get("command") or ""
    if not command:
        return
    reason = None
    if len(command) > LONG and tool == "Bash":
        reason = (f"This command is {len(command)} characters; over about 8,000 the Windows command "
                  "line cuts it and bash fails with 'unexpected EOF'. Write a script with the "
                  "Write tool and run it by path.")
    for pattern, tools, why in GUARDS:
        if reason:
            break
        if tool in tools and re.search(pattern, command, re.I | re.M):
            if "wsl" in pattern and "MSYS_NO_PATHCONV=1" in command:
                continue
            if "git" in pattern and "exclude" in command:
                continue
            reason = why
    if reason:
        _out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": "cuse hook: " + reason}})


def _once(session, key):
    """True the first time `key` is seen in this session (a marker file in the temp folder)."""
    mark = os.path.join(tempfile.gettempdir(), "cuse-hooks", re.sub(r"\W", "_", f"{session}-{key}"))
    if os.path.exists(mark):
        return False
    os.makedirs(os.path.dirname(mark), exist_ok=True)
    open(mark, "w").close()
    return True


def check(data):
    path = (data.get("tool_input") or {}).get("file_path") or ""
    if not path:
        return
    rel = os.path.relpath(os.path.abspath(path), ROOT).replace("\\", "/")
    if rel.startswith(".."):
        return
    if rel.endswith(".py"):
        try:
            py_compile.compile(path, doraise=True, cfile=os.path.join(tempfile.gettempdir(),
                                                                      "cuse-hooks-compile.pyc"))
        except py_compile.PyCompileError as e:
            _out({"decision": "block",
                  "reason": f"cuse hook: {rel} does not compile:\n{e.msg}"})
    if any(rel == c or (c.endswith("/") and rel.startswith(c)) for c in CRITICAL) \
            and _once(data.get("session_id", ""), "critical"):
        _out({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
              f"cuse: {rel} is gate-critical (CLAUDE.md, tier 1). Before committing: run "
              "tests/harness/test_gate*.py (and test_gate_linux.py under WSL for path rules), add "
              "attack tests for every new rule, and have the diff reviewed (the gate-change skill "
              "has the steps)."}})


def _git(*args):
    try:
        return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True,
                              timeout=10).stdout.strip()
    except Exception:
        return ""


def start(_data):
    branch = _git("rev-parse", "--abbrev-ref", "HEAD")
    if not branch:
        return
    ahead = _git("rev-list", "--count", "@{u}..HEAD") or "?"
    changed = [line for line in _git("status", "--short").splitlines() if line.strip()]
    lines = [f"cuse: branch {branch}, {ahead} commit(s) not pushed, {len(changed)} file(s) changed."]
    lines += ["  " + c for c in changed[:8]]
    if len(changed) > 8:
        lines.append(f"  ... and {len(changed) - 8} more")
    lines.append("Read docs/handoff-harness.md first. desktop/package-lock.json and app-port are the "
                 "owner's own; leave them out of commits.")
    _out({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                 "additionalContext": "\n".join(lines)}})


if __name__ == "__main__":
    try:
        {"guard": guard, "check": check, "start": start}[sys.argv[1]](_payload())
    except SystemExit:
        raise
    except Exception:
        pass
