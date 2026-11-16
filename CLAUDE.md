# cuse

A general agent harness for a PC: a model drives typed tools (browser, native apps, shell,
files, web) behind a policy gate, with a desktop app and a terminal interface.
Branch `harness`. The repository is private.

## Read first

1. `docs/handoff-harness.md`: where things stand and what is next. Keep it current.
2. `docs/designs/harness.md`: the contract of the harness.
3. `docs/work-orders.md`: every remaining job as a ready brief, in order.
4. The design of whatever you are about to build, in `docs/designs/`:
   `app.md`, `terminal.md`, `hooks.md`, `mcp.md`, `session-search.md`, `gaps.md`,
   `local-models.md`, `local-harness.md`, `distribution.md`, `next-features.md`,
   `app-controls.md`, `parity.md`, `mobile.md`, `sandbox.md`.

The idea to hold on to: more freedom for the agent than any other harness, with stronger
safety. Block harmful targets, not initiative; ask the person only where a wrong guess cannot
be undone.
5. `docs/improvements.md`: the ordered list of work. `docs/status/harness.md`: what is built,
   tested and untested.

## How work is done here

- **Design first.** Every feature has a design file in `docs/designs/` before code, with a
  "Done when" section. If you change the behaviour, change the design in the same commit.
- **A stronger model designs and reviews; Opus subagents build.** Run them at low effort with a detailed brief. At most five at once, each
  with one whole job, files that do not overlap, and the exact files to read.
- **Quality and features before speed.** The owner has time but few tokens. Do a job once and
  properly; resume a builder that was cut off rather than starting a new one; wait for a
  limit to reset rather than commit something half-checked.
- **Finish means run.** Tests, then a live run or the bench, then update `docs/status/` and the
  handoff, then commit and push. `git add -A -- . ':(exclude)@AutomationLog.txt'`.
- **No rule may name a bench task, a site or an app** (`docs/designs/no-hardcoding.md`).

## Layout

- `cuse/`: the harness. `loop.py`, `gate.py`, `llm.py`, `session.py`, `tools/`, `app/` (local
  server and UI), `tui/` (terminal).
- `agent/`: the device layer (browser over CDP, UI Automation, input).
- `desktop/`, `packaging/`: the Tauri shell and the frozen server.
- `bench/`, `scripts/bench_harness.py`: the bench. `tests/`: `pytest`.
- `legacy/`: the retired engine. Nothing imports it.

## Commands

- Tests: `python -m pytest -q`
- One goal: `python -m cuse "goal"`; the app in development: `python -m cuse.app`
- Bench: `python scripts/bench_harness.py --set files` (also `web`, `mixed`, `hard`)
- Installers: `powershell -ExecutionPolicy Bypass -File desktop\build.ps1`

## Safety rules that were learned the hard way

- Never start Chrome or Edge with a new profile folder without
  `agent.web.hidden.seed_profile`: each unseeded start is a failed Windows sign-in and ten lock
  the owner out. One browser at a time. Check the counter around browser runs:
  `([ADSI]"WinNT://$env:COMPUTERNAME/$env:USERNAME,user").BadPasswordAttempts.Value`
- Never stop a program by name; only processes a script started, by id.
- The harness never elevates. Admin windows and UAC prompts go to the owner.
- The agent stays in its working folder and never touches saved logins, credential stores or
  the owner's personal folders. `--yes` is for sandboxes only.
- The bench approver refuses whatever a task does not list. Never loosen it to pass a task.
- The agent installing a library a task needs is wanted. Block harmful targets, not initiative.
