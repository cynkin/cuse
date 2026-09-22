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

## Carried over from graph.py (23 September)

Jev cannot write a question, so the engine writes it, from what Jev decided:
an `ask` node, an `interrupt()` like graph.py's, and the same words, so the
bench answers either.

1. **A value it cannot source** is asked for: "Use my profile" (only when the
   local model judges the person might answer differently here, as graph.py
   did), "Type it myself", or "Leave it empty". Remembered per field. Nobody
   there: left empty.
2. **A consent box the profile has an answer for** is offered, and choosing it
   asks the person (yes, no, the same for the rest). Nobody there: no.
3. **Jev's calibration is used to ask.** When the probability of the control
   Jev chose is under `config.ASK_BELOW` (0.5), a person who is there picks
   from its three best guesses. Stuck, before giving up, the person is asked
   what to do; the answer goes into the history Jev reads. graph.py's planner
   could ask anything; here the questions are the ones code can ground.
4. **A person using the machine** pauses the run: input since the agent's own
   last input (graph._at_keyboard's test) is a handover. Posted clicks and CDP
   input are not input to the OS, so they never look like the person.
5. **Memory**: what the engine did on its own and saw work on a site — a pop-up
   it answered, a list it closed, a page that needed waiting for — is kept per
   site (a page's host, an app's executable) and shown to Jev on the next run
   there. **Trajectories**: every decision (the state Jev saw, its answers)
   and every action, in `runs/trajectories/<thread>.jsonl`.
6. **What was not done**: a run that ends without its claim asks Jev one more
   request, a yes/no for each part of the goal, and lists the parts nothing
   shows done.
7. **Privacy**: in an Open or Save As dialog only its fields and its buttons
   (Save, Open, Cancel…) are sent; the folders, files and path it shows stay
   on this machine, and Jev is told so. An app in `config.LOCAL_ONLY_APPS`
   (password managers by default) is never read into a request at all: the run
   stops instead.

## From app to app (22 September)

"Go to the chat, send this prompt, copy the answer into a new Notepad file and
save it" needs three things the engine did not have. Jev picks; the engine
remembers. That split is the idea: an agent's working memory is state the
engine keeps across tools and apps, not something the model has to hold.

1. **COPY and PASTE.** A page's text comes as blocks: each paragraph, and the
   article, section or code block around it (a chat's whole reply is one
   article). COPY takes the block Jev picks; the run keeps it (`Run.carried`)
   and puts it on the clipboard, as Ctrl+C would. A page's own Copy button
   works too: after any click, the clipboard's sequence number is compared,
   and only a change made by that click is read, so what the person had
   copied before the run never is. PASTE puts the carried text into the field
   Jev picks, in whatever app the run is in by then. Jev is shown the start of
   what it carries (`copied_text`). COPY is offered only when the goal speaks
   of copying or pasting, so a form's run is asked nothing new.
2. **An app the goal only mentions.** "into a new Notepad file", "in Paint":
   `surface.apps_mentioned` finds it next to `apps_named`, "the notes field"
   is not one, and it is opened only with the person's yes.
3. **A reply still being written.** A page is busy while a "Stop streaming"
   (generating, responding…) button shows, as well as while it loads; the
   engine waits it out before asking Jev anything, up to
   `config.BUSY_SECONDS` in a run. Copied half-way, a reply is half a reply.

The bench task `chat-notes` does all of it: a chat fixture built like
ChatGPT's page, then the Notes fixture and its Save As dialog, judged by the
file saved. The reply repeats the prompt, so the file shows the prompt was
typed right as well.

Found on the way: LangGraph runs a node again from the top when an interrupt
in it is answered. `open_app` took the app off its list before asking for the
yes, and the second pass failed. Nothing may change before an `interrupt()`.
