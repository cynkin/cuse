# Module 1 — ML & LLM foundations, just enough

## Prerequisites

None, if you can program. Where this module leans on something bigger than it
wants to teach in full (the transformer's attention mechanism, backpropagation)
it says so explicitly and points you to Module 0's research-topics table
instead of hand-waving past it.

## Why this module exists before any agent code

Every later module treats an LLM or a VLM as a component you call — like a
database or an external API. That's the right way to *use* one, and it's
exactly how `cuse` treats them (`agent/ollama.py` is the *only* file that
speaks HTTP to a model). But "treat it as a black box" only works once you
know what's inside the box well enough to predict its failure modes. Almost
every subtle bug in this repository — a model that "thinks" instead of
answering, a prompt that gets silently truncated, a planner that types the
same text twice — traces back to a gap in exactly the concepts this module
covers.

## First: five words you must not let blur together

The user brief for this course insisted on this, and it's worth doing before
anything else, because the rest of the repository constantly moves between
these levels and conflating any two of them will make the code look magical
instead of mechanical.

```
a PARAMETER          one learned number inside a model (there are ~8 billion
      │               of them in "qwen3:8b")
      ▼
a MODEL               billions of parameters arranged in a fixed architecture;
      │               on disk, this is just a big file of numbers
      ▼
an LLM / a VLM         a model trained on a specific objective (predict the
      │               next token; given an image, do the same)
      ▼
INFERENCE               running the model FORWARD on some input to get an
      │                output — no learning happens; the parameters don't change
      ▼
a PROMPT                the specific text (and, for a VLM, image) you hand
      │                to one inference call
      ▼
an AGENT                 code that calls a model (maybe repeatedly), decides
                        what to do with its output, and acts on a real
                        environment
```

`agent/config.py` names two models: `PLANNER = "qwen3:8b"` and
`VLM = "...MAI-UI-8B-GGUF:Q6_K"`. Both are just files of parameters sitting on
an Ollama server. `agent/ollama.py`'s `generate()` function performs one
*inference* call. `loop.SCHEMA` plus the goal and screen description is one
*prompt*. `agent/loop.py`'s `run()` function is the *agent* — the part that
decides, from a model's output, to call `primitives.click(...)`, which is not
a model at all, just Python and Windows APIs.

Keep this ladder in your head. Nothing above the "agent" line requires you to
understand backpropagation; everything above it requires you to understand
every rung below it.

## Parameters, and what "training" vs. "inference" means

A model's parameters are just numbers — weights that get multiplied against
input numbers and summed, over and over, through many layers, to turn an
input into an output. A tiny, made-up example, small enough to compute by
hand: suppose a one-layer "model" takes two numbers `[x1, x2]` and has two
parameters `w1 = 0.5, w2 = -1.0`. Its output is `y = w1*x1 + w2*x2`. Given
`x = [4, 1]`, `y = 0.5*4 + -1.0*1 = 1.0`. That's the entire computation a
parameter performs — real models chain millions of these, with nonlinear
functions between layers, but there is no step in there that isn't
"multiply, add, repeat."

**Training** is the process of *choosing* those numbers so the model is good
at some task, by feeding it examples, checking how wrong its output is, and
nudging every parameter slightly to reduce that wrongness (gradient descent,
computed via backpropagation). **Inference** is running the model forward
with the parameters *frozen* — no nudging, no learning, just computing an
output from an input.

**`cuse` never trains anything at runtime.** Every model call in this
repository is inference: `qwen3:8b`'s and MAI-UI's parameters were fixed
before `cuse` was written, by whoever trained and published them. The
`docs/roadmap.md` item about fine-tuning the planner on collected trajectories
(`scripts/make_dataset.py`) is the one place *training* becomes relevant to
this project, and it's explicitly future work, not something running today.
The mechanics of training (loss functions, gradient descent, backpropagation)
are flagged as a research topic in Module 0 precisely because you can build
and run this entire agent without them — you only need training theory if you
go do that fine-tuning step yourself.

> **Research topic reminder:** *self-attention & the transformer block.* The
> "nonlinear functions between layers" glossed over above is, in a real LLM, a
> stack of transformer blocks built from self-attention. You don't need the
> mechanism to use an LLM through an API, only to build one from scratch. See
> Module 0, item 1.

## From "a model" to "a language model": next-token prediction

An LLM is a model trained on one deceptively simple objective: given some
text, predict a probability distribution over what token comes next. A
**token** is the model's unit of text — often a word, sometimes a word
fragment or punctuation mark. "the cat sat" might be 3 tokens; "internationalization"
might be 4 or 5. You don't need the exact tokenizer rules; you need to know
that **cost, context-window limits, and truncation are all measured in
tokens, not characters or words**, and that whatever text you send gets
converted to a sequence of these token IDs before the model ever sees it.

Concretely: feed the model the tokens for `"The capital of France is"`, and it
does not output the word "Paris." It outputs a **probability for every token
in its vocabulary** — tens of thousands of them — of being the next one. A
tiny, illustrative slice of that distribution might look like:

| candidate next token | probability |
|---|---|
| `" Paris"` | 0.86 |
| `" the"` | 0.04 |
| `" a"` | 0.02 |
| `" located"` | 0.01 |
| ...thousands more, tiny probabilities... | |

That's the entire "creative" act of an LLM: producing this distribution, one
token at a time, each new token added to the input before predicting the
next. Everything that looks like "reasoning" or "planning" in `qwen3:8b`'s
output is this process repeated hundreds of times.

## Sampling and temperature — how you get *a* token out of a distribution

Having a distribution isn't the same as having an answer. Something has to
turn "86% Paris, 4% the, ..." into a single chosen token. That something is
**sampling**, and **temperature** is the dial that controls how sampling
behaves.

At **temperature 0**, sampling is not really sampling at all — it's
"greedy": always take the single highest-probability token. Deterministic:
the same prompt gives the same output every time (modulo floating-point
noise). At **temperature > 0**, the raw probabilities are reshaped before
sampling — dividing each token's logit (its pre-probability score) by the
temperature and renormalizing. A higher temperature flattens the
distribution (low-probability tokens become relatively more likely to be
picked); a temperature near 0 sharpens it toward the top choice. You do not
need the softmax formula to reason about this correctly — you need the
shape: **temperature 0 = always the model's single best guess; temperature
> 0 = sometimes something else, in proportion to how likely the model thought
it was.**

This is not academic for `cuse` — every model call in the codebase makes an
explicit choice about it, and the choices differ by role:

| Call | Temperature | `agent/loop.py` / `agent/vision.py` |
|---|---|---|
| `vision.describe`, `vision.ask`, `vision.is_true`, `vision.locate`, `vision.pick_mark` | **0.0** (the `ollama.generate` default, never overridden) | perception and judgment calls — you want the *same* answer to "is this true?" if you ask twice |
| `loop.plan_from_prompt` (choosing the next action) | **0.2** | |
| `loop.decompose` (splitting the goal into steps) | **0.1** | |
| `loop.reflect_from_prompt` (thinking about why it's stuck) | **0.2** | |
| `loop.might_differ` (would the person answer differently?) | **0.0** | a yes/no judgment, like the vision checks |

Every perception and pure-judgment call runs at 0 — reproducibility matters
more than variety when you're asking "is X true." The two calls that pick
*what to do next* (`plan_from_prompt`, `reflect_from_prompt`) run slightly
above 0. The repository's docs and comments do not state *why* 0.2 rather
than, say, 0.1 or 0.3 was chosen for those two — that number is not
independently justified anywhere I read, so don't take it as a rule with a
documented reason. Treat it as a real, deliberate-looking choice whose exact
value is unexplained, and see the exercise below.

> **Check yourself.** `is_true` and `plan_from_prompt` are both single-choice
> decisions the engine trusts completely — one becomes an outcome tick, the
> other becomes a click. Why might you *still* want zero variability for one
> and a little for the other? (There's no single correct answer recorded in
> the repo; construct your own reasoning about repeatability vs. escaping a
> repetitive failure mode, and see if it survives Module 5's discussion of
> `STUCK_LIMIT` and repeat detection.)

## Structured output / constrained decoding — the single most load-bearing ML mechanism in this repo

Here is the problem a raw LLM call has: you ask `qwen3:8b` to output exactly
one line like `click: the Save button`, and most of the time it will. But
"most of the time" is not good enough when a malformed reply has to be caught
and retried, or when you specifically need the model to be *incapable* of
choosing an option you've just ruled out.

Recall the next-token distribution from earlier: the model produces a
probability for *every* token in its vocabulary at each step. **Constrained
decoding** (also called grammar-constrained or schema-constrained decoding)
works by taking that distribution and **zeroing out the probability of any
token that would make the eventual output fail to match a required shape** —
then renormalizing over what's left and sampling (or taking the greedy
choice) only from the survivors. The model is never "asked nicely" to follow
JSON; it is *physically incapable* of emitting a token that breaks the
schema, one token at a time, all the way through the reply.

You've already seen this mechanism used twice, without me naming it, in
`agent/ollama.py` and `agent/loop.py`:

```python
# agent/ollama.py — generate()
payload = {"model": model, "prompt": prompt, ...}
if schema is not None:
    payload["format"] = schema        # Ollama enforces this at the decoder
```

```python
# agent/loop.py
def action_schema(exclude=()):
    return {
        "type": "object",
        "properties": {
            "verb": {"type": "string",
                     "enum": [v for v in VERBS if v not in exclude]},
            "arg":  {"type": "string"},
        },
        "required": ["verb", "arg"],
    }
```

`exclude` is the payoff. When an action gets refused, the *next* call to the
planner is built with that verb's name physically removed from the JSON
Schema's `enum`. Ollama constrains decoding to this schema, so — not "the
model is told not to," but — **the decoder cannot produce that verb's token
sequence at all**, because every one of those tokens now has probability
zero at the relevant position.

This is worth internalizing as the sharpest example in the whole repository
of a distinction you'll need constantly: **a sentence in a prompt is
persuasion; a schema constraint is a guarantee.** The README documents the
exact experiment that discovered this (and Module 6 will walk it in full,
because it's also a safety-gate design decision, not just an ML one):

| Refusal method | Note style | Finished | Mean actions |
|---|---|---|---|
| wording only | quotes the refused action | 0/5 | 4.4 |
| wording only | says what to do instead | 0/5 | 3.0 |
| **verb barred from the schema** | quotes the refused action | 1/5 | 9.8 |
| **verb barred from the schema** | says what to do instead | **5/5** | **6.0** |

Note the shape of that table: wording alone never worked, *and* barring the
verb alone wasn't enough either — the worst combination (verb barred, but the
note still quoted the failed action, apparently re-priming the model to want
it) only got 1/5. **Both** the code-level guarantee and the wording mattered,
and a single ablation test wouldn't have shown that either one alone was
insufficient. That's a methodology lesson as much as an ML one: a single
planning decision is the wrong unit to measure an agent's behavior by,
because effects compound over a whole run.

`vision.is_true`'s `TRUTH_SCHEMA` (`{"answer": {"type": "boolean"}}`) is the
same idea used for a much smaller purpose: before it existed, the code did
`raw.startswith("yes")` on free text, and a model that answered "Based on the
screenshot, yes" — a perfectly correct answer, worded slightly differently —
would have been silently read as "no," and every subsequent outcome check
would fail. The docstring is blunt about the cost: *"wrong here is total,
because every outcome then goes unconfirmed and every run reports everything
as unmet."* Constraining the schema turns a brittle string match into a
guarantee about the shape of the reply, independent of which words the model
chooses to use around it.

## Quantization — why the model you're running is not "the whole model"

`config.py` picks `VLM = "hf.co/mradermacher/MAI-UI-8B-GGUF:Q6_K"`, with a
`Q4_K_M` variant commented out just above it. `GGUF` is a file format for
quantized models (used by `llama.cpp`-family runtimes, which Ollama builds
on); `Q4_K_M` and `Q6_K` name **quantization schemes** — roughly, "each
weight is stored using about 4 bits" vs. "about 6 bits," instead of the 16 or
32 bits a weight is normally trained and stored in.

Why this matters concretely: an 8-billion-parameter model at 16-bit precision
needs roughly `8e9 * 2 bytes = 16 GB` just to hold the weights in memory,
before you've done any actual computation. Quantized to roughly 4 bits per
weight, the same model needs roughly a quarter of that — around 4-5 GB (real
GGUF quantization schemes mix precisions and add small overhead, so this is
an order-of-magnitude estimate, not exact arithmetic). That's the difference
between "needs a data-center GPU" and "runs on a machine at home," and it's
the entire reason a *local-first* agent like `cuse` is possible at all.

The cost is accuracy: representing a weight in 4 bits instead of 16 loses
precision, and a smaller/cheaper quantization (`Q4_K_M`) will generally
reason and follow instructions slightly worse than a larger one (`Q6_K`) of
the same underlying model. `config.py`'s comment shows this traded off
directly against a second, harder constraint — GPU memory shared between
*two* models running side by side (see the next section) — which is exactly
why the repo doesn't just pick "the best" quantization in isolation.

## Context windows and the KV cache — why `config.py` reads like a budgeting spreadsheet

An LLM does not see unlimited history. Its **context window** is the maximum
number of tokens (prompt + everything the model has generated so far) it can
attend to in one call. `config.py` sets this per model:

```python
PLANNER_CTX = 4096
VLM_CTX = 8192
PLANNER_PROMPT_BUDGET = PLANNER_CTX - 400   # 300 for the reply, 100 margin
```

Two consequences follow directly, and both are visible elsewhere in the
codebase:

1. **Truncation, silently, from the front.** `config.py`'s own comment says
   it plainly: *"Past PLANNER_CTX a prompt is cut from the front without an
   error, taking the rules with it."* This is exactly why
   `loop.recent_history()` exists at all — it doesn't just trim history to
   the last N lines for tidiness, it actively re-engineers what stays in the
   window (keeping `STEP DONE` lines, dropping stale advice) because losing
   the *wrong* content to truncation silently breaks the agent with no error
   message anywhere.

2. **GPU memory is proportional to context size, per model, and it's shared.**
   Every token a model has processed needs its **KV cache** — memoized
   intermediate values (the "keys" and "values" from self-attention) kept
   around so that generating the *next* token doesn't require recomputing
   attention over the entire history from scratch. The KV cache's size grows
   with context length, and it lives in GPU memory alongside the model's own
   weights. `config.py` documents the exact arithmetic this project hit on
   its own hardware:

   ```
   planner 8192 + vision 8192  = 14.4 GB  → does not fit; Ollama swaps models
                                              on every call (3-4s each)
   planner 8192 + vision 4096  = 13.6 GB  → both stay loaded
   planner 4096 + vision 8192  = 13.7 GB  → both stay loaded  ← the chosen config
   ```

   The vision model gets the larger window (8192) because its prompts
   measured up to 3,264 tokens (choosing one of ~80 numbered controls), while
   the planner's measured up to 1,957. This is `check_models.py`/
   `scripts/prompt_sizes.py`-measured, not guessed — a recurring theme you'll
   see in every module: this project treats "how big does this actually need
   to be" as an empirical question, not a default left at whatever the model
   ships with.

   The failure mode when this budget is blown is subtle and expensive:
   Ollama does not error, it **reloads whichever model wasn't just used**,
   every single call, because the two no longer fit together. `agent/ollama.py`
   measures exactly this and reports it back through `agent/timing.py`:

   ```python
   loading = (data.get("load_duration") or 0) / 1e9
   if loading >= LOAD_WORTH_NOTING:
       timing.add("loading a model", loading)
   ```

   and `timing.report()` prints a specific warning line when it detects this
   pattern (`SWAPPING_LOADS`, `SWAPPING_SECONDS`) — because, as the README
   notes, one live popup-dismissal run spent **31 of its 70 seconds** doing
   nothing but reloading models between calls, a cost that's invisible
   unless you specifically instrument for it.

> **Research topic reminder:** the mechanism *behind* the KV cache — why
> attention lets you cache per-token keys/values at all, and why that scales
> with context length — is part of the transformer internals flagged in
> Module 0. You need the budgeting consequence above to read this codebase;
> you need the mechanism to build an LLM's inference engine yourself.

## Instruction-tuned models, briefly

`loop.SCHEMA` (the big multi-paragraph string with rules like *"To work in a
different application, use `launch` rather than clicking the taskbar or Start
menu yourself"*) works as *instructions* the model actually follows, at least
probabilistically. That's not automatic: a raw, freshly-pretrained language
model is only trained to continue text plausibly — given "You plan computer
actions," it might continue with more prose about planning, not obediently
emit `{"verb": "click", "arg": "..."}`.

**Instruction tuning** (and typically further alignment, like RLHF) is a
second training stage, applied after the base "predict the next token"
training, that teaches a model to treat a prompt as a request to be followed
rather than just text to continue. `qwen3:8b` and MAI-UI are both
instruction-tuned models — that's *why* a prompt containing rules and a
worked example reliably produces obedient, schema-shaped output instead of
free-associated prose. This is background you need to correctly interpret
*why* prompting works as well as it does in this repo, but it is not
something `cuse` does or needs to redo — it's a property of the models it
downloads, and it's the last piece of theory before Module 2 puts a camera on
top of all of this.

## Local inference serving — what Ollama actually is

`agent/ollama.py` is deliberately the *only* file in the codebase that speaks
HTTP. What it talks to is **Ollama**, a local model server: it loads GGUF
models into GPU memory, exposes an HTTP API (`POST /api/generate`), accepts a
`format` field for schema-constrained decoding, an `images` field for
multimodal prompts, and reports timing metadata like `load_duration` back in
its response. Practically, for this course, treat Ollama as *the boundary
where "a model" becomes "a network service you POST to"* — everything above
`agent/ollama.py` in the dependency stack never touches model weights or GPU
memory directly, only this HTTP call.

One gotcha, documented directly in `ollama.py`'s own comments, is worth
knowing because it's a *general* lesson about model-serving abstractions
leaking: some "thinking" models (chain-of-thought models that emit reasoning
in a separate channel before a final answer) put their **entire** answer into
that reasoning channel and leave the actual `response` field empty, even when
explicitly told `"think": false`. `qwen3-vl`, tried as a vision-model swap,
did exactly this — every visual judgment it made was *correct*, but every
`response` field was empty, so every click read as "nothing on screen
matches" and the agent failed **silently**, with no error, just wrong
behavior end to end. The fix (`ollama.generate`'s fallback to
`data["thinking"]` when `response` is blank) is a good first example of a
theme the whole codebase repeats: **a wrapper around a model has to actively
verify the model is behaving as assumed, because "the API contract looks
fine" and "the model is actually cooperating" are different claims.**

## What's explicitly *not* here, and why that matters

Two things a beginner AI/ML course would often include, that this repository
genuinely does not use anywhere:

- **Embeddings / vector search / RAG.** There is no embedding call, no
  vector database, and no retrieval step in `cuse`. Its "memory"
  (`agent/memory.py`) is a flat per-site JSON list of short text lessons, read
  and written directly — not similarity-searched. If your mental model of
  "agent" includes "it must have a vector store," this repo is useful
  evidence that it doesn't: an agent needs *some* way to carry state across
  time, and a vector store is one tool for that, not a prerequisite for
  calling something an agent.
- **Multi-agent orchestration.** `cuse` runs exactly one planner and one
  vision model, never model-to-model. Nothing here spins up "sub-agents" or
  routes between multiple LLM personas. Where the repo *does* have more than
  one deciding role (the reflection call, described next module), it is still
  one model, called with a different prompt — worth noticing precisely
  because "agent" gets used loosely enough in industry discussion that seeing
  a real, working, non-multi-agent system is clarifying.

## Check yourself

1. In your own words, what does it mean that `agent/config.py`'s
   `PLANNER_CTX = 4096` is measured against `PLANNER_PROMPT_BUDGET =
   PLANNER_CTX - 400`, and what exactly happens if a built prompt exceeds it?
2. Why does barring a verb from the JSON Schema's `enum` provide a *guarantee*
   that a warning sentence in the prompt cannot provide? Answer at the level
   of "what happens inside the decoder," not just "it's stricter."
3. `vision.is_true` runs at temperature 0.0 and returns a schema-constrained
   boolean. Suppose it instead ran at temperature 0.7 with free-text output
   parsed by `raw.startswith("yes")`. Name two independent ways this change
   could make a run *fail silently* rather than loudly.
4. `config.py` chose `VLM_CTX = 8192` for the vision model and `PLANNER_CTX =
   4096` for the planner, constrained by a combined ~13.7 GB GPU budget. If
   you swapped which model got the larger window, what evidence in this
   module tells you that's very likely the wrong call — and what would you
   run to check, rather than guess?
5. Where, precisely, is quantization traded off against something *other*
   than raw accuracy in this repo? (Hint: it's not really a two-way
   accuracy/size trade here — a third constraint from this module's KV-cache
   section is what actually pins the choice.)

## Where this connects back to the mental model

Every box in Module 0's end-to-end trace that says "one VLM call" or "one
planner call" is now a concrete thing: a POST to Ollama, carrying a prompt
built from your token budget, sampled at a chosen temperature, its shape
guaranteed (or not) by a JSON Schema, running a model whose precision was
traded against GPU memory it shares with another model. Module 2 takes that
same machinery and adds a picture to the prompt — turning "call an LLM" into
"perceive a screen."

---

Next: **Module 2 — Vision-language models & the grounding problem**
(`02-vision-and-grounding.md`).
