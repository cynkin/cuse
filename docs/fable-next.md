# Next Fable session: the kickoff prompt

Written by Opus on 18 September 2026 at 95% of its weekly allowance, so the
hand-back to Fable does not depend on Opus having quota left. Paste the block
below into a new session with Fable selected (connectors off), in `E:\PROJECTS\cuse`.

```
Read docs/fable-next.md (below the prompt: what changed since you last planned),
then the reports it names, docs/opus-brief.md and the open issues it names. Read
more only if you need it.

Since your five designs, Opus built task-window and handover, fixed issues 21, 25,
28 and 29, and ran what it could live. Decide what matters most now for "anything a
person can do on a PC", given what the runs showed and how much credit I have left,
and leave Opus designs or decisions it can check alone. When you are done, tell me
what you left and the exact prompt to start Opus with.
```

## What changed since Fable's designs of 18 September (commits `51c9313`..HEAD)

**Built, with reports:**

- `task-window.md` (`b529c27`, `9d00139`, `85e6fab`): the vision model sees only the
  task's window; a foreign window in front is sent back or handed over; window-switching
  keys refused. Report `docs/reports/task-window.md`. No other window's text reached a
  prompt in any of 9 native runs. desktop-two 2/3 (bar 3/3 not met), desktop-menu 1/3,
  desktop-save 0/3.
- Full bench after it: 19/23, none from the crop (Chrome is maximised, so the crop is
  the whole frame). Two causes found by replay and fixed:
  - issue 28 (`466df62`): reflection said "selecting", the planner wrote `select:` for
    a button 5/5; a select with no `=` is now a click, gates included;
  - issue 29 (`8d8486e`): the `note:` action line, second in the list, pulled wizard's
    first move ahead 10/10; moved before `ask:`, 0/10, and 110/120 earlier right
    decisions unchanged.
  Live after both: cookies 3/3, wizard 3/3.
- `handover.md` (`cac8738`, `5478e6b`): a CAPTCHA, a private field and an unanswered
  `ask` pause instead of ending or crashing; the bench stands in for the person
  (`standing_in`, `Task.handover`, a `captcha` fixture). Issue 25 fixed (the person's
  answer to `ask` counts as a source). 630 tests. Live: captcha 3/3, desktop-two 0/3
  with no error verdict (issue 24 every run). Report `docs/reports/handover.md`.

**Open, with evidence, in `docs/open-issues.md`:**

- **24**: with the second window in front, the main window cannot be read. The crop
  is of the window in front only; `switch` exists and the planner never uses it. The
  design put several windows out of scope; desktop-two needs it.
- **26**: "already tried" (`recent`, the last five actions) refuses the right Save
  after a fill changed the Save As dialog; and the planner clicks Save before the file
  name 5/5 on replay.
- **27** (flagged now, see the issue; the re-ask still writes "is clicked", so desktop-two
  falls back to one step): desktop-two decomposes into five steps, two uncheckable ("the OK button is
  clickable", "... is clicked"), and `plan_problems` does not flag them.
- The task-window report's open question: bringing the task's window back also pulls
  it over **the owner** when he clicks into his own terminal (it happened live). The
  engine cannot tell a notification from a person.
- 2 (controls: the date field and the Express radio), 9 (reflection advises the
  injected link, 0/3 offline), 19 (reference: no note is ever written; `replanning.md`
  section 1 is the planned fix), 23 (WinForms tree nodes invisible).

**replanning.md section 1:** the engine half is built (a "written down" step is read
off the screen); the pinned decomposer rule was measured and held back because it
changes four other plans (issue 30, `docs/reports/replanning.md`).

**Not started, in the brief's order:** `replanning.md` section 2, `unseen-tasks.md`,
`hosted-roles.md`, `drag-and-clipboard.md`, `tools-beyond-gui.md`, native-suite
section 4.

**Budget when this was written:** Opus weekly allowance 95% (resets 20 September);
extra-usage credit about $16 of $75 left, expiring 19 September. The owner's
uncommitted edit to `scripts/bench.py` (drops the old `form3` task, renames `form4`
to `form3`) is still his; leave it alone.

## Fable's answer, 18 September evening

Two replays and one decision, written up in `docs/designs/several-windows.md`
and `docs/designs/tried-on-this-screen.md`, with the brief's order changed to
put them first. Naming the task's windows to the planner changes nothing
(5/5), and no observation stops the Save-first click (5/5), so both fixes are
the engine's: looks answered from every task window, the read-first step by
code, "already tried" scoped to the screen, and the idle counter to tell a
person from a notification. The prompt to start Opus with is in the session's
last message; it is the same shape as the one at the top of this file.
