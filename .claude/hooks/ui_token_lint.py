"""Token lint for the cuse UI (docs/designs/app-v4.md, "Tokens only").

As a PreToolUse hook (Edit, Write, MultiEdit): refuses an edit to cuse/app/ui/ that ADDS a raw
colour, easing or duration outside cuse/app/ui/tokens.css. Values already in the file are not
counted, so the old CSS can be migrated step by step: the count can only go down.

    python .claude/hooks/ui_token_lint.py hook     (reads the hook payload on stdin)
    python .claude/hooks/ui_token_lint.py --all    (reports every raw value; exit 1 if any)
"""
import json
import os
import re
import sys
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
UI = "cuse/app/ui/"
SKIP = ("cuse/app/ui/tokens.css", "cuse/app/ui/vendor/", "cuse/app/ui/dev/")
EXTS = (".css", ".js", ".html")

HEX = r"(?<![\w&-])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])"
FUNC = r"\b(?:rgba?|hsla?|oklch|cubic-bezier)\(\s*[\d.]"   # var() inside rgb(...) is not matched
DUR = r"(?<![\w.-])\d+(?:\.\d+)?m?s\b"
MOTION_PROP = re.compile(r"\b(transition|animation)[\w-]*\s*:", re.I)


def _rel(path):
    return os.path.relpath(os.path.abspath(path), ROOT).replace("\\", "/")


def _watched(rel):
    return rel.startswith(UI) and rel.endswith(EXTS) and not rel.startswith(SKIP)


def raw_values(text, rel):
    """The raw values in `text` that should be tokens, as a Counter."""
    found = Counter()
    css = rel.endswith(".css") or rel.endswith(".html")
    for line in text.splitlines():
        if "theme-color" in line:                     # <meta name="theme-color"> needs a literal
            continue
        stripped = line.strip()
        if css and stripped.endswith("{"):            # a selector line: '#id' is not a colour
            continue
        for m in re.finditer(HEX, line):
            value = m.group(0)
            if not css and len(value) < 7:            # in JS, '#abc' is usually an id
                continue
            found[value.lower()] += 1
        for m in re.finditer(FUNC, line, re.I):
            found[m.group(0).split("(")[0].lower() + "(…)"] += 1
        if css and MOTION_PROP.search(line):
            for m in re.finditer(DUR, line):
                found[m.group(0)] += 1
    return found


def added(before, after, rel):
    """Raw values present in `after` more often than in `before`."""
    b, a = raw_values(before, rel), raw_values(after, rel)
    return {v: n - b.get(v, 0) for v, n in a.items() if n > b.get(v, 0)}


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def hook():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    tool = data.get("tool_name", "")
    inp = data.get("tool_input") or {}
    path = inp.get("file_path") or ""
    if not path:
        return
    rel = _rel(path)
    if not _watched(rel):
        return
    if tool == "Write":
        new = added(_read(path), inp.get("content") or "", rel)
    elif tool == "Edit":
        new = added(inp.get("old_string") or "", inp.get("new_string") or "", rel)
    elif tool == "MultiEdit":
        new = {}
        for e in inp.get("edits") or []:
            for v, n in added(e.get("old_string") or "", e.get("new_string") or "", rel).items():
                new[v] = new.get(v, 0) + n
    else:
        return
    if not new:
        return
    listed = ", ".join(f"{v} (x{n})" if n > 1 else v for v, n in sorted(new.items()))
    reason = (f"cuse hook: {rel} would add raw values: {listed}. The UI uses tokens only "
              "(docs/designs/app-v4.md, section 1). Add or reuse a token in cuse/app/ui/tokens.css "
              "and write var(--name) here. If this check is wrong, fix the hook; do not work "
              "around it.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))


def report_all():
    total = 0
    for base, _dirs, files in os.walk(os.path.join(ROOT, UI)):
        for name in files:
            path = os.path.join(base, name)
            rel = _rel(path)
            if not _watched(rel):
                continue
            found = raw_values(_read(path), rel)
            n = sum(found.values())
            if n:
                total += n
                top = ", ".join(f"{v} x{c}" for v, c in found.most_common(5))
                print(f"{n:5}  {rel}   ({top})")
    print(f"{total:5}  raw values outside tokens.css")
    return 1 if total else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--all":
        sys.exit(report_all())
    hook()
