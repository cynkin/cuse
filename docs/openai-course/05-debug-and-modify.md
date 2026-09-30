# 05 — Debug and modify safely

**Outcome:** You can turn a reported failure into a focused test, implement a
small vertical-slice change, and decide whether it improved the system.

**Prerequisites:** Modules 01–04; working pytest fixtures and `monkeypatch`; Git
branch, diff, log and blame commands. You do not need browser automation or
OpenAI API access to complete the offline parts.

## 1. The debugging loop

Do not begin with a code change. Begin with a failure that can be explained.

```mermaid
flowchart TD
    A[Observe a symptom] --> B[Find first wrong transcript / assertion line]
    B --> C[Classify the failed contract]
    C --> D[Reproduce at the cheapest faithful level]
    D --> E[Write or locate a focused regression test]
    E --> F[Make smallest structural change]
    F --> G[Run focused test and full unit suite]
    G --> H{Needs model or live evidence?}
    H -->|yes| I[Run model check or bench repeatedly]
    H -->|no| J[Review diff and document trade-off]
    I --> J
```

The cheapest faithful level matters:

| Failure source | First reproduction target |
|---|---|
| state transition, gate, parser, routing | `pytest` unit test with fakes |
| VLM response / prompt capability | `scripts/check_models.py` with known image or state |
| focus, Chrome, real UI Automation, timing | narrow local fixture through `scripts/bench.py` |

Running an end-to-end benchmark for a branch condition is slow, non-deterministic
and risks confusing unrelated failures with your own change.

## 2. Read a transcript as a causal trace

Look in `runs/bench/` for failed live runs. Start at the top and stop at the
first surprising event—not at the final failure message.

```text
[2] fill: the Email field = ana@example.com
  -> found the 'Email' EditControl
  !! the click on the 'Email' EditControl did not reach it: something is in front
```

This is not evidence that typing failed. It is evidence that grounding located a
plausible control, the click did not focus it, and `Covered` was raised before
typing. The right investigation starts in `primitives._click` and `_reached`,
then checks the screenshot for a popup or suggestion list.

Use this triage table:

| First wrong event | Likely owner | Next evidence |
|---|---|---|
| screen description contradicts page | `vision.py` / model | saved screenshot, targeted model check |
| `found the ...` names wrong control | `marks.py`, `vision.pick_mark` | `scripts/ground.py`, mark image |
| action is unsuitable despite good screen | `loop.plan`, prompt/history/schema | trace input, scripted plan test |
| action correctly denied | `loop.py`, `graph.approve` | exact gate reason and test expectations |
| correct action but no outcome tick | `_confirm`, `vision.is_true` | subgoal wording, verification screenshot |
| false success | `check_done`, `finish`, benchmark judge | earlier `[x]` confirmation and page title |

## 3. Use tests as controlled experiments

`tests/test_graph.py` provides the main isolation harness. It replaces model
answers, screenshot capture and OS input with predictable fakes. The helper
names are worth memorising:

| Helper | Purpose |
|---|---|
| `harness` | monkeypatch the VLM, planner transport and OS; collect calls |
| `script` | preselect planner actions in order |
| `drive` | invoke the graph and provide interrupt answers |

The test should prove behaviour, not implementation trivia.

```python
# Pseudocode shape: use actual project helpers and assertions.
script(monkeypatch, [
    ("fill", "the Name field = Ana"),
    ("done", "finished"),
])
state = drive(goal="fill name then save", thread="done-too-early")
assert state["result"] is None
assert "saved" not in harness["act"]
```

The precise expected fields will depend on the existing test style. First find
the closest real test and modify its setup only as far as your new case requires.

## 4. A safe change workflow

Make your changes in a branch. If your Git configuration supports it, begin with:

```powershell
git switch -c codex/my-small-agent-change
pytest
```

Then work as a vertical slice:

```mermaid
flowchart LR
    Request[New behaviour] --> Contract[Define input / output / safety policy]
    Contract --> Test[Failing test]
    Test --> Implementation[Smallest code change]
    Implementation --> Wiring[Schema, route or config only if needed]
    Wiring --> Verification[Focused test + full pytest]
    Verification --> Evidence[Model check / bench if perception or UI changed]
```

### Example workshop: add `hover: <element>`

This is a compact feature because it crosses the real boundaries without
changing policy by accident.

1. **Specify it.** Hover moves the mouse over a grounded element and does not
   click or type. Decide whether it should count as an action for progress.
2. **Planner contract.** Add `hover` to `loop.VERBS` and its description to the
   action schema. Add parser tests.
3. **Tool boundary.** Implement `primitives.hover(description, img=None)` by
   resolving the element exactly as click does, then calling `pyautogui.moveTo`.
   Do not reimplement grounding in a second place.
4. **Dispatch.** Add it to `primitives.act`. Inspect `graph.route` and
   `graph.approve`: a hover normally routes like an ordinary action, but confirm
   safety and progress logic deliberately.
5. **Tests.** Fake `moveTo`; assert the same grounding helper is used; drive a
   scripted graph run; add a fixture only if a real hover effect needs proving.
6. **Evidence.** Run `pytest`. If the feature changes model behaviour, add a
   model check. If it changes live screen behaviour, run a narrow bench task
   repeatedly and report pass rate plus false claims.

Do not implement this exercise in a production branch until you have written
the specification and tests. The goal is the method, not the verb.

## 5. Make a test page when the existing suite cannot represent the bug

Bench fixtures live under `tests/fixtures/`. A useful fixture has a visible
state and a deterministic independent verdict. Its page title must follow the
repository's `[cuse]` convention because `scripts/bench.py` uses it to judge
outcomes.

```text
Agent says: "done"
Page itself says: "Saved: name=Ana, newsletter=no"
Benchmark result: pass / fail / false claim
```

The page, not the agent's final prose, is the authority. A false claim is worse
than a fail: it tells the user a task completed when the independently observed
page says otherwise.

## 6. Review your change like a production PR

Before calling a change complete, answer these questions in the PR description
or your engineering notes:

1. What user-visible failure did this address?
2. Which contract was wrong and why?
3. Why does this solution belong in a prompt, schema, tool, state machine or
   human gate?
4. Which regression test fails without it?
5. What new failure could this introduce?
6. What evaluation did you run, and what remains untested?

Use history when a rule looks arbitrary:

```powershell
git log --oneline -- agent/graph.py
git blame agent/primitives.py -L 1,80
git log -S "unique phrase from a comment" --oneline
```

Comments in this project often cite the live failure that motivated a rule.
That rationale is part of the design, not decoration.

## Lab: debug a failure without touching the screen

1. Select a graph test whose name describes a real failure.
2. Read its docstring and the closest production code.
3. Temporarily change the condition it protects (in a disposable branch).
4. Run the focused test and verify that it fails for the expected reason.
5. Restore the condition and run `pytest`.
6. Write a one-paragraph explanation of why the test is a better reproduction
   than a manual live run.

## Check yourself

- Why should you find the first wrong event rather than inspect the final error?
- Which failures require real models, and which can be simulated safely?
- What makes a benchmark verdict independent of the agent?
- In the `hover` workshop, why should grounding be reused instead of rewritten?
- What evidence would let you claim a change improved reliability?
