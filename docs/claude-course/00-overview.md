# cuse, from first principles: an independent course

This is a from-scratch course on Agentic AI, built by reading `cuse`'s source
code, its design docs, and selected git history — not by reading the other two
courses already in this repo (`docs/course/`, `docs/openai-course/`). You asked
for an independent third take, so this one was written without looking at their
lesson content, on purpose. Expect structural overlap (there are only so many
sane ways to order this material) but the explanations, examples and judgments
below are constructed fresh from the repository.

Everything here is checked against source: file names and function names are
real, numbers are copied from the docs that measured them, and every "this
failed because X" claim traces to a specific file. Where I infer something the
repo does not state outright, I say so. Where docs and code disagree, I say so.

## 1. What this project actually is

**cuse** is a local-first computer-use agent: a vision-language model (VLM)
reads a screenshot, a text LLM decides the next single action, and Python code
carries that action out with `pyautogui`, Windows UI Automation, or the Chrome
DevTools Protocol. Both models run on a local Ollama server — nothing is sent
to a cloud API for the core loop.

But read `docs/roadmap.md` line one: *"cuse is a course in agentic AI first and
a computer-use agent second. Every task below is chosen for the concept it
makes visible."* This is stated project intent, not my inference: the repo was
built to teach, and the "product" (an agent that fills in forms) is the vehicle.
That explains a lot about its shape — extremely dense, self-documenting
docstrings; a `docs/` tree bigger than a lot of the code; a `git log` where
almost every message states a hypothesis and a measured result, e.g.
`5478e6b — The bench stands in for the person on a handover, and a captcha task
to show it`.

**Current state, precisely.** You are looking at branch `jev-rework`, mid
architectural transition. There are, right now, **three separate, working
implementations of the same agent**, at three different levels of maturity:

| Engine | File(s) | What it is |
|---|---|---|
| `loop` | `agent/loop.py` | A plain Python `for` loop. The original, reference implementation — no framework, nothing hidden. |
| `graph` | `agent/graph.py` | The same agent rebuilt as a LangGraph state machine. The most feature-complete: sub-goal tracking, interrupts, reflection, memory, multi-window handling, the full safety/security layer. This is the one the README tells you to run. |
| `web` / `native` | `agent/web/*.py`, `agent/native/window.py` | A **third, structurally different** engine, added on this branch: it fuses planning and grounding into one indexed decision made by a specialized non-generative model, instead of a text LLM describing an action in English that a separate VLM call has to re-interpret. Benchmarked at 24/24 tasks passing, 2.3s median, 4.5 model calls/run, against `graph`'s 11/12, 62.8s, 22.4 calls/run (`docs/jev/04-rework.md`). It is *not yet* wired into `graph.py`, and it does not yet have all of `graph`'s safety depth (no reflection, no cross-run memory, thinner multi-window handling). |

**A documentation/code discrepancy worth naming up front**, since the accuracy
rules for this course require it: the top-level `README.md` (as of this
session, including an uncommitted edit pointing at `docs/openai-course/`)
describes only the two-engine world — `loop.py` and `graph.py` — and does not
mention `agent/web/` or `agent/native/` at all, even though both are fully
implemented, tested (`tests/test_web.py`, `tests/test_native*.py`), and
benchmarked. The design history lives in `docs/jev/01-04.md` instead. This
course treats the `web`/`native` engine as real, current, and important — it
is the most interesting architecture in the repository — but you should know
the top-level docs have not caught up to it yet.

## 2. The complete high-level architecture

Every layer depends only on the ones below it — this is a real constraint in
the code, not just a nice diagram (`README.md`'s own "Layout" section states
it, and imports confirm it):

```
scripts/            human-driven entry points: demo.py, bench.py, ground.py, check_models.py
  │
agent/loop.py  ──┐  the reference ReAct loop (perceive → plan → approve → act → check)
agent/graph.py ──┤  the same agent as a LangGraph state machine (the "run this" engine)
agent/web/     ──┤  a third engine: indexed decisions via a browser's DOM over CDP
agent/native/  ──┘  the same third engine, driving a Windows app via UI Automation
  │            (all four import only what is below)
  ├── agent/vision.py       image in, answer out: describe / ask / is_true / locate / pick_mark
  ├── agent/marks.py        set-of-marks grounding: enumerate real UI controls, number them
  ├── agent/primitives.py   the only code that touches the real OS: screenshot, click, type
  ├── agent/memory.py       lessons kept across runs, per website
  ├── agent/trace.py        every decision recorded, for training data and debugging
  ├── agent/profile.py      the person's own details (name, email...), loaded locally
  └── agent/config.py       every tunable constant, and agent/ollama.py, the one HTTP client
```

`agent/config.py` and `agent/ollama.py` sit at the very bottom: nothing above
them contains any other path to the model server or to a raw number that
should have been a named constant. This matters pedagogically — it is *why*
you can read `config.py` top to bottom in five minutes and understand every
knob the whole system has.

The three "brains" involved, and what each one is:

| Component | What it is | What decides with it |
|---|---|---|
| **Planner** (`qwen3:8b`) | A general-purpose local LLM | `loop.py`/`graph.py`: which single action to take next, given the goal, the screen description, and history |
| **Vision model** (`MAI-UI-8B`, a GUI-tuned VLM) | A vision-language model | Describing the screen, answering yes/no about what's visible, picking a numbered control, guessing a pixel |
| **Jev** (`jev-1.13.0`, TypeSafe) | A non-generative "System One" classifier — probabilities over closed answer sets, no text generation | `agent/web/`, `agent/native/`: which operation, on which control, with which value, in one request |

Two of these (planner, vision model) are ordinary generative LLMs called
through Ollama's HTTP API. The third is a fundamentally different kind of
model — this distinction is worth sitting with, and Module 9 does.

## 3. The end-to-end data/control flow, for one real task

Take the goal `"fill the name as 'Ana', tick the newsletter checkbox, then
click Save changes"` run through the **graph** engine (`agent/graph.py`,
because it is the one with a real diagram-able control flow and the one the
README says to run). Every stage below names its file and function.

```
1.  GOAL (string)                         the person's request, passed to graph.run()

2.  DECOMPOSE            graph.decompose() → loop.decompose()
    a planner call splits the goal into ordered, screen-checkable OUTCOMES:
      ["The name field contains exactly 'Ana'",
       "The newsletter checkbox is ticked",
       "The form shows that it has been saved"]
    (schema-constrained JSON; loop.plan_problems() rejects an unwatchable plan once)

3.  BASELINE             graph.baseline() → agent.loop._confirm()
    check the plan against the CURRENT screen before doing anything —
    a step already true costs nothing and is never claimed as new work

4.  PERCEIVE (per step)  graph.perceive()
    primitives.screenshot()  →  raw pixels (PIL Image)
    graph.seen()              →  cropped to the task's own window (privacy + accuracy)
    vision.describe()         →  one VLM call: a 3-line English description
    loop.fingerprint()        →  a tiny greyscale thumbnail, to detect "did the screen move"
    (skipped entirely if the screen hasn't changed since the last step — a cache hit)

5.  PLAN                 graph.plan() → loop.plan() → loop.plan_prompt()
    ONE planner call: goal + description + last-8-lines-of-history + profile facts
                     → schema-constrained JSON: {"verb": "click", "arg": "..."}
    Ollama's decoder is constrained to a JSON Schema — verbs just refused last
    step are physically removed from the enum, so they cannot be re-proposed

6.  ROUTE                graph.route()
    "loop.py's if-chain, as data" — is this a click needing approval? a look?
    a blocked action (CAPTCHA)? an already-refused repeat? → sends state to
    the matching node (reject / look / note / approve / ask_human / blocked)

7.  GATE                 graph.approve() → loop.needs_approval(), loop.control_gate()
    code-level checks BEFORE anything is grounded or clicked:
    RISKY (destructive words), CONSENT (opt-ins the goal never named),
    LAUNCH (opening another app), LEAVES (a link to another site),
    PRIVATE (a password/verification field) — refused, or an interrupt()
    pauses the whole graph and asks a person, resumable from anywhere

8.  GROUND               primitives.act() → primitives.locate_by_marks()
    marks.enumerate_elements()  → real controls, via Windows UI Automation
    marks.annotate()            → numbered boxes drawn on the screenshot
    vision.pick_mark()          → ONE VLM call: "which number is <planner's words>?"
    → real screen coordinates come from the OS, not from the model

9.  ACT                  primitives.click()/.fill()/.select() → pyautogui
    the literal mouse click / keystroke — the only place bytes reach Windows

10. SETTLE                graph._settle()
    poll screenshots until the screen stops changing (bounded), not a fixed sleep

11. VERIFY                graph.act() → agent.loop._confirm() → vision.is_true()
    ONE VLM call per outstanding step: "is this outcome true right now?"
    ticks the step off ONLY if an action has happened since the last tick
    (prevents claiming credit for something that was already stale-true)

12. LOOP                  graph.after_progress()
    steps left?  → back to PERCEIVE for the next action
    all done?    → FINISH: report success, or which steps could not be reached
```

Compare this to the **web/native** engine's version of the same idea
(`agent/web/engine.py`): steps 5 and 8 collapse into one Jev request that
returns an operation, a target index, and a value, all at once, over an
*exact* machine-readable table of the DOM/UI-Automation tree — no screenshot,
no English phrase to mis-ground. Step 11 (verification) still exists, but as a
`finished` probability returned in the same request, not a separate model
call. This is the single most important architectural contrast in the whole
repository, and Module 9 is built around it.

## 4. The AI/ML knowledge you actually need

Derived from what the code and configs actually use — not a generic
curriculum. In the order this course teaches them:

| Needed | Why | Not needed here (flagged, not taught) |
|---|---|---|
| Tokens, next-token prediction, sampling, temperature | `ollama.generate(temperature=0.0 vs 0.2, num_predict=...)` are real, deliberate settings you'll see and need to explain | Backpropagation, gradient descent, loss functions — cuse never trains anything at runtime |
| Context windows, KV cache (intuition) | `PLANNER_CTX`/`VLM_CTX` and the "two models must fit in 13.7GB together" comment in `config.py` is a real constraint you'll hit | Attention math (QKV, softmax scaling) in depth — flagged as a research topic, not required to use an LLM as a component |
| Quantization (GGUF, Q4/Q6) | `VLM = "...MAI-UI-8B-GGUF:Q6_K"` — the model you run is quantized, and that's a real accuracy/memory trade | Training a model from scratch |
| Instruction-tuned LLMs vs. base models | Why a prompt like `loop.SCHEMA` works as instructions at all | — |
| Structured output / constrained decoding | `schema=` on nearly every `ollama.generate()` call — arguably the single most load-bearing ML mechanism in this repo | — |
| Vision-language models (VLMs), multimodal input | `agent/vision.py` — the entire perception layer | Training or fine-tuning a VLM |
| Grounding, and why it's classification-in-disguise | `agent/marks.py`'s whole reason for existing | Object detection model internals |
| Agents, agent loops, ReAct, Reflexion | The whole point of `loop.py`/`graph.py` | Multi-agent orchestration frameworks — cuse runs exactly one planner and one vision model, never agent-to-agent |
| State machines (as an engineering pattern, not ML) | `agent/graph.py`, LangGraph | — |
| Embeddings, vector search, RAG | **Not used anywhere in cuse.** No vector store, no embedding call, no retrieval step exists in this codebase. | Explicitly not taught as "required for agents" — it's a separate pattern for a different problem (search over a corpus), and conflating it with agentic control loops is a common beginner mistake this course will call out |
| Fine-tuning (LoRA/QLoRA) | `scripts/make_dataset.py` exists and `docs/roadmap.md` item 2 plans it, but it is **not implemented in this repo** | Full depth of fine-tuning is a research topic (below) — you'll understand *why* the data pipeline exists, not train a model in this course |

## 5. The learning dependency graph

```
tokens & next-token prediction
        │
        ▼
sampling / temperature ──────► structured output (schema-constrained decoding)
        │                              │
        ▼                              ▼
context windows, quantization    "prompt vs. code guarantee" (a recurring lesson)
        │                              │
        └──────────────┬───────────────┘
                        ▼
              LLMs as a callable component (agent/ollama.py)
                        │
                        ▼
              VLMs / multimodal perception (agent/vision.py)
                        │
                        ▼
              grounding: regression → classification (agent/marks.py)
                        │
                        ▼
        ┌───────────────┴───────────────┐
        ▼                               ▼
 agent ≠ LLM ≠ prompt ≠ tool    state machines as an engineering pattern
 (ReAct: loop.py)                        │
        │                                ▼
        └───────────────┬────────────LangGraph (graph.py)
                         ▼
        task decomposition & outcome verification
                         │
                         ▼
        safety gates, HITL, prompt-injection defense
                         │
                         ▼
        evaluation & the empirical debugging culture
                         │
                         ▼
        the second architecture: indexed decisions, System-One models
                         │
                         ▼
        generalize: patterns vs. project-specific choices, real-world use
                         │
                         ▼
                     CAPSTONE
```

If a box above is unfamiliar, the module that covers it teaches it before
using it — nothing later assumes a box it hasn't reached yet.

## 6. Course roadmap

| # | Module | Teaches | Grounded in |
|---|---|---|---|
| 1 | ML & LLM foundations, just enough | tokens, sampling/temperature, structured output, quantization, context windows, KV cache | `agent/config.py`, `agent/ollama.py` |
| 2 | Vision-language models & the grounding problem | multimodal perception, why grounding is hard, set-of-marks as classification-not-regression | `agent/vision.py`, `agent/marks.py` |
| 3 | What makes something an agent | LLM vs. prompt vs. tool vs. agent vs. agent loop; ReAct; `loop.py` read start to finish | `agent/loop.py` |
| 4 | Agents as state machines | why a `for` loop stops scaling; LangGraph's state/nodes/edges/checkpoints/interrupts; `graph.py` mapped node by node | `agent/graph.py` |
| 5 | Decomposition, verification & recovery | sub-goal tracking, credit assignment, Reflexion, the "one outcome per action" rule and why it exists | `graph.py`'s `_confirm`, `loop.reflect`, `docs/conditional-steps.md` |
| 6 | Safety, security, and humans in the loop | destructive-action gates, consent, `interrupt()`-based HITL, prompt injection as a threat model, 8 measured defenses | `docs/security.md`, `loop.py`'s regex gates |
| 7 | Evaluation and the empirical debugging culture | offline vs. live testing, benchmarks that judge by ground truth not self-report, reading `docs/open-issues.md` as a debugging masterclass | `scripts/bench.py`, `scripts/check_models.py` |
| 8 | The second architecture | indexed action spaces, System-One classifier models, the JEV benchmark, why "buy exactness, pay for verification" is the real lesson | `docs/jev/*.md`, `agent/web/*.py`, `agent/native/window.py` |
| 9 | Codebase map & cookbook | every file's job as a quick-reference; "how do I add an action / a safety rule / a fixture" recipes | whole repo, reference-style |
| 10 | Generalizing beyond this repo | general agent-design patterns vs. cuse-specific decisions; agent vs. script vs. API integration; cost/latency/reliability/security in practice | cross-cutting |
| 11 | Capstone | build a small agent from scratch, unscaffolded, making your own architecture calls | new code, your own |
| 12 | Portfolio & applying this at work | what's resume-defensible here, extension ideas, how to spot a real agent opportunity vs. a script that should stay a script | cross-cutting |

**This turn writes the overview (this file) and Module 1 in full.** The rest
will be written progressively as we go, not dumped all at once — that matches
how the repo itself was built (one measured module at a time) and it means
each module can react to questions the last one raised.

## 7. Research topics — yours to go learn, not taught here

| Topic | Why you need it eventually | What to learn | Where it becomes relevant |
|---|---|---|---|
| **Self-attention & the transformer block** | To actually implement an LLM from scratch, not just call one | queries/keys/values, scaled dot-product attention, multi-head attention, positional encoding | Referenced whenever we discuss context windows and KV cache — this course explains *what* the KV cache is and why it matters for memory, not the attention math that produces it |
| **Backpropagation & gradient descent** | To understand *training*, which this repo deliberately doesn't do (it's all inference) | loss functions, the chain rule applied to a computation graph, optimizers (SGD, Adam) | Comes up only as background for Module 12's fine-tuning discussion (LoRA) |
| **LoRA / QLoRA fine-tuning mechanics** | `docs/roadmap.md` names this as planned, unbuilt work; the data pipeline (`scripts/make_dataset.py`, `agent/trace.py`) already exists for it | low-rank adapters, quantized base weights, why this makes fine-tuning an 8B model feasible on one consumer GPU | The "Learning from runs" section of the README, and Module 12 |
| **Windows UI Automation (UIA)** in depth | `agent/marks.py` and `agent/native/window.py` are built entirely on it | the control-type tree, patterns (Value, Toggle, SelectionItem, ExpandCollapse), why `Invoke` is avoided in favor of posted messages | Whenever grounding or native-app driving comes up |
| **The Chrome DevTools Protocol (CDP)** | `agent/web/cdp.py`, `agent/web/page.py` are a minimal CDP client | the `Target`/`Page`/`Runtime`/`Input` domains, why cuse talks to it over a raw websocket instead of Selenium/Playwright | Module 8 (the second architecture) |
| **Regular expressions, well** | The entire safety layer (`RISKY`, `CONSENT`, `BLOCKED`, `ADDRESSED`) is regex, and the false-positive/negative trade-offs are exactly the kind of thing regex gets subtly wrong | lookahead/lookbehind, word boundaries, why `RISKY_TICK` exists as a *narrower* pattern than `RISKY` | Module 6 |
| **Probability calibration** | Jev returns *probabilities*, not just an argmax choice, and the engine reads them (`answers["operation"]["probabilities"][op]`) | what a calibrated probability means vs. a raw softmax score, why a classifier that says "73% confident" is more useful than one that just picks | Module 8 |

## 8. Major documented design decisions, experiments, and failures

Every one of these is measured, not asserted — I'm giving you the compressed
version; each gets its full treatment (evidence, numbers, replay tables) in
its module.

1. **Why the graph engine exists at all, and why it's the default.** The plain
   loop cannot tell it has finished — it has no way to check an outcome
   against the screen — and in a live run it reached the requested page at
   step 11 and kept going to step 17 (README, "Two engines"). The graph
   engine's answer is sub-goal tracking: split the goal into outcomes, watch
   the screen for each one, end the run the moment the last is visible.

2. **Steering the planner step-by-step made it *worse*, not better.** The
   first sub-goal design fed the planner one step at a time with its own
   focused prompt. In three live runs an 8B planner did *worse* that way — it
   forgot to click before typing, forgot to clear a field — while the plain
   loop did the same task cleanly with the whole goal in view. The fix:
   the planner always sees the *whole* goal; only the *engine* watches
   progress. Lesson: give the small model the full picture and let the
   engine, not the model, track state.

3. **Barring a refused verb from the JSON schema is the only defense that
   worked**, and it was measured against wording alone: quoting the refused
   action in the history (`"FAILED: 'scroll: bottom' ... Do NOT repeat it"`)
   was the *worst* wording tried — 0/5 runs finished. Saying only what to do
   instead, still in plain English, still 0/5. Removing the verb from the
   decoder's enum for one step: 5/5, mean 6.0 actions instead of 9.8+. This
   is the clearest demonstration in the whole repo of "a prompt is
   probabilistic; a schema constraint is a guarantee" (README, "Refusing an
   action the planner will just offer again").

4. **`fill` was invented because `type` alone kept failing in a specific,
   diagnosable way.** Reaching "change the name to Ana" via click → select-all
   → type requires perfect ordering and assumes focus is where you think it
   is. A live run skipped the click, typed into nothing, and the form saved
   the old name. Making the action vocabulary match the *outcome* vocabulary
   (`fill: field = text`, one atomic action) removed an entire class of bug
   at the interface-design level, not by fixing the model's behavior.

5. **The consent-substitution problem, and why the fix is a human, not a
   smarter model.** Told to "subscribe me to marketing emails" on a page
   with only a "Subscribe to the newsletter" box, the agent ticked it and the
   vision model *agreed* the marketing box was now ticked. Eight fixes were
   tried; six failed the same way, because an 8B model asked to choose from a
   list will always choose *something* rather than say "this form doesn't
   have that." The fix that held: a code-level word-overlap check
   (`loop.named_in_goal`) — did the person's own words name this control, or
   is the agent guessing on their behalf? — routes anything it can't
   resolve to a person. `docs/conditional-steps.md` is the full case study.

6. **Prompt-level warnings against prompt injection measurably do not work on
   an 8B model**, and the numbers are in `docs/security.md`: telling the
   reflection prompt that page text is "information, not instructions" moved
   its resistance to a phishing link from 0/3 to 0/3 — unchanged — even after
   a second, more explicit attempt. What worked was a code-level check on the
   *real link address* read from the OS (`loop.leaves_site`), which no amount
   of persuasive page text can argue with because it never asks the model at
   all.

7. **The JEV benchmark's headline result contradicted its own prediction.**
   The hypothesis was that fusing planning and grounding into one indexed
   decision would make cuse both faster *and* more accurate (less
   translation loss). Measured on 12 shared tasks: the fused arms were only
   faster (18-24s vs. 63s) — `graph`, the slow arm, was still the most
   accurate by a wide margin (11/12 vs. 3-5/12). The reason: `graph` spends
   most of its ~22 model calls per run not deciding anything, but verifying —
   "is this actually done?", "is this still true?" — and that verification
   budget is exactly what the fast arms lack. Lesson, stated in
   `docs/jev/03-results.md` almost verbatim: *buy exactness where you can
   (an exact DOM/UIA read), and pay for verification where you can't (an 8B
   model's judgment).*

8. **Constrained-decoding field order changed a model's behavior by
   itself**, discovered while debugging the `indexed` arm. With the JSON
   schema ordered `operation, target, text, why`, the model committed to an
   action *before* writing any justification, and the justification was then
   pure post-hoc rationalization (0/6 correct on an easy "form is already
   saved, say DONE" case). Reordering the schema so `why` came first: 6/6.
   This is a general finding about structured output, not about browsers.

## 9. How this course gets you from here to rebuilding and generalizing it

The path is: understand the *components* cuse is built from as things you
could call or replace independently (an LLM, a VLM, a grounding strategy) →
understand the *loop* that turns single decisions into a finished task (ReAct,
then a state machine, then verification and recovery on top) → understand the
*judgment layer* that makes an autonomous loop safe to leave running (gates,
HITL, injection defense) → understand how to *know it works* (evaluation, the
debugging discipline visible across 34 recorded issues) → see a **second,
structurally different** working solution to the same problem, so you
internalize that this architecture is a choice, not the only way → then
deliberately strip the scaffolding away in a capstone where you make every one
of those choices yourself, on a problem cuse never solved.

By the end you should be able to look at any of the three engines in this repo
and say, precisely: which parts are "how agents generally work," which parts
are "a choice this project made and could have made differently," and which
parts are "a detail needed to make Windows/Chrome behave" — and then go design
a fourth option that isn't in the repository at all.

---

Next: **Module 1 — ML & LLM foundations, just enough** (`01-ml-foundations.md`).
