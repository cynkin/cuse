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
| 9 | **CAPTCHA handed to the person** (1), **sign-in with 2FA** (6) | a CAPTCHA is detected (`loop.BLOCKED`) and the run **ends** (`graph.blocked`); private fields are gated | pause, tell the person, wait while they solve it or sign in, look again and carry on. The agent never solves a CAPTCHA and never types a password or a code |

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
