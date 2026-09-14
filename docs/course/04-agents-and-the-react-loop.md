# 04 · Agents and the ReAct loop

> **Prerequisites:** chapters 02 and 03. Chapter 01 on regexes and exceptions.
> **Optional reading:** the ReAct paper (Yao et al., 2022, "ReAct: Synergizing
> Reasoning and Acting in Language Models"). The abstract and figure 1 are enough.
> Anthropic's "Building effective agents" essay, for the workflow-versus-agent distinction.

---

## 1. What makes something an agent

| | Who decides the next step? | Example |
|---|---|---|
| **A chatbot** | the person, every turn | ask a question, get an answer |
| **A workflow** | the programmer, in advance | "summarise, then translate, then email" |
| **An agent** | the model, at run time, from what it observes | "fill in this form", on a form it has never seen |

An **agent** is a model in a loop:

```
observe the environment -> decide one action -> act -> observe the result -> ...
```

It keeps going until it decides it is finished or runs out of budget. What separates
it from a workflow is that the *sequence* is not written in advance. The model picks
each step from what it sees.

For this project, the environment is the Windows desktop. The observation is a
screenshot turned into a description. The actions are mouse and keyboard operations.

## 2. ReAct: reason, then act

**ReAct** (Reason + Act) is the pattern most agents follow: at each step, the model
reasons about the situation, chooses an action, and reads the **observation** (the
result) before the next step. Observations accumulate in the prompt, so each decision
is informed by what happened before.

In cuse:

| ReAct part | In this project |
|---|---|
| Observation | `CURRENT SCREEN:` the vision model's description |
| Memory of the episode | `ALREADY DONE:` the last 8 history notes |
| Reasoning | implicit: the model chooses from the goal, screen and notes |
| Action | one line: `verb: argument` |
| Tool | the executor for that verb in `primitives.act` |

## 3. The action space

An agent can only do what its actions allow. The planner chooses exactly one per step
(`VERBS` in `agent/loop.py`):

```
look    click   fill    select   type    key
clear   scroll  launch  wait     ask     done
```

Designing this list is a real design decision. Two lessons from this project:

- **Match actions to outcomes.** Early on, typing into a form took three actions:
  click the field, clear it, type. The planner often skipped the click, and the text
  went nowhere. `fill: the Name field = Ana` does all three at once. The mistake
  became impossible instead of discouraged.
- **Every verb needs rules.** `SCHEMA` in `agent/loop.py` explains each verb and its
  pitfalls. It is the planner's manual. Read it once in full.

## 4. The reference loop, line by line

Open `run` in `agent/loop.py` (search `def run(`). It is the whole agent in about 150
lines, with no framework. Here is its skeleton, with what each part is for:

```python
def run(goal, max_steps=20, dry=False):
    history, recent = [], []       # notes for the planner; the last 5 actions
    frame, screen = None, None      # the last screenshot and its description
    stuck = 0                       # steps in a row that achieved nothing

    for n in range(max_steps):                          # BUDGET: a step cap
        if screen is None:                              # OBSERVE (only when needed)
            frame = primitives.screenshot()
            screen = vision.describe(frame)

        verb, arg = plan(goal, screen, history, exclude)  # DECIDE

        if verb == "done":  return arg                   # the model says it is finished
        if verb == "ask":   history.append(...)          # human in the loop

        deny = refusal(verb, arg, recent, last_fill)     # GUARD: repeats, double typing
        if verb == "look":  ...                          # a question, not an action
        if is_blocked(...): return None                  # GUARD: never solve a CAPTCHA
        if not approve(verb, arg, goal): ...             # GUARD: risky or consent

        point = primitives.act(verb, arg, img=before, gate=control_gate(goal))  # ACT

        after = primitives.screenshot()                  # OBSERVE the result
        if changed(frame, after): screen = None          # the old description is stale
        history.append("... the screen changed, so this worked")  # FEEDBACK
```

Four ideas are hiding in there.

### Observation caching

Describing the screen costs about a second. If an action did not change the screen
(`changed(frame, after)` is false), the old description is still true, so the next
step reuses it. Transcripts mark this as `(cached screen)`.

### History as short-term memory

The model has no memory between calls. Everything it knows about the episode is in
the prompt, so `history` is the agent's working memory. What goes in it, and how it
is worded, changes what the model does next. Measured in this project:

- Notes that **quote a refused action** ("FAILED: 'scroll: bottom' — do NOT repeat
  it") made the planner propose it again. 0 of 4 correct decisions after one such
  note, against 4 of 4 when the note only said what to do instead. Refusal notes
  never quote the action (`refusal` in `agent/loop.py`).
- Recording only failures left the planner unable to tell a working click from a dud,
  so the loop says plainly when a click worked.

### Guards around the model

The model proposes; code decides whether the proposal runs. `refusal` rejects exact
repeats. `is_blocked` refuses anything touching a CAPTCHA. `approve` gates risky and
consent actions. Chapter 07 covers these.

### Budgets

- `max_steps` caps the run.
- `stuck` counts steps in a row that achieved nothing. At `config.STUCK_LIMIT` (4)
  the run gives up, instead of repeating a doomed action until the cap.
- The look throttle: more than two `look`s in a row are refused ("take a real action").

## 5. Why the planner and the perceiver are separate models

The planner (`qwen3:8b`) never sees a pixel. It reads the vision model's text. Why
split them?

- **Specialisation.** A GUI-trained VLM reads screens well; a text model plans well.
  Neither 8B model does both well.
- **Cost.** Planning from 300 words of description is far cheaper than planning from
  1,600 image tokens every step.
- **Debuggability.** When the agent does something wrong, the transcript shows what
  it was told the screen looked like. You can tell a perception mistake ("the VLM
  said there was no Save button") from a planning mistake ("it knew, and clicked
  Cancel").

The price is that the planner only knows what the description mentions, so the
`look` action exists to ask a specific question.

## 6. How agents fail

These all happened here. You will see them in any agent:

| Failure | What it looks like | Defence here |
|---|---|---|
| **Loops** | the same action, reworded, until the budget runs out | repeat detection, stuck limit, reflection (ch. 06) |
| **False success** | "done: saved the form" when it was not | outcomes checked on screen before `done` is accepted (ch. 06) |
| **Substitution** | asked for marketing emails, ticks the newsletter box | consent gate in code (ch. 07) |
| **Compounding errors** | one wrong click, and every later step builds on it | look again at done steps before saving (ch. 06) |
| **Acting on stale observations** | clicking where a button used to be | fresh screenshot before each action; change detection |
| **Wrong window** | typing into the terminal after a question | window brought back after every question (ch. 07) |

The recurring lesson, written up in `docs/conditional-steps.md`: **prompt wording is
a weak fix and structure is a strong one.** When a rule matters, enforce it in code:
a schema, a gate, a check. Do not only ask in the prompt.

## 7. The loop's limits, and why the graph exists

`loop.py` cannot tell whether it has finished. It trusts the model's `done`. In one
live run it reached the requested page at step 11 and kept clicking until step 17.
It also has no structured state, no way to pause for a person without blocking, and
nothing to draw. `agent/graph.py` keeps every piece of logic above, the same planner
prompt, grounding and gates, and adds tracking and structure. That is chapter 05.

---

## Try it

1. `python scripts/demo.py "search for raft consensus" --dry --loop`. `--dry` sends
   no clicks, so only the first action or two are meaningful. Read the printed actions.
2. Read `SCHEMA` in `agent/loop.py` fully. Pick one rule and find the commit that
   added it: `git log -S "text from the rule" --oneline`, then `git show <hash>`.
3. Read `refusal` in `agent/loop.py`. List the four reasons an action can be turned
   away, in the order they are checked.
4. In `tests/test_loop_caching.py`, find the test that shows a screen is only
   described once while it is unchanged.

## Check yourself

- What is the difference between a workflow and an agent?
- In ReAct terms, what are this agent's observations, actions and memory?
- Why does `fill` exist, when `click` + `key` + `type` could do the same?
- Why do refusal notes never quote the refused action?
- Name three budgets or limits in `loop.run` and what each one prevents.
