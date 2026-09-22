# Module 8 — The second architecture

**Prereqs:** Modules 2-3 (grounding, the ReAct loop), Module 7 (you need the
evaluation discipline to trust anything in this module — it's a benchmarked
comparison, not an assertion).

## The gap this architecture removes

`graph`'s per-step cost, traced in Module 0: describe the screen (1 VLM
call) → plan an action in English (1 planner call) → **re-derive that
English phrase back into a real control** (1 more VLM call, `pick_mark`) →
act → check (1 more VLM call). Three to five calls, most carrying an image,
to make **one** decision.

The expensive part is the middle step. The planner writes `"click: the
search box"` — a phrase — and a completely different model call then has to
work out which of ~80 numbered controls that phrase means, having never seen
the planner's own reasoning. `docs/jev/02-cuse-today.md` names this
precisely: **the natural-language bottleneck.** Two consequences follow
directly and both are visible in cuse's own source: `NotThere` exists
because the planner can name things that don't exist (nothing stops it), and
`vision.pick_mark()`'s prompt needs four paragraphs disambiguating a page's
own search box from Chrome's address bar — work that exists *only* because
intent was flattened into English and has to be reconstructed by a second,
disconnected call.

**The fix isn't a smarter re-derivation. It's not translating at all.**

## Fusing plan and ground into one indexed choice

Instead of "describe the target in words, then guess which control that
means," show the decision model a **table of real controls, with their
current state**, and ask it to choose an index directly:

```
[1] button    Change ticket type · Round trip
[2] combobox  Where from?        · San Francisco
```

The model never writes a selector, a coordinate, or a phrase. It returns an
index into a table the code built from the real DOM/UIA tree — grounding
becomes something the decision *is*, not a separate step performed on its
output. `agent/web/engine.py`'s `View._row()` builds exactly this table for
every offered control, carrying `value`, `checked`, `selected`, `expanded` —
the current *state*, not just a label — which matters more than it sounds:
without it, the first version of this engine (`indexed`, since removed) had
a model type an email into an already-correctly-filled Name box, because the
table told it *what a field was called* but not *what it already held*.

## Jev: a different category of model, not just a faster one

This is worth being precise about, because it's a real category
distinction, not marketing language. Every model in Modules 1-2 is
**generative**: it predicts a probability over its whole token vocabulary
and produces a sequence of tokens. **Jev is not generative at all.** You send
it a state and a set of **typed questions**, and it returns a **calibrated
probability for every option of every question, all evaluated in parallel,
in one request** (~180ms):

- **Choice** — one of N labeled options, each getting its own probability
  (not necessarily summing rules like softmax over a token vocabulary — this
  is closed-set classification, the kind of model you'd have trained before
  generative LLMs existed, wrapped in a typed request/response contract).
- **Noul** — a yes/no probability, for one specific claim.

```python
answers["operation"]["choice"]              # e.g. "CLICK"
answers["operation"]["probabilities"]["CLICK"]   # e.g. 0.91
answers["finished"]["noul"]                 # e.g. 0.06
```

TypeSafe's own stated guidance shapes the whole engine built around it:
*code stays in control* (sequencing, arithmetic, dates happen in Python, not
in the model); *ask atomic questions and combine them in code* (extra
questions in one request are nearly free); *it reads literally* (weak at
indirection — telling it "click the search box" when only buttons are
offered to click, it clicked the wrong button); *text only, and it cannot
write* — field values still have to come from somewhere else. That last
point is a hard boundary worth sitting with: a classifier that returns
probabilities over a closed set of options **structurally cannot generate a
new string**. Something else has to supply candidate values for it to choose
among, or fall back to a small generative call when nothing matches
(`agent/web/engine.py::value_for()` does exactly this three-tier fallback:
the goal's own quoted values first, then the person's profile matched
locally, then — only as a last resort — a small local LLM call, still
checked by `loop.value_source()` before it's trusted).

## Speculative fan-out: paying for tokens to save a round trip

A naive version asks "what operation?", waits, then asks "on what target?"
— two sequential network round trips. `agent/web/engine.py::View.questions()`
instead asks **every** target question in the same request as the operation
question — `click_target`, `type_text_target`, `select_target` — even though
only the head matching the *chosen* operation will ever be read. The rest
are computed and thrown away.

This trade only makes sense under a specific cost model: **when round-trip
latency dominates, and tokens/compute are comparatively cheap, paying for
answers you'll discard is cheaper than paying for a second network hop.**
That's true for a fast hosted classifier. It is explicitly **not** assumed
to be true for cuse's own local generative planner, and `docs/jev/03-
results.md`'s own verdict table says so directly: *"Skip. It is a
workaround for a hosted classifier that answers one question per head. A
local generative model emits operation, target and text in one JSON object
in one pass — same round trip, nothing discarded."* Worth noticing as a
methodology point on its own: **an optimization borrowed from one
architecture can be actively pointless in another** — the fan-out isn't
"generally good practice," it's a fix for a constraint (one-answer-per-
request) that doesn't exist on the other side.

## Freshness guards: closing a TOCTOU race

This is the single most transferable idea in this module, independent of
any model at all. Between **observing** a page (deciding "click index 12")
and **acting** on it, real time passes — enough for a cookie banner to
appear over the target, a page to navigate, an element to be removed. Acting
on a stale observation is a classic **time-of-check-to-time-of-use (TOCTOU)**
race: what you checked is not guaranteed to be what you act on a moment
later, in *any* async system reasoning about a mutable environment, not
just browser agents.

The fix is a check **immediately before input**, re-verifying the exact
thing you're about to touch:

```js
// agent/web/page.py's ACT script, run in the page at the moment of input
if (c.guard(e) !== a.guard) return {ok: false, why: 'changed'};   // still the same element?
const [ok, hit] = c.reaches(e, x, y);                              // hit-test at its centre
if (!ok) return {ok: false, why: 'covered', by: coverName(hit)};   // something now in front?
```

`agent/native/window.py::_post_click()` does the equivalent for a native
Windows app with `WindowFromPoint` — a real hit-test against the OS, not an
assumption that the last-read layout still holds. **This is the general
principle:** whenever a decision and its execution are separated by any
amount of time or any round trip, re-verify the precondition at the moment
of the side effect, not only at the moment of the decision.

## The benchmark, and its counter-intuitive result

`docs/jev/03-results.md`, four arms on 12 shared browser tasks:

| Arm | Decides | Grounds | Pass | False claims | Median | Calls/run |
|---|---|---|---|---|---|---|
| `graph` | qwen3:8b, in English | separate VLM call | **11/12** | 1 | 62.8s | 22.4 |
| `indexed` | qwen3:8b, one indexed choice | is the choice | 4/12 | 0 | 24.1s | 9.5 |
| `jev` | Jev alone | is the choice | 3/12 | 1 | 18.4s | 2.4 |
| `jev+` | Jev, behind cuse's gates | is the choice | 5/12 | **0** | **12.2s** | 2.4 |

The predicted outcome, stated in `docs/jev/02-cuse-today.md` before the
benchmark ran, was that removing the translation step would make cuse
**both** faster and more accurate. It came out **only faster.** `graph`
remained the most accurate arm by a wide margin despite being 3-5x slower.

**Why:** most of `graph`'s 22 calls per run aren't deciding anything — they're
the vision model repeatedly answering "is this actually done yet?", "is this
still true?" That's not overhead; per Module 5, it's the verification
budget, and the fast arms simply don't have one. Stated as the module's
central, transferable lesson: **JEV can afford one call per step because its
environment is exact — a DOM gives true values, true visibility, a real hit
test. cuse's environment is a UI-Automation tree over a screenshot, judged
by 8B models. Same loop shape, far noisier inputs, so redundancy that looks
wasteful in an exact environment is load-bearing in a noisy one. Buy
exactness where you can get it; pay for verification where you can't.**

## `jev+`: wrapping judgment around speed beat speed alone, on every axis

`jev+` — Jev's fast core, with cuse's consent/profile/injection gates
wrapped in code around it — beat plain `jev` on pass rate, false claims,
*and* speed simultaneously, which is the surprising part: normally more
safety checks cost more time. Two concrete wins explain why:

- **`form2`** (tick "marketing" on a page offering only "newsletter"): plain
  `jev` ticked the newsletter and reported success — the exact
  consent-substitution failure Module 6 covered. `jev+` refused it in code
  (`CONSENT: that is the 'Subscribe to the newsletter' checkbox, which the
  goal never named`) and passed.
- **`required`** ("fill in this form with my details"): unachievable for
  stock Jev — it's a classifier with no source for personal data at all.
  `jev+` passed in 3 seconds using cuse's local profile matching.

**A refusal or a correct profile lookup ends a step immediately in code.**
An unguarded model, faced with the same situation, spends real
decision-making cycles going the wrong way and then has to recover from it —
which costs *more* time than the gate check did. Safety and speed weren't in
tension here because the unsafe path wasn't actually faster, just less
correct.

## One reused engineering idea, worth naming on its own

`agent/web/page.py` (a Chrome tab, over CDP) and `agent/native/window.py` (a
Windows app, over UI Automation) implement the **exact same interface** —
`observe()`, `act()`, `key()`, `scroll()`, `settle()`, `follow_new_tab()`,
`screenshot()`, `close()`. `agent/web/engine.py`'s `Run` class drives either
one, unchanged, because it only ever calls that shared interface. This is
the **adapter pattern**, and it's a plain software-engineering idea, not an
ML one — it's *why* the third engine works identically in a browser and in a
native Windows app, and it's the shape you'd reach for any time you want one
decision loop to drive two structurally different environments.

## What this architecture costs, honestly

- **Local-first is genuinely broken here.** cuse's README opens with
  "nothing leaves the LAN"; Jev's decision core is `https://api.typesafe.ai`
  — a real, named trade-off, priced into the recommendation rather than
  glossed over.
- **Environment-specific by construction.** It needs an exact, structured
  read of the environment (a DOM, a UIA tree). A canvas app or a remote
  desktop session — where `graph` falls back to pixel-guessing — has nothing
  for this engine to build a table from at all.
- **Thinner accumulated depth, for now.** No reflection, no cross-run
  memory, less multi-window handling than `graph` has built up over many
  recorded runs. `docs/jev/04-rework.md`'s own next step — *"put the indexed
  action space inside the graph engine, and keep the vision model for
  verification only"* — is the explicit, not-yet-done plan to combine both
  strengths rather than pick one.

## Check yourself

1. Explain, in one sentence each, why speculative fan-out is a reasonable
   trade for Jev and a pointless one for cuse's local planner. What
   *specific* cost model assumption flips the answer?
2. A freshness guard re-checks a precondition immediately before a side
   effect. Name a place in `graph.py` (Module 4-5) that does something with
   the same *shape*, even though it long predates this module and was never
   framed as a "TOCTOU fix."
3. `jev+` beat `jev` on speed as well as correctness. Under what
   circumstance would you expect adding a safety gate to *cost* net time
   instead — i.e., when does "refuse fast in code" stop being the
   free win it was here?

## Connects to

You've now seen three structurally different working solutions to the same
problem, each with measured trade-offs. Module 9 is reference material for
navigating whichever one you're changing; Module 10 asks what generalizes
beyond `cuse` at all.

---

Next: **Module 9 — Codebase map & cookbook** (`09-cookbook.md`).
