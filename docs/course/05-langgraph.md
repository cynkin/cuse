# 05 · LangGraph: agents as state machines

> **Prerequisites:** chapter 04; chapter 01 on `TypedDict`, `Annotated` and dicts.
> **Intuition only:** what a finite state machine is (states, and transitions between
> them chosen by conditions).
> **Reference:** the LangGraph docs ("Low-level concepts": graphs, state, nodes, edges,
> persistence, human-in-the-loop). The free LangChain Academy "Introduction to
> LangGraph" course covers the same ground with videos.

---

## 1. Why put an agent in a framework at all

`loop.py` works, so why rewrite it? The README's table says it best:

| `loop.py` | `graph.py` |
|---|---|
| six local variables | one typed `State` |
| an `if`/`elif` chain | conditional edges you can draw |
| `input()` blocks the process | `interrupt()` pauses and persists the run |
| a crash loses the run | every node writes a checkpoint |
| has to notice for itself when it is finished | ends once every step's outcome is on screen |

The biggest of these is the interrupt. A question to the person no longer needs a
terminal waiting on `input()`. The run saves itself and waits to be resumed with an
answer, which could come from a terminal, a web page or another program.

## 2. The five concepts

### State

One dict holds everything the agent knows. Its shape is declared once:

```python
class State(TypedDict, total=False):
    goal: str
    subgoals: list[str]         # the goal as outcomes you can see on screen
    current: int                # index of the first outcome not yet seen
    screen: Optional[str]       # the description; None means "look again"
    history: Annotated[list[str], operator.add]
    stuck: int
    ...
```

Read every field of `State` at the top of `agent/graph.py`. Each has a comment saying
what it is for. When debugging a run, the question is always: *which field had the
wrong value, and which node wrote it?*

### Nodes

A **node** is a plain function: it takes the state and returns a dict with **only the
keys it wants to change**.

```python
def perceive(state: State) -> dict:
    """Describe the screen, but only once it has actually moved on."""
    if state.get("screen"):
        return {"started": time.time(), "cached": True}
    frame = primitives.screenshot()
    return {"started": time.time(), "cached": False,
            "screen": vision.describe(frame), "screen_fp": loop.fingerprint(frame)}
```

Nodes never modify the state in place. They return updates, and LangGraph merges them.

### Reducers

How does LangGraph merge an update? By default, the new value **replaces** the old.
A field declared with a **reducer** is combined instead:

```python
history: Annotated[list[str], operator.add]
```

Here `operator.add` concatenates lists, so a node returning
`{"history": ["a note"]}` *appends* one note. `unmet` works the same way. Forgetting
this is a classic bug: returning `{"history": state["history"] + [note]}` would
duplicate the whole history.

### Edges and conditional edges

**Edges** say which node runs next. A **conditional edge** calls a router function
that looks at the state and returns a *key*. A mapping turns the key into the next node:

```python
g.add_conditional_edges("perceive", check_budget,
                        {"plan": "plan", "reflect": "reflect",
                         "skip_step": "skip_step", "give_up": END})
```

```python
def check_budget(state: State) -> str:
    if state.get("steps", 0) >= state.get("max_steps", 20):
        return "give_up"
    if state.get("stuck", 0) >= config.STUCK_LIMIT:
        return "skip_step" if ... else "give_up"
    if state.get("stuck", 0) >= config.REFLECT_AT and state.get("reflected") != state.get("current", 0):
        return "reflect"
    return "plan"
```

Routers only *decide*. They do not change state. This is what makes routing into data
that can be drawn.

### Compile, checkpoint, invoke

```python
app = g.compile(checkpointer=MemorySaver())
state = app.invoke(payload, {"configurable": {"thread_id": "run-1"}})
```

- `compile` checks the wiring and produces a runnable app.
- A **checkpointer** saves the state after every node. `MemorySaver` keeps it in
  memory; database-backed ones survive restarts.
- A **thread id** names one run's saved history, so it can be resumed.
- `recursion_limit` caps how many node transitions one `invoke` may take.
  `graph.run` sets it to `max_steps * 8 + 20`, because each agent step is several nodes.

A consequence: **checkpointed state must be serializable.** A PIL screenshot is not,
which is why the state keeps `screen_fp`, a small byte fingerprint, instead of the image.

## 3. The graph of this agent

Wired in `build()` at the bottom of `agent/graph.py`:

```mermaid
flowchart TD
    START([start]) --> decompose --> baseline
    baseline -->|all done| finish
    baseline -->|else| perceive
    perceive -->|budget ok| plan
    perceive -->|stuck, first time on this step| reflect --> plan
    perceive -->|stuck limit| skip_step
    perceive -->|out of steps| END1([end])
    plan -->|junk reply| perceive
    plan -->|done| check_done
    plan -->|ask| ask_human --> perceive
    plan -->|CAPTCHA| blocked --> END2([end])
    plan -->|repeat / refused| reject --> perceive
    plan -->|look| look --> perceive
    plan -->|too many looks| throttle_look --> perceive
    plan -->|anything else| approve
    approve -->|refused / held back| perceive
    approve -->|allowed| act
    act -->|all steps done| finish
    act -->|else| perceive
    check_done -->|all steps done| finish
    check_done -->|else| perceive
    skip_step -->|all steps done| finish
    skip_step -->|else| perceive
    finish --> END3([end])
```

Render it yourself with `python scripts/draw_graph.py`.

| Node | Job, in one line | Chapter |
|---|---|---|
| `decompose` | split the goal into checkable outcome steps | 06 |
| `baseline` | tick steps already true before anything is done | 06 |
| `perceive` | describe the screen, unless the last description is still valid | 03 |
| `reflect` | when stuck: ask what is really in the way, write the answer to history | 06 |
| `plan` | ask the planner for one action | 04 |
| `route` (router) | send the action to the right node | this chapter |
| `look` | answer the planner's question about the screen | 03 |
| `ask_human` | pause the run and ask the person | 07 |
| `reject` | turn away a repeat or already-refused action | 04 |
| `throttle_look` | turn away a third look in a row | 04 |
| `approve` | every safety check before acting | 07 |
| `act` | ground and perform the action, then check what happened | 03, 06 |
| `check_done` | accept `done` only if every outstanding step shows | 06 |
| `skip_step` | give up one step, after scrolling for it first | 06 |
| `finish` | report what was done and what could not be | 06 |
| `blocked` | stop: a CAPTCHA needs a person | 07 |

## 4. Interrupts: pausing for a person

Inside a node, `interrupt(value)` stops the run and hands `value` out to the caller:

```python
def ask_human(state: State) -> dict:
    answer = interrupt({"kind": "question", "question": state["arg"]})
    return {"history": [f"asked '{state['arg']}', human said '{answer}'"], "screen": None}
```

The caller sees the pending interrupt, gets an answer however it likes, and resumes:

```python
state = app.invoke(payload, cfg)
while "__interrupt__" in state:
    request = state["__interrupt__"][0].value
    answer = input(...)                          # graph.run uses the terminal
    state = app.invoke(Command(resume=answer), cfg)
```

Two things that bite:

1. **The interrupted node runs again from the top on resume.** The second time,
   `interrupt()` returns the answer instead of pausing. Anything *before* the
   interrupt runs twice, so it must be safe to repeat. That is why
   `loop.might_differ` is cached with `lru_cache`: a model asked twice might answer
   differently, and then a different question would be paired with the stored answer.
2. **`interrupt` works by raising `GraphBubbleUp`.** A node that catches
   `except Exception` would swallow it. `act` re-raises it explicitly, because the
   click gate can ask a consent question from deep inside `primitives.click`.

Three kinds of request are used here: `approval` (y/N), `question` (free text) and
`choice` (numbered options, `_choose` in `graph.py`).

## 5. Runtime config versus state

Some things a run needs are not facts the agent knows: the thread id, and the
recorder that writes each decision to a file. Those go in the **config**, not the
state:

```python
cfg = {"configurable": {"thread_id": thread, "trace": recorder}}

def plan(state: State, config: RunnableConfig = None) -> dict:
    recorder = ((config or {}).get("configurable") or {}).get("trace")
```

LangGraph passes the config to any node that declares a `config` parameter. Rule of
thumb: *state is what the agent knows; config is how this run is being operated.*

## 6. `graph.run`: the terminal front end

Read `run` at the bottom of `agent/graph.py`. It:

1. builds the initial `payload`, with every state field given a starting value;
2. creates a `trace.Trace` recorder and puts it in the config;
3. calls `app.invoke` in a loop, answering each interrupt from the terminal;
4. notes which window was in front before a question, and brings it back afterwards;
5. prints what could not be done, writes the trace file and prints the time breakdown.

Its docstring says it plainly: *a web UI would replace this function and nothing else.*

---

## Try it

1. `python scripts/draw_graph.py` and compare the drawing with `build()`.
2. Build a toy graph in a scratch file with a counter state, one node that adds 1 and
   one router that ends at 3. Then change the counter to an `Annotated[list, operator.add]`
   and see how the updates combine.
3. In `tests/test_graph.py`, read the helper `drive()`. Find how it answers
   interrupts, then read one test that uses `resume=[...]`.
4. Add a `print` at the start of `check_budget` and run
   `pytest tests/test_graph.py -k reflects -s` to watch the routing decisions.
   Remove the print afterwards.

## Check yourself

- What does a node return, and what does LangGraph do with it?
- What would happen if `history` had no reducer?
- Why are routers not allowed to change the state?
- A node calls a model, then `interrupt()`. What happens on resume, and why can that
  be a bug?
- Why does the recorder go in the config and not in the state?
- Why does the state hold a fingerprint instead of the screenshot?
