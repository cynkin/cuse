# Module 9 — Codebase map & cookbook

Reference material, not a linear lesson — skim once, then come back to it
when you're actually changing something. Prereqs: Modules 1-8.

## Every file's job, in one line

| File | Job |
|---|---|
| `agent/config.py` | Every tunable constant. Nothing else defines a raw number that should live here. |
| `agent/ollama.py` | The only code that speaks HTTP to a model. |
| `agent/vision.py` | Image in, answer out: `describe`/`ask`/`is_true`/`still_true`/`locate`/`pick_mark`. |
| `agent/marks.py` | Set-of-marks grounding: enumerate real UIA controls, number them, describe them for the model. |
| `agent/primitives.py` | The only code that touches the real OS: screenshots, clicks, keystrokes, window handles. |
| `agent/loop.py` | The reference ReAct loop, and every shared safety/parsing/history function `graph.py` reuses. |
| `agent/graph.py` | The LangGraph state machine: sub-goals, interrupts, reflection, multi-window handling. |
| `agent/memory.py` | Lessons kept per site across runs, with its own poisoning defenses. |
| `agent/trace.py` | Every decision recorded, labeled by outcome, for debugging and future fine-tuning. |
| `agent/timing.py` | Where a run's wall-clock time actually went, by category. |
| `agent/profile.py` | The person's own details, loaded locally, secrets rejected on read. |
| `agent/web/cdp.py` | A minimal Chrome DevTools Protocol client over a raw websocket. |
| `agent/web/page.py` | One browser tab: observe/act/settle, via CDP + injected JS. |
| `agent/web/jev.py` | The one client for TypeSafe's Jev API. |
| `agent/web/engine.py` | The indexed-decision engine (Module 8): observe → filter → decide → gate → act → settle. |
| `agent/native/window.py` | The same engine's `Page` interface, implemented over Windows UI Automation instead of CDP. |
| `scripts/demo.py` | Run one goal, live or `--dry`. |
| `scripts/bench.py` | The pass-rate suite for `loop`/`graph`, ground-truthed by fixture page titles. |
| `scripts/bench_engines.py` | The equivalent suite for the `web`/`native` engine. |
| `scripts/check_models.py` | Offline model-behavior checks — no screen, no mouse (Module 7). |
| `scripts/ground.py` | Debug one grounding decision in isolation. |
| `scripts/replay.py` | Resend one recorded prompt to the real model, under variants (Module 7). |
| `scripts/view_run.py` | Turn a recorded trajectory into a readable page. |
| `scripts/make_dataset.py` | Passing runs' decisions → fine-tuning examples, held-out tasks kept apart. |
| `tests/fixtures/` | Local HTML/PowerShell pages, each encoding its own ground truth in its title. |

## Recipes

**Add a new action verb.** `loop.VERBS` (the tuple), `loop.action_schema()`
picks it up automatically since it builds the enum from `VERBS`;
`primitives.act()`'s `if/elif` dispatch needs the new branch; write both a
positive test (it does the thing) and a refusal-path test if it should ever
be gated; update `loop.SCHEMA`'s prose so the planner knows when to use it —
Module 1's lesson applies here directly: the schema constrains *which* verb
can be chosen, the prose is what makes the model choose it *correctly*, and
neither alone is enough (issue #29, Module 7).

**Add a new safety gate.** Add a regex near `loop.py`'s existing ones
(`RISKY`, `CONSENT`...), wire it into `needs_approval()`, and be deliberate
about false positives the way `RISKY_TICK` had to be carved out of `RISKY`
(Module 6) — write a test showing both a case it correctly refuses *and* a
case it correctly lets through that looks similar on the surface. If it's a
prompt-injection-shaped concern, put it through the same before/after
measurement discipline `docs/security.md` uses, not just a unit test.

**Add a new bench fixture task.** Write `tests/fixtures/<name>/index.html`
whose `<title>` changes to encode ground truth on save (see any existing
fixture for the pattern); add a `Task(...)` entry to `scripts/bench.py`'s
`TASKS` list with `ready`/`expect` titles; if it needs a consent decision to
run unattended, give it `answers=(...)` (Module 6's HITL choices, scripted).

**Swap a model.** Edit `PLANNER` or `VLM` in `config.py`, then run
`scripts/check_models.py` **before** trusting it — Module 1's "thinking
model" story is the reason this step isn't optional. Watch specifically for
context-size GPU-fit warnings (Module 1's KV-cache arithmetic) if the new
model's typical prompt size differs from the old one's.

**Debug a live failure.** `runs/bench/<task>-<engine>-<verdict>.log` and
`.png` — read what actually happened before running anything again. Find the
matching trajectory in `runs/trajectories/`, render it with
`scripts/view_run.py`, find the one decision that went wrong, and replay
*that exact recorded prompt* with `scripts/replay.py` under variant wordings
before touching a live run again — this is Module 7's whole methodology,
and it's how the majority of `docs/open-issues.md`'s 34 case studies were
actually solved.

## The life of one step, as a pointer

Already traced in full, stage by stage with real function names, in
`00-overview.md`'s section 3. Not repeated here — go there if you need the
sequence again; this module is for "which file do I open," not "what
happens in what order."

---

Next: **Module 10 — Generalizing beyond this repo** (`10-generalizing.md`).
