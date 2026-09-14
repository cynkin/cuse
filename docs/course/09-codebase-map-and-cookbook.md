# 09 · Codebase map and cookbook

> **Prerequisites:** chapters 04 and 05. Use this chapter as a reference: skim it once,
> then come back when you need to find or change something.

---

## 1. Layers

Each layer only uses the layers below it:

```
scripts/  bench.py  check_models.py  demo.py  ground.py  make_dataset.py  draw_graph.py  payload.py
             |
agent/    graph.py            the LangGraph engine (the one that runs)
          loop.py             the plain loop, AND shared helpers: planner prompt, gates, parsing
             |
          vision.py           image + question -> answer        trace.py    decisions to a file
          primitives.py       screenshot, ground, click, type   timing.py   where the time went
          marks.py            UI Automation controls            profile.py  your details
             |
          ollama.py           the only code that speaks HTTP
          config.py           every setting
```

Two rules make the code navigable:

- **Only `primitives.py` touches the OS** (mouse, keyboard, screen, windows).
- **Only `ollama.py` talks to the models.**

If you are looking for "where does it click?", the answer is always `primitives.py`.
For "what did it send to the model?", it is always `ollama.generate`, called from
`vision.py` or `loop.py`.

## 2. File by file

### `agent/config.py`
Every setting, each with a comment explaining the value. Model names and context sizes,
timeouts and pauses, image size and format, grounding (`MARK_LIMIT`), budgets
(`STUCK_LIMIT`, `REFLECT_AT`, `SCROLL_TRIES`), `UNATTENDED`.
**Change here first** before changing a module.

### `agent/ollama.py`
`generate(model, prompt, image, num_predict, temperature, schema, label, **options)`:
builds the request, sets the model's context size, encodes the image
(`_encode`: resize, JPEG, base64), times the call, separates model-loading time, handles
errors and thinking-model replies. `installed_models()` for the connectivity test.

### `agent/vision.py`
The vision model's questions: `describe`, `ask`, `is_true` (`TRUTH_SCHEMA`),
`still_true` (`STILL_SCHEMA`), `pick_mark` (`MARK_SCHEMA`), `locate` (pixel fallback).

### `agent/marks.py`
UI Automation. `enumerate_elements` walks the front window's control tree and returns
`Element`s (index, name, kind, rect, on_page), page controls first. `annotate` draws the
numbered boxes; `describe_elements` writes the numbered list.

### `agent/primitives.py`
The hands and eyes on the OS.

| Function | Job |
|---|---|
| `screenshot` | grab the screen |
| `to_click_space` | image coordinates to screen coordinates |
| `locate_by_marks` | UIA + `pick_mark` -> (point, element); raises `NotThere` |
| `click` / `_click` | ground, run the gate (`Refused`), click, check focus (`Covered`) |
| `fill` | click (at a date's left edge if it looks like a date), select all, delete, type |
| `select` | dropdown: click, type the option, Enter; radio/text field handled differently |
| `act` | the dispatcher: verb -> executor |
| `active_window`, `bring_back`, `wait_for_window` | keep the right window in front |
| `split_fill`, `unquote`, `wait_until` | helpers |

### `agent/loop.py`
Two jobs in one file.

1. **The reference agent:** `run`.
2. **Shared helpers the graph imports:**

| Area | Names |
|---|---|
| Safety patterns | `RISKY`, `CONSENT`, `BLOCKED`, `is_blocked`, `named_in_goal`, `needs_approval`, `control_gate`, `consent_target` |
| Planner | `VERBS`, `SCHEMA`, `action_schema`, `plan_prompt`, `plan`, `parse_action` |
| Reflection | `REFLECT_PROMPT`, `REFLECT_SCHEMA`, `reflect` |
| Decomposition | `DECOMPOSE_PROMPT`, `decompose`, `plan_problems` |
| Repeats | `refusal`, `typed_already`, `REFUSED_NOTE` |
| Change detection | `fingerprint`, `differs`, `changed`, `changed_near` |
| Profile values | `value_source`, `_dates_in`, `might_differ`, `profile_says` |

### `agent/graph.py`
The engine. Top to bottom:

1. `State`: every field, commented.
2. Step tracking: `_confirm`, `_skip`, `_skip_and_look`, `_pass_still_done`, `_look_further`, `_report_unmet`.
3. Nodes: `decompose`, `baseline`, `perceive`, `plan`, `look`, `ask_human`, `reject`, `throttle_look`.
4. Before acting: `_consent_choice`, `_is_save`, `_recheck_before_save`, `_saving_early`, `_check_fill`, `_consenting_gate`, `approve`.
5. Acting: `_settle`, `_page_message`, `_mention_errors`, `act`.
6. Ending: `check_done`, `finish`, `blocked`.
7. Routers: `check_budget`, `route`, `after_approve`, `after_progress`; the nodes `reflect` and `skip_step`.
8. `build()`: the wiring.
9. The terminal front end: `_notify`, `_choose`, `run`.

### `agent/trace.py`, `agent/timing.py`, `agent/profile.py`
Recording decisions with outcome labels; the time breakdown; loading and checking your
details (`use()` swaps in test details).

### `scripts/`

| Script | Takes over the screen? | Purpose |
|---|---|---|
| `demo.py` | yes (not with `--dry`) | run one goal; `--loop` for the plain engine |
| `bench.py` | yes | pass rates on local pages |
| `ground.py` | reads it; clicks with `--click` | debug grounding, writes `runs/pred.png` |
| `check_models.py` | no | the real models against known answers |
| `make_dataset.py` | no | recorded runs to a training set |
| `draw_graph.py` | no | the graph as a diagram |
| `payload.py` | reads it | screenshot bytes per format and width |

### `tests/`
`test_graph.py` (the engine, via `harness`/`script`/`drive`), `test_parsing.py`,
`test_marks.py`, `test_bench.py`, and others (chapter 08). `tests/fixtures/` holds the
bench's pages, plus `screens/` with screenshots from real runs.

## 3. The life of one step

Follow one action, `fill: the Email field = Ana@gmail.com`, through the code:

```
graph.run
 └ app.invoke
    perceive                         screen unchanged? reuse; else screenshot + vision.describe
    check_budget (router)            steps left? stuck? -> "plan" (or reflect/skip/end)
    plan                             loop.plan -> ollama.generate(PLANNER, plan_prompt, action_schema)
                                     loop.parse_action -> ("fill", "the Email field = Ana@gmail.com")
                                     trace.decide(...)
    route (router)                   not done/ask/look/blocked; loop.refusal -> no -> "approve"
    approve                          _saving_early -> None
                                     _check_fill -> value_source: in the goal -> fill as planned
                                     loop.needs_approval -> None
                                     _with_recheck -> not a save -> nothing
    after_approve (router)           verb kept -> "act"
    act                              before = primitives.screenshot()
                                     primitives.act("fill", ...)
                                      └ fill -> click(at="centre")
                                          └ _click -> locate_by_marks
                                                        └ marks.enumerate_elements   (UIA)
                                                        └ vision.pick_mark           (VLM picks a number)
                                                      gate (consent on the real control)
                                                      pyautogui.click; _reached -> focus inside? yes
                                         pyautogui: ctrl+a, delete, write
                                     after = _settle(before)
                                     moved_on / landed; history note
                                     _confirm -> vision.is_true(after, current step) -> tick
                                     _mention_errors (only after a save that did not show)
    after_progress (router)          all steps done? -> finish : perceive
```

Knowing this path by heart is most of what "navigating the codebase" means.

## 4. Cookbook

### Add a new action verb

Say, `hover: <element>`.

1. `agent/loop.py`: add `"hover"` to `VERBS`; add a line and a rule to `SCHEMA`.
2. `agent/primitives.py`: write `def hover(description, img=None)` (ground with
   `locate_by_marks`, then `pyautogui.moveTo`); add a branch to `act`.
3. `agent/graph.py`: check `route` and `approve` still send it the right way (most verbs
   need nothing), and whether `act`'s "did it land" logic needs a case.
4. Tests: `parse_action` accepts it (`test_parsing.py`); `act` calls `moveTo`, with
   `pyautogui` faked; a graph test with `script([("hover", ...), ("done", "ok")])`.
5. `pytest`, then a bench or demo run.

### Add a bench task and fixture page

1. Create `tests/fixtures/<name>/index.html`. The rules, enforced by `tests/test_bench.py`:
   - `<title>` starts with `[cuse] `, and every `document.title = ...` it sets does too;
   - the result is also shown on the page (`textContent = ...`), not only in the title;
   - the title changes only on a real result.
2. Add a `Task(...)` to `TASKS` in `scripts/bench.py`, and a goal free of risky words.
3. Add the expected step count to `EXPECT_STEPS` in `scripts/check_models.py`.
4. Open the page in a browser and check its logic by hand first.
5. `pytest tests/test_bench.py`, then `python scripts/bench.py --task <name>`.

### Change a model

1. Pull it on the host: `ollama pull <name>`.
2. `python scripts/check_models.py --vlm <name>` (or `--planner`). Every section must pass.
3. Check both models fit: `ollama ps` after a check. Adjust `PLANNER_CTX` / `VLM_CTX`.
4. Change `config.py`, then run the bench several times.

### Add a safety rule

1. Decide which layer: a regex in `loop.py` (`needs_approval`) for words; a check in
   `graph.approve` for run-state rules; a check in the gate for the real control.
2. Write the failing test first, in `test_who_has_to_say_yes` or as a graph test.
3. Make it pass without breaking the "ordinary work is not interrupted" cases.

### Add a graph node

1. Write `def mynode(state: State) -> dict` returning only changed keys.
2. Add any new state field to `State` and to `payload` in `graph.run`.
3. Wire it in `build()`: `add_node`, and edges or a router key.
4. Update `test_routing_is_data_and_can_be_drawn` in `tests/test_graph.py`, which lists every node.
5. Write a test that drives the graph into the node.

### Add a model check

1. Write `def check_<name>(runs)` in `scripts/check_models.py`, returning `False` if a
   must-pass case failed.
2. Add it to `SECTIONS`.
3. Use real screenshots (`tests/fixtures/screens/`) or states rebuilt from transcripts.

## 5. Conventions in this codebase

- **Comments explain why, usually naming the live failure** that made the code
  necessary. Keep that habit: a future reader, which may be you, needs the reason more
  than the mechanics.
- **Tests are named as sentences about behaviour**
  (`test_a_click_something_was_in_front_of_can_be_tried_again`).
- **Commit messages** say what broke, what was measured, and why the fix is right.
- **Measure, do not guess**: timings, token counts, pass rates are all in comments,
  docstrings and commits.
- **One place per concern**: OS in `primitives`, HTTP in `ollama`, settings in `config`.
