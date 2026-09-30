# 03 — LangGraph without magic

**Outcome:** You can read `agent/graph.py` as a state machine, explain why it
exists beside `agent/loop.py`, and locate a routing or checkpoint bug.

**Prerequisites:** Modules 01–02; Python dictionaries and type hints. Learn the
reading-level meaning of `TypedDict`, `Optional`, and `Annotated` before this
module. No distributed-systems background is required.

## 1. Start with the version without a framework

Read `loop.run` before reading the graph. It has the familiar shape:

```python
for n in range(max_steps):
    screen = vision.describe(frame)
    verb, arg = plan(goal, screen, history, exclude)
    # reject / approve / act / observe again
```

The graph does not make the agent more intelligent. It makes execution state,
routing and pausing explicit. That matters when a run must be inspected,
resumed, or handed to a person.

| Plain-loop concern | Graph equivalent | Why it helps |
|---|---|---|
| local variables | fields on `State` | all nodes share one documented shape |
| `if` / `continue` control flow | routes and conditional edges | possible transitions are visible and testable |
| terminal `input()` | `interrupt()` | the run can pause and resume |
| process memory | a checkpointer | state can survive between node executions |

## 2. Read `State` as the agent's memory contract

At the top of `agent/graph.py`, `State(TypedDict, total=False)` declares the
keys nodes may read and write. Categorise them while you read:

| Category | Representative fields | Question answered |
|---|---|---|
| Task progress | `goal`, `subgoals`, `current`, `unmet` | What is the agent trying to accomplish? |
| Perception | `screen`, `screen_fp`, `cached` | What does it believe it sees? |
| Decision history | `history`, `recent`, `denied` | What has it tried or ruled out? |
| Human and safety | `chosen`, `consented`, `allowed`, `barred` | What did a person explicitly allow? |
| Recovery | `stuck`, `reflected`, `scrolled` | How is the run responding to failure? |
| Reporting | `result`, `stopped`, `handovers` | How did the run end? |

A node returns only an update. It should not mutate the input `state`:

```python
def perceive(state: State) -> dict:
    if state.get("screen"):
        return {"cached": True}
    frame = primitives.screenshot()
    return {"cached": False, "screen": vision.describe(frame)}
```

LangGraph merges the update. Most keys are replaced. Fields declared with a
reducer have custom merging:

```python
history: Annotated[list[str], operator.add]
```

Returning `{"history": ["a note"]}` appends one note. A common bug is returning
the old history plus the new note; the reducer will append the old history again
and duplicate it.

## 3. Nodes decide; routes choose where to go

Think of a node as a small state transformer and a router as a pure transition
decision.

```mermaid
stateDiagram-v2
    [*] --> decompose
    decompose --> baseline
    baseline --> perceive: task remains
    baseline --> finish: already complete
    perceive --> plan: normal
    perceive --> reflect: stuck for first time
    perceive --> skip_step: stuck limit
    plan --> approve: ordinary action
    plan --> look: inspect question
    plan --> ask_human: needs a person
    plan --> check_done: planner says done
    approve --> act: allowed
    approve --> perceive: denied / deferred
    act --> perceive: more work
    act --> finish: all outcomes verified
    check_done --> perceive: outcome missing
    check_done --> finish: all outcomes verified
    finish --> [*]
```

Find these four areas in `graph.py`:

1. nodes: `perceive`, `plan`, `approve`, `act`, `finish`;
2. routers: `check_budget`, `route`, `after_approve`, `after_progress`;
3. wiring: `build()` and its `add_node`, `add_edge`, and
   `add_conditional_edges` calls;
4. runner: `run()`, which supplies initial state, config, thread id and human
   answers.

**Rule:** a route should select a path, not silently mutate agent facts. Put
state changes in a node. It is easier to replay and test.

## 4. Checkpoints and interrupts explain why graphs are useful

The graph compiles with a `MemorySaver`. A checkpoint captures serializable
state after node execution. The terminal runner assigns a `thread_id`, so a
sequence of invokes refers to the same saved run.

An interrupt is not an ordinary return:

```python
answer = interrupt({"kind": "question", "question": state["arg"]})
return {"history": [f"person answered: {answer}"]}
```

When first reached, `interrupt(...)` pauses the graph. On resume, the node runs
again from its beginning and `interrupt(...)` yields the supplied answer.

```mermaid
sequenceDiagram
    participant N as ask_human node
    participant C as Checkpointer
    participant R as graph.run / UI
    N->>C: save state before pause
    N-->>R: interrupt(question)
    R->>R: obtain answer from person
    R->>N: Command(resume=answer)
    Note over N: node restarts from its first line
    N-->>R: state update with answer
```

That restart has an engineering consequence: code before `interrupt()` must be
safe to repeat. A model call with randomness can produce a different question
on resume. Read the comments around `loop.might_differ` and `GraphBubbleUp` for
the project's defence against replay hazards.

## 5. Debugging a graph means finding a bad state transition

Use this chain, in order:

```text
symptom
  -> current State field that is surprising
  -> last node that writes it
  -> router that reads it
  -> focused test with a scripted planner and fake OS
```

Example: the graph saves a form before the email step is complete.

1. Inspect `current`, `subgoals`, `history` and `verb` immediately before
   `approve`.
2. Read `_saving_early`: it decides whether a save must be held back.
3. Read `after_approve`: confirm a denied save goes to `perceive`, not `act`.
4. Find the corresponding `test_graph.py` test and reproduce with `script()`.

Do not start by changing a prompt. First determine whether the planner received
bad context or whether the graph ignored good context.

## Lab: observe routing in a test

1. Open `tests/test_graph.py` and locate the `harness`, `script` and `drive`
   helpers.
2. Read `test_routing_is_data_and_can_be_drawn` to see the expected graph
   surface.
3. Temporarily insert a `print` in `check_budget`, then run one focused test:

   ```powershell
   pytest tests/test_graph.py -k reflects -s -vv
   ```

4. Remove the print. In a real change, prefer an assertion in a test to a
   debugging print left behind.

## Check yourself

- What separates a node from a router?
- Why is `history` annotated with `operator.add`?
- Which state should be checkpointed, and which data should remain an ephemeral
  input resource?
- Why can a model call before `interrupt()` be a replay bug?
- How would you trace a wrong route without running the real mouse automation?
