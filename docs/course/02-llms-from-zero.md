# 02 · LLMs from zero

> **Prerequisites:** chapter 01, sections on JSON and HTTP.
> **Intuition only, learn elsewhere:** how neural networks are trained (3Blue1Brown's
> "Neural networks" series) and what attention is in a transformer (Jay Alammar,
> "The Illustrated Transformer"; Andrej Karpathy, "Intro to Large Language Models").
> You do not need the maths to follow this chapter.

This chapter explains everything you need to understand before an LLM can be part of
an agent: what the model actually does, what "8B" and "Q4_K_M" mean, what a context
window and a KV cache are, why two models must fit in GPU memory together, and how
this project talks to its models. Every idea is tied to a number measured on this
project.

---

## 1. What an LLM does

A large language model does one thing: **given some text, predict the next piece
of it**. To write a reply, it predicts a piece, appends it, and predicts again, until
it produces a stop marker or hits a limit.

Those pieces are **tokens**. A token is roughly a word or part of a word. In English,
100 tokens is about 75 words. "Save changes" might be 2 tokens; "Ana@gmail.com"
might be 5.

Everything is measured in tokens: what you send (the **prompt**), what comes back
(the **completion**), and the model's limits. In this project:

| Prompt | Tokens (measured) |
|---|---|
| Planner, first step of a run | 847 |
| Planner, typical step with history and your details | 1,223 |
| Planner, a deliberately long worst case | 1,957 |
| Vision model, one 1600×1000 screenshot plus a question | ~1,600 |
| Vision model, picking one of 80 on-screen controls | 3,264 |

Notice that a screenshot costs far more tokens than a paragraph of text. That single
fact explains most of this project's speed choices (chapter 03).

## 2. Parameters: what "8B" means

A model is a very large set of numbers called **weights** or **parameters**,
learned during training. `qwen3:8b` has about 8.2 billion of them.

To run a model, its weights must be in memory, ideally the GPU's memory (**VRAM**),
because GPUs do the matrix maths fast. The size is simple arithmetic:

```
memory ≈ number of parameters × bytes per parameter
8.2 billion × 2 bytes (16-bit numbers) ≈ 16.4 GB
```

That would not fit on most consumer GPUs, which is where quantization comes in.

> **Careful: "parameters" means two different things.** The model's *parameters*
> are its learned weights. People also say "parameters" for the settings you pass
> when you call it: temperature, context size, maximum output length. Ollama calls
> those `options`. This chapter says **weights** for the first and **settings** for
> the second.

## 3. Quantization: Q4_K_M, Q6_K, Q8_0

**Quantization** stores each weight in fewer bits. It rounds the weights to a
coarser set of values and loses a little accuracy in exchange for a lot of memory.

| Name | Roughly bits per weight | qwen3:8b size | Quality |
|---|---|---|---|
| F16 | 16 | ~16 GB | the original |
| Q8_0 | 8 | ~8.7 GB | nearly identical |
| Q6_K | ~6.5 | ~6.7 GB | very close |
| Q4_K_M | ~4.8 | ~5.2 GB | good; the usual default |

The letters are details of the GGUF format: `K` is a smarter block-wise scheme and
`M` is medium. For choosing, only the bit count matters.

**In this project:** the vision model MAI-UI was tried at Q4_K_M (5.8 GB file) and
Q6_K (7.5 GB). Both passed all ten original bench tasks. Q8_0 (9.5 GB) was not
worth it, because it would not fit beside the planner (section 6). The planner is
`qwen3:8b` at Q4_K_M.

Run `ollama ls` on the Ollama host to see sizes.

## 4. The context window

The **context window** is the maximum number of tokens the model can consider at
once: prompt and reply together. In Ollama the setting is `num_ctx`.

```
prompt tokens + reply tokens  must be ≤  num_ctx
```

If a prompt is longer, Ollama cuts it to fit, dropping the beginning, typically
without raising an error. The model then works from half its instructions. So:

- measure your real prompt sizes (section 1 did);
- give each model a context comfortably larger than its largest prompt;
- do not make it much larger than needed, because context costs memory (next section).

**In this project:** `config.PLANNER_CTX = 4096` (largest planner prompt 1,957) and
`config.VLM_CTX = 8192` (largest vision prompt 3,264). `ollama.generate` sends the
right size on every call.

## 5. The KV cache

> **Prerequisite:** the intuition that a transformer "attends" to every earlier token
> when predicting the next one.

To predict each new token, the model uses information computed from every token
before it. Recomputing that for the whole prompt at every step would be very slow,
so the model stores it as it goes. That store is the **KV cache** (K and V stand
for the "keys" and "values" of attention).

Two consequences you will actually feel:

**1. It costs memory, in proportion to the context size.** Ollama reserves the cache
for the full `num_ctx` when it loads the model, whether you use it or not. A rough
formula:

```
KV cache bytes ≈ 2 × layers × KV heads × head size × bytes per number × num_ctx
qwen3:8b (36 layers, 8 KV heads, head size 128, 16-bit) ≈ 0.14 MB per token
  at 4,096 tokens ≈ 0.6 GB      at 8,192 tokens ≈ 1.2 GB
```

Measured: `qwen3:8b` takes 5.6 GB loaded at 4096 and 6.3 GB at 8192. That is the
cache, plus some working buffers.

**2. It makes repeated prompts fast.** If a new prompt starts with exactly the same
tokens as the last one, Ollama can reuse the cached part and skip recomputing it.
Measured on MAI-UI, checking a step on a 1600px screenshot:

| | Time |
|---|---|
| The same screenshot again | 0.21 s |
| A new screenshot | 0.78 s |

A live run sends a new screenshot almost every time, so it pays the 0.78 s. Early
latency numbers in this project were measured with one repeated image and looked
four times better than reality. Measure the way the real system works.

## 6. The VRAM budget: why both models must fit together

This agent alternates between two models, the planner and the vision model, several
times per step. What is loaded on the GPU:

```
loaded size = weights + KV cache (for num_ctx) + working buffers
```

Ollama reports it with `ollama ps`:

```
NAME                                    SIZE     PROCESSOR    CONTEXT
hf.co/mradermacher/MAI-UI-8B-GGUF:Q6_K  8.1 GB   100% GPU     8192
qwen3:8b                                5.6 GB   100% GPU     4096
```

If the two do not fit together, Ollama unloads one to load the other, on *every*
call. Nothing errors. It just gets slow. Measured on this project's host:

| Planner context | Vision context | Total | What happened |
|---|---|---|---|
| 8192 | 8192 | 14.4 GB | swapped on every call, 3–4 s each; a 70 s run spent 31 s loading |
| 8192 | 4096 | 13.6 GB | both loaded |
| 4096 | 8192 | 13.7 GB | both loaded (**the current setting**) |

Two things now catch this. `ollama.generate` counts Ollama's reported
`load_duration` as "loading a model" in the time breakdown, and `timing.report`
prints a warning when models keep being reloaded.

Other ways to fit more, not yet tried here: a smaller quantization, or a quantized KV
cache on the host (`OLLAMA_KV_CACHE_TYPE=q8_0`, usually needing flash attention).

**One more trap:** Ollama reloads a model whenever `num_ctx` *changes* between calls.
Alternating 2048 and 4096 cost 1.7–6.5 s per call against 0.09 s. That is why every
call to a model uses that model's one context size.

## 7. Settings that shape the reply

| Setting | What it does | Used here |
|---|---|---|
| `temperature` | Randomness. 0 is nearly deterministic; higher is more varied | 0 for yes/no checks; 0.1 to split a goal; 0.2 to choose an action |
| `num_predict` | Maximum reply length in tokens | 32 for a yes/no; 120 to describe a screen; 300 for an action |
| `num_ctx` | The context window | from config, per model |
| `top_p`, `top_k` | Limit which tokens are considered | model defaults |
| `format` | A JSON Schema the reply must match | most calls; see next section |
| `think` | Whether a "thinking" model reasons before answering | `False` everywhere |

**Where:** `generate` in `agent/ollama.py`, and every caller in `agent/vision.py` and
`agent/loop.py`.

## 8. Prompts and structured output

A prompt is just text, but an agent's prompts have a structure. The planner's
(`plan_prompt` in `agent/loop.py`) is:

```
SCHEMA         the list of actions and the rules for using them
FACTS          your details, if the goal needs them
GOAL           what you asked for
CURRENT SCREEN what the vision model said it sees
ALREADY DONE   the last 8 notes about what happened
Next action:
```

Models are bad at producing reliably parseable text. "Answer yes or no" comes back
as "Based on the screenshot, yes." The fix is **constrained decoding**: you pass a
JSON Schema as `format`, and Ollama only lets the model produce tokens that keep the
reply valid against it.

```python
TRUTH_SCHEMA = {"type": "object",
                "properties": {"answer": {"type": "boolean"}},
                "required": ["answer"]}
```

This project uses constrained decoding for more than parsing:

- `action_schema(exclude)` in `agent/loop.py` builds the schema with an `enum` of
  allowed verbs. After an action is refused, its verb is left out of the enum for
  one step, so the model *cannot* produce it. Asking it nicely not to had failed
  repeatedly.
- `still_true` in `agent/vision.py` constrains answers to `"yes"`, `"no"` or
  `"not shown"`.

Parsers still keep a fallback (`parse_action` has a regex path) for servers that
ignore `format`.

## 9. Thinking models

Some models, such as Qwen3, can "think": write out reasoning before answering. It
often helps hard problems but costs tokens and time. This project sends
`"think": False`.

A trap found here: `qwen3-vl:8b` ignores that request. It answered correctly but put
every answer in a separate `thinking` field and left `response` empty, so the agent
read every answer as blank. `ollama.generate` now reads an answer from `thinking`
when `response` is empty, and raises a clear error if the model ran out of tokens
while still thinking.

**Lesson:** changing a model is an engineering change, not a config tweak. That is
what `scripts/check_models.py` exists for (chapter 08).

## 10. Talking to Ollama

**Ollama** runs models locally and serves them over HTTP on port 11434. Here it runs
on another machine on the LAN (`HOST` in `.env`).

A complete call, by hand:

```bash
curl http://wdesktop:11434/api/generate -d '{
  "model": "qwen3:8b",
  "prompt": "Reply with the word ok.",
  "stream": false,
  "think": false,
  "options": {"num_predict": 5, "temperature": 0, "num_ctx": 4096}
}'
```

The reply includes `response` (the text), `prompt_eval_count` (prompt tokens),
`eval_count` (reply tokens), `load_duration` (nanoseconds spent loading the model)
and `done_reason` (`stop` or `length`).

Useful commands on the host:

| Command | Shows |
|---|---|
| `ollama ls` | installed models and file sizes |
| `ollama ps` | loaded models, size in memory, GPU share, context |
| `ollama show qwen3:8b` | a model's architecture, default settings and template |
| `ollama pull <name>` | download a model |

## 11. Local models versus cloud models

| | Local (this project) | Cloud (GPT, Claude, Gemini) |
|---|---|---|
| Privacy | nothing leaves your network | screenshots go to a provider |
| Cost | the GPU you already own | per token |
| Capability | 8B models make many small mistakes | far stronger reasoning |
| Latency | depends on your GPU and memory budget | network plus provider load |

The course uses local models on purpose. A weak planner makes the agent's *engineering*
visible. Most of what you will study (verification, gates, recovery) exists because
an 8B model gets things wrong, and those techniques matter just as much with
stronger models.

---

## Try it

1. Run the `curl` call above with your host, then change `num_predict` to 1 and look
   at `done_reason`.
2. Run `ollama ps` before and after `python scripts/check_models.py --only replies`.
   Which models are loaded, at which context size?
3. Read `generate` in `agent/ollama.py` from top to bottom. Find where the context size
   is chosen, where loading time is separated out, and where an empty `response` is handled.
4. Read `is_true` in `agent/vision.py`. What happens if the model ignores the schema?

## Check yourself

- Why does a 16-bit 8B model need about 16 GB, and a Q4_K_M one about 5 GB?
- What is in the KV cache, why does it make generation faster, and why does a bigger
  `num_ctx` cost memory even if prompts are short?
- The agent got much slower after raising the planner's context from 4096 to 8192.
  Nothing errored. What happened, and which two tools would show it?
- Why is a repeated screenshot about four times cheaper than a new one?
- How does a JSON Schema make an LLM's reply reliable, and how does this project also
  use it to *forbid* an action?
