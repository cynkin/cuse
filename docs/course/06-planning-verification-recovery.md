# 06 · Planning, verification and recovery

> **Prerequisites:** chapters 03, 04 and 05.
> **Optional reading:** the Reflexion paper (Shinn et al., 2023, "Reflexion: Language
> Agents with Verbal Reinforcement Learning"), sections 1–3; and this repo's
> `docs/conditional-steps.md`, which is a real case study of this chapter's ideas.

This is the heart of the course. A small model will make mistakes. What makes an agent
dependable is not a model that never errs, but a system that **notices** errors and
**recovers** from them. This chapter covers how cuse plans, how it checks its own work,
and what it does when things go wrong.

---

## 1. Decomposition: goals as outcomes

Before acting, the graph splits the goal into steps (`decompose` node →
`loop.decompose`). The key design choice is *what a step is*:

| A step as an action (weak) | A step as an outcome (strong) |
|---|---|
| "Click the name field and type Ana" | "The name field contains exactly 'Ana'" |
| "Click Save" | "The form shows that it has been saved" |
| "Download the report" | "The page shows that the CSV report has been downloaded" |

An outcome can be **checked against the screen**, so the agent can know whether it
happened. The decomposition prompt (`DECOMPOSE_PROMPT` in `agent/loop.py`) spells out
the rules: outcomes not actions, settled not in progress, one result per step, no step
for something already on screen.

Prompts are not enough on their own, so `plan_problems` checks the plan with regexes
(a step starting with "click", a step "being downloaded", a step "saved to the device"
the screen cannot show). A bad plan is sent back once with the problems listed. If the
second try is no better, the whole goal becomes a single step. One checkable step
beats several uncheckable ones.

**Important design choice:** the planner is *not* steered step by step. It still gets
the whole goal. An earlier version fed it one step at a time and did worse. The steps
are for the part of the system that can *see*: the tracker.

## 2. Tracking: ticking outcomes off

`state["current"]` is the index of the first step not yet seen. After an action,
`_confirm` in `agent/graph.py` asks the vision model whether `subgoals[current]` is
true. If yes, it prints `[x] step 2/4 confirmed on screen` and moves `current` on.

When `current` reaches the end, `after_progress` routes to `finish`. The run ends
itself once every outcome has been seen, whether or not the planner has noticed.

### One outcome per action

`_confirm` ticks **at most one step per action**, tracked with the `acted` flag. Why so
strict? Two false successes came from ticking a second outcome off the back of one action:

- a form was saved, *then* the missed checkbox was ticked, and "the form shows it has
  been saved" was still true of the *old* save;
- a form never saved, but a claim naming the values was answered from the fields.

The screen cannot say *when* a save happened. The engine can, because it knows the
order of its own actions. This is **verification by construction**: use what the
system knows for certain (its own action order) instead of asking a model a question
it cannot answer.

### Baseline: what was already true

Before doing anything, `baseline` checks the plan against the starting screen. A goal
that already holds is reported as such, not claimed as work. `hold_records=True` stops
it trusting a "saved" message it did not cause.

### Accepting `done`

When the planner says `done`, `check_done` checks every outstanding step. If one is
missing it pushes back once (`Not finished yet: the screen does not show ...`) and bars
`done` and `look` for the next step, so the reply must be a real action. If the planner
insists again, that step is **skipped and recorded** in `unmet`.

## 3. Reporting honestly

Skipped steps go into `unmet` and are printed at the end:

```
FINISHED 3 of 4 steps
  COULD NOT DO:
    - The marketing checkbox is ticked
```

A run that did not meet every step returns no success result. This matters more than it
looks: an agent that says "I could not find a marketing option" is useful; one that
says "done" after ticking the wrong box is dangerous. The bench scores the second case
as a **false claim** (chapter 08).

## 4. Detecting that the agent is stuck

`stuck` counts steps in a row that made no progress. It goes up on refusals, repeats,
push-backs, clicks that found nothing, and clicks something was in front of. It goes
back to 0 when the screen visibly moves or a step is ticked. A `look` changes nothing,
so it does *not* reset it. That was a real bug: alternating refusals with looks kept the
run going until the step cap.

What happens as `stuck` rises, decided by `check_budget`:

| `stuck` | Routing |
|---|---|
| ≥ `REFLECT_AT` (2), first time on this step | `reflect`: think about why |
| ≥ `STUCK_LIMIT` (4) | `skip_step`: scroll down and look once more, then give the step up |
| steps ≥ `max_steps` | end the run |

## 5. Recovery patterns

Each pattern below exists because of a live failure. Together they are a catalogue of
recovery techniques you can reuse in any agent.

### Look further before giving up

`_look_further` scrolls down one screen and checks the current step again, up to
`SCROLL_TRIES`. Only a scroll that moves the page counts. Without it, a field below the
fold was reported as missing from the form.

### Not on this page

When grounding finds nothing (`NotThere`):

- if the page has a Next/Continue button, the planner is told to click it (a three-page
  form looked for its Save button on page 2);
- otherwise the engine scrolls to look further.

The failed attempt is **not** remembered as tried. Nothing was done, and the same action
is right once the page changes. This too was a bug: page 3's Save button was refused as
"already tried" because of the attempt on page 2.

### Something in front

When a click did not reach a text field (`Covered`), nothing is typed. The planner is
told a banner, pop-up or list may be in front and to deal with it first.

### Hold back an early save

`_saving_early`: a save clicked (or Enter pressed) while an earlier step is still open
is held back once. Saved forms record what is on them *at that moment*, so a step done
afterwards is not in the record. If the planner insists, the engine looks once more at
each open step and records the ones still not done as not possible.

### Look again before saving

`_recheck_before_save`: just before a save, every step already ticked is checked again
in one call (`vision.still_true`). A wrong click can undo an earlier step: in the
`misclick` fixture, a click aimed at Email lands on a suggestion list and replaces the
name. A step the screen now contradicts goes back in the queue, and the save waits.
The answer `"not shown"` is *not* `"no"`: the fields from page 1 of a form are simply
not visible on page 3. Doubt never undoes a step.

### Wait out a busy page

`_mention_errors`: after a save that did not show, the page is asked for any message.
A busy one ("Saving…") is watched until something replaces it, because "Saving…" sits
perfectly still and waiting for the screen to settle ended too soon. An error ("Phone
is required") goes to the planner word for word, and into the final report.

### Wait for the screen to settle

`_settle`: after every action, poll screenshots until two in a row match, instead of
sleeping a fixed time. Quick actions do not pay for slow ones.

## 6. Reflexion: thinking again when stuck

A planner choosing one action at a time tends to *reword* a failing action instead of
changing strategy. Live runs asked for a pop-up's Subscribe button three times, and for
a button on the next page until the budget ran out.

The `reflect` node asks the same model a **different question**. Not "what next?", but
"what is really in the way?", with everything laid out: the goal, the current step, the
screen, every action tried, every refusal, and the notes on why each failed
(`loop.reflect`, prompt `REFLECT_PROMPT`). The answer is written into history:

```
THINKING AGAIN, because nothing has worked: A pop-up covers the form.
Do this instead: Click the 'No thanks' button to close the pop-up.
```

This is the core idea of **Reflexion**: self-critique in words, fed back into the
agent's context. It needs no training. It runs once per step, only when stuck, so it
costs one extra planner call where it can help.

It was tested before any live run: `python scripts/check_models.py --only reflection`
replays three stuck moments rebuilt from real transcripts, and checks the advice points
the way out.

## 7. Credit assignment: learning which decisions were good

A run passes or fails as a whole, but its individual decisions do not. `agent/trace.py`
labels every decision by what happened before the next one:

| Label | Meaning |
|---|---|
| `progress` | a step was ticked off |
| `dead end` | `stuck` went up, or a step was given up |
| `neutral` | neither |

This is **credit assignment**, the problem of deciding which actions deserve credit
for an outcome, in its simplest form. `scripts/make_dataset.py` keeps the `progress`
and `neutral` decisions from passing runs as examples to fine-tune the planner on
(roadmap item 2).

## 8. The principle behind all of it

Read `docs/conditional-steps.md` now. Eight live failures on one small form, each fixed
and each exposing the next. The pattern across them:

> Prompt wording kept failing. Structure kept working.

A rule the model must follow belongs in code: a schema that cannot produce a forbidden
verb, a gate that refuses, a tracker that will not tick a record it did not cause. Use
the prompt to *inform* the model and the code to *guarantee* the behaviour.

---

## Try it

1. `python scripts/check_models.py --only decompose --runs 1`: see how each bench goal is
   split, and which plans get flagged.
2. Read `_confirm` in `agent/graph.py` with its docstring. Then read
   `test_an_outcome_already_true_is_still_ticked_off` in `tests/test_graph.py`.
3. Change `REFLECT_AT` to 3 in a scratch copy of `config` inside a test (use
   `monkeypatch.setattr(graph.config, "REFLECT_AT", 3)`) and see which reflection test fails, and why.
4. Take a failed run's log in `runs/bench/` and, for each `[n]` line, say which recovery
   pattern (if any) the next lines show.

## Check yourself

- Why are steps written as outcomes, and why is the planner not given them one at a time?
- What is "one outcome per action", and what false success does it prevent?
- What is the difference between `NotThere` and `Covered`, and what does each lead to?
- Why is `"not shown"` treated differently from `"no"` before a save?
- What does the reflect node ask that the plan node does not, and when does it run?
- In `trace.py`, how can a decision in a passing run still be labelled a dead end?
