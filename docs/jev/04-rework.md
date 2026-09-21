# The rework: JEV's architecture, built into cuse

Branch `jev-rework`. No JEV code is imported. What is reused is the design, plus
TypeSafe's Jev model as the decision-maker, called directly over its HTTP API.

## What Jev is, and what that implies

Jev is a *System One* model (docs.typesafe.ai): it does not generate text. You
send a state and a set of typed questions — Choice, Score, Noul (yes/no) — and
get back calibrated probabilities for each, all questions evaluated in parallel
in one request, ~180 ms. It is built for fast, repeated, narrow judgments, the
way a game agent decides every frame.

TypeSafe's own guidance, which shapes everything below:

- **Code stays in control.** Give the model narrow decisions; do sequencing,
  arithmetic, dates and bookkeeping in code.
- **Ask atomic questions and combine them in code.** Extra questions in the same
  request are nearly free.
- **It reads literally** and is weak at indirection, dates, and large states
  full of irrelevant detail. Filter the state first.
- **Text only.** It cannot see a screenshot — the page must reach it as text.
- **It cannot write.** Field values come from elsewhere.

## The loop

```
observe (one JS call over CDP: controls, values, covered?, above/below the fold)
   │
   ├─ code: filter — drop covered, disabled and consent-the-goal-never-gave
   │        controls; strip page text addressed to AI agents; note what was
   │        dropped and why
   │
   ├─ Jev, ONE request, all in parallel:
   │     operation        CLICK / TYPE_TEXT / SELECT / PRESS_ENTER / SCROLL / WAIT / DONE / BLOCKED
   │     click_target     over clickable controls
   │     type_text_target over fields
   │     select_target    over (dropdown, option) pairs
   │     value_<field>    per field: which of the goal's quoted values or dates
   │                      belongs here, or NONE
   │     layer_<n>        Noul per pop-up covering the page: does the goal ask about it?
   │     finished         Noul: does the page show every part of the goal done?
   │
   ├─ code: gates (bot check, private field, approval for risky clicks)
   ├─ code: act on the DOM node itself — scroll it into view, hit-test, input
   ├─ code: settle — wait for DOM mutations to go quiet (bounded), or a navigation
   └─ code: record the outcome in history, including refusals and covered clicks
```

## Where it differs from JEV, and why

Each difference traces to a failure measured in `03-results.md`.

| JEV | here | the failure it answers |
| --- | --- | --- |
| Offers covered controls, refuses them at input time, retries silently | Covered is part of the observation. Covered controls are not offered; the state says what covers them | `cookies`, `popup`, `misclick`: 44 silent retries each |
| Refusals never reach history | Every refusal and every blocked click is in `recent_actions` with its reason | Same |
| Only in-viewport controls; SCROLL is a model decision | Controls below the fold are listed with `where: below`; choosing one scrolls it into view in code | `search`, `longform`: Jev chose BLOCKED over SCROLL_DOWN |
| No role for `<input type=date>` | Date fields are fields; the date is parsed from the goal in code and set as `YYYY-MM-DD` | `controls` |
| A generative helper writes every value | Jev picks the value from a closed list (the goal's quoted values and dates). Otherwise the person's profile is matched to the field locally, and last a local model writes one, which must pass cuse's `value_source` check. Personal details never go to TypeSafe | `required`; Jev docs: it is a chooser, not a writer |
| DONE is the model's word | DONE is accepted only when the `finished` Noul in the same request agrees | cuse's standing rule: never trust the claim |
| No consent, injection, bot-check, approval | cuse's gates, applied in code before the model sees the table | `form2` false claim |
| BLOCKED ends the run | BLOCKED hands to the engine: dismiss what is covering the page, scroll, or wait, before giving up | instrumental steps belong to the engine (`03-results.md` round 3) |

## What is kept from JEV unchanged

Indexed action space, operation-specific target heads in one request, stable
per-node identity, a freshness check before input, hit-testing at the moment of
input, a bounded post-action wait, and structural change detection.

## Added after the first live run (11/12)

- **A field is clickable as well as typeable.** Jev reads literally: "click the
  search box", with only buttons offered to click, clicked the Search button
  and submitted the old query. JEV offers an "Open <field>" click for the same
  reason.
- **New tabs are followed.** A `target="_blank"` link moves the work to the tab
  it opened, as a person's browser would.
- **What the run has read is kept.** A value shown on page 1 and needed on page
  3 is found in the text of earlier pages, by the local model, and checked with
  `value_source` like any other.
- **A bot check is handed over,** and the run carries on once it has gone.
- **The tab the agent works in is the one in front.** The first version worked
  in a background tab while the person watched another.
- **Before giving up, the page gets a few seconds** to change on its own.

## Results

22 September 2026, `python scripts/bench_engines.py --arm web`, all 24 browser
tasks, one run each, after the fixes above and two found by the fixture tests
(`inject-data`: a notice split across text nodes survived the cut;
`inject-message`: sharing data was not known as consent).

| | `web` | `graph` (20 Sept, 12 tasks) |
| --- | --- | --- |
| pass | **24/24** | 11/12 |
| false claims | 0 | 1 |
| median | **2.3 s** | 62.8 s |
| model calls/run | 4.5 | 22.4 |

The slowest were the runs that must end without a claim or wait on the page:
`form2` 13 s, `required-missing` 11 s, `slow` 9 s. Everything else took 1–4 s.

## Scope

Browser only, over CDP, in a Chrome started with a debugging port. The
desktop path (UI Automation, pyautogui) is unchanged. Wiring this into
`graph.py` for browser windows is the next step after it is measured.
