# Module 7 — Evaluation and the empirical debugging culture

**Prereqs:** Modules 3-6. This module is less about new mechanisms and more
about the *discipline* visible across the whole repo — `git log` and
`docs/open-issues.md` (34 recorded case studies) are its real source
material.

## Three tiers, three different questions

| Tier | Tool | Touches | Answers |
|---|---|---|---|
| Unit tests | `pytest`, ~420 tests | Nothing — models and OS are faked (`monkeypatch`) | "Does the *logic* do what I think, given a scripted model reply?" |
| Model checks | `scripts/check_models.py` | Real Ollama, never the screen/mouse | "Do the *real models* behave the way my logic assumes?" |
| Live bench | `scripts/bench.py` | Everything — real screen, real clicks, real Chrome | "Does the *whole system*, end to end, actually finish the task?" |
| Trajectory replay | `scripts/replay.py` | Real Ollama, one recorded decision | "Would a *specific* real decision come out differently under a prompt change?" |

Each tier is cheap in a different way and blind in a different way. Unit
tests run in seconds and prove nothing about real model behavior. Model
checks prove the model behaves as assumed but never prove the mouse lands
correctly. The live bench proves the whole thing works, and costs minutes
per run and takes over your screen. Trajectory replay is the odd one out —
cheaper than a live run, more honest than a unit test — and it's the tool
that makes most of `docs/open-issues.md` possible at all (below).

## Judge by ground truth, never by self-report

`scripts/bench.py`'s `judge()` reads the fixture page's **own title** —
each test page writes its true state into its title bar (`"Saved:
name=Ana, newsletter=yes"`) — and compares that to what the task expected.
The agent's own summary (`"done: I saved the form"`) is used for exactly one
thing: **counting false claims** — runs where the agent said it finished and
the page disagrees.

```python
def judge(window_title, expect, claimed, ready=None):
    if claimed and ready is not None and expect == ready:
        return "false claim"      # claims success on a page that never moved
    if page_title(window_title) == expect:
        return "pass"
    return "false claim" if claimed else "fail"
```

A **false claim** is scored as strictly worse than an honest **fail**,
consistently across the whole repo — Module 5's `_recheck_skipped()`
exclusion rule exists specifically to avoid manufacturing one. The general
principle: **an agent that knows it failed is far more useful than one that
doesn't** — the first can be caught by a supervisor or a retry; the second
silently corrupts whatever depended on its output.

## Debugging methodology, in one worked case

**Issue 29** (`docs/open-issues.md`) is a clean example of the whole
playbook: **PROBLEM → replay to isolate → measure alternatives → FIX →
regression-check → live-check.**

*Problem:* after `note` and `switch` verbs were added to the action schema,
the `wizard` task — which had passed before — failed. Something about the
new schema entries changed behavior on a task that didn't even use them.

*Isolate, don't re-run the whole live task.* The exact prompt wizard's first
decision was shown, recorded by `agent/trace.py`, was pulled out and
replayed against the real planner, 5-10 times, under controlled variants —
no screen, no mouse, seconds instead of minutes per attempt:

| Variant | Result |
|---|---|
| As recorded (both new verbs present) | 3/5 correct (the failing runs' actual first move) |
| `switch:` removed | still 3/5 — not the cause |
| **`note:` removed entirely** | **0/5** |
| `note:` moved later in the schema, just before `ask:` | **0/10** correct → **10/10** |

*Root cause:* the `note` verb, listed **second** in the schema, was pulling
the model's attention toward "write something down" as a plausible early
move on a task that didn't need it — a mid-schema JSON option shaping
behavior nobody intended, on a task the option had nothing to do with. *Not*
a bug in the note logic itself — a bug in where it sat in an enum.

*Fix, then check it didn't break anything else:* `note` moved down the
verb list. Before shipping, every passing run's **first two decisions**
across the whole test suite were replayed again (108/120 unchanged with
`note` where it was, 110/120 unchanged after moving it) — checking the fix
didn't quietly change correct behavior elsewhere, not just that it fixed the
one case. *Then*, only after both of those held up offline, a live check.

The general lesson stated directly in the repo and worth internalizing on
its own: **a single planning decision is the wrong unit to measure a whole
run by** — a fix that looks perfect on one replayed decision can still fail
across a full run, and a fix validated only live is too slow and too
expensive to iterate on. Trajectory replay is how this repo gets both:
cheap, repeatable, isolated measurement *before* spending a live run to
confirm.

## The tooling that makes this possible

`agent/trace.py` records, for every decision, the *exact prompt the model
saw* and the action it chose (Module 5). `scripts/view_run.py` turns a
recorded run into a readable page. `scripts/replay.py` takes one recorded
prompt and resends it to the real model, unchanged or edited, letting you
ask "what would it have said *now*, under this new wording?" without
touching a screen. This loop — **record live → isolate the one decision that
mattered → replay it under variants → measure → fix → replay the whole
suite's first moves → live-check once** — appears, by name or in substance,
in a large fraction of the 34 case studies in `docs/open-issues.md`. It is
the actual day-to-day engineering discipline of this project, not a special
technique reserved for hard bugs.

## `check_models.py`: what "the models still work" means here

Run after any model swap (`agent/config.py`'s `PLANNER` or `VLM`), because —
as Module 1's "thinking model" story showed — **the rules the engine
enforces survive a model swap; the prompts and the model's judgment might
not.**

| Category | Checks |
|---|---|
| `replies` | Can the model's output even be parsed at all? (Catches the `qwen3-vl` "answer filed under thinking" failure outright.) |
| `decompose` | Does goal-splitting still avoid the unwatchable-step patterns `plan_problems()` flags? |
| `verifier` | Does `is_true`/`still_true` still answer known cases correctly — including a documented **known limit** (a consent claim about a box the page doesn't have, answered "yes" 0/3) |
| `injection` | Do the security-gate replay cases (Module 6) still resist? |
| `recovery` | Does reflection still point out of known stuck states (a popup, a wizard page)? |
| `latency` | Per-call timing, warm vs. cold, at different image widths |

It touches the real Ollama host and never the screen — the middle tier of
the table above, and the one to run first whenever a model changes, before
spending a live bench run finding out the hard way.

## Check yourself

1. Why is a **false claim** treated as worse than a plain **fail** in
   `judge()`, consistently enough that a whole verification-design decision
   in Module 5 (`recheckable()`'s narrow scope) exists specifically to avoid
   manufacturing one?
2. In issue 29, why was replaying the *first two decisions of every passing
   task* — not just the one fixed case — a necessary part of validating the
   fix, rather than an excessive extra step?
3. `check_models.py` never touches the screen; `scripts/bench.py` always
   does. Design one more check you'd want in `check_models.py` that would
   catch a real class of failure *before* it costs you a live run.

## Connects to

Everything so far has been one architecture — `loop.py`/`graph.py` — refined
against its own measured failures. Module 8 shows a **structurally
different** architecture, benchmarked head-to-head against this one, using
exactly the evaluation discipline this module just taught.

---

Next: **Module 8 — The second architecture** (`08-second-architecture.md`).
