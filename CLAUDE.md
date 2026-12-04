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
   `app-controls.md`, `parity.md`, `mobile.md`, `phone-app.md`, `sandbox.md`, `conversation.md`,
   `live-view.md`, `platform.md`, `bridge.md`, `verification.md`, `core-next.md`, `linux.md`, `research-pane.md`,
   `free-mode.md`.

The idea to hold on to: more freedom for the agent than any other harness, with stronger
safety. Block harmful targets, not initiative; ask the person only where a wrong guess cannot
be undone.
5. `docs/improvements.md`: the ordered list of work. `docs/status/harness.md`: what is built,
   tested and untested.

## How work is done here

- **Design first.** Every feature has a design file in `docs/designs/` before code, with a
  "Done when" section. If you change the behaviour, change the design in the same commit.
- **Four tiers (from 16 Nov).** Each tier does only what the tier below cannot.
  1. **Fable (lead):** designs, and builds or reviews the crucial parts itself: anything in
     `gate.py`, `approve.py`, `hooks.py`, `mcp.py`, `sandbox/`, `app/remote.py`, `app/phone_router.py`, `app/relay_client.py`, `relay/`, and any design
     a weaker model would get wrong. Reads every diff that touches those before a commit.
  2. **Opus (second planner):** takes one design, reads the code it touches, splits it into
     jobs with files that do not overlap, writes a brief per job, hands them to Sonnet,
     then reviews, runs the tests and reports. Effort medium; high only for a hard split.
     Opus writes code itself only where a job is too tangled to brief.
  3. **Sonnet (coder):** one job from one brief. Effort low for a mechanical job, medium when
     the job needs judgement. Never high.
  4. **Haiku:** searching, listing, simple replacements, running a command and reporting its
     output. Effort low. Never design or review.
  If a lead cannot start agents itself, it returns its briefs and the session lead starts them.
  At most five agents at once. Resume a cut-off agent; do not start a new one.
- **Quality and features before speed.** The owner has time but few tokens. Do a job once and
  properly; resume a builder that was cut off rather than starting a new one; wait for a
  limit to reset rather than commit something half-checked.
- **Finish means run.** Tests, then a live run or the bench, then update `docs/status/` and the
  handoff, then commit and push. `git add -A -- . ':(exclude)@AutomationLog.txt'`.
- **No rule may name a bench task, a site or an app** (`docs/designs/no-hardcoding.md`).
- **Claude tooling** (`.claude/`): skills `finish`, `gate-change`, `wsl-test`, `new-design` hold the
  procedures above; `.claude/hooks/cuse_hooks.py` refuses the commands this PC has punished before
  (kill by name, fresh browser profiles, `python -` heredocs, bare `wsl.exe`, long commands) and
  compiles every edited `.py`. If a guard is wrong, fix the guard; never work around it.

## Layout

- `cuse/`: the harness. `loop.py`, `gate.py`, `llm.py`, `session.py`, `tools/`, `app/` (local
  server and UI), `tui/` (terminal).
- `agent/`: the device layer (browser over CDP, UI Automation, input).
- `desktop/`, `packaging/`: the Tauri shell and the frozen server.
- `bench/`, `scripts/bench_harness.py`: the bench. `tests/`: `pytest`.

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
- Elevation (changed 24 Nov: the never-elevate rule is removed). With "Allow administrator
  commands" ticked for a task, cuse starts its own admin helper, the owner clicks that one Windows
  prompt, and cuse then runs admin commands, starts programs elevated and operates elevated windows
  through the helper; every action still passes the gate (`docs/designs/bridge.md`, section 4;
  `docs/designs/computer-use-next.md`). cuse never clicks, reads or auto-accepts a UAC prompt and
  never turns off the secure desktop. Without the tick, admin windows go to the owner.
- CAPTCHAs and bot checks (changed 24 Nov): handed to the owner by default. With the Settings
  switch or the task's tick on, every agent of the run solves every kind with its own tools
  (`browser_look`, `browser_point`), hidden browser and sub-agents included; it asks only for
  codes, e-mail checks, payments and sign-ins not in the vault; never an outside solving service
  (`docs/designs/captcha.md`). Tests and benches use local pages only, never a live third-party
  CAPTCHA.
- The agent stays in its working folder and never touches saved logins, credential stores or
  the owner's personal folders. `--yes` is for sandboxes only.
- The bench approver refuses whatever a task does not list. Never loosen it to pass a task.
- The agent installing a library a task needs is wanted. Block harmful targets, not initiative.
