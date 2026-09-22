# Module 4 — Agents as state machines

**Prereqs:** Module 3 (`loop.py`'s five stages).

## The problem that motivates the rebuild

Three concrete failures of the plain loop, all documented, none
hypothetical:

1. **It can't tell when it's finished.** The loop has no way to check an
   outcome against the screen — it plans until the model says `done` or the
   step budget runs out. In one live run the goal was actually met at step
   11; the loop kept going, planning and acting, until step 17.
2. **Approval blocks the process.** `input()` for a `[y/N]` prompt means the
   whole Python process sits frozen on stdin. There's no way to ask from a
   web UI, no way to have the question arrive somewhere else, no way to walk
   away and come back.
3. **A crash loses the run.** Everything is local variables. Kill the
   process at step 14 and there is nothing left to resume from — you start
   over.

None of these are solved by writing better prompts. They're structural —
the *shape* of "a `for` loop with local variables" doesn't have a place to
put "can I check my own progress," "can I pause here and come back," or
"can I survive a crash." `agent/graph.py` is the same agent, rebuilt in a
shape that has those places.

## A state machine, generally, before LangGraph specifically

A state machine is a graph of **nodes** (units of computation) connected by
**edges** (which node runs next), operating on one explicit **state** object
that every node reads and can write to. The alternative — six separate local
variables threaded through a loop by hand — has the exact same information,
just scattered: "what does the agent currently know" has six different
answers instead of one. Making it explicit doesn't add capability by itself;
it's what makes the next three capabilities *possible to add*.

## LangGraph's four ideas, mapped to real code

**1. Explicit, typed state.** `agent/graph.py`'s `State` is a `TypedDict`
with ~35 fields — every local variable `loop.py` had, plus more. Most fields
just get overwritten by whatever a node returns. A few are declared with a
**reducer**:

```python
unmet: Annotated[list[str], operator.add]
history: Annotated[list[str], operator.add]
```

`operator.add` means: when a node returns `{"unmet": [...]}`, LangGraph
**appends** that to the existing list rather than replacing it. This is why
`unmet` only ever grows across a run (an outcome, once recorded as missed,
stays recorded — `graph.outstanding()` separately tracks which of those
were later redeemed, rather than removing them from `unmet` itself). Every
other field — `current`, `screen`, `stuck` — is plain replace-on-write. The
reducer is a deliberate choice about which kind of update a field needs, not
a default.

**2. Routing as data, not an `if`-chain.** Compare `loop.run()`'s inline
`if verb == "done": ... elif verb == "ask": ...` to `graph.route()`:

```python
def route(state: State) -> str:
    if verb is None: return "perceive"
    if verb == "done": return "check_done"
    if verb == "ask": return "ask_human"
    if loop.is_blocked(...): return "blocked"
    if loop.refusal(...): return "reject"
    if verb in ("look", "note"): return "look" or "throttle_look"
    return "approve"
```

then wired once, declaratively:

```python
g.add_conditional_edges("plan", route, {
    "perceive": "perceive", "check_done": "check_done", "ask_human": "ask_human",
    "reject": "reject", "look": "look", "note": "note",
    "throttle_look": "throttle_look", "approve": "approve", "blocked": "blocked",
})
```

Same decision, but now it's data LangGraph can walk and `scripts/draw_graph.py`
can render as an actual picture — not logic buried inside a function body.

**3. Checkpointing.** `build(checkpointer=None)` defaults to `MemorySaver()`,
and every node's return value is persisted against a `thread_id` after it
runs. This is what makes resuming possible at all — but it comes with a real
constraint: **checkpointed state must be serializable.** A `PIL.Image`
screenshot is not, so `State` never stores one. Instead, `loop.fingerprint()`
reduces a frame to a tiny greyscale thumbnail (160×90 bytes) before it goes
into state — enough to answer "did the screen change," useless for anything
else. The repo's own framing of this is worth keeping: *"pixels are a
resource the agent used, not a fact it knows."* That's a genuinely
transferable rule for designing any agent's state: **state should hold
facts and decisions, not raw sensory data the next step doesn't need
verbatim.**

**4. Interrupts — the one that actually changes what's possible.**
`interrupt(payload)` does not block. It raises internally, LangGraph
persists the state *exactly at that point*, and `graph.run()`'s driving loop
sees a `state["__interrupt__"]` value come back from `app.invoke()`:

```python
while True:
    state = app.invoke(payload, cfg)
    pending = state.get("__interrupt__")
    if not pending:
        break
    request = pending[0].value                  # {"kind": "approval", ...}
    answer = ...                                 # from a terminal, a web UI, anywhere
    payload = Command(resume=answer)             # resumes from the exact interrupt point
```

`ask_human()`, `approve()`'s risky-action gate, and the profile-preference
questions in `_consent_choice()` all call `interrupt()` instead of `input()`.
The node that raised it **re-runs from the top on resume** — which is why
`hand_over()` is a separate node from `perceive()`: an interrupt raised
*inside* `perceive`'s foreground-window check would re-run that whole check
on resume and could take a different branch the second time, before ever
reaching the code that needed the answer.

Nothing under `agent/` calls `input()` anymore. Only the thin terminal front
end in `graph.run()` does — which means a completely different front end (a
web page, a Slack bot) could drive the exact same graph by answering
interrupts differently, with zero changes to the agent's logic.

## What the graph adds, concretely

| | `loop.py` | `graph.py` |
|---|---|---|
| State | 6 local variables | 1 typed `State`, reducers on 2 fields |
| Routing | `if`/`elif` chain | conditional edges, drawable |
| Approval | `input()` blocks the process | `interrupt()` pauses and persists |
| Crash recovery | none — run is lost | every node checkpointed |
| Knowing when it's done | never — plans until told or capped | sub-goal tracking ends it the moment the last outcome is on screen (Module 5) |

## Check yourself

1. Why does `unmet` use an `operator.add` reducer while `current` (the
   index of the next unconfirmed step) does not? What would break if it were
   the other way around?
2. `hand_over()` exists as its own node specifically so an `interrupt()`
   raised there doesn't re-run `perceive`'s foreground check on resume. Trace
   through what *would* happen if `hand_over`'s logic were inlined at the top
   of `perceive` instead.
3. A screenshot never enters `State`. Name one other piece of data in this
   agent that's tempting to keep in full but should probably be reduced to a
   fingerprint the same way, and why.

## Connects to

State machines and checkpointing are the *engineering* half of what makes
`graph.py` better than `loop.py`. The other half — actually knowing when the
task is done, and recovering when it isn't — is sub-goal tracking, next.

---

Next: **Module 5 — Decomposition, verification & recovery** (`05-verification.md`).
