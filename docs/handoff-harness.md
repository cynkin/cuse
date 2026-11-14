# Handoff: the harness, 14 Nov 2026

For a fresh session. Read this, then `docs/designs/harness.md` and `docs/status/harness.md`.
Do not re-audit the old engine or re-research other harnesses: that is done and is in the design.

## State

- Branch `harness`, pushed. New package `cuse/`. The old engine moved to `legacy/agent_engine/`
  (14 Nov, `legacy/README.md`); `agent/` is the device layer the harness imports.
- Phase 1 and phase 2 of the design are built: loop, gate, browser, native apps, shell, files,
  web, sub-agents, memory, skills. 570 tests. Bench: 36 tasks, hard set 12/12.
- Nothing is in flight.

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

## The desktop app: where it stands (14 Nov, evening)

Design: `docs/designs/app.md`. Backend `cuse/app/*.py` and interface `cuse/app/ui/` are built and
committed. Run it for development with `python -m cuse.app` (a pywebview window) or
`python -m cuse.app --no-window --dev` and open the printed address. Screenshots of every state:
`runs/app-shots/` (made with `cuse/app/ui/dev/mock_server.py`).

Not done, in order:

1. Server gaps the interface found: session rows need `folder`, `mode`, `workdir`, `toolsets`,
   `model`; `/api/state` needs `first_run`; `/api/policy` returns empty lists although
   `policy.toml` has rules.
2. Interface rough edges: under 1100 px the inspector covers the end card; New task and the
   question card's "Don't answer" were not tried against the real server; remove the leftover
   `window.cuseDebug`; an approval row shows the gate's raw reason (reword in the gate: say what
   and why in a dozen words).
3. A real run started from the app, end to end, with an approval answered in the window.
4. The Tauri shell (`desktop/`): needs Rust (`winget install Rustlang.Rustup`), which the owner
   has not yet agreed to; Node and Visual Studio are installed. The shell starts the server with
   `--no-window --parent-pid`, reads its one JSON line, opens the window. Decide who draws the
   window buttons if the frame is hidden (keep the system frame at first).
5. The sidecar: freeze the server with PyInstaller (`packaging/cuse-server.spec`); Tauri bundles
   the NSIS `.exe` and the `.msi`, per-machine. Unsigned: SmartScreen will warn.
6. `pip install -e .` must be re-run for the `cuse` command to exist.
7. `tests/test_tab.py`: 50 errors at setup ("the extension never gave itself an instance id")
   after the engine move; not yet checked against the commit before it.

Then `docs/improvements.md`, in its order.
