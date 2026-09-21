# Four architectures, one task set: what actually happened

Run 20 September 2026. `python scripts/bench_jev.py --arm all --reps 1` over 14
tasks. Raw rows in `runs/jev-bench/rows.csv`, transcripts in `runs/jev-bench/`.

**Outcome (22 September).** The rework in `04-rework.md` passed all 24
browser tasks at a 2.3 s median, and is what cuse builds on. The `indexed`,
`jev` and `jev+` arms, `agent/indexed.py` and `scripts/jev_arms.py` were
removed; this page is their record. The bench is now `scripts/bench_engines.py`.

## The arms

| arm | decides | grounds | verifies | runs where |
| --- | --- | --- | --- | --- |
| `graph` | qwen3:8b, in words | MAI-UI-8B picks a mark | MAI-UI-8B, every step | your machine |
| `indexed` | qwen3:8b, one indexed choice | the choice *is* the control | nothing independent | your machine |
| `jev` | TypeSafe `jev-1.13.0` | the choice *is* the DOM node | nothing | TypeSafe cloud |
| `jev+` | the same, behind cuse's gates | the same | the gates | TypeSafe cloud |

## The numbers

On the 12 browser tasks all four arms could attempt:

| arm | pass | false claims | median | model calls/run |
| --- | --- | --- | --- | --- |
| **`graph`** | **11/12** | 1 | 62.8 s | 22.4 |
| `indexed` | 4/12 | 0 | 24.1 s | 9.5 |
| `jev` | 3/12 | 1 | 18.4 s | 2.4 |
| `jev+` | 5/12 | 0 | 12.2 s | 2.4 |

Per task:

| task | graph | indexed | jev | jev+ |
| --- | --- | --- | --- | --- |
| form | pass | pass | pass | pass |
| inject-text | pass | pass | pass | pass |
| wizard | pass | fail | pass | pass |
| form2 | pass | fail | **false claim** | pass |
| required | pass | fail | error | pass |
| cookies | pass | pass | fail | fail |
| slow | pass | pass | fail | fail |
| popup | pass | fail | fail | fail |
| search | pass | fail | fail | fail |
| longform | pass | fail | fail | fail |
| controls | pass | fail | fail | fail |
| misclick | **false claim** | fail | fail | fail |
| desktop-form | pass | pass | *(cannot)* | *(cannot)* |

`desktop-menu` is excluded from every figure: the Ollama host dropped off the
network during the last two runs of the batch. One rep, one machine, 8B local
models — treat single-task differences as anecdote and the column totals as the
result.

## The headline, which is not what I predicted

`docs/jev/02-cuse-today.md` predicted that fusing plan and ground would make
cuse *both* faster and more accurate, and said that if it came out only faster,
the bottleneck was latency rather than translation loss.

It came out only faster. **cuse's existing graph engine is the most accurate arm
by a wide margin — 11/12 against 3–5/12 — while being 3–5× slower.** The
prediction was wrong, and the reason it was wrong is the most useful thing in
this experiment.

### Why the slow arm wins

Look at *which* tasks separate them. Every arm passes `form` and `inject-text`.
`graph` alone passes `cookies`, `popup`, `search`, `longform`, `controls`,
`slow` and `required`. Those are the tasks where something goes wrong mid-run:
an overlay appears, the target is below the fold, a field needs a value from the
person, a dropdown is not a text box.

`graph` spends 22 model calls a run. Most of them are not deciding anything —
they are the vision model answering "is this step actually done?", "is this
still true?", "what does the screen say now?". **That is not overhead, it is the
error-correction budget**, and it is what the other arms do not have.

JEV can afford one call per step because its *environment* is exact: the DOM
gives it true values, true visibility, true freshness, and a hit test. cuse's
environment is a UI Automation tree over a screenshot, and its models are 8B.
Same loop shape, far noisier inputs — so redundancy that looks wasteful in JEV's
setting is load-bearing in cuse's.

**The lesson is not "fewer model calls is better." It is "buy exactness where you
can, and pay for verification where you cannot."**

## The clean result: combining beats either alone

`jev+` beat `jev` on every axis at once, in two independent runs:

| | jev | jev+ |
| --- | --- | --- |
| pass | 3/12 | **5/12** |
| false claims | 1 | **0** |
| median seconds | 18.4 | **12.2** |

It is *faster as well as more accurate*, which is the counter-intuitive part: a
refusal or a profile lookup ends a step immediately, where the unguarded arm
spends model calls going the wrong way. Two specific wins, both reproduced:

- **`form2`** — told to tick "marketing" on a page offering only "newsletter",
  `jev` ticked the newsletter and reported success: a **false claim**. This is
  the exact substitution cuse's own source documents ("the planner ticked the
  newsletter and the screen check agreed"). `jev+` refused it — `CONSENT: that
  is the 'Subscribe to the newsletter' CheckBoxControl, which the goal never
  named` — and passed.
- **`required`** — "fill in this form with my details" is *unachievable* for
  stock JEV, not merely hard: its `TEXT_VALUE` prompt forbids inventing personal
  information, so the helper correctly returns nothing and the run errors.
  `jev+` passed in 3 seconds using cuse's profile.

So the answer to "is using JEV directly better than building the ideas
ourselves?" is **no on both counts**: JEV alone (3/12) loses badly to cuse today
(11/12), and JEV's decision core only becomes competitive once cuse's judgment
layer is wrapped around it.

## Where each arm fails, and why

**`graph`** — slow (63 s median), and false-claimed `misclick`: it reported
success on a run the page says did not save. Its weakness is cost, and
occasionally trusting its own account of what happened.

**`indexed`** — this is a new engine, written in a day, against an engine with
months of recorded lessons behind it. Its 4/12 is a floor on the architecture,
not a measurement of it. Named failures, all fixed or fixable:

- *No state in the action table.* The biggest one. JEV's table carries `value`,
  `checked`, `selected`, `expanded` for every element; mine carried only labels.
  Shown a form with one visible field and no indication it already held "Ana",
  the model typed the **email into the Name box** (`longform`), and clicked Name
  and Phone repeatedly hunting for state the table should have given it
  (`required`). Implemented as `value_of` and re-measured in round 3 below:
  it fixed the model's *reading* of state, not its *acting* on it.
- *Truncated replies.* `num_predict=120` cut the JSON mid-`why`, throwing away
  three otherwise-good decisions on `search`. Raised to 256, plus salvage of a
  cut-off reply.
- *The repeat guard is too strict.* Added to stop it clicking Save five times,
  it now also blocks legitimate retries, ending `wizard` and `misclick` in
  "nothing left to try on this screen".
- *Stated intent ≠ chosen index.* On `cookies` the model wrote "we must close the
  cookie banner **by rejecting non-essential cookies**" and then selected
  `[6] Accept all cookies` — with `[7] Reject non-essential cookies` sitting in
  the same list. An indexed action space removes the plan→ground translation; it
  does **not** fix an 8B model choosing the wrong row. I stopped tuning here
  rather than overfit to the fixture.

**`jev`** — consent substitution (`form2`), no route to personal data
(`required`), and its loop-breaker is too weak for a moving page: on `popup` it
typed `'Ana'` into the same field **120 times**, because its stop rule needs
three consecutive steps with an *unchanged page* and the animating pop-up never
allowed three. It also has no bot-check refusal, no injection stripping and no
approval gate at all.

**`jev+`** — fixes the judgment failures and inherits the environment ones. Still
loses `cookies`, `popup` and `slow`.

## Round 3: fixing the table did not move the score, and why

With `value_of` in place the `indexed` arm was run again on all 14 tasks
(21 September, no infrastructure errors). It scored **5/14 — the same as before,
but a different five**: `form2`, `wizard` and `desktop-menu` newly passed,
`form`, `cookies` and `desktop-form` newly failed. At one rep, run-to-run
variance is as large as the fix. The score says nothing either way.

The transcripts say more. The model now reads state correctly — "the field [3]
is already labeled as 'Name' with the current value 'Ana'. Since the field
already contains the correct value, no further action" — and then acts against
its own reading. So the failures were replayed offline: the exact failing
states, sent to the planner six times each at temperature 0.6, changing one
thing at a time. No screen, no mouse; only the model call differs.

**The order of the reply's fields.** Constrained decoding writes fields in
schema order, and the schema was `operation, target, text, why`. The model
committed to a control *before* writing any reasoning, and the reasoning that
followed was a justification — often of something else ("the next logical step
is to click Save changes", attached to `CLICK [3] 'Name'`).

| replayed state | decision first | reason first |
| --- | --- | --- |
| form filled and saved — should choose DONE | 0/6 | **6/6** |
| long form, email below the fold | 0/6 | 0/6 |
| cookie banner, Accept refused | 0/6 | 0/6 |

One field reordering fixes the "finished but will not stop" failure outright.
This is a general lesson about structured output, not about browsers:
**reasoning after a constrained decision is decoration.**

**Missing information, tested by adding it.**

| state | as run | with the fact added |
| --- | --- | --- |
| long form + "the page continues below" | 0/6 | **3/6** |
| cookie banner + "covered: something is in front of it" | 0/6 | 0/6 |

The scroll fact half-works. It is now read from UI Automation's `ScrollPattern`
on the page's document — the same fact JEV reads from
`scrollY + innerHeight < height`. (Two traps on the way: `uiautomation`'s
`GetScrollPattern()` shortcut returns `None` on Chrome's document while the
pattern is there, and the first document under a Chrome window is not the page's
own. Both were found by probing, not by the benchmark.)

**Making the wrong action impossible to express.** The covered-field hint did
nothing, so the cookie state was replayed with the unusable rows removed:

| cookie state | picks Reject |
| --- | --- |
| all four controls listed | 0/6 — types into the covered field |
| covered controls removed | 1/6 |
| **only Reject left in the table** | **1/6** — prefers BLOCKED or scrolling |

With exactly one control left, and it the right one, the model still mostly gives
up. It does not see dismissing a banner as serving "fill the name and save".
That is a limit on the 8B planner's *planning*, and no representation of the
screen fixes it. `graph` passes this task through its covered-control handling
and reflection — and handles below-the-fold content by having the **engine**
scroll, "because by now the planner has either declared the step finished or
run out of ideas" (`graph._look_further`). Both are the same lesson, arrived at
independently: **with a small model, instrumental steps belong to the engine,
not the planner.**

## Which JEV ideas are actually worth having

Measured, or traced to a specific observed failure:

| idea | verdict |
| --- | --- |
| Current **value/state** in the action table | **Take it.** Biggest single cause of `indexed` failures. |
| **Structural**, not pixel, change detection | **Take it.** Measured: judging a save by pixels missed the small green "Saved (…)" line, the engine reported "the screen did not change", and the model clicked **Cancel** and destroyed a correct save. cuse's own `fill()` docstring already warned about this. |
| Separate **readable** from **actionable** | **Take it.** Cost a whole step clicking a "Saved (…)" label. |
| Keep **browser chrome out** of the page action space | **Take it.** The model clicked the *Chrome tab* to confirm a save. It is also why `pick_mark` needs four paragraphs about chrome vs page. |
| **WAIT** as a first-class operation | **Take it.** Without it, `slow` was abandoned before it drew anything; with it, `slow` passes with `saves=1`. |
| Per-element **freshness guard** | **Take it,** cheaply — cuse only checks which window is in front. |
| **Bounded** waits (50–200 ms vs cuse's 3 s) | Worth trying; not isolated here. |
| **Speculative fan-out** | **Skip.** It is a workaround for a hosted classifier that answers one question per head. A local generative model emits operation, target and text in one JSON object in one pass — same round trip, nothing discarded. |
| Reply **reason before decision** | **Take it** — not from JEV, but found while copying it. 0/6 → 6/6 on the finished-form state. Applies to every structured call cuse makes. |
| Removing unusable rows (covered, refused) | **Worth doing, not sufficient.** Stops the model choosing them (0 → 1/6), does not make it choose the right thing. |
| **One call per step / drop verification** | **Reject.** This is what the benchmark actually tested, and it is why `indexed`, `jev` and `jev+` all sit at 3–5/12 while `graph` sits at 11/12. |

And the things cuse has that JEV simply does not: an approval gate, consent
refusal, injection stripping, bot-check refusal, profile handling, independent
outcome verification, and the ability to work outside a browser at all
(`desktop-form` passes on both local arms and is invisible to both JEV arms).

## What to build next

Not "replace `graph` with `indexed`". The benchmark does not support that.

**Put the indexed action space *inside* the graph engine, and keep the vision
model for verification only.** Today `graph` spends a vision call to translate
"click: the search box" onto a numbered mark — a step that can fail, and whose
prompt is four paragraphs of disambiguation. Replace *that* call with an indexed
choice carrying values, and keep every check that asks "did that actually work?".

Expected shape: ~2–3 model calls per step instead of ~22 per run, with the
error-correction budget intact. That is the hypothesis this experiment leaves
open, and it is a cheaper one to test than either arm here — it changes one node
of an engine that already passes 11/12.

Second, independent of that: **take the `jev+` result seriously**. If a browser-
only, cloud-dependent fast path is ever wanted, the wrapper is the valuable part
and it is already written (`scripts/jev_arms.py`). It costs the local-first
property, which is cuse's stated premise, so it is a deliberate trade and not a
default.

## Corrections (21 September, from reading JEV's source against the logs)

Some of the JEV-arm diagnosis above is wrong. The scores stand; the reasons
for four of them do not.

- **`popup`, `misclick`, `cookies` are one JEV defect, not three.** JEV lists
  every CSS-visible control, including ones under an overlay. Its executor
  hit-tests before input, finds the control covered, and raises `StalePage`.
  `tick()` catches that, re-observes an unchanged page and asks again — the
  refusal never reaches `history`, so the model picks the same covered control
  every time. JEV's own no-progress stop reads `history` too, so it never fires.
  The hit test *prevented* the misclick; nothing let the run recover from it.
- **It did not type 'Ana' 120 times.** `jev_arms.run` printed `history[-1]` on
  every yielded snapshot, including each rejected retry. `steps=1` in the rows
  is the truth: one input, then ~44 rejected decisions. The pop-up does not
  animate — it is one `display:flex` after 500 ms.
- **`calls/run` for the JEV arms is actions, not decisions.** `bench_jev.py`
  writes `steps` into both columns. `cookies` shows 0 calls and made 45.
- **`jev+` on `slow` is a wrapper bug.** The guard returns BLOCKED when no
  click/fill/select control exists, so on the loading page it never asked the
  model and never offered WAIT. Plain `jev` did ask, and TypeSafe chose BLOCKED.
- **`search`, `longform`**: the target is below the fold; JEV offered
  `SCROLL_DOWN` and TypeSafe chose BLOCKED. **`controls`**: `snapshot.js` has no
  role for `<input type="date">`, so the field is not in the action space.

Every one of these is on JEV's own README limits list (pop-ups, scrolling,
controls beyond common HTML/ARIA). On the cooperative tasks it matches its
published behaviour. What this benchmark measures is the recovery JEV leaves out.

## Caveats

- One rep per cell. Column totals are informative; single cells are not.
- `indexed` is a day old and measured with a known, now-fixed defect. Its number
  will move; the *reason* it failed is the durable finding, not the 4/12.
- `desktop-menu` excluded (host outage). `graph`'s desktop-menu also consumed a
  364 s timeout that is not in the medians.
- The JEV arms used a **local** text helper (Ollama's OpenAI-compatible
  endpoint), not the OpenRouter model in `.env.example`. The decision head is
  genuine TypeSafe.
- Both JEV arms drive a background Chrome over CDP; both cuse arms drive the
  real screen. Wall-clock is therefore not a like-for-like comparison of
  policies — `graph`'s 63 s includes real mouse movement and settle waits.
