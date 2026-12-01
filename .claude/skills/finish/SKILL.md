---
name: finish
description: Close out a piece of cuse work the way CLAUDE.md's "Finish means run" requires - targeted tests, then a live run or the bench, then docs/status and the handoff, then a commit (and a push when the owner asked). Use when a feature or fix is built and you are about to say it is done, or when the user says "finish", "wrap up", "commit this" or "ship it" on cuse.
---

# Finish a piece of cuse work

Work is not done until each step below has happened or is named as not done. Do them in order;
stop and report at the first failure rather than pressing on.

## 1. Tests, narrowest first

- The tests for the files you touched: `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider <files>`.
  Find them with Grep for the module name under `tests/`.
- Gate-critical files (`cuse/gate.py`, `approve.py`, `hooks.py`, `mcp.py`, `sandbox/`,
  `agent/hands/risk.py`, `cuse/platform_paths.py`): also every `tests/harness/test_gate*.py`, and
  `test_gate_linux.py` under WSL (the `wsl-test` skill). Follow the `gate-change` skill.
- Then the whole suite in the background: `.venv/Scripts/python.exe -m pytest -q -x --timeout 300`
  (run_in_background; it takes minutes). Known, unrelated failure: `test_10a_clipboard` fails when
  the PC's clipboard is held; it fails on the commit before too. Say so rather than hiding it.
- Compare against HEAD before calling a failure yours: `git stash` is not allowed with the owner's
  uncommitted files present, so check out HEAD in a temporary worktree and run the same test there.

## 2. A live run or the bench

- Pick the bench set that exercises the change: `.venv/Scripts/python.exe scripts/bench_harness.py --list`,
  then `--set files|web|mixed|hard|hooks|mcp|app|skills|screen|speed` or `--only <ids>`.
  Bench runs need no yes. Live runs that take over the screen: one at a time, stay quiet while
  they run, and never start a browser with a fresh profile (CLAUDE.md, safety rules).
- No bench task, site or app may be named in a rule to make it pass (`docs/designs/no-hardcoding.md`).

## 3. Docs, in the same commit

- `docs/status/<area>.md`: what is built, tested, untested, with the numbers you measured.
- `docs/handoff-harness.md`: the entry for this work, ending with "Next: ...".
- The design in `docs/designs/` if behaviour changed: update it, keep its "Done when" honest.

## 4. Commit (and push only when asked or already agreed)

- Stage by name, or `git add -A -- . ':(exclude)@AutomationLog.txt'`. Never stage
  `desktop/package-lock.json` or `app-port` (the owner's), `.env`, `*.dat`, `*.key`.
- Message: what changed and why in plain words, then the Co-Authored-By line.
- Branch is `harness`; `git push origin harness`. Pushing is allowed on this project, but say
  what you pushed.

## 5. Report

Lead with what is now true, then what is not verified (for example "pacman branch untried").
