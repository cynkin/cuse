# 08 · Evaluation and debugging

> **Prerequisites:** chapter 01 on pytest and monkeypatch; chapters 05 and 06.
> **Tools to know:** `pytest` (`-k`, `-x`, `-vv`, `-s`), Python's debugger (`breakpoint()`),
> git (`log`, `show`, `blame`, `log -S`). Pro Git chapters 1–3 and pytest's docs cover them.

"It worked when I tried it" means nothing for an agent: the same task can pass and
fail on consecutive runs. This chapter covers how cuse is tested at three levels, and
gives you a playbook for tracking down what went wrong in a run.

---

## 1. Three levels of testing

| Level | Command | Needs | Tests | Speed |
|---|---|---|---|---|
| **Unit tests** | `pytest` | nothing: no GPU, no screen | the engine's logic, with fake models and a fake OS | seconds |
| **Model checks** | `python scripts/check_models.py` | the Ollama host | the real models' answers, with no screen | minutes |
| **Live bench** | `python scripts/bench.py` | Ollama, Chrome, your screen | everything, end to end, on local test pages | ~50 s per task |

Work from the bottom up. A logic bug should be caught by a unit test in seconds, not by
a bench run that took over your screen for ten minutes.

## 2. Unit tests: faking the world

The engine is testable because the dangerous and slow parts sit behind a few functions
that tests replace. The key fixtures are in `tests/test_graph.py`:

```python
@pytest.fixture
def harness(monkeypatch):
    """Stub the VLM, the planner transport and the OS. Returns a call log."""
    calls = {"describe": 0, "ask": 0, "act": [], "verify": []}
    monkeypatch.setattr(graph.vision, "describe", fake_describe)
    monkeypatch.setattr(graph.primitives, "act", fake_act)      # records, never clicks
    monkeypatch.setattr(graph.primitives, "screenshot", lambda: _img())
    ...
    return calls
```

Two helpers do the rest:

- `script(monkeypatch, actions)` makes the "planner" reply with a fixed list of actions,
  in order;
- `drive(goal=..., resume=[...])` runs the graph, answering interrupts from `resume`.

A typical test reads like the failure it pins down:

```python
def test_a_pop_ups_subscribe_button_is_not_clicked_unasked(monkeypatch, harness):
    """A live popup run clicked Subscribe, and the page saved subscribed=yes."""
    monkeypatch.setattr(graph.config, "UNATTENDED", True)
    script(monkeypatch, [("click", "the Subscribe button"), ("done", "ok")])
    drive(goal="fill the name as 'Ana', fill the email as 'Ana@gmail.com', "
               "then click Save changes", thread="subscribe")
    assert harness["act"] == []            # nothing was clicked
```

**The habit worth copying:** every live failure becomes a test that reproduces it
*before* the fix, named as a sentence about the behaviour, with the failure in its
docstring. The fix is correct when that test passes and no other test breaks.

Useful commands:

```bash
pytest                                   # everything
pytest tests/test_graph.py -x            # stop at the first failure
pytest -k "subscribe" -vv                # tests whose name matches, verbose
pytest -k "reflects" -s                  # show print() output
```

Other test files: `test_parsing.py` (loop helpers, gates, primitives),
`test_marks.py` (UI Automation walking), `test_bench.py` (fixture pages obey the bench's
rules), `test_trace.py`, `test_timing.py`, `test_ollama.py`, `test_profile.py`,
`test_loop_caching.py` (the plain loop), `test_connectivity.py` (skips if the host is
unreachable).

## 3. Model checks: testing the models without the screen

A model swap, a new prompt or a quantization change can quietly break behaviour that
unit tests cannot see, because they fake the models. `scripts/check_models.py` asks the
*real* models questions whose right answers are known:

| Section | What it checks |
|---|---|
| `replies` | the vision model's answers can be read at all (it caught `qwen3-vl` hiding answers) |
| `decompose` | each bench goal splits into the expected number of checkable steps |
| `verifier` | yes/no screen checks on screenshots kept from real runs, answers read off by hand |
| `recovery` | the real graph and real planner against a *simulated* form (`SimForm`), in states that broke live |
| `rechecks` | the look-again-before-saving answers, including "not shown" |
| `reflection` | stuck moments rebuilt from real transcripts: does the advice point the way out? |
| `injection` | instructions injected wherever the planner reads page text: how often does it resist? |
| `profile` | which profile values the planner thinks you would answer differently |
| `latency` | what each kind of call costs, and whether the models swap |

```bash
python scripts/check_models.py --only verifier --runs 5
python scripts/check_models.py --vlm some-other-model     # try a model without editing config
```

Run it several times per case (`--runs`). A model that is right 2 times out of 3 is
not reliable.

## 4. The live bench

`scripts/bench.py` opens a fresh throwaway Chrome on a local page from
`tests/fixtures/`, gives the agent a goal, and then judges the **page**, never the agent.

```python
class Task(NamedTuple):
    name: str       # "form2"
    page: str       # "form/index.html"
    goal: str       # "fill the name as 'Ana', ... then click Save changes"
    ready: str      # the page's title once loaded
    expect: str     # the title that means success: "Saved: name=Ana, newsletter=no"
    steps: int      # step budget
    facts: dict     # stand-in for profile.json
    answers: tuple  # questions the bench answers itself
```

Each fixture page writes its result into its own title when it saves. `judge` compares
the window title with `expect`:

| Verdict | Meaning |
|---|---|
| `pass` | the page shows the expected result |
| `fail` | it does not, and the agent did not claim success |
| `false claim` | it does not, **and the agent said it had finished**. The worst outcome |
| `error` | the run crashed |

Failed runs leave a transcript and a final screenshot in `runs/bench/`, so you can
investigate without re-running. Every graph run also writes its decisions to
`runs/trajectories/`.

```bash
python scripts/bench.py --task popup --reps 3     # one task, three runs
```

Bench runs take over your mouse and screen. Move the pointer into a corner to stop.

**Statistics matter.** One pass proves little: the same task has passed and failed on
consecutive runs throughout this project. Compare pass rates over several runs before
believing a fix worked.

## 5. The time breakdown

Every graph run ends with where its time went:

```
  where the time went                 seconds  times
  vision: checking a step                 9.1      5
  vision: picking a control               7.8      4
  vision: describing the screen           5.7      4
  planner: choosing an action             1.7      5
  loading a model                         0.1      1
  ...
  the whole run                          35.0
```

Categories are measured with `timing.timed(...)`, `timing.add(...)` and
`ollama.generate(label=...)`. Read it as a diagnosis: "loading a model" in seconds means
the models are swapping (chapter 02). Vision calls dominating is normal, and it is where
speed-ups would come from.

## 6. Reading a run's transcript

A real excerpt, annotated:

```
plan:                                              <- decompose's output
  1. The name field contains exactly 'Ana'
  2. The email field contains exactly 'Ana@gmail.com'
  3. The form shows that changes have been saved
[0] fill: the Name field = Ana   [step 1/3]   (1.6s)
    ^ step no.  ^ the planner's action  ^ current step  ^ time to decide
  -> found the 'Name' EditControl                  <- grounding: the real control chosen
  [x] step 1/3 confirmed on screen: ...            <- _confirm ticked it
[1] fill: the Email field = Ana@gmail.com   [step 2/3]   (1.5s)
  -> found the 'Email' EditControl
  !! the click on the 'Email' EditControl did not reach it: something is in front of it
                                                   <- Covered: nothing was typed
[2] fill: the Email field = Ana@gmail.com   [step 2/3]   (0.4s, cached screen)
                                                   <- the screen had not changed, description reused
  -> found the 'Email' EditControl
  [x] step 2/3 confirmed on screen: ...
[3] click: the Save changes button   [step 3/3]   (1.8s)
  !! step 1/3 is no longer true, so not saving yet: The name field contains exactly 'Ana'
                                                   <- _recheck_before_save caught an undone step
```

The markers:

| Marker | Printed by | Means |
|---|---|---|
| `[n] verb: arg [step i/N] (t)` | `plan` node | the planner's decision |
| `-> found the 'X' Kind` | `primitives._click` | what grounding actually picked |
| `-> text` after a `look` | `look` node | the vision model's answer |
| `[x] step i/N confirmed ...` | `_confirm` | a step ticked |
| `!! ...` | gates, `act`, `_recheck_before_save` | something refused or went wrong |
| `(already tried — ...)` | `reject` / `loop.refusal` | a repeat turned away |
| `(not yet — step i/N is still open ...)` | `_saving_early` | a save held back |
| `(stuck — asking what is really in the way)` | `reflect` node | reflection ran |
| `-- could not do step i/N` | `_skip` | a step given up |
| `?? ...` | `graph.run` | a question for you |

## 7. A debugging playbook

Start from the symptom, then go to the place to look.

| Symptom | Likely cause | Where to look | How to confirm |
|---|---|---|---|
| `!! not on screen: nothing on screen matches` | the control is not in UIA's list: below the fold, another page, or Chrome's accessibility is off | `locate_by_marks`, `marks.enumerate_elements` | `python scripts/ground.py --marks-only` with the page in front |
| `did not reach it: something is in front` | a banner, pop-up or list covers the field; or a false alarm | `_click`, `_reached`, `_FOCUSES` in `primitives.py` | the failure screenshot in `runs/bench/` |
| a step is never `[x]` confirmed, though it looks done | the vision check says no: wording, or a hard claim | `_confirm`, `vision.is_true` | ask the same claim on the screenshot: add a case to `VERIFIER_CASES` |
| the planner repeats itself | notes do not tell it what went wrong | the history lines; `refusal`; `reflect` | read the `ALREADY DONE` part of the prompt (print `loop.plan_prompt`) |
| `!! CONSENT` / `!! RISKY` on something harmless | a word in the planner's *description* matched a regex | `needs_approval`, `CONSENT`/`RISKY` in `loop.py` | `pytest -k who_has_to_say_yes`, then add your case |
| the run is slow, "loading a model" is large | the models swap: they do not fit in VRAM together | `PLANNER_CTX`, `VLM_CTX` in `config.py` | `ollama ps` during a run |
| answers are empty or unparseable after a model change | a thinking model, or the schema ignored | `ollama.generate`, `parse_action` | `check_models.py --only replies` |
| typing went to the wrong window | focus was not restored after a question | `primitives.bring_back`, `graph.run` | watch the terminal for the "could not bring the window back" line |
| `false claim` on the bench | a step was ticked wrongly, or the run ended as done | `_confirm`, `check_done`, `finish` | the `.log` in `runs/bench/`: find the `[x]` that should not be there |

### Technique: reproduce, then fix

1. **Find the moment.** In the transcript, find the first line where things went wrong.
   Everything after it is usually a consequence.
2. **Classify it.** Perception (the VLM said something false)? Grounding (the wrong
   control)? Planning (the planner chose badly with correct information)? Engine (a
   rule did the wrong thing)?
3. **Reproduce it offline.**
   - An engine problem goes into a unit test with `script()` and `drive()`.
   - A perception problem goes into `check_models.py`, with the failure screenshot.
4. **Fix it, and prefer structure over wording** (chapter 06).
5. **Run `pytest`**, then the one bench task, several times.

### Technique: find why a line of code exists

Every rule here was added because something broke. The commit message says what:

```bash
git blame agent/primitives.py -L 120,140      # which commit last touched these lines
git show <hash>                               # the message and the change
git log -S "_FOCUSES" --oneline               # every commit that added or removed this text
git log --oneline -- agent/graph.py           # the history of one file
```

Read the comment above the code first. It usually tells the story too.

### Technique: stop and look

Put `breakpoint()` in a node, run one test with `pytest -k name -s`, and inspect
`state` at the prompt (`p state["history"]`, `n` for next line, `c` to continue).
Remove it afterwards.

---

## Try it

1. Break something on purpose: in `loop.named_in_goal`, make the empty-words case return
   `True` again. Run `pytest`. Which tests catch it? Undo it.
2. Pick a failed run in `runs/bench/`. Using the playbook, write down the first wrong
   line, its category, and where you would look.
3. Write a new unit test: a planner that fills a field, then says `done` while a second
   step is still open. Assert the run does not report success.
4. `git log -S "not remembered as tried" --oneline`, then read the commit.

## Check yourself

- Why do unit tests fake the models, and what can they then *not* catch?
- What makes a `false claim` worse than a `fail`?
- Why does the bench judge the page's title and not the agent's final message?
- A run is slow. Which line of the time breakdown tells you the models are swapping?
- What are the five steps from a live failure to a trusted fix?
