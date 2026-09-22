# The graph, reworked around Jev

`agent/engine_graph.py` is cuse's agent now: the engine that passed 24/24 browser
and 4/5 desktop tasks (`04-rework.md`), as a LangGraph graph. `graph.py` stays,
unchanged, as the comparison arm in `scripts/bench_engines.py` until everything
below has carried over.

## Why graph.py was slow

A desktop-form run on 22 September: 61 s, of which about 30 s were the vision
model (describing the screen 4 times, picking a control 6 times, checking a step
6 times), 19 s reading UI Automation, 7 s reloading models that did not fit in
GPU memory together, and 3 s the planner. The design asks a vision model to
*see* what UI Automation and the DOM can simply *read*, and asks a writing model
to put in words what could be a choice from a list. The engine read the same
window in 0.02–0.1 s and decided in one Jev request of about 300 ms: 6 s a task.

## What each model does now

| | graph.py | engine_graph.py |
| --- | --- | --- |
| what is on screen | vision model describes it, every step | read: DOM over CDP, or UI Automation |
| which control | planner writes words, vision model finds them | Jev chooses a row of the table |
| is a step done | vision model, every step | Jev's `finished` question, in the same request |
| a value the goal does not state | planner | local model, checked with `value_source` |
| what the tree cannot read | — | vision model, that region only (`native/window.py`) |

## The flow

```
attach ──> decide ──act──> gate ──> act ──> decide ...
             ├──again──────────────────────> decide
             ├──open_app──> open_app ──────> decide
             ├──handover──> hand_over ─────> decide, or finish
             └──stop──────> finish ──> END
```

- **attach**: the window in front when the run starts. cuse's own Chrome
  (`python -m agent.browser`, which listens on `config.CDP_PORT`) is read over
  CDP; any other window, an everyday Chrome included, through UI Automation.
  Chrome refuses a debugging port on a person's everyday profile.
- **decide**: `engine.Run.next_move`, one read and one Jev request, plus what the
  engine does on its own (dismiss a pop-up, scroll, wait).
- **gate**: a click that needs a yes is an `interrupt()`; so is a handover and
  opening an app the goal did not name. The run pauses and persists; the
  terminal front end, the bench or a web page answers it.
- **open_app**: an app the goal says to launch ("launch notepad", "open notepad
  and type…", not "open Settings from the File menu") is offered as OPEN_APP;
  the run goes on in its window.

The engine's live objects (a CDP connection, UI Automation elements) sit in the
run's config beside the thread id, not in the checkpointed state.

## Not carried over yet from graph.py

In order of how much it matters:

1. **Asking the person for a value** it cannot source: the engine refuses the
   field and stops "unsure"; graph.py asked (`USE_GUESS`, `LEAVE_EMPTY`).
2. **A consent box the profile has an answer for**: graph.py put it to the person;
   the engine refuses every consent the goal did not give.
3. **Pausing when the person uses the machine** (the idle counter).
4. **Memory of lessons per site**, and **trajectories** for learning from runs.
5. **Reporting which parts of the goal were not done**: the engine says done or
   not done, and why it stopped, but not which part.
6. **Privacy for desktop apps**: window text goes to TypeSafe, as page text does.
   A Save As dialog lists folder names. A rule for what stays local is owed.
