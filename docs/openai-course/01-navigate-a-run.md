# 01 — Navigate one real run

**Outcome:** You can start with a transcript line such as `fill: the Email field
= ana@example.com` and follow it through the implementation without guessing.

**Prerequisites:** Python functions, imports, dictionaries and `try`/`except`.
If you have not used editor-wide search, learn that first: VS Code's
`Ctrl+Shift+F` or `rg` in PowerShell is enough.

## The first principle: follow behaviour, not folders

Do not begin by reading every file. Pick one observable behaviour and trace its
path. A typical graph-engine action moves through the following layers:

```mermaid
flowchart TD
    A[Goal passed to scripts/demo.py] --> B[graph.run]
    B --> C[perceive node]
    C --> D[vision.describe screenshot]
    D --> E[plan node]
    E --> F[loop.plan returns verb and argument]
    F --> G[route and approve]
    G --> H[act node]
    H --> I[primitives.act]
    I --> J[UI Automation marks or pixel fallback]
    J --> K[pyautogui input event]
    K --> L[vision verifies an on-screen outcome]
    L --> M[finish or next perception]
```

The software does not send the plan directly to the mouse. Each arrow is a
boundary where the information is transformed and can be checked.

## 1. Establish a safe baseline

Run the offline tests after setup:

```powershell
pytest
```

Then inspect, but do not execute, a live entry point:

```powershell
Get-Content scripts/demo.py
python scripts/demo.py "open a search page" --dry
```

`--dry` performs the model-facing planning path but does not emit OS input. A
dry run cannot validate a whole multi-step task because the screen never changes;
use it to learn the shape of planning output, not to claim task success.

## 2. Build the map in your editor

These files answer different questions. Keep this table beside your editor.

| Question | Start in | Then follow |
|---|---|---|
| Which command starts a run? | `scripts/demo.py` | `agent.graph.run` or `agent.loop.run` |
| What settings control the run? | `agent/config.py` | the config constant's references |
| How is one action requested? | `agent/loop.py` | `plan_prompt`, `action_schema`, `plan` |
| How does the graph decide what comes next? | `agent/graph.py` | `route`, `after_approve`, `after_progress`, `build` |
| Where does a click really happen? | `agent/primitives.py` | `act`, `click`, `_click` |
| Why was a particular control selected? | `agent/marks.py` and `agent/vision.py` | `enumerate_elements`, `pick_mark` |
| Why did the run report success or failure? | `agent/graph.py` | `_confirm`, `check_done`, `finish` |
| How do I reproduce the issue safely? | `tests/test_graph.py` | `harness`, `script`, `drive` |

Try these searches instead of scrolling:

```powershell
rg -n "def (run|plan|act|route|_confirm|build)" agent
rg -n "\[x\] step|COULD NOT DO|FINISHED" agent
rg -n "primitives\.act|vision\.describe|loop\.plan" agent\graph.py
```

Search for a distinctive string printed in a transcript. The function that prints
it is usually close to the decision you need to understand.

## 3. Walk through a single fill action

Imagine the person asks: *Fill the Email field with `ana@example.com` and save.*
The planner may choose:

```text
fill: the Email field = ana@example.com
```

Trace it with this checklist:

1. `graph.plan` calls `loop.plan` with the goal, a screen description and
   history. The planner is constrained to an action schema rather than asked
   for arbitrary prose.
2. `graph.route` distinguishes `fill` from special actions such as `done`,
   `look` and `ask`; ordinary action verbs go through `approve`.
3. `graph.approve` checks whether the requested value has a legitimate source,
   and whether the action needs human approval.
4. `graph.act` captures a fresh screenshot and calls `primitives.act`.
5. `primitives.fill` first grounds the described control, then clicks it,
   selects existing text, deletes it and types the replacement value.
6. Grounding normally uses `marks.enumerate_elements`: Windows exposes real
   controls and their rectangles; `vision.pick_mark` picks among numbered boxes.
7. After the input event, `graph.act` waits for a stable screen and `_confirm`
   asks whether the current visible outcome is now true.

The important separation is:

| Question | Owner | Example |
|---|---|---|
| What should happen next? | planner | `fill the Email field` |
| Which physical control matches that description? | grounding | `Email` `EditControl` at a rectangle |
| May it happen? | deterministic gates + person | no made-up email; approval if needed |
| Did it achieve the intended outcome? | verifier | the field visibly contains the exact email |

When debugging, do not fix a grounding error in the planner prompt or a
verification error in `pyautogui`. First identify which question was answered
incorrectly.

## 4. Learn the two engines by contrast

`agent/loop.py` contains the reference implementation: a plain Python loop that
is easiest to read linearly. `agent/graph.py` uses most of the same helpers, but
places the loop's local facts into graph state and makes routing explicit.

```mermaid
flowchart LR
    subgraph Plain Python
      L1[local variables] --> L2[for / if / continue] --> L3[input]
    end
    subgraph LangGraph
      G1[typed State] --> G2[nodes and routes] --> G3[checkpoint / interrupt]
    end
    L2 -.shared prompts, vision, OS primitives.-> G2
```

Read `loop.run` first. Then find the corresponding `graph.py` node. This keeps
LangGraph from feeling like hidden magic.

## Lab: make a code-path note

Create a personal note—not a code change—with these answers:

1. Which function chooses an action?
2. Which function sends the keyboard event?
3. Which function decides the current outcome is complete?
4. What happens when an `EditControl` is covered by a pop-up?
5. Which test fixture replaces the real OS interaction?

For each answer, record the function name and one sentence about its inputs and
outputs. Do not include line numbers: they are fragile. A durable reference is
`agent/graph.py :: act`.

## Debugging habit to keep

When a run looks wrong, find the **first** wrong line. Later actions usually
respond to that first mistake. Classify it before proposing a change:

```text
wrong screen description  -> perception
wrong numbered control    -> grounding
bad action with good info -> planning
correct action refused    -> policy / safety
wrong completion claim    -> verification / state
```

Module 05 turns this into a repeatable workflow.

## Check yourself

- Why is `--dry` useful but insufficient for validating a multi-step task?
- What is the difference between planning and grounding?
- Why does `primitives.py` own every `pyautogui` call?
- If a transcript says the agent selected the wrong button, which two layers must
  you distinguish before changing code?
