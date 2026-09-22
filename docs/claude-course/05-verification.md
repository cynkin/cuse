# Module 5 — Decomposition, verification & recovery

**Prereqs:** Modules 3-4 (the loop, LangGraph state/checkpoints).

## Decomposition: turning a goal into checkable claims

`loop.decompose()` asks the planner to split a goal into an ordered list of
**outcomes visible on screen** — not steps to perform, results to observe:

```
TASK: click the name field, clear it, type 'Ana', then save the form
STEPS: ["The name field contains exactly 'Ana'",
        "The form shows that it has been saved"]
```

Clicking, focusing, clearing are never steps themselves — they're *ways of
reaching* an outcome, and the prompt says so explicitly, because the first
version didn't: it once produced `"The search box is selected"` as step 1, a
state that barely changes any pixels and can't be confirmed by looking, and
a run burned its whole budget trying.

`loop.plan_problems()` is a second, code-level check *after* the model
answers — catching exactly that class of mistake by pattern, not by asking
the model to self-critique:

| Pattern caught | Example rejected |
|---|---|
| An action, not an outcome | `"click the Next button"` |
| Still in progress | `"the file is being downloaded"` |
| Not screen-visible at all | `"saved to the device"` |
| A control's own state, not what the task changed | `"the OK button is clickable"` |

A plan that fails this check gets sent back to the model **once**, with the
specific problems named; if the second attempt is no better, the whole goal
collapses to a single step — falling back to exactly how `loop.py` behaves.
**One step that can actually be checked beats several that can't.**

## The engine watches; it doesn't steer

Once decomposed, the planner is never shown "do step 3 now" — it always sees
the *whole* goal, the same prompt `loop.py` uses. `graph.py`'s job is only to
watch the screen after each action and tick off whichever outcome is now
visible. This was a deliberate reversal of the first design, which fed the
planner one step at a time: in three live runs that made an 8B planner
*worse* — it skipped clicking before typing, forgot to clear a field — while
giving it the whole goal and letting the engine track progress did the same
task cleanly. **Tracking state is the engine's job; deciding what to do is
the model's — conflating them made the model's job harder, not easier.**

## One outcome per action — and why "the screen looks right" isn't enough

`graph._confirm()` only checks for a newly-true outcome **after an action has
actually happened since the last check** (`acted=True`). This sounds like a
minor implementation detail; it exists because of two measured false
claims, each solved by the *opposite* wording of the same idea, until both
were tried and both failed:

- A form was saved, then a missed checkbox was ticked afterward. The claim
  *"the form shows that it has been saved"* was still visually true — of a
  **stale** record, made before the last change. 3/3 false positives.
- A form was never saved at all. A claim naming the actual field values
  ("...saved with the name 'Ana'...") was answered from the fields
  themselves, which *did* hold those values, even though nothing had been
  submitted. 1/3 false positives, in the other direction.

**The screen genuinely cannot say *when* something happened — only what it
looks like right now.** The engine can, because it knows its own action
history. So a tick is gated on "has an action occurred since the last tick,"
not on the vision model's opinion alone — a verification rule built from
*what the engine knows* that the model doesn't, layered on top of what the
model *can* see.

## Recovery, before giving up on a step

Three code-level (not model-level) recovery moves, each tried before a step
is abandoned:

- **`_look_further`** scrolls down once and re-checks, up to `SCROLL_TRIES`
  times — a field below the fold used to be reported as nonexistent.
- **Busy-page waiting** (`_mention_errors`) — if a save doesn't take and the
  page says `"Saving…"`, the engine polls up to `BUSY_WAIT` seconds instead
  of reporting failure on a page that's still working.
- **`_recheck_before_save`** — just before a save-like click, every
  already-ticked step is re-checked once, because a wrong click earlier in
  the run (a misclick onto a suggestion list, say) can silently undo one; if
  the screen no longer shows it, the step goes back in the queue and the
  save waits.

If a step still can't be confirmed after all of that, `_skip()` gives up on
*just that one outcome*, records it, and **the run continues with the
rest** — rather than the whole task failing because one sub-goal (a
consent box the page doesn't even offer) can never be reached. The report at
the end says exactly what was missed:

```
FINISHED 3 of 4 steps
  COULD NOT DO:
    - The marketing checkbox is ticked
```

`_recheck_skipped()` gives skipped steps one final look at the very end of
the run — but only for `recheckable()` steps, which are narrowly *field
content only*, never a tick, a consent choice, or a record. That exclusion
is deliberate and pinned by a comment, not an oversight: the vision model is
known to answer "yes" to a consent claim the page genuinely doesn't offer
(`check_models.py --only verifier`), so re-checking that category would risk
turning an honest "couldn't do it" back into a false claim — the exact
failure sub-goal tracking exists to prevent.

## Reflexion: a different question, not a retry

`STUCK_LIMIT` (4) ends a run; `REFLECT_AT` (2), lower, triggers something
first. Below `STUCK_LIMIT` there's still budget left to act on what
reflection concludes. `loop.reflect()` doesn't ask "what now?" again — it
asks a **different question**, with everything tried and every refusal laid
out: *"what is really in the way?"* Its answer goes into history as advice,
which the next planning call reads like any other note. This is the
**Reflexion pattern**: self-critique written back into the context the agent
reasons from next, rather than blindly retrying the same framing.

Why this is needed at all: the planner chooses one action at a time from
what's immediately in front of it, and a failed choice tends to get
*reworded*, not rethought — live runs asked for a pop-up's Subscribe button
three different ways, or hunted for a button that was actually on the next
page of a form, until the step budget ran out. Reflection interrupts that
pattern once, deliberately, rather than letting the same shallow retry loop
run to the cap.

## Credit assignment: judging decisions, not just runs

`agent/trace.py` labels **every individual decision**, not just the run's
final pass/fail: `progress` (a step got ticked), `dead end` (a refusal, or a
step given up), `neutral` (neither). A refused click inside a run that
*overall* passed is still a bad example; a correct fill inside a run that
*overall* failed is still a good one. This is credit assignment in its
simplest form, and it's what `scripts/make_dataset.py` uses to pick training
examples later — the coarse pass/fail label a bench run produces is too
blunt to learn from directly.

## Check yourself

1. Why couldn't a single, better-worded claim ("the form is saved with the
   right values") solve *both* the stale-record false positive and the
   unsaved-form false positive at once? What does that tell you about the
   limits of what a screenshot alone can answer?
2. `recheckable()` explicitly excludes consent/tick steps from the
   final-look redemption pass. Construct the exact false-claim scenario this
   exclusion prevents.
3. `REFLECT_AT < STUCK_LIMIT` is a specific ordering choice. What would go
   wrong if they were equal — i.e., the run gave up at the same moment it
   first stopped to reflect?

## Connects to

Verification decides *what's true*; it says nothing about *what's allowed*.
Module 6 covers the layer that decides whether an action should even be
attempted.

---

Next: **Module 6 — Safety, security & humans in the loop** (`06-safety.md`).
