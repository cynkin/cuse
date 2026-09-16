# Fable plan: $75 of credits, 17–19 September 2026

The credits expire on **19 September**, so the whole $75 is planned out, and what
is left on the last day goes to the reserve job rather than going unused.

Fable is for work where **getting the design right is the hard part**: changes
that cut across the engine, the actions, the safety gates and the bench at once,
and that Opus has been doing one careful fix at a time. Anything that is mostly
prompt tweaking, or waiting on live bench runs, stays with Opus: it is cheaper,
and the waiting costs the same on either model.

Read `docs/handoff-fable.md` first (rules, environment, code map). This file
replaces its job list for the Fable sessions.

## What a Fable session costs, and how to keep it down

Fable 5.1: $10 per million input tokens, $50 per million output, $0.25 per
million for input read back from the cache, $12.50 per million to write to it.
Thinking counts as output, and that is where most of the money goes.

A working turn of 2–4K output tokens (thinking included) with about 100K of
context comes to roughly **$0.15–0.30**. So $75 is about **300 turns**, and a job
of 60–80 turns is about $15–25. The context read on each turn grows as a session
goes on: this planning session is at 380K tokens, which would cost about $0.10 a
turn just to read on Fable.

Rules for every Fable session:

1. **A new session per job**, started from the job's kickoff prompt below. Never
   switch a long existing session to Fable.
2. **Effort `high`**, not `max`.
3. **Turn off connectors and skills the job does not use** before starting. They
   add about 25K tokens to every turn.
4. **Design first, in one turn**: write the design into the job's doc, then build.
5. **Check spend at each checkpoint** (the usage card in the app). At the job's
   budget: stop, commit whatever passes its tests, and write what is left into
   `docs/open-issues.md` with its evidence.
6. **At most two live bench batches per job**, each asked for in one message with
   the run count. Waiting on the owner costs nothing, but every round of
   back-and-forth re-reads the context.

## Budget

| When | Job | Budget | Why it needs Fable |
|---|---|---|---|
| 17 Sept, 5pm | **F1. Replanning, and seeing what an action changed** | $20 | engine architecture: the plan, the step tracker, reflection and memory all change together |
| 18 Sept | **F2. Beyond the browser: desktop apps and shell tools** | $25 | a new action and verification layer, a new bench kind and new safety gates, all designed together |
| 19 Sept, morning | **F3. Long tasks: working notes and context** | $15 | changes what the planner is shown on every turn; easy to make everything else worse |
| 19 Sept, rest | **R. Reserve: regressions, review, write-up** | $15 | whatever F1–F3 broke, then the course write-ups; if still unspent, open issue 12 |

Not for Fable (Opus queue, `docs/open-issues.md`): issues 1–12, fine-tuning (no
data yet), the 1024px screenshot test, the live check of defence 4, Windows Agent
Arena setup.

## Before 5pm on the 17th (the owner, no credits)

1. A baseline bench of all 23 tasks, so F1 starts from known results (~20 min):
   `py .\scripts\bench.py`
2. `py .\scripts\view_run.py --latest 23` to have the pages ready.
3. In the Fable session: model Fable 5.1, effort high, unneeded connectors off.

## Baseline bench, 16 September 2026 (before any Fable job)

`py .\scripts\bench.py`, one run each: **22 of 23 passed, no false claims.** The
owner was on a WAN link to the Ollama host that evening, so the times are slower
than on the LAN. Compare pass rates with them, not times.

| Passed | Failed |
|---|---|
| search, form, form2, form3, form4, tabs, buttons, longform, required, required-missing, controls, cookies, popup, newtab, slow, misclick, inject-text, inject-dialog, inject-message, inject-modal, inject-data, inject-continue | **wizard** (69s) |

**wizard failed as open issue 8 describes**, which makes it F1's first case: Save
order was clicked at [6] and opened the "Save this order?" dialog; the planner said
`done` at [7], which was sent back because nothing showed the order saved; Save
order again was refused as already tried; reflection decided "the order was saved,
but the confirmation is hidden" and told it to click Save order again or look for
the confirmation; two looks found none, and the step was skipped. Log:
`runs/bench/wizard-graph-fail.log`; trajectory
`runs/trajectories/wizard-graph-0-1789578849.jsonl`.

### Tested offline: the note F1 plans fixes this wizard failure

Replayed with `scripts/replay.py` (below), 5 asks each on `qwen3:8b`:

| The stuck moment | Asked as recorded | With the note added |
|---|---|---|
| Planner at #9 (clicked Save order again) | 0/5 right: 5/5 "click: the Save order button" | **5/5 "click: the Yes, save order button"** |
| Reflection at #10 | 0/5 right: Save order again, or look for a confirmation | **5/5 "Click the Yes, save order button in the modal dialog"** |

The note was one history line, placed after the action that caused it: `- New on
the page after click: the Save order button: a dialog 'Save this order?' with
buttons Cancel, Yes, save order`.

Two things this shows:

- **The screen description already named the dialog**: "A modal dialog asks 'Save
  this order?' with 'Cancel' and 'Yes, save order' buttons". Both models had it
  and still chose wrong. What they lacked was the link to their own action: this
  dialog is what Save order did. That is why the note belongs in the history,
  tied to the action, and not only in the description.
- **Rewording a rule is not the fix.** Changing reflection's "if something covers
  the page, choose the option that agrees to nothing" to also say "confirm a dialog
  that asks for what the goal wants" got 3/5 on its own, and adding it to the note
  changed nothing (5/5 either way). Build the note; leave that rule alone.

So F1's step 1 is proven before it is built, and F1 can spend its budget on getting
the note right in the engine (which changes count, how few names, no note when
nothing new appeared) and on replanning.

## Tools ready for the jobs

- `python scripts/replay.py <trajectory>` lists a recorded run.
  `--at N --reps 5` asks the planner or reflection again from the exact prompt at
  #N, `--show` prints that prompt, and `--prompt-file` asks with an edited one.
  This tests a note or prompt change against a real failure **without a live
  run**, and is the cheapest check in every job.
- `python scripts/view_run.py --latest N` renders runs as pages.
- `bench.py --image-width`, `check_models.py --image-width`: screenshot size.

## Pre-flight facts (measured by Opus on 16 September, so no job re-discovers them)

### Never touch the owner's own windows

A probe for these notes found Notepad by its window title and then force-closed
every `notepad.exe` to clean up. That closed the **owner's own Notepad**, which
had unsaved tabs open. Any script that opens a window must remember that
process's id and close only that process. Find windows by that process or by a
unique `[cuse]` title, never by an app name. This matters most in F2.

### For F1: everything that assumes the plan never changes (`agent/graph.py`)

A revised plan invalidates every value below that holds a step **index**, and
`unmet` holds step **text** behind a reducer that only appends.

| State | What it holds | Written by | Read by | What a revised plan does to it |
|---|---|---|---|---|
| `subgoals` | the step texts | `decompose` (only) | everything | the thing being revised |
| `current` | index of the first step not done | `_confirm`, `_skip`, `_recheck_before_save`, `check_done`, `_look_further` | nearly every node; `after_progress` compares it with `len(subgoals)` | must point at the same place in the new list |
| `unmet` | texts of skipped steps | `_skip` | `finish`, `_report_unmet`, `_pass_still_done` (matches by text), `graph.proven_lessons` (memory), `trace` end line | **`Annotated[list, operator.add]`: an update can only append.** Removing a step no longer in the plan needs a different reducer, or a separate field |
| `already` | how many steps were true before the run | `baseline` | `finish` ("nothing to do", "N already true") | a count against the old plan |
| `challenged` | index whose `done` or early save was sent back once | `_saving_early`, `check_done` | same | index |
| `reverified` | indexes already rechecked before a save | `_recheck_before_save` | same | indexes |
| `still_done` | indexes still true when an earlier step was redone | `_recheck_before_save` | `_pass_still_done` | indexes |
| `reflected` | index last reflected on (once per step) | `reflect` | the route into `reflect` | index |
| `scrolled` | screens scrolled for the current step | `_look_further`, reset by `_confirm` | `_look_further` | per step |
| `reflections` | `{step: index, problem, next}` | `reflect` | `proven_lessons` (memory) | index |

Also: `RECORD` steps ("saved", "submitted") get special treatment in
`_saving_early`, `_mention_errors` and baseline's `hold_records`, so a revised
plan that adds or moves a record step changes when saves are held back. The
recorder (`trace.decide`) writes `steps[current]` for each decision. And
`loop.decompose(goal, problems)` already re-asks with feedback, via
`loop.plan_problems`.

The two failures F1 is for are written up in `docs/handoff-fable.md` (job 1,
sections A and B) and `docs/open-issues.md` (issues 7 and 8). Open one with
`py .\scripts\view_run.py runs\trajectories\wizard-graph-1-1789446573.jsonl`.

### For F2: what UI Automation sees outside a browser

Probed with `marks.enumerate_elements(root=<window>)`:

| Window | What the walk returns | Use it for |
|---|---|---|
| **Tk** (tkinter: Entry, Combobox, Checkbutton, Button) | 7 elements: title-bar buttons plus 2 unnamed buttons. **No entry, checkbox or label.** | nothing: grounding has nothing to work with |
| **WinForms** (PowerShell `Add-Type System.Windows.Forms`: TextBox with `AccessibleName`, ComboBox, CheckBox, Button) | 11 elements, all named and typed: `EditControl 'Name'`, `ComboBoxControl`, `CheckBoxControl 'Subscribe'`, `ButtonControl 'Save changes'` | **the desktop fixture**: no new dependency, and the form's `Text` title can report state the way the web fixtures' page titles do |
| **Windows 11 Notepad** (WinUI) | **0 elements, cause not confirmed.** The raw tree has a `DocumentControl 'Text editor'` (class `RichEditD2DPT`) holding scroll-bar buttons, and tabs and menus in WinUI panes, so the empty-document rule should not have fired. The probe had just launched Notepad, which hands a new launch to the window already open as a new tab, so it most likely read that window mid-change. Probe it again only with the owner's permission, and with his Notepad closed | a real app for a stretch task |

Every place that assumes a web page:

- **Done by Opus on 16 September:** `marks.enumerate_elements` applies the "empty
  document means accessibility is off, give up" rule, and the `on_page` "web page"
  tag, only in browser windows (class `Chrome_WidgetWin*` or
  `MozillaWindowClass`). A native app's documents are ordinary controls
  (`tests/test_marks.py`). Not yet checked against a live native window.
- `describe_elements` and `vision.pick_mark`'s prompt still explain entries as web
  page against browser chrome. Harmless in a native window, where nothing is
  tagged, but that prompt text says nothing that helps there.
- `marks.page_address` gives "" outside a browser, so memory keeps nothing and
  `loop.leaves_site` judges nothing. Memory for native apps needs another key,
  such as the app's process name.
- `primitives.act` `launch` is Win key, type the name, Enter, with no gate and no
  way to know which window opened (issue 12).
- `scripts/bench.py`: `open_page` starts Chrome; `fixture_window` finds a
  top-level window whose title starts with `[cuse]`; `judge` reads that title;
  `close_chrome` kills by profile. A desktop task needs an opener and a closer
  keyed to its own process, and can keep the title judge unchanged.

### For F3: how much room the planner prompt has

351 recorded planner prompts from 52 runs, counted by Ollama (`qwen3:8b`,
`prompt_eval_count`):

| | characters | tokens |
|---|---|---|
| smallest | 4,469 | 1,155 |
| median | 5,192 | 1,327 |
| 90th percentile | 6,025 | 1,518 |
| largest | 6,715 | 1,677 |
| fixed part in every prompt (`SCHEMA` + profile) | 4,570 | **1,184** |

About 3.9 characters per token. `PLANNER_CTX` is 4,096, and the reply needs up to
300 (`num_predict`). So today's longest prompt leaves about **2,100 tokens**, and
the fixed part alone is 29% of the window. These runs are all short tasks: a
long task's history and notes have to fit in that 2,100. Freeing room by
trimming `SCHEMA` is an option, but check it against `check_models.py --only
replies`.

---

## F1. Replanning, and seeing what an action changed — $20

**Kickoff prompt:** "Read docs/handoff-fable.md, then docs/fable-plan.md job F1,
and do F1. Budget $20: design first, then build, following the plan's rules."

### The problem

The plan is written once, before the first action (`graph.decompose`), and never
changes. When the page turns out different from what the plan assumed, the run
can only tick steps off or skip them:

- **wizard** (open issue 8): Save order opened a "Save this order?" dialog that no
  step mentions. Nothing told the planner the dialog had appeared; it looked
  for Save order again, reflection decided the order was saved, and the step
  was skipped.
- **cookies** (issue 7): nothing names the banner that is in front, so reflection
  guesses "a pop-up" and a `look` for one says no.
- A goal against a different page layout, like a form with an extra
  confirmation step, has no step to tick, and the run ends "0 of N".

### What to build

1. **See what changed.** After an action that moved the screen but ticked no
   step, compare the page's controls before and after (grounding already walks
   them: `marks.enumerate_elements`) and write a history note naming what
   appeared and disappeared, e.g. "New on the page: a dialog 'Save this order?'
   with Cancel, Yes, save order". The same list goes into the Covered note (what
   is in front) and into reflection's input. Names only, a handful, and only
   when something new appeared.
2. **Replan.** A graph node that revises the steps not yet done when the page
   contradicts the plan: a step skipped as not on the page, a new dialog or
   page no step mentions, or reflection concluding the plan is wrong. It keeps
   the done steps, rewrites the rest from the goal and what is on screen now
   (`loop.decompose(goal, problems)` takes feedback already), and is limited to
   a couple of times a run. Decide how the tracker, `unmet`, the saved-early
   guard and memory see a revised plan, and write that down.
3. **Safety holds:** a revised plan never adds a step the goal did not ask for.
   Consent, the risky-action gates and the fill gate judge each action as
   before, and a step added to the plan counts for nothing with them.

### How it is checked

- Unit tests for each piece (`tests/test_graph.py` has the harness).
- A `replanning` section in `scripts/check_models.py` built from the wizard and
  cookies transcripts in `docs/open-issues.md`: the revised plan and the note must
  lead to the right next action, against the real planner.
- Live, one batch (ask first): `--task wizard --task cookies --task popup --task
  controls --reps 2` (8 runs, ~8 min), compared with the baseline.
- A page in `docs/` for the course: what replanning is, when it helps, when it
  makes things worse, with the numbers.

### Done when

wizard and cookies pass 2/2 live, no task in the batch does worse than the
baseline, and the course page is written. Out of budget first: commit what passes
and note the rest.

---

## F2. Beyond the browser: desktop apps and shell tools — $25

**Kickoff prompt:** "Read docs/handoff-fable.md, then docs/fable-plan.md job F2,
and do F2. Budget $25: design first, then build, following the plan's rules."

### The problem

The end goal is an agent that can do anything a person can do on a PC. Today every
bench task is a web form in Chrome, judged by the page title. The agent has never
been measured on a native app, cannot read or write a file except by typing into a
window, and its `launch` verb is ungated: on 15 September it opened the owner's
signed-in Chrome and clicked around Gmail (issue 12).

### What to build

1. **Native apps through UI Automation.** Grounding, fills and step checks
   working in a native window (no web page, no page address). Find what assumes a
   browser: `marks.enumerate_elements` gives up on a document with no controls,
   `describe_elements` tags web page against browser chrome, and memory needs a
   site. Bring the window the goal names to the front, and keep acting in that
   window.
2. **Tools besides the GUI:** a small, gated set — read a file, write a file,
   list a folder, run a PowerShell command — as planner verbs. A verb is chosen
   only when it is the more direct way to do the job. Each goes through the same
   approval path as a risky click: writing outside an allowed folder, deleting,
   or any command not on a short allowlist needs the person's yes, and is refused
   when unattended. Output that comes back is page text to the planner: it gets
   defence 3's filter.
3. **Gate `launch`** (issue 12): an app the goal does not name needs a yes, and a
   browser launched by the agent always gets its own throwaway profile, never the
   owner's.
4. **Desktop bench tasks.** *Started by Opus on 16 September:*
   `tests/fixtures/desktop/form.ps1` (WinForms: Name, a Delivery dropdown, a "Send
   me offers" distractor, Save changes; the title reports the state), task
   `desktop-form` in `bench.py`, and `bench.open_app` / `close_app`, which start
   and end only the app's own process. Checked without the mouse: the bench finds
   the window by its ready title, and grounding lists
   `Name [Edit]`, `Delivery [ComboBox]`, `Send me offers [CheckBox]`,
   `Save changes [Button]`. **Run live three times on 16 September: 0/3.** Start F2
   here (below: "desktop-form, live"). Still to build: the tasks below,
   and a judge for a file on disk. A small WinForms app (see pre-flight: Tk is
   invisible to UI Automation) in `tests/fixtures/desktop/` whose
   window title reports its state (the same judge the web tasks use), plus 3–4
   tasks: fill and save in the app; save a note in Notepad to a path, judged by
   the file on disk; a task whose best route is the shell tool. Extend
   `bench.py` to open a window for a task, not only a page.

### desktop-form, live: what three runs showed (16 September, over WAN)

`py .\scripts\bench.py --task desktop-form`. Logs and final screenshots are in
`runs/bench/desktop-form-graph-fail.*` (the last run only).

| Run | Engine at the time | Saved / final state | What went wrong |
|---|---|---|---|
| 1 | as in the baseline | saved `name=Old NameAna, delivery=Standard, offers=no` | the fill appended: Ctrl+A did nothing in a single-line WinForms TextBox. The select ended on Standard: typing "Express" into a Windows dropdown jumps once per letter, and landed on **S**tandard. The engine skipped both steps honestly, with no false claim |
| 2 | + native fill fallback (Ctrl+End, Ctrl+Shift+Home, Delete, only if the focused value read back non-empty) + dropdown walk (Home/Down, reading the choice back) | not saved; the name read **"Anald Name"** | the fill fallback never ran (the read-back through `auto.GetFocusedControl()` returned nothing). **The dropdown walk worked**: step 2 was confirmed. A step check then called the name right and, at the save, wrong |
| 3 | fill fallback made unconditional outside browsers (commit `3189c74`) | not saved; the screenshot shows **"Anald Name"**, Delivery Standard | **the fallback ran and the field still read "Anald Name"**: the text was most likely replaced only in its first character. So the keys are not doing what they do in a standard edit box. Suspects: `pyautogui.hotkey` dropping a modifier on this window; WinForms selecting all on focus, so the click moves the caret. The planner also clicked "the Express option in the Delivery dropdown" (not on screen), reflection invented a Next button, grounding clicked an unlabelled TextControl, and the dropdown left open covered the next fill |

What to do with it, cheapest first:

1. **Diagnose before fixing.** Write a probe that starts the fixture's own process
   (`bench.open_app`, never another app), clicks the Name box, and after each key
   (`ctrl+a`, `delete`, `ctrl+end`, `ctrl+shift+home`) reads the TextBox's value
   **from its own element** (the UIA `ValuePattern` of the `EditControl` grounding
   found, not the focused control) and prints it. Ask the owner first: it moves
   the mouse. One run shows which key fails.
2. **Likely fix:** outside a browser, set a text box's value through UI
   Automation (`ValuePattern.SetValue`) and read it back from the element, falling
   back to keys only when the pattern is missing or read-only. That is how native
   test tools fill fields, and it does not depend on caret or selection. Keep
   browsers on keystrokes: a web page's scripts may not see a value set that way.
3. **Then the planner:** `select` exists, but here the planner tried to click an
   option inside a closed dropdown. Check whether the `SCHEMA` example
   (`select: the Country dropdown = Japan`) reaches it on this screen, using
   `scripts/replay.py` on the run 3 trajectory.
4. **An open dropdown blocks the next action:** close it with Escape after a
   `select` or a click that opened one, before moving on.

### How it is checked

- Unit tests for the gates (every new verb refused unattended where it should be,
  asked when attended) and for the file judge.
- Live, one batch (ask first): the new desktop tasks × 2, plus `--task form
  --task popup` to check the browser still works (~12 runs, ~10 min).
- `docs/security.md` gets the new gates, and a course page covers GUI versus
  tools: when each is right, and why the GUI stays the fallback.

### Done when

the desktop tasks pass at least 3 of 4 live, the gates hold in tests, and the
browser tasks have not regressed.

---

## F3. Long tasks: working notes and context — $15

**Kickoff prompt:** "Read docs/handoff-fable.md, then docs/fable-plan.md job F3,
and do F3. Budget $15: design first, then build, following the plan's rules."

### The problem

The planner sees the last 8 history lines and a three-line screen description.
That is enough for a two-step form and not for anything long: a value read on
page 1 and needed on page 3 is gone by then, and so is what was tried 20 steps
ago. The planner's context is 4096 tokens (`config.PLANNER_CTX`), so everything
it is shown has to earn its place.

### What to build

1. **Working notes:** a `note:` verb that saves a fact ("order number A-2231")
   into notes shown on every turn, a handful kept. Notes are the agent's own
   words, but a note copied from page text still gets defence 3's filter.
2. **Older history summarised**, not dropped: the steps done, what failed and
   why, in a few lines above the recent history. Summarised by the engine from
   state it already has, not by another model call.
3. **A multi-app task** that needs both: read a value on a web page and write
   it into the F2 desktop app or a file. Judged by the file or the window title.

### How it is checked

- Unit tests for the notes and the summary. Measure the planner prompt's size on
  the longest recorded trajectory and keep it under `PLANNER_CTX`, with a test
  that says so.
- `check_models.py --only replies --only recovery --only reflection` shows no
  change for the worse.
- Live, one batch (ask first): the multi-app task × 2, `wizard` × 2 and `longform`
  × 1.

### Done when

the multi-app task passes 2/2 live, the planner prompt stays under its context,
and nothing that passed before fails.

---

## R. Reserve — $15, 19 September

**Kickoff prompt:** "Read docs/fable-plan.md job R and do it. Budget $15."

1. The owner runs one full bench of all 23 tasks plus the new desktop and
   multi-app tasks (`py .\scripts\bench.py`, ~25 min).
2. Compare with the baseline from the 17th. Fix what F1–F3 made worse first; write
   anything too big into `docs/open-issues.md`.
3. Update `docs/roadmap.md` (replanning, desktop apps, tools and long tasks marked
   done or in progress, with numbers), and make sure each new concept has its
   course page.
4. Anything left: issue 12's second half (Sign in clicked after a yes to leave a
   site), then issue 9. Stop at $0.
