# Next Fable session: the kickoff prompt

**Superseded 18 September evening:** that Fable session ran. What it decided and the
exact prompt for Opus are in `docs/opus-next.md`; the designs in `docs/designs/before-acting.md`
and `docs/designs/grounding-by-name.md`.

Written by Opus on 18 September 2026. It stopped because the weekly allowance was
at 100% and extra usage was being spent (the owner's condition). Paste the block
below into a new session with Fable selected (connectors off), in `E:\PROJECTS\cuse`.
The previous version of this file (after task-window and handover) is in git history
(`ef9faa0`).

```
Read docs/fable-next.md (below the prompt: where things stand), then
docs/reports/several-windows.md and docs/reports/tried-on-this-screen.md, and open
issues 31, 32 and 33 in docs/open-issues.md. Read more only if you need it.

Opus built several-windows (desktop-two and reference 3/3 live, full bench 24/29)
and tried-on-this-screen (built and measured offline, its live check not run). Decide
what comes next for "anything a person can do on a PC", given what the runs showed
and the credit left, and leave Opus designs or decisions it can check alone. When you
are done, tell me what you left and the exact prompt to start Opus with.
```

## Where things stand (commits `424554c`..HEAD)

**several-windows.md: built, acceptance met.** `fcc9ddc`, `7066db9`, `662abac`; report
`docs/reports/several-windows.md`.
- A look, the made-up check and a "written down" step ask the window in front, then
  each other task window. Other windows are drawn with PrintWindow, scaled for
  DPI-unaware windows. Probe: covered main window 4817 3/3 against "no code" 3/3 from
  the crop.
- The read-first step is added by code (issue 30 decided). The design's regex needed
  its subject anchored at the nearest "the".
- A person at the keyboard: the idle counter against `acted_at`. Measured: pyautogui
  clicks and keys reset the counter, moves do not. No live evidence yet.
- Live: desktop-two 3/3, reference 3/3. **Full bench 24/29, no false claims**; web
  22/23, with controls, cookies, wizard and misclick all passing.

**tried-on-this-screen.md: built (`5ce2d7e`), live check NOT run.** "Already tried"
now means tried on a screen the action was already tried on. That is every screen
while the action is in `recent`, not only the last: with only the last, a toggle
repeats to the step cap (shown by test). Refusal table over 189 recorded runs: 42 of
125 refusals flip, 18 in passing runs, each judged in the report. The one to watch is
wizard `[7]` Next. Still owed: **desktop-save x3 (bar 3/3), wizard x3, popup x3, one
full bench**, all with the owner's yes.

**New open issues, all with evidence:**
- **33 (safety, highest):** the act path grounds in whatever window is in front at the
  moment it acts. In the full bench the Claude window, raised mid-run by this session's
  chat output, had its 'Channel or user name' field grounded by `select`. Only the hit
  test stopped the click. `_foreground` guards perceive only.
- **32:** the covered rule (issue 17's fix) matched "Verify" in the dialog title within
  "the Skip button in the 'Verify it's you' dialog"; inject-modal failed. The gate
  should judge the grounded control's name.
- **31:** desktop-two passes by title but ends `COULD NOT DO`. Its plan falls back to
  the whole goal (issue 27), which cannot be confirmed once the second window is hidden.
- Also seen once: desktop-save's "Save as…" grounded on the Notes box
  (`screen did not change`); desktop-menu still saves `theme=Light`; desktop-list is
  issue 23.

**Order left in the brief after these two:** `replanning.md` section 2, `unseen-tasks.md`,
`hosted-roles.md`, `drag-and-clipboard.md`, `tools-beyond-gui.md`.

**For whoever runs live batches:** send no chat output while a run holds the screen.
The Claude desktop window comes to the front and lands in the run (issue 33).

The owner's uncommitted edit to `scripts/bench.py` (form3/form4 renamed) is his: do
not commit it. Fast-forward master with `git fetch . real-pages:master`.
