# Handoff: the harness, 14 Nov 2026

For a fresh session. Read this, then `docs/designs/harness.md` and `docs/status/harness.md`.
Do not re-audit the old engine or re-research other harnesses: that is done and is in the design.

## State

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
