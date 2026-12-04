# Handoff: the harness, 14 Nov 2026

For a fresh session. Read this, then `docs/designs/harness.md` and `docs/status/harness.md`.
Do not re-audit the old engine or re-research other harnesses: that is done and is in the design.

## State

- **Free mode (4 Dec, `docs/designs/free-mode.md`).** Plan steps 1-3 built by an Opus subagent:
  every hard-coded rule is a `policy.toml` setting read by `cuse/policy.py` (the one reader;
  `agent/policy.py` follows it), and `mode = "free"` or `CUSE_FREE=1` sets them all to allow, with
  `[defences]` on and the dollar cap kept. New in every mode: `[sites] blocked` is enforced by the
  harness gate, and a secret in the request is held out of the model and the log (`cuse/held.py`).
  Tier-1 changes waiting for a second reader: `cuse/gate.py` (routing, held cards and secrets,
  blocked sites, system keys, "without deleting", the guard switch), `cuse/approve.py` (unattended
  allow), `cuse/app/phone_router.py` (one laptop-only route). Bench: the files set 8/8 and the four
  injection tasks 4/4, with the default policy and with `CUSE_FREE=1` (status, 4 Dec).
  Next: plan step 4 (hand-off and resume for CAPTCHA and sign-in, interruptions, replanning, drag,
  input without the mouse, large windows, word lists), then MINIMIZE, `demo --real` and local-only
  apps routed to the local model.
- **Research pane (3 Dec, `docs/designs/research-pane.md`).** Built by an Opus subagent and
  reviewed by the session lead: the browser pane became a Browser / Search / Crawl / Data / Sources
  workspace, with new tools `web_crawl` (robots.txt, delay, page cap, same site by default) and
  `web_extract` (tables, JSON-LD, meta, selector records; every row has `_source`; JSON and CSV).
  The person can use the pane: during a run through Take over, after which the model gets a note
  (URL, title, tabs, searches; never typed text); with no run, the pane opens its own isolated,
  seeded browser and offers "Continue from <host>" to the next request. Gate-related changes:
  seven new routes `LAPTOP_ONLY` in `phone_router.py`, and the pane note enters the run as a
  reminder, not as the person's words. Tests pass (see status). Not run live: no real model
  has called the tools, and the pane's own Chrome is untested. Known gap: with `same_site=false`
  the gate judges only the start address, as with `web_fetch` redirects.
  Screens are in `docs/screens/research-pane/`.
- **Linux (1 Dec, `docs/designs/linux.md`).** Design committed. Section 2 (the gate on Linux and
  WSL) is built and committed: `cuse/platform_paths.py`, changes in `cuse/gate.py` and
  `agent/hands/risk.py`, `tests/harness/test_gate_linux.py`. Windows suite: 3083 passed, 1 failed
  (`test_10a_clipboard`, which also fails on the commit before: the PC's clipboard was held). Under
  WSL (`cuse-ubuntu`, a new distro on `D:`) the Linux gate tests pass 217 of 217 and no other gate
  test got worse. Reviewed by an Opus subagent (Fable was out of credits); its three must-fix
  findings are fixed. Fable may still read it when it has credits. OCR on Linux (section 5d: RapidOCR, then Tesseract) and
  `scripts/install-linux.sh` are built; the installer passes in `cuse-ubuntu`, its pacman branch is
  untried until the owner runs it on Arch. Next: phase 1 of the design.
  Status: `docs/status/ubuntu.md`, "Gate (1 Dec)" and "The WSL machine".
- **The phone app (1 Dec, `docs/designs/phone-app.md`).** Built and tried end to end on this PC:
  the relay Worker (`relay/`), the laptop's relay client, the phone router (every desktop route
  classified), the desktop UI over the relay (`transport.js`), the Capacitor Android project
  (`phone/`, `phone/build-apk.ps1` gives a debug APK). Its "As built" section lists what was tried
  and what was not. Next: the owner deploys the relay (`relay/README.md`) and installs the APK;
  then "Stay connected" notifications and APK updates from the laptop (section 7, steps 5-6);
  then, with the owner's yes, remove the tunnel and the old PWA.

- **Computer use next (24/25 Nov, `docs/designs/computer-use-next.md`).** Sections 1-8 are built,
  tested and pushed. Details are in `docs/status/harness.md` (24/25 Nov entry) and
  `docs/compare-computer-use.md` section 12.
  - Elevated device worker: checked live on 24 Nov (two helper bugs found and fixed).
  - Done 24 Nov evening: the app bench (3/4), the screen bench (5/5), sight on the person's
    desktop (30/30), the MCP head-to-head, and the Cua v2 BenchLab tasks (section 12).
  - Next: cuse's background-condition disturbances (front changes, pointer).
  - Next: a cua-driver standard-mode rerun.
  - Next: `npm ci` for the CDB-G02 and CDB-G03 apps.

- **Head-to-head bench (22 Nov).** `scripts/bench_h2h.py` (design `docs/designs/h2h-bench.md`): ten tasks standing
  for OSWorld, WindowsAgentArena, WebVoyager/WebArena, Terminal-Bench and tau-bench, run on cuse and, by hand, on
  other harnesses (`docs/h2h-run-deepseek.md`). First cuse run (Flash), computer use rerun after vision-chrome merged: see bench/results/h2h.md (reviewer cache
  under the 85% target). Open fail: app-editor-save (still writes the file
  with a file tool instead of the app). Rerun app/screen after
  vision-chrome merges. Fixed on the way: `sync_milestones` crashed with NameError (local import).

- Branch `harness`, pushed. New package `cuse/`. The old engine moved to `legacy/agent_engine/`
  (14 Nov, `legacy/README.md`); `agent/` is the device layer the harness imports.
- Phase 1 and phase 2 of the design are built: loop, gate, browser, native apps, shell, files,
  web, sub-agents, memory, skills. 570 tests. Bench: 36 tasks, hard set 12/12.
- Nothing is in flight.

## In flight (15 Nov, afternoon)

Designs for everything left are written: `docs/designs/` `hooks.md`, `mcp.md`,
`session-search.md`, `terminal.md`, `gaps.md`, `local-models.md`, `distribution.md`,
`next-features.md` (features 4 to 10). `CLAUDE.md` at the root points at them.

Five Opus builders were started, each owning its own files. Each writes a status file when done;
none commits. Whoever picks this up: read the status file, check the work (tests, then a live
run), commit, then start the next job.

| Job | Design | Status file | Files |
|---|---|---|---|
| Hooks, follow-ups (`loop.run(follow_up=)`), lone `update_plan`, compaction limit | `hooks.md`, `terminal.md`, `gaps.md` 2, `local-models.md` 1 and 3 | `docs/status/loop-features.md` | `cuse/loop.py`, `config.py`, `hooks.py`, `prompts.py`, `verify.py`, `cuse.toml` |
| Gaps 9, 1, 6, 7, 3, 4, 5, 8, 10 | `gaps.md` | `docs/status/gaps.md` | `cuse/gate.py`, `tools/browser.py`, `bench/` |
| Terminal interface | `terminal.md` | `docs/status/terminal.md` | `cuse/tui/`, `cuse/cli.py`, `cuse/summary.py` |
| Session search; Ollama settings and measurement | `session-search.md`, `local-models.md` | `docs/status/session-search.md`, `local-models.md` | `cuse/search.py`, `cuse/llm.py`, `tools/memory.py`, `app/server.py` |
| Review of Codex's uncommitted UI changes | `app.md` | `docs/reviews/codex-ui-15-nov.md` | `cuse/app/ui/`, `agent/panel/` |

State when the usage limit cut in (15 Nov): the Codex review is committed (2681d9c). The loop
job is finished and reported (`docs/status/loop-features.md`, 850 tests pass) but NOT committed.
The MCP client was started as a sixth job (`docs/status/mcp.md`, same loop files). The gate,
terminal and search jobs had not reported. Check `git status` and each status file before
trusting any of it. Still to apply by hand: `scripts/bench_harness.py` must read `[[task.hooks]]`
(and `[task.mcp.*]`) into the config and know the `hooks` set; `test_task_file_has_the_sets`
has stale counts; the terminal must call `loop.run(follow_up=)`.

16 Nov: the four interrupted jobs were resumed and a sixth started: real app controls, Harness
views on real data, and motion (`app-controls.md`, status `docs/status/app-controls.md`).
New designs, not started: `parity.md` (features and optimisations from Claude Code and dsh;
its Job 0 audit comes first), `local-harness.md` (profiles, constrained tool calls, planner and
executor), `mobile.md` (the phone app, built last).
Order after the jobs in flight: commit them; parity Job 0; parity O1, O8, O4, F1, F7, F8;
`local-harness.md` 1 to 3; the compiled build; `next-features.md` 4 to 10; the rest of parity;
`mobile.md`.

Then, in order: the MCP client (`mcp.md`, after the loop job, same files), Ubuntu fixes the
terminal job lists, the compiled release build (`distribution.md`), then `next-features.md` 4 to 10.

Open decision for the owner: ship under MIT or a proprietary licence (`distribution.md`, 6).

## Rules that cost a day to learn

- **Never start Chrome or Edge with a new profile folder without `agent.web.hidden.seed_profile`.**
  Each unseeded one is a failed Windows sign-in; ten in ten minutes lock the owner out. Verified.
  `legacy/scripts/bench.py` `open_page` (the owner's file) still does it.
- The agent must stay in its working folder. The first bench left files in the owner's home.
- `--yes` answers every approval: sandboxes only, never real accounts.
- `everyday` browser mode can close a tab the owner opened. Do not use it until fixed.
- Jev is the checker, not the driver. The owner has not objected; confirm if it comes up.

## Next, in order

1. Re-run the files, web and mixed sets after the fixes, and run the same goals through the old
   engine (`legacy/scripts/demo.py`) for the comparison the redesign was for.
2. Use the native-app tools in whole runs: add bench tasks that need Notepad, Calculator, a
   file dialog, and one mixed browser-plus-app goal.
3. An OS-level sandbox for `shell_run` (the gate cannot see inside scripts).
4. The panel (`agent/panel`) as the approver and live view; fix `everyday` browser mode.
5. Visible-browser runs on real sites with the owner watching.
6. Done 14 Nov: the old engine is in `legacy/` (`legacy/agent_engine/`, `legacy/scripts/`,
   `legacy/tests/`), after `docs/reports/harness-vs-engine.md`.

- The owner wants initiative: the agent may install a library a task needs without asking.
  Block harmful targets (saved logins, his folders, money, deletes), not initiative.
- The bench approver refuses everything a task does not list; never go back to "yes to all".

## Spending tokens well

- Fable: decisions, interfaces, reviews of what Opus built. Short turns.
- Opus subagents: all building. One brief per job, files disjoint, at most five at once,
  each told exactly which files to read. Each agent costs 100–240k tokens to read itself in,
  so give one agent a whole job rather than three agents a third each.
- Fable is available to the owner only until 15 Nov 2026. After that this file and the design
  are what the next model works from, so keep both current.

## The desktop app: where it stands (15 Nov)

Design: `docs/designs/app.md`. Build: `docs/app-build.md`. Backend `cuse/app/*.py`, interface
`cuse/app/ui/`, Tauri shell `desktop/`, frozen server `packaging/`.

- Built on the owner's PC (Rust and Visual Studio Build Tools 2022 are installed):
  `desktop/src-tauri/target/release/bundle/nsis/cuse_0.1.0_x64-setup.exe` (36 MB) and
  `.../msi/cuse_0.1.0_x64_en-US.msi` (47 MB). Rebuild: `desktopuild.ps1`.
- Checked: the built `cuse.exe` opens its window, starts the server as a child on 127.0.0.1,
  refuses a request without the token, and leaves no process behind when closed. Its home is
  `%APPDATA%\cuse`.
- Checked on the real server with deepseek-flash: a task, an approval answered once, undo, an
  outright refusal, a note mid-run, stop and resume.
- Development window: `python -m cuse.app`.

Not done:

1. Nobody has run the INSTALLER, or done a first run on a PC with no keys: the first-run sheet
   (add a key, test it) has only been seen against mock data.
2. No licence file. The owner must choose one before publishing.
3. Unsigned: SmartScreen warns on download. Publish the SHA-256 beside the files.
4. The server should itself copy bundled skills into the home folder on first start (today
   `packaging/server_entry.py` does it); the bundled default `cuse.toml`/`policy.toml` are unused;
   numpy is pulled in by a dependency and adds size.
5. Links that open a new window are not sent to the default browser yet.
6. The gate asks about `Get-ChildItem | Select-Object` as if it were an overwrite.
7. `tests/test_tab.py`: 50 errors at setup after the engine move; not yet traced.
8. No updater. A user on 0.1.0 must download the next version by hand.

Then `docs/improvements.md`, in its order.

## Handoff, 17 Nov 2026, 12:30 (the designing model's quota ends 13:29; Opus continues)

Read `CLAUDE.md`, then this section, then `docs/work-orders.md`. Designs for everything below
exist; do not redesign, build. The owner's standing wishes: tokens before time (one builder at a
time where files overlap, resume a cut-off builder, never restart); design file before code; no
rule, prompt or code may name a bench task, site or app; his `custom` bench set is held out:
run it for scores only, never read its tasks or traces without his word.

The core goal, in his words: given a laptop, the agent can do anything a person can do, faster.
Seeing the screen and interactive speed are the top priorities.

### Done and pushed today
- Policy layers and locks in the gate (`cuse/policy.py`), provenance on every decision.
- Trust store (`cuse/trust.py`); project hooks and MCP wait in `cfg.untrusted`.
- Vault and sign-in checks (`cuse/vault.py`). Journal of unrepeatable actions (`cuse/journal.py`).
- Seeing the screen (`agent/native/sight.py`, `cuse/tools/screen.py`), gate kinds `by_sight` and
  `synthetic_input`. Vision role is `deepseek:deepseek-flash` only, by his choice; the local MAI-UI
  model is downloaded on the laptop `legion` (reach it by an SSH tunnel to port 11434; do not open
  its firewall) and is used only when he says.
- Interactive speed (`cuse/steps.py` do_steps and replay, `cuse/stats.py`, event waits).
- Live shell, browser pointer, conversations/context/effort, scheduled runs, skill proposals.
- A gate hole closed: a secret posted by a fetcher that is not the first word of a shell line.

### Numbers that matter (all on DeepSeek flash)
- His held-out `custom` set: **5 of 10**. All five failures ended "done" in 5 to 10 steps with a
  wrong file or answer: the agent stops early and the checker agrees. Verification is the
  weakest part of the harness. The designer's own sets (files, mixed) pass 8 of 8, so they
  flatter it.
- After verification was built (17 Nov, not committed; `docs/status/verification.md`): `custom`
  **6 of 10** (the four failures still ended `done`); files 8/8, median 33 s (18 s on 14 Nov);
  mixed 8/8, 66 s (30 s); hard 11/12, 91 s (30 s), with `hard-form-retry` turned from a pass into
  `doubted` (the reviewer cannot see what a submitted form held). The review itself costs 6 to
  57 s a run; the acceptance call about 2 s.
- Screen: text tasks 7 of 8; the vision task 2 of 2 (one run wandered 21 steps).
- Speed: web median per browser action 5.99 s before, 7.06 s after (noise; reading tasks did not
  batch). Time is 57% model, 35% tool, 3% waiting. 40 records: 128 s with do_steps; replay 146 s
  and failed (the model retyped a row twice). Neither target of `bridge.md` 3 is met.
- Local `qwen3:14b`: 0 of 8, from two harness faults (see `work-orders.md`, "State, 17 Nov").

### What to build next, in this order
1. **Verification: built, waiting for the designer's review** (`docs/designs/verification.md`,
   "As built"; `docs/status/verification.md`, "Findings"). Decide: what the reviewer does with
   "cannot tell" on what only an action's moment showed (a submitted form), and whether its time
   (a third model on every run that writes) is acceptable or it should run without thinking or
   on another model. Then commit. Turning the shell sandbox on gives it `run_check`.
2. **W24 long work** (`bridge.md` 2): milestones with checks, budget per milestone, compaction at
   milestone edges, the recovery ladder, identical-call stall, drift check, resume. Wire
   `cuse/journal.py` into `Run.permit` / `Run.call_tool`: `journal.needs(kinds, effect)` decides;
   `begin` before the call (fsynced), `done(confirmed=...)` after, `failed` when it did not
   happen; `guard` before: "done" and "maybe" refuse with the journal's own sentence; `unsettled()`
   is told to the person on resume; `clear` only on the person's yes. `do_steps` and `replay`
   must pass through the same wiring.
3. **Speed, second pass** (`docs/status/speed.md`): `browser_fill_form` makes about 8 round
   trips per field: do the whole form in one page call; `replay` rows from a file or a tool
   result, never retyped by the model; show the time split in the Traces view.
4. **Screen, second pass** (`bridge.md` 1 and 5): confidence on targets, `app_survey`, file-dialog
   and new-window routines, a constrained reply for the mark choice (see `agent/vision.py`
   `MARK_SCHEMA`), the visual claim check (`agent/vision.py` `is_true`), the native pointer, the
   canvas page in a visible browser. The 0-1000 grid in `_ground` is applied only for pictures
   over 1000 pixels: make it a property of the model profile before the local model is used.
5. **W26** (`bridge.md` 4): the `sign_in` browser tool over `vault.secret_for` (the page address,
   frame address and field type must come from the browser, never from the model; set
   `security_auto`, `visible`, `scheduled`, `remote` in the run's state), Settings page, header
   badge, codes from a mail tab. The administrator helper last, and **not run until the owner
   has read its code**: it never clicks or avoids the Windows prompt.
6. **W16 remainder, W17 to W22** (`platform.md`, each section's "Left for the Opus lead").
7. Local model faults, when the owner says the local host is on.

### Rules for whoever continues
- Any diff in `gate.py`, `approve.py`, `policy.py`, `trust.py`, `vault.py`, `journal.py`,
  `hooks.py`, `mcp.py`, `sandbox/` is read line by line before a commit, and gets a test that
  fails without it. When unsure, make the gate ask more, never less.
- After every job: the full suite once (`.venv\Scripts\python.exe -m pytest tests/harness -q`,
  about 7 minutes), the relevant bench set, the status file, this handoff, commit, push.
- Not yet looked at in the app by anyone: every screen built since 16 Nov. Opening the app and
  using it for a day would find more than another feature would.

### Added 17 Nov, 13:00: three more designs (`docs/designs/core-next.md`)
- **A `run_plan`**: a plan as a small JSON program the harness runs, rows read from a file, every
  call through the gate. Replaces replay; the real answer to model time. After verification and W24.
- **B provenance of text**: where each value in an outgoing action came from; private text
  leaving, a destination a page supplied, a page's text in a secret field. **Before W26 is
  switched on.** The gate change is safety-critical: property tests, and ask more, never less.
- **C sharing the PC**: C1 pause when the person uses the mouse or keyboard (build with the
  screen second pass); C2 the agent's own Windows desktop, a spike first.

### Added 17 Nov, afternoon: cores the designer built before leaving (none wired, all lightly checked)

Each file's header says what is left. The owner asked for building over testing in this last
stretch, so treat every one of these as unreviewed code: read it, test it, then wire it.

| File | What it is | To switch on |
|---|---|---|
| `cuse/journal.py` | actions that must not repeat | call from `Run.permit` / `call_tool`, `do_steps`, plans (7 tests exist) |
| `cuse/milestones.py` | long work: checks, budget shares, ladder, resume | create from the plan; `step`, `try_close`, `stuck`; compact at close |
| `cuse/plan.py` | `run_plan`: a JSON program run by the harness | core tool with the same `call` closure as `do_steps`; journal; approver rule for rows |
| `cuse/provenance.py` + gate kind `from_content` | where outgoing text came from | the loop must keep `ctx.state["provenance"]` and label each result's source |
| `agent/presence.py` + `_turn` in `cuse/tools/screen.py` | pause for the person, one key hands back | load `[desktop] handover = "on"`, `handover_key` in `config.py`; the pill; Settings; also the browser and app tools' real input |
| `cuse/vault.py` | sign-in checks and the vault | the `sign_in` browser tool, Settings, badge (tests exist) |
| `cuse/elevated.py` | administrator helper | `ENABLED = False`. **Never run. The owner reads it first.** |
| `cuse/tools/screen.py` | confidence on a mark, `[screen] grid` | set `grid = 1000` when MAI-UI returns to the vision chain |
| `agent/native/desktop_spike.py` | the agent's own desktop | see `docs/status/agent-desktop.md`: seeing and typing work, clicking did not on tkinter |

Order suggested: verification (in flight) -> journal + milestones together -> `run_plan` ->
provenance switched on (watch the ask counts) -> presence -> sign-in tool -> the rest.

## 17 Nov (Opus): journal and milestones wired (W24)

- `Run.journalled`: a non-core, non-read call whose gate kind is outside this PC (journal.needs) is written to journal.jsonl before it runs; done/cleared after. A repeat with the same arguments is refused; on resume the driver is told of unsettled entries.
- Plan steps are milestones (progress.json): budget share per step, ladder line added to stall reminders; a step marked done in the plan closes its milestone (no per-step check; the finish review is the check). milestones.step now extends the budget after a rung, so it does not fire every step.
- Tests 1497 pass. Bench: hard all run pass (form-retry done), mixed 8/8.
- Not done: compaction at closed_record(), resume from resume_point(), per-milestone checks.


## 17 Nov (Opus): run_plan wired; UI pass

- `run_plan` is a core tool (cuse/tools/core.py -> Steps.plan in cuse/steps.py -> plan.run). Every call goes through Run.prepare/call_tool (gate, person, hooks, journal) and is logged as a substep; core tools other than wait are not offered inside a plan. check=true previews.
- speed-register-40: pass, 18 steps, 150 s (do_steps alone was 128 s); model time 42 s, tool 63 s. The driver called run_plan 6 times (plans stopped and were resent). Next: find why plans stop (expect text, surprises) so one plan covers the 40 rows.
- UI pass (Opus subagent): approval digit keys guarded (no repeat, not in fields, 0.8 s after the card shows), buttons lock after one answer; under 760 px the runs panel floats. Checked on the mock server only.


## 20 Nov (Opus): provenance and the pause switched on; what of the designer's work is in

- Provenance: `Run.label` gives every ok result to `ctx.state["provenance"]` (outside: web, browser,
  MCP, app, screen; private: reads outside the working folder, memory; own: the rest), substeps
  too. The gate's `from_content` was already built. Bench: no `from_content` ask on speed, files,
  mixed or hard.
- The pause: `agent.primitives.TURN` / `check_turn()`, called at the start of every borrowed real
  input in `agent/native/window.py`; armed by `Run` when `[desktop] handover = "on"`, cleared at
  `end`. Browser input goes over CDP, not the OS, so it needs none. Pill and Settings: not done
  (the UI is another session's for now).
- run_plan: a preview (check=true) is never refused for max_rows. The 40-record task still does
  row 1 by hand and copies the rest to a new file before one plan runs all 39 rows; 150-180 s.
- Acceptance: a path with * ? [ is a pattern, met by any match (files-photo-dates had failed on a
  literal "photos/*.json").
- Bench 20 Nov: speed 1/1 (180 s), files 7/8 before the pattern fix, mixed 8/8, hard 12/12
  (local driver skipped). Tests 1502 passed.

| From the designer | State |
|---|---|
| verification (acceptance, reviewer, doubted) | in |
| journal | in (single calls, do_steps, run_plan) |
| milestones | partly: budget shares and ladder in; per-milestone checks, compaction at close, resume_point not |
| run_plan | in; replay does not yet offer a plan |
| provenance | in |
| presence (C1) | screen and app input in; pill and Settings not |
| vault + sign_in (W26) | vault built, tool not |
| administrator helper | off by the owner's rule, unreviewed |
| own desktop (C2) | spike only; clicking fails |
| screen second pass, speed second pass | not started (W16-W22 done 20-21 Nov, platform.md) |
| local model faults | waiting for the local host |

## 22 Nov (Opus, side session): backend for processes, cost limit, presets, plugins

See the 22 Nov section of `docs/status/harness.md`. New routes for the UI session:
`GET /api/processes` (rows: pid, command, kind, started, state running|ended|stopped, session),
`POST /api/processes/<pid>/stop` ({stopped, message}; 404 for a pid cuse did not start),
`POST /api/presets` (name, description, brief, mode, toolsets, effort, limits, memory, overwrite),
`POST /api/plugins` ({name, description} or {defaults: true}); `GET/PUT /api/settings` limits now
carry `limit_by` and `cost`. Next: a live run of each (a background server stopped from the app;
a cost-capped run; a creator run that writes a skill; `cuse plugin defaults` then `/page-md`).
loop.py was touched in two places only: budget() and the preset brief in the first message.

## 22 Nov (Opus, side session): vision clicking and everyday Chrome

The C2 row is now: own desktop clicks by sight (29/30 on the sight bench, 0 wrong); screen second
pass: clicking done, keys by sight on the own desktop not. Sight bench on the person's desktop 30/30.
Everyday Chrome falls CDP → extension → UIA/sight. Next: the owner ticks chrome://inspect and runs
`python -m cuse --browser everyday "open example.com and read its heading"`; a grounding fixture
(a spot with no edge region); posted keys on the own desktop. Designs: `vision-click.md`,
`everyday-chrome.md`. Live goal by the driver clicked both targets (2 clicks, 0 misses) once cuse.toml had the screen toolset.

## 23 Nov (Opus, side session): everyday Chrome live; sight goals

CDP into the owner's running Chrome works (prompt-watcher fix). Sight: tool bench 30/30 person,
29/30 + 12/12 own (works while locked); driver goals 4/5 runnable. Is vision clicking complete?
On the person's desktop, yes for clicks (no misses through screen_click); not for whole goals on
the own desktop (app_open of a script there does nothing) or for keys by sight there. Next: those
two, then a larger goal set while the PC stays unlocked.
## 23 Nov (Opus, side session): child sessions

Delegated children are real sessions now (`docs/designs/child-sessions.md`). For the UI:
`GET /api/sessions` rows have `parent` (id or null) and `children` (ids). The parent's event
stream has `{"type": "child", "session", "n", "goal", "kind"}` the moment a child starts. Nest a
child under its parent in the sidebar and link both ways. Old `sub/` children of older sessions
are not migrated.

## 24 Nov (Opus): looser limits, Phase A of the DSH comparison

`docs/designs/looser-limits.md`, status in `docs/status/harness.md`. The owner now wants better
results over minimal tokens.
- Done:
  - cost is the default guard;
  - no step or time cap;
  - new-token counting;
  - 40k results;
  - trim, not stub;
  - no stage 0;
  - 256k trigger;
  - overflow retry;
  - optional plan-first.
- Next:
  - Phase B (each needs a design first):
    - no cache break when a tool set opens mid-run;
    - fork sub-agents on the parent's prefix;
    - measure reasoning_content, then decide. DeepSeek returns 400 without it, so stripping is
      only possible inside a compaction.
  - Phase C: programmatic tool calls, with each inner call gated. That is Fable's work (gate.py).
- Open:
  - web-login fails on the provenance rule (a password from the page into a secret field). The bench
    task needs a way to supply the password, not a looser gate.
  - A live run past 256k.
  - A new installer, so the app gets these changes.

## 24 Nov (Opus): Phase B built

`docs/designs/cache-forks.md` is built and tested. See the status entry of the same date. The probe
answered the reasoning question (case 2).
- Next:
  - keep the PC awake while a run works, and do not count standby against the seconds budget. The
    bench lost a night to it.
  - Phase C: programmatic tool calls, gated per inner call (Fable).
  - A new installer, so the app gets Phase A and B.
- Open:
  - web-login and the provenance rule.
  - Forks in the UI: the copied part shown collapsed (UI session).

## 24 Nov (Opus): Phase C built (run_code)

`docs/designs/run-code.md` is built, attacked and reviewed by Opus in place of Fable. See its "As
built" and "Review (no Fable)" sections and the status entry of the same date.
- **State.**
  - run_code is on for large models where the sandbox is available.
  - The bench pass rate held (28/29, as before).
  - Flash rarely writes programs, so no saving shows yet.
- **Next:**
  - A new installer, so the app gets Phases A to C (`cuse_tools.py` is not a data file in the
    frozen build; run_code is off there for want of a plain Python).
  - The two direct-call follow-ups from the review:
    - a direct `web_fetch` whose address carries private text is never checked (a read does
      not "leave");
    - `provenance.verdict` matches named places by substring.
- **Open:**
  - web-login and the provenance rule.
  - Forks in the UI.
