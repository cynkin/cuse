# Review: Codex's uncommitted interface changes (15 Nov 2026)

Scope: the uncommitted changes under `cuse/app/ui`, `cuse/app/window.py`, `agent/panel` and
`tests/test_hands.py`, plus the new `cuse/app/ui/views/harness.js`. I tested them against the mock
server and the real server (`python -m cuse.app --no-window`, no task started), in light and
dark, at 1280 and 800 wide. The console showed no errors. `pytest tests/test_hands.py`: 19 passed.
Nothing is committed.

## Bugs, most serious first

1. **`app.css` (Codex's lines 494-602, 920-1002 and 1106-1127): the look was replaced and light mode was gone.**
   The appended block set dark colours and `color-scheme: dark` on the base `:root`, so anyone
   whose Windows is in light mode got a black window. "Light" became pink and "Dark" became black
   with a red accent. That red was close to the colour used for errors, so the primary button
   looked like a warning. The block also added gradients, glows, a pulsing halo, a grid
   background, blurred surfaces, 300-640 ms entrance animations with blur and skew, hover
   lifts, shadows on cards and the composer, and blue and green "signal" colours for icons and
   code. Each of these goes against "The look" in `docs/designs/app.md`. **Fixed:** I rewrote the
   appended block. The original neutral palette and ink-blue accent are back for system, light
   and dark, with the contract sizes (260/320 px panels, 6 px radius, 120 ms). I kept every
   new component's layout (Harness, filters, pins, status bar, starter cards, theme cards,
   artifacts) and removed the decoration. The six extra colour themes are still there as
   opt-in choices, with a few accents darkened so white text on them is readable.
   *Owner decision:* `app.md` says light and dark follow the system and there are no coloured
   backgrounds. Keep the extra themes or remove them? Codex's original stylesheet is at
   `C:\Users\Lohith\AppData\Local\Temp\claude\cdd0a3e8d3de7462\dfceb8fd-7059-441f-abc7-a943330d03ea\scratchpad\app.css.codex` until the scratchpad is cleared. Git has only the
   committed version.
2. **`views/harness.js`: table headers merged into one cell, and chart labels appeared in the wrong place.**
   In `h()`, the header labels were adjacent bare strings. Inside a grid or flex row, adjacent
   strings become a single item, so headers read "SUITEFOCUSCASESLAST SCORELAST RUN" on all four
   tables. The chart axis read "100%75%50%25%" on one line. The chart's "Run −11 … Latest" labels
   were positioned against the whole workspace, so they showed up in the left navigation under
   "Back to runs". **Fixed:** each cell now gets its own span (`headRow`), and `.harness-chart` is
   `position: relative`.
3. **`views/sessions.js`: the filter buttons never changed their highlight.** The buttons were
   built once when the panel loaded, so "All" stayed highlighted and `aria-pressed` never changed
   when you picked another filter. A filter with no matches said "No runs yet. Start one with New
   task." **Fixed:** the buttons now update on every render, and the empty message names the
   filter.
4. **`app.js`: `openHarness` received the click event as the tab name.** The sidebar's Harness
   button and the strip icon call `openHarness` directly as the click handler, so `harnessTab`
   was set to a `MouseEvent`. No tab was highlighted and arrow-key navigation started from the
   wrong place. **Fixed** with a type check, the same way `openSettings` already handles it.
5. **`index.html` / `app.js`: the window controls showed everywhere but only worked in the
   development window.** Minimize, maximize and close appeared in the browser and in the Tauri
   shell, which has its own native frame, and did nothing there. **Fixed:** they are hidden until
   the pywebview API is present (`pywebviewready`), and the top bar only reserves room for them
   when they show.
6. **`views/run.js`: Pause and Checkpoint on a live run did nothing.** They only showed a
   "UI placeholder" toast, so someone could believe a run was paused while it kept acting.
   **Fixed:** both buttons are removed. Export, Browse, Diagnostics, Preview, Open trace and
   "Export current run" are still placeholders. They are harmless, but their toasts and labels
   speak to a developer ("connect your … API when it is ready", "need your backend"). Owner to
   decide.
7. **`views/run.js`: the approval card invented reasons and showed a developer note.** With no
   `why`, the card showed a made-up reason ("This action can change data…"), and the card
   repeated the tool name. The timeout line ended with "Approval expiry is a backend-provided
   timestamp." **Fixed:** the card shows `why` only when it exists, as it did before, and the
   developer sentence is gone. Keys 1-4 were checked and still answer the request.
8. **`app.js` `renderTelemetry`: the status bar showed the wrong token totals.** It added up
   usage over every event, including the `end` event that already holds the total, so finished
   runs counted twice. It read the token limit from `info.limits` instead of
   `info.config.limits`, so the limit never showed. It used the labels "Gateway online" and
   "Agents". **Fixed:** it uses the `end` total, or adds up `assistant` events while a run is
   going, and reads the correct limit. Against a real session the bar now matches the end card
   (26.6k / 2.0M). The labels are now "Connected", "N active runs" and "This run".
9. **`app.js`: Ctrl+Shift+H opened Harness behind an open sheet.** It was handled before the
   open-sheet check. **Fixed:** it now runs after the check, like the other shortcuts.
10. **`views/sheets.js`: New task crashed when storage was off.** The task draft used
    `localStorage` without `try`, so New task threw an error when storage was unavailable.
    **Fixed:** reads and writes are guarded.
11. **`views/run.js`: the starter cards were not announced as buttons.** They were
    `<button role="listitem">`, which overrides the button role for screen readers. **Fixed:**
    the role is removed.
12. **`views/settings.js` / `sheets.js`: theme names matched the old colours.** They were "Red
    dark" and "Pink light". **Fixed:** they are "Light" and "Dark" again, the swatches match, and
    the cards are keyed by value instead of position.
13. **`window.py`: pressing a top-bar button could start a window drag.** pywebview walks up from
    the pressed element, so every button inside the drag region could drag the window. **Fixed:**
    `DRAG_REGION_DIRECT_TARGET_ONLY = True`, and the title also carries the drag class.
    **Not fixed (owner):** `frameless=True` in WinForms sets `FormBorderStyle.None`. pywebview
    6.2.1 has no hit-testing for frameless windows, so the development window can no longer be
    resized from its edges and Windows snap is lost. Only maximize works. Reverting to a framed
    window is a one-line change.
14. **Inspector "Artifacts": the list misses new files.** It lists the paths from
    `/api/sessions/{id}/changes`, and that route lists backups only. A file the run created has
    no backup, so a real run that "Wrote threshold.txt" showed "No files were changed". To make
    the tab correct, the server needs to report the files a run wrote or created. Not fixed, and
    it needs a server change.

Checked and fine: every string still enters the page as text (`h()`), so there is no HTML
injection. Every route the UI calls exists in `server.py`. `browser: headless|own|everyday` is
accepted by `runs.py` and `store.py`. Panel toggles are still remembered. Listeners are added
once per mount. No horizontal page scroll at 800 px.

## The placeholder views (Harness: Overview, Suites, Runs, Traces, Datasets, Baselines, Schedules)

**All invented.** `harness.js` makes no server calls: every number and name is a constant in the
file. That includes the 91.4% pass rate, "128 of 140", the 2.1% false-claim rate and the 18.6 s
median, the 12-bar trend, the release gates, suites such as "Browser grounding, 24 cases, 92%",
run ids such as `desktop-nightly-017`, the five-step trace, and the datasets, baselines and
schedules. A banner ("Scores and run data are illustrative") and "Demo workspace" labels say
so, but the numbers look real. Every action button only shows a toast. Nothing crashes.

What each would need to be real:
- **Overview:** a server summary of bench results over time: pass rate, verified/total,
  false-claim rate (a claimed "done" the checker rejected), median seconds, and the last N runs.
  The data is in `bench/` results and in session `end` events (`status`, `verified`, `seconds`,
  `usage`).
- **Suites:** a list of bench sets (`files`, `web`, `mixed`, `hard`) with task counts, last score
  and last run time. This means reading `bench/` task files and their latest results. "Run a
  suite" would need a route that starts `scripts/bench_harness.py --set …`, which costs money
  and should ask first.
- **Runs:** stored bench run results (id, set, status, passed/total, duration) and a compare
  endpoint.
- **Traces:** already almost possible today. `GET /api/sessions/{id}/events` returns the full
  log, so the timeline could show a real session's events without any server change.
  Screenshots and DOM evidence would need a file route for session artifacts
  (`/api/sessions/{id}/file` already serves text files only).
- **Datasets, Baselines, Schedules:** no backing data exists. These need new design work.

## The four non-UI files

- **`agent/panel/edge.py`:** `DEFAULTS["edge"]` goes from `True` to `False`, so the full-screen
  coloured border is off unless chosen. The code is correct. But `docs/designs/hands.md` and
  `panel.md` still say the edges run red while a risky action waits. By default that signal is
  now gone, and the design was not updated.
- **`agent/panel/ui/panel.js`:** the same default, plus a one-time migration that turns the edge
  off for existing profiles and records `cuse.screen-edge-preference-v2`. It works, but it
  silently overrides anyone who had turned the edge on deliberately, once.
- **`cuse/app/window.py`:** makes the development window frameless and adds a `WindowControls`
  JS bridge (minimize, maximize/restore through the maximized/restored events, close). It is
  correct for pywebview 6.2.1, since private `_window` and `_attach` are not exposed. I added
  the direct-target drag setting. The loss of edge resizing is above (item 13).
- **`tests/test_hands.py`:** adds `test_screen_edge_overlay_is_opt_in`, which checks the new
  default. Correct, and it passes. The full suite has one unrelated failure in
  `tests/harness/test_bench_harness.py::test_task_file_has_the_sets`, which belongs to another
  builder's files.
