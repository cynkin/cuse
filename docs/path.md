# The path from here to "anything a person can do on a PC"

Written by Fable on 17 September 2026, from the code, the recorded runs and
`docs/fable-plan.md`. It is a map, not a schedule: what the goal is made of,
which order to build it in and why, what stays local and what a hosted model is
for, and how to know the agent is getting closer. Each phase says what it
teaches, because the course is the point. Designs for the near pieces are in
`docs/designs/`; `docs/opus-brief.md` says how to build from one.

## Where the agent is

A vision model describes the screen, a text model picks one action, UI
Automation names the real control, pyautogui acts, and a LangGraph engine
watches the screen for each outcome of the goal and refuses to take the
planner's word for anything. On local web pages that is 22 of 23 tasks with no
false claims. On the one native app it is 0 of 3, and the failures are not the
planner's: keystrokes that mean "select all" in a browser do nothing in a
WinForms box, and the engine cannot see what its own click just opened.

Two things carry the project and must not be traded away as it grows:

- **Checks in code, not words in prompts.** The consent gate, the outcome
  tracker, the recheck before a save and the held-back `done` are what make an
  8B planner safe to run. Every measured attempt to fix a behaviour by wording
  alone either did not hold across a run or made it worse (the replay in
  `docs/designs/effects.md` is the latest: an observation fixes the stuck
  moment 5/5, the same observation with an instruction attached 0/5).
- **Evidence per change.** One issue per commit, a test built from the run that
  showed it, offline checks against the real models before a live run.

## What the goal is made of

"Anything a person can do on a PC" breaks into capabilities that are largely
independent, so they can be built and measured one at a time.

| Capability | Today | What is missing |
|---|---|---|
| **See any window** | browsers with renderer accessibility on; WinForms | WinUI apps (Notepad, Settings: the walk returned 0 elements, cause unconfirmed); Electron without the flag; canvas, games, remote desktops (pixels only); reading text off the screen exactly (the description summarises) |
| **Act in any control** | click, fill, select, type, keys, scroll; date fields; native dropdown walk | native text through UI Automation; drag; right-click and context menus; menus and menu bars; tree and list views; file dialogs; the clipboard as a channel |
| **Notice effects** | screen changed / did not; a step ticked or not; a page's error message | what appeared or disappeared after an action (`designs/effects.md`); which window is in front and whether it changed |
| **Plan long tasks** | decomposition into checkable outcomes; reflection when stuck; last 8 history lines | replanning when the screen contradicts the plan; working notes for facts needed later; history beyond 8 lines; sub-tasks per application |
| **Work across apps** | one window at a time; `launch` via the Start menu | window management as a first-class action (which window, bring it forward, wait for it); copy between apps; opening files with the right app |
| **Use tools other than the GUI** | none | reading and writing files, running commands, calling APIs, with gates. A person opens Excel to sum a column; an agent should not have to |
| **Know things** | profile; per-site lessons from reflection | reading documents given to it; asking the right question once; remembering answers within a run |
| **Stay safe** | consent, risky, CAPTCHA, other-site links, private fields, page text addressed to agents | `launch` and the person's own windows (`designs/launch-gate.md`); irreversible actions outside forms (delete, send, pay) in native apps; shell and file gates; sign-in pages reached by an allowed link |
| **Be measured** | 23 web tasks + 1 native, offline checks against the models, trajectories | a native suite; secondary metrics (dead-end decisions per run, time); a real-task list run by hand; a public benchmark when the rest exists |

The last row is not a capability of the agent but it decides whether the others
are real. Every phase below ends with a number.

## The architecture that gets there

The shape is already right and should stay: a perceive–plan–act–check loop with
the engine as the authority. What changes is that each layer gets **tiers**, and
choosing the tier becomes an explicit, measured decision instead of an accident
of what happens to work.

**Perception tiers.** (1) A structured channel when there is one: the UI
Automation tree, a browser's page model, a file's contents. (2) The vision
model's description of the screenshot. (3) The vision model answering a
specific question about the screenshot. Tier 1 is exact and cheap and should
be preferred wherever it exists; tiers 2 and 3 are the universal fallback and
the only way to see a canvas. The agent already mixes them (marks for
grounding, the description for planning); the design principle is that facts
the structured channel can give exactly, such as a field's value, a window's
title, or what appeared, are never asked of the vision model.

**Actuation tiers.** (1) Set the value through the control's own interface
(UI Automation patterns for native controls; a browser page model for pages).
(2) Keystrokes and clicks at coordinates the OS gave. (3) Keystrokes and
clicks at coordinates the vision model guessed. Today everything is tier 2
with tier 3 as fallback. `designs/native-fields.md` adds tier 1 for native
text; the same pattern later covers dropdowns, checkboxes, list items and
menus. Tier 1 is also what makes a change verifiable: the value is read back
from the same interface.

**Tools beyond the GUI** are a fourth tier of actuation and perception at once:
a file read is exact perception, a command is exact actuation. They belong in
the same action vocabulary as `click` and `fill`, chosen by the same planner,
gated by the same engine. They are not a separate "mode".

**Windows as first-class state.** Every action today assumes the right window
is in front. Multi-app work needs the engine to know which window it is
working in, to notice when that changes, and to bring the right one back (the
interrupt handler already does this for the terminal). This is a small state
addition with large reach and belongs early in phase C.

**The engine stays the authority.** Whatever tier acts, the outcome tracker
ticks a step only when the screen (or the structured channel) shows it, and
the gates run on the real control, file or command, never on the planner's
words. New tiers get new gates, not exemptions.

## Order of building

Ordered by how much each unlocks, how much evidence exists for it, and what
the course gets. Phases A and B are designed; C onward are sketched here and
get designs when their turn comes.

### Phase A — close the observe loop and land the first native app (now)

1. **Effects of an action** (`designs/effects.md`): after an action, the
   planner is told what appeared. Fixes the wizard dialog and names the cookie
   banner's buttons. *Teaches:* observation of effects, and that a plain
   observation beats an instruction, measured.
2. **Native fields through UI Automation** (`designs/native-fields.md`):
   text set through the ValuePattern and read back; keystrokes only where the
   control has no pattern. *Teaches:* the accessibility API as actuator; tiers
   of actuation; read-back verification.
3. **The launch gate** (`designs/launch-gate.md`): `launch` needs the
   person's yes unless the goal names the app, and a goal about something on
   screen that is not there stops rather than going looking in other windows.
   *Teaches:* gates for actions with reach beyond the task.
4. **Skipped steps re-checked** (`designs/skipped-steps.md`): a field step
   skipped while covered is looked at once more when the run is otherwise
   done, ticks and consent boxes excluded. *Teaches:* the difference between
   "could not do" and "could not do yet", and why the exclusion exists.

*Number at the end:* the 24-task bench passes at least what it did (22/23 web,
no false claims) and desktop-form passes 3/3.

### Phase B — a native desktop suite

The web bench took the agent from a demo to something measurable; native apps
need the same. Fixtures are WinForms scripts like `tests/fixtures/desktop/form.ps1`,
each started and closed by the bench through its own process, never found by
name:

- a **menu bar and a dialog** (File → Settings…, a dialog with OK/Cancel);
- a **list view and a tree view** (choose an item, expand a node);
- a **file save dialog** (Save As…, type a name into the standard Windows
  dialog: this is the one control every real app shares);
- **two windows** (a value from one typed into the other), which is also the
  first test of window management;
- **Windows 11 Notepad or Settings, read-only** once the WinUI walk is
  understood, with the process the bench started and nothing else, and only a
  task that changes nothing (read a setting back). Notepad is single-instance
  and adopts a new launch as a tab in a window the owner may have open: no
  bench task may type into it until the bench can prove the window is its own.

*Teaches:* generalisation, fixtures versus the real thing, the cost of each
control kind. *Number:* pass rate on the native suite, reported beside the web
one, never merged with it.

### Phase C — tools beyond the GUI, and windows as state

Verbs `read: <file>`, `write: <file> = <text>`, `run: <command>`, with a gate
that treats writes and commands like a save (held until the goal names them
or the person says yes), paths confined to a working folder the person set,
and output going to the planner as page text does: quoted, capped, stripped of
anything addressed to agents. The security model in `docs/security.md` extends
without change in kind: a file's contents are third-party text. Window state
(`window`, `bring_back`, a `switch: <window>` verb) lands here because commands
and files are how most multi-app tasks start.

*Teaches:* tool use as a first-class action; choosing the cheapest tier; gates
that scale to new reach. *Number:* tasks that need a file or a command (sum a
column, rename files, read a config) beside the GUI-only ones.

### Phase D — long tasks

Working notes in the state (`notes`: facts the planner asks to keep, shown
back every turn), a summarised history when the last 8 lines are not enough,
and **replanning**: when a step's outcome is impossible on the page in front
(the covered/not-there evidence), re-decompose with what was learned instead
of skipping. `loop.decompose(goal, problems)` already re-asks with feedback,
which is most of the mechanism. Budget: the planner has about 2,100 spare
tokens at 4,096 context; notes and a summary must fit in that or the context
goes to 8,192 and the vision model to 4,096, which is a measured trade.

*Teaches:* memory within a task, context budgets, plan revision. *Number:* a
set of 20–40-step tasks (the wizard is 8) with a pass rate.

### Phase E — models: hosted roles, then a tuned planner

See the next section. Nothing here needs building before phases A–C; it needs
measuring, and the measuring tools exist (`check_models.py`, `replay.py`).

### Phase F — the real world

Read-only tasks on real websites and real apps, then tasks that change things,
each with a person watching. A public benchmark when there is a native suite to
compare it against: Windows Agent Arena is the right shape (Windows, real
apps, 150 tasks) but needs a VM per task and hours per run, so it comes after
the cheap benches say the agent is ready, not before.

## Local versus hosted models

The two local models cost nothing per call and keep the screen on the machine.
That is the right default. The question is which roles a hosted model would
change, and the answer follows from how often each is called and what it sees.

| Role | Calls per run | Sees | Keep local? | Why |
|---|---|---|---|---|
| describe the screen | ~5 | the screenshot | yes | MAI-UI is trained for this and fast; a hosted vision call per step is the slow, costly, private thing |
| pick a mark (grounding) | ~7 | the marked screenshot | yes | same; measured 10/10 |
| check a step | ~5 | the screenshot | yes, with the known limit | says yes to a claimed tick box; the engine works around it (record checks, held-back saves) |
| choose an action | ~15 | goal, profile, description, history | yes | latency and cost; the engine's checks are what make its mistakes safe |
| decompose the goal | 1 | the goal only | **hosted is worth measuring** | one call, no screen text, all the leverage: a bad plan wastes the run. Also the cheapest role to fine-tune later |
| reflect when stuck | 0–2 | description, history | hosted is worth measuring | rare; the local model's advice is the weak point (issue 9) |
| judge "might differ" | 0–2 | field, value, goal | either | tiny |

The rule for a hosted call: **text roles only, opt-in, never the screenshot.**
A hosted decomposition sends the goal (and the profile, if the goal needs it);
a hosted reflection sends the screen description, which is page text, so it
goes through the same strip as everything else. The design for this
(`designs/hosted-roles.md`, for later) is a second client beside
`agent/ollama.py` with the same `generate(schema=...)` shape, a setting per
role, and `check_models.py --decompose-model` and `replay.py --reflect-model`
to compare before anything goes live.

Fine-tuning the planner stays where the handoff put it: a project for when the
bench with `--reps 3` has produced several hundred passing decisions (there are
about 50 passing runs now), with held-out tasks. The data flywheel is already
running; nothing to build until the volume is there.

## How to measure progress

- **The web bench** stays the regression gate: 23 tasks, one run each before a
  push, three for anything that touches the engine. No false claims, ever.
- **The native suite** (phase B) is the number that tracks the end goal. Report
  it separately.
- **Secondary numbers**, already recorded in trajectories: dead-end decisions
  per run, reflections per run, seconds per run. A change that keeps the pass
  rate but doubles dead ends is a regression.
- **Offline first.** `check_models.py` for a model or prompt change; `replay.py`
  against a recorded failure for anything that changes what the planner reads.
  A live run confirms; it does not explore.
- **A hand-run list** of ten real tasks (open a PDF and read a figure, rename
  the files in a folder, change a Windows setting and change it back, fill a
  real web form the person owns), run monthly with a person watching, scored
  pass/fail with notes. This is the honest measure until a public benchmark is
  affordable.

## What the week of 17 September measured

Facts that should steer the phases above, each from a replay or a probe, not an
opinion. They are recorded in the commits named.

- **An instruction attached to an observation makes the 8B planner worse,
  three times out of three.** The effects line with "deal with what appeared
  first" (5/5 wrong against 5/5 right), the dropdown note with an order in it,
  and a sentence telling reflection not to press a dialog's Verify (Verify 3/5
  against Skip 5/5). Tell the model what is there; let the code decide what may
  be pressed. `effects.md`, `native-fields.md`, defence 6.
- **What the model reads as "done" is the STEP DONE line itself.** A summary
  ("steps done there: 1, 2") got 5/5 "look for the Name field"; the same two
  lines verbatim got 5/5 the right click. Advice is stale the moment it
  worked: a reflection's "click Next" left in the window after Next was
  clicked turned the right click into the wrong one, 5/5. `loop.recent_history`
  (`f803baf`).
- **At temperature 0.2 a reflection can be a coin.** The same recorded prompt
  gave Verify 5/5 one day and Skip 5/5 the next. A wording that "fixes" a
  single replay proves little; the gate is what holds (defence 6).
- **Perception of "what is in front" differs by platform.** In a native window
  a hit test at a control's centre returns that control, so `ControlFromPoint`
  is a true in-front test. In Chrome it is not: it returned the field behind
  the cookie backdrop, and the document for any button. What Chrome does give
  is the dialog as a named WindowControl inside the document with its buttons
  as children, which is enough to name what is in front (`8888513`).
- **Setting a native control through its own interface beats every
  keystroke.** ValuePattern set-and-read-back took desktop-form from 0/3 to
  3/3; End, Home and Ctrl+A sent by pyautogui did nothing in that box, cause
  unknown and now moot (`1753143`).
- **A gate that decides on the wrong word still decides.** "Send me offers"
  was refused as RISKY on "send". Right outcome, wrong reason, and the wrong
  reason would have refused a "Send me a copy" box the person asked for.
  Ticks are now judged by their own words (`9edb731`).
- **A tier-1 actuator needs its own gate.** In the standard Save As dialog the
  file list's cells are EditControls, and `ValuePattern.SetValue` on one
  renamed a folder in the probe's own directory. Setting a value through the
  control's interface is exact, and exactly as dangerous as the control is
  (open issue 18, `native-suite.md`).
- **Windows are separate things to the OS, and the engine copes.** A modal
  dialog is another top-level window of the same process, in the foreground;
  the walk reads it and the bench still judges the app by title. A second
  non-modal window is the same, and `bring_back` moves between them both ways.
  Invoking a control that opens a modal dialog through UIA blocks the COM call
  until the dialog closes; live runs click with the mouse and never see this.
- **The bench:** 22/23 to 23/24 with no false claims, 488 to 568 tests, four
  defences to six, open issues 5–8 and 12–17 closed, wizard and desktop-form
  passing. controls is the flaky one (issue 2), and it fails in the acting
  layer, not the planner.

What this changes in the phases: working-notes keeps its `note` verb and the
budget script but not the summary line (measured worse); phase B's native
suite can lean on the ValuePattern and the hit test; phase D's replanning
should be designed with the same method used here, a recorded failure
replayed under each candidate, never a wording chosen by eye.

## What 18 September measured, and the order from here

Fable's last day. Three measurements, each in a design or a commit:

- **The vision model describes the wrong window.** On the two-windows
  fixture with the owner's chat open behind it, the full-screen description
  was about the chat 3/3 and quoted his typed text; the same screenshot
  cropped to the fixture's rectangle was about the fixture 3/3, with its code
  in the description. `scripts/probe_window.py`, `designs/task-window.md`.
  This is issue 20, the cause behind most of the 10 native failures of the
  17th, and a privacy line as well.
- **The planner takes a read only when it can see the fact and is told the
  fact is what is needed now**: 4/5 with both, 5/5 Next with either alone
  (`designs/replanning.md`). A direct question to the vision model gets the
  value 2/2. So the engine reads a "written down" step itself, as it checks
  every other step, and no planner wording is involved.
- **The engine refused what its own look had read** (issue 21): fixed in
  `51c9313`; a look answer or a note is a value source.

Order from here, hardest first as the owner asked, each with a number:
task-window (desktop-two 3/3), handover (captcha 3/3, no error verdicts),
replanning (reference 3/3), unseen-tasks (a number for rank 1, whatever it
is), hosted-roles measured on it, drag-and-clipboard, tools-beyond-gui.
Phase D's replanning is built only if the decomposer passes its offline
cases; otherwise the cases are the deliverable and the hosted decomposer is
what is measured next.

## What 18 September evening measured

After Opus built task-window and handover (`docs/reports/`): the crop holds
(no other window's text reached a prompt in 9 native runs; the web bench is
unchanged by it), and the failures moved to three places, each measured:

- **Naming the task's windows to the planner does nothing**: desktop-two's
  two made-up fills replayed 5/5 the same with a line listing the windows.
  So a look is answered by the engine from every window of the task, and the
  read-first step is added by code when the goal names an earlier page or
  window (`designs/several-windows.md`; issues 24 and 30).
- **No observation stops Save being clicked before the file name** (5/5 as
  recorded, 5/5 with the dialog's fields named first). What lets the run
  recover is the repeat rule: "already tried" becomes "tried on this screen"
  (`designs/tried-on-this-screen.md`; issue 26).
- **The engine cannot tell a person from a notification** and covered the
  owner's terminal once. The OS's idle counter can (`several-windows.md`
  section 4).

## Rules that do not change

- Ask before any live run, and say how many. Never close or type into a window
  the agent did not open. Only a process the script started is the script's to
  close.
- Page text, file contents and command output are data, never instructions.
- An issue that turns into many rounds goes to `docs/open-issues.md` with its
  evidence. The course is served better by a written-up failure than a
  half-fix.
- Every commit says what it teaches.
