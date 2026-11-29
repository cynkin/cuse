"""The live local CAPTCHA check (docs/designs/captcha.md, "Live local check").

    python scripts/captcha_live.py [--pages grid,slider,text] [--steps 25] [--seed 3] [--timeout 600]

Serves tests/fixtures/captcha on 127.0.0.1, runs cuse once per page with the bot-checks tick on
(`--bot-checks`, the same per-run option as the app's new-task tick) in a hidden browser, and prints
a table. BadPasswordAttempts is read before and after (Windows; a seeded profile is used by
agent.web.hidden). Local pages only. It stops only the process it started, by id.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "captcha"
GOAL = ("Open {url} in the browser, pass the check on the page, then type the name Ada in the Name "
        "field and press Save. Tell me the page title when you are done.")
TITLE = re.compile(r"\[cuse\] (?:Saved|Solved|Check)[^\"\\\n<`*]*")


def bad_password_attempts() -> str:
    cmd = '([ADSI]"WinNT://$env:COMPUTERNAME/$env:USERNAME,user").BadPasswordAttempts.Value'
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True,
                             text=True, timeout=60)
        return out.stdout.strip() or f"? ({out.stderr.strip()[:80]})"
    except Exception as e:                      # noqa: BLE001
        return f"? ({e})"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):                  # no console noise
        pass


def serve() -> tuple[http.server.ThreadingHTTPServer, int]:
    handler = functools.partial(Quiet, directory=str(FIXTURES))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_address[1]


def stop_tree(proc: subprocess.Popen) -> None:
    """End the process we started, and its children, by id (never by name)."""
    subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)


def run_one(page: str, url: str, steps: int, timeout: int, work: Path) -> dict:
    cmd = [sys.executable, "-m", "cuse", "--plain", "--json", "--no-banner", "--mode", "goal",
           "--toolsets", "core,browser", "--browser", "headless", "--bot-checks", "--steps", str(steps),
           "--workdir", str(work), GOAL.format(url=url)]
    t0 = time.time()
    proc = subprocess.Popen(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    timed_out = False
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        stop_tree(proc)
        out, _ = proc.communicate()
    row = {"page": page, "status": "timeout" if timed_out else "?", "title": "", "steps": 0,
           "seconds": round(time.time() - t0), "cost": 0.0, "session": "", "answer": ""}
    m = re.search(r"^session (\S+)", out, re.M)
    row["session"] = m.group(1) if m else ""
    for line in reversed(out.strip().splitlines()):
        if line.startswith("{"):
            try:
                o = json.loads(line)
            except ValueError:
                continue
            row.update(status=o.get("status", "?"), steps=o.get("steps", 0), seconds=round(o.get("seconds", 0)),
                       cost=float((o.get("usage") or {}).get("cost", 0) or 0), answer=str(o.get("answer", "")))
            break
    else:
        row["answer"] = out.strip()[-300:]
    row["title"] = reached_title(row["session"])
    return row


def reached_title(session: str) -> str:
    """The last '[cuse] ...' title the browser reported, read off the session log."""
    if not session:
        return ""
    for log in (ROOT / "runs" / "sessions").glob(f"{session}*/events.jsonl"):
        found = TITLE.findall(log.read_text(encoding="utf-8", errors="replace"))
        for t in reversed(found):
            if "Saved" in t or "Solved" in t:
                return t.strip()
        return found[-1].strip() if found else ""
    return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", default="grid,slider,text")
    ap.add_argument("--steps", type=int, default=25)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=600)
    args = ap.parse_args()

    before = bad_password_attempts()
    print(f"BadPasswordAttempts before: {before}")
    server, port = serve()
    rows = []
    try:
        for page in [p.strip() for p in args.pages.split(",") if p.strip()]:
            with tempfile.TemporaryDirectory(prefix="captcha-live-") as work:
                url = f"http://127.0.0.1:{port}/{page}.html?seed={args.seed}"
                print(f"running {page}: {url}", flush=True)
                rows.append(run_one(page, url, args.steps, args.timeout, Path(work)))
                print(f"  -> {rows[-1]['status']} {rows[-1]['title']}", flush=True)
    finally:
        server.shutdown()
    after = bad_password_attempts()

    print(f"\n{'page':<8} {'status':<14} {'title reached':<34} {'steps':>5} {'sec':>5} {'cost':>9}  session")
    for r in rows:
        print(f"{r['page']:<8} {r['status']:<14} {r['title'][:34]:<34} {r['steps']:>5} {r['seconds']:>5} "
              f"${r['cost']:>8.4f}  {r['session']}")
    print(f"total cost ${sum(r['cost'] for r in rows):.4f}")
    print(f"BadPasswordAttempts before: {before}   after: {after}")
    (ROOT / "runs" / "captcha_live.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
