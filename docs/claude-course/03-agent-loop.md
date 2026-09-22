# Module 3 — What makes something an agent

**Prereqs:** Modules 1-2.

## Extending the ladder: tool, agent, agent loop

Module 1 built parameter → model → LLM/VLM → inference → prompt. Two more
rungs, precisely:

- A **tool** is a deterministic function an agent can call to affect the
  world — `primitives.click()`, `primitives.fill()`. Calling a tool is not
  intelligence; it's the mechanical last step of a decision already made.
- An **agent** is code that (1) observes some state, (2) calls a model to
  decide what to do about it, (3) acts via a tool, and (4) does this in a
  **loop**, using the result of each action to inform the next decision.

A single LLM call — even one that outputs `{"verb": "click", "arg": "..."}`
— is not yet an agent. It becomes one only once something *loops*: observes
the new state after acting, and decides again. `agent/loop.py`'s `run()`
function is the smallest complete example of this in the repo — no
framework, no hidden control flow, literally a `for` loop.

## ReAct: the general pattern, named

**ReAct** (Reason + Act) is the standard name for exactly this shape:
alternate between reasoning about the current state and taking one action,
observing the result, and reasoning again — rather than planning an entire
multi-step sequence up front and executing it blind. `loop.py`'s own
docstring names it directly: *"The ReAct loop: perceive → plan → approve →
act → check."* This is the general, reusable pattern; everything else in
this module is cuse's specific implementation of it.

The alternative — plan the whole sequence first, then execute — is
tempting because it needs fewer model calls, but it can't react to anything
unexpected (a cookie banner, a page that didn't load, a button that moved).
ReAct trades more model calls for the ability to notice reality diverging
from expectation, one step at a time.

## The five stages, and where each lives

```python
for n in range(max_steps):                          # the budget
    if not cached: screen = vision.describe(frame)   # PERCEIVE
    verb, arg = plan(goal, screen, history, exclude)  # PLAN
    if refusal(...): continue                        # (repeat/refusal check)
    if not approve(verb, arg, goal): continue         # APPROVE
    point = primitives.act(verb, arg, gate=...)       # ACT
    after = primitives.screenshot()                   # CHECK
    history.append(...)                               # feed the next PERCEIVE
```

(Condensed from `agent/loop.py::run()` — the real function also handles
`look`, `ask`, `done`, and every exception path; this is the skeleton.)

**PLAN** is one schema-constrained call (`loop.plan()` →
`ollama.generate(schema=ACTION_SCHEMA)`) choosing exactly one action from a
**closed vocabulary**:

```
look   click   fill   select   type   key   clear
scroll launch  switch wait     note   ask   done
```

Why closed, not free-form: Module 1's structured-output lesson applies
directly — a fixed enum is what makes barring a just-refused verb from the
schema a *guarantee* rather than a request. An open-ended "describe what to
do" action space couldn't be constrained this way at all.

**APPROVE** is a full topic of its own (Module 6). For now: `loop.approve()`
checks `needs_approval()` against regex gates (`RISKY`, `CONSENT`) and either
proceeds, blocks on a `[y/N]` prompt, or — unattended — refuses outright.

**CHECK** answers two different questions with two different comparisons,
and conflating them was a real, documented bug:

```python
if changed(frame, after):        # is the OLD description still accurate?
    screen = None                #   → force a re-describe
if verb == "click":
    if changed(before, after) or changed_near(before, after, point):
        # did THIS action visibly do anything?
```

`changed()` shrinks both frames to 160×90 and counts differing pixels above a
threshold (`0.002`) — cheap, and *deliberately* coarse. `changed_near()`
checks a tight window *around the click point at full resolution* — added
because the coarse whole-screen diff erases a text caret or focus ring, so
every click into a text field looked like a miss, and the planner kept
re-clicking a box that had already worked.

**Typed text is never judged this way at all.** `fill()`'s docstring is
explicit: a live run typed correctly into a search box, the whole-screen
diff missed it (new text is about as many pixels as a blinking clock), the
history said the fill *may* have failed, and the planner dutifully typed it
again — `"hello worldhello world"`. The fix wasn't a better pixel threshold;
it was recognizing pixel-diffing is the *wrong tool* for "does this field
contain the right text" and answering that question a different way
entirely (the sub-goal tracker, Module 5). **General lesson: match your
verification method to the kind of claim you're checking, don't reach for
one generic diff for everything.**

## Budgets: what stops a loop that isn't finishing

Three independent limits, each catching a different failure:

| Limit | Catches |
|---|---|
| `max_steps` | The run genuinely never converges — hard ceiling |
| `STUCK_LIMIT` (consecutive no-progress steps) | Thrashing: repeating variations of a refused/failed action |
| repeat detection (`recent`, last 5 actions) | The exact same action, verbatim, tried again with nothing having changed |

Repeat detection is judged **per-screen**, not globally — `refusal()`'s
`_moved_since()` check means an action that failed here is fair game again
*after* the screen has genuinely moved (a scroll revealed something new), but
stays refused if nothing changed. This distinction — "already tried" means
"already tried *on this exact state*," not "ever tried" — is a small but
real design decision worth noticing: global repeat-blocking would eventually
forbid a legitimately different situation that happens to need the same
action.

## One action per step is itself the design decision

It would be faster to let the planner emit a whole batch of actions per
call. cuse never does. The cost is more model calls; the benefit is that
every single action gets its own **approve → act → check** cycle — every
click is individually gated, individually verified, individually recorded.
Batching actions would mean batching *trust* in them too. This is a
generalizable trade-off, not a cuse-specific quirk: **the granularity at
which you loop is the granularity at which you can verify and recover.**

## Check yourself

1. `changed()` and `changed_near()` both exist because one comparison
   couldn't answer two different questions correctly. What are the two
   questions, in your own words, and why does using the wrong one for typed
   text specifically make things *worse* than not checking at all?
2. Repeat detection resets when the screen changes. Sketch a concrete
   scenario where a *global* (never-changes) repeat block would incorrectly
   prevent the agent from doing something it legitimately needs to do twice.
3. The action vocabulary is closed and enforced by schema. What would you
   lose, and what would you gain, if `type` accepted free-form natural
   language like `"press enter twice then wait a second"` instead of one
   `verb: arg` pair per call?

## Connects to

`loop.py` is a `for` loop with local variables threaded through by hand. The
next module rebuilds the exact same five stages as an explicit state machine
— and shows what breaks in the plain-loop version that motivated the rebuild
in the first place.

---

Next: **Module 4 — Agents as state machines** (`04-langgraph.md`).
