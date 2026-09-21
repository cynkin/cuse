# What the owner wants next: twelve capabilities, hardest first

Written 18 September 2026 from the owner's list, checked against the code at
`ab9b4c4`. This is what he asked for and where each thing stands. How to plan it,
what to design, what to leave for later and what to change in this list is
Fable's to decide.

## The order he asked for

Hardest to easiest, so the design time goes where the thinking is hardest. The
ranking below is Opus's reading of "hardest"; it is open to argument.

| Rank | Capability | Exists today | Missing |
|---|---|---|---|
| 1 | **Open-ended goals on sites the agent has never seen** (8) | every bench task is a fixture written for it | the agent working out how an unfamiliar site works; a way to measure this (goal-only tasks on unseen pages and real sites, judged on the outcome); probably a stronger planner for some roles (`designs/hosted-roles.md`) |
| 2 | **Recovery and replanning** (12) | reflection when stuck; effects lines; skipped steps looked at again; `loop.decompose(goal, problems)` re-asks with feedback | investigating instead of failing: did the page change, is it still loading, did the last action fail, did the window change, is something in front, is there another route. Replanning is phase D in `path.md` |
| 3 | **Interruptions** (11) | cookie banners and pop-ups; the covered check and defence 6; effects; `wait` for loading; the dialog in front named | error dialogs in their own windows, Windows notifications, update prompts, connection failures, an expired session in the middle of a task |
| 4 | **Drag and spatial interaction** (9) | `scroll: down/up/top/bottom` only | drag from a place to a place; horizontal scroll; selecting several things (ctrl/shift-click); moving and resizing windows (UIA TransformPattern may do this exactly); drawing; canvas apps such as Photoshop's layer list |
| 5 | **Multi-application workflows** (7) | windows as state, `switch`, `bring_back` (`811c758`) | live 0/3 on desktop-two, from open issues 20 (the description is of the whole screen) and 21 (a looked-up value refused as made up) |
| 6 | **Clipboard and cross-application transfer** (10) | nothing | copy and paste of text, images and files; formatted content kept (HTML/RTF formats); the owner's example is a table from a PDF into Excel with the columns intact |
| 7 | **Email** (4) and **calendar** (5) | nothing specific | probably composed from the rest (web mail or a desktop client, a send gate, date fields already work) or reached through tools; sending is irreversible |
| 8 | **File management and navigation** (2), **CLI operations** (3) | nothing built; `designs/tools-beyond-gui.md` is written | build it, or redesign it in the light of the above |
| 9 (CAPTCHA built 18 Sept; `designs/expired-session.md` for the rest) | **CAPTCHA handed to the person** (1), **sign-in with 2FA** (6) | a CAPTCHA is detected (`loop.BLOCKED`) and the run **ends** (`graph.blocked`); private fields are gated | pause, tell the person, wait while they solve it or sign in, look again and carry on. The agent never solves a CAPTCHA and never types a password or a code |

His words on rank 1, which set the bar for the whole list: it should not need a
benchmark written as "click X, click Y, type Z"; given "book me a flight to
Delhi for Friday under ₹8,000", the agent has to work out how that site works.

## Open items that bear on the list

From `docs/open-issues.md` and the last two reports:

- **20**: native tasks describe the whole desktop, not the task's window
  (blocks 5, 6 and most native work);
- **21**: a value read with `look` is refused as made up (blocks 5);
- **22**: an `ask` crashes a bench run (matters for rank 9, and for any task
  that hands over);
- **19**: the planner never writes a note, so the reference task fails 0/3.
  Replays say wording does not fix it (bears on 2 and on long tasks);
- **23**: WinForms tree nodes are invisible on PowerShell 5.1;
- the full bench has not been run since working-notes changed the prompt for
  every task, and native-suite did not recheck desktop-form x3.
- An uncommitted edit to `scripts/bench.py` removes the `form3` task and renames
  `form4` to `form3`. It is the owner's working copy; leave it alone.

## The budget as it stands

- Fable: about **$24** of usage credit left, and it **expires on 19 September**.
  After that Opus builds alone, with nobody reviewing, from whatever designs,
  measurements and acceptance criteria exist.
- Opus: the weekly allowance is at 89% and resets on 20 September.
- Live runs take over the owner's screen: each batch needs his yes, with the
  number of runs said first.

## Fable's plan for the list, 18 September

Read with `docs/opus-brief.md` (the order) and `docs/path.md` (the
measurements). Hardest first, as asked; each rank gets a design with a number,
or a reason it needs none yet.

| Rank | Decision | Where |
|---|---|---|
| 1 open-ended goals | measure before building: six unseen pages and three open-goal decompose cases; the decomposer (local, then hosted) is the first lever | `designs/unseen-tasks.md`, `hosted-roles.md` |
| 2 recovery and replanning | the engine reads a "written down" step itself (measured); replanning is built only if the decomposer passes three offline cases | `designs/replanning.md` |
| 3 interruptions | a window the task did not open in front is brought back or handed over, never acted on; keys that switch windows are refused; an expired session is a sign-in handover | `designs/task-window.md` s.2-3, `handover.md` |
| 4 drag and spatial | `drag`, `scroll: left/right`, `holding ctrl/shift`, `window` (TransformPattern measured: CanMove, CanResize) | `designs/drag-and-clipboard.md` |
| 5 multi-application | the vision model sees the task's window (measured 3/3 against 0/3); issue 21 fixed in `51c9313`; desktop-two 3/3 is the bar | `designs/task-window.md` s.1 |
| 6 clipboard | `copy` reads the clipboard text into the history, `paste` is gated as a fill, and the agent never writes the clipboard, so every format the source put there survives | `designs/drag-and-clipboard.md` |
| 7 email, calendar | no design: composed from a web client, the send gate and date fields; on the hand-run real-site list first | `designs/unseen-tasks.md` s.2 |
| 8 files, CLI | as designed | `designs/tools-beyond-gui.md` |
| 9 CAPTCHA, 2FA | hand over and take the task back; the agent never solves or types either; a `captcha` fixture; 2FA is a hand-run real task | `designs/handover.md` |

Left undesigned on purpose: drawing and canvas apps, right-click menus, WinUI
apps whose walk returns nothing, and any public benchmark. Each is named in a
design's "not in scope" with what it waits for.

## Where each item stands, 21 September (Opus)

| Rank | Built | Measured | Owed |
|---|---|---|---|
| 1 open-ended goals | three open-goal decompose cases; the hosted client | local decomposer 0/3 on each (the flight plan books with no stop before paying) | the six unseen pages (a fresh session); hosted numbers (an API key) |
| 2 recovery and replanning | `replan` offline check | 0/3 on all three cases, so replanning is not built (issue 35) | a hosted decomposer against the same cases |
| 3 interruptions | the act path re-checks the window; a sign-in in front is handed over whole | tests | session x3, captcha x3 live |
| 4 drag and spatial | `drag`, `scroll: left/right`, `holding ctrl/shift`, `window` | the action list A/B within noise; teaching `holding ctrl` moved 24/198 decisions, so it is not taught | drag, hscroll, multiselect x3 live |
| 5 multi-application | (18 Sept) | issue 31's example not kept | desktop-two once 31 is decided |
| 6 clipboard | `copy` (reads, never writes), `paste` (gated as a fill) | tests | clipboard x3 live |
| 7 email, calendar | nothing new, by design | | the hand-run real-site list |
| 8 files, CLI | `read`, `write`, `run`, confined to a workspace; file steps read from the file | the planner never picks `read` by itself (0/5); an injected file line is cut before it reaches the planner | files-* x3 live |
| 9 CAPTCHA, 2FA | CAPTCHA (18 Sept); the whole sign-in handed over, `hunter2` in no log (test) | tests | session x3 live |
