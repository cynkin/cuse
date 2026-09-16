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
4. **Desktop bench tasks.** A small Tk app in `tests/fixtures/desktop/` whose
   window title reports its state (the same judge the web tasks use), plus 3–4
   tasks: fill and save in the app; save a note in Notepad to a path, judged by
   the file on disk; a task whose best route is the shell tool. Extend
   `bench.py` to open a window for a task, not only a page.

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
