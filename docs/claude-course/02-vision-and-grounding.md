# Module 2 — Vision-language models & the grounding problem

**Prereqs:** Module 1 (tokens, inference, structured output, temperature).

## A VLM is an LLM with a second input channel

Everything from Module 1 still applies — next-token prediction, sampling,
schema-constrained decoding. A vision-language model just accepts an image
alongside text: the image is chopped into patches, each patch turned into a
vector (an *embedding* — a learned numeric representation), and those vectors
are fed into the model as extra tokens, interleaved with the text prompt.
From there it's the same machinery: attend over everything in context,
predict the next token. `MAI-UI-8B` is such a model, specifically tuned on
GUI screenshots rather than general photos.

`agent/ollama.py`'s `generate(image=...)` is the only place cuse crosses this
boundary — it base64-encodes the image and adds it to the request payload.
Nothing above that line needs to know how patch embeddings work.

## `agent/vision.py`: five narrow questions, not one open-ended one

Every VLM call in cuse asks something specific and schema-constrained, never
"tell me about this screenshot in general":

| Function | Asks | Returns | Temp | Schema |
|---|---|---|---|---|
| `describe(img)` | "what's on screen, in 3 lines" | free text | 0.0 | none |
| `ask(img, question)` | one specific question | free text | 0.0 | none |
| `is_true(img, claim)` | "is this true right now?" | bool | 0.0 | `{"answer": bool}` |
| `still_true(img, claims)` | N claims at once | `yes/no/not shown` per claim | 0.0 | array of enums |
| `locate(img, description)` | "where is X?" | `(x, y)` | 0.0 | none (regex-parsed) |
| `pick_mark(img, listing, description)` | "which numbered box is X?" | an index | 0.0 | `{"index": int}` |

`still_true` is worth noting for its third answer: `"not shown"`, distinct
from both yes and no. It exists because doubt must never *undo* a step — on
page 3 of a form, page 1's fields genuinely aren't visible, and that's not
evidence they're wrong. Collapsing "I can't tell" into "no" would make the
agent redo work it already finished correctly.

`is_true`'s docstring records exactly why it's schema-constrained rather than
matched with `raw.startswith("yes")`: a model answering *"Based on the
screenshot, yes"* — correct, just phrased differently — would read as "no,"
and *"wrong here is total, because every outcome then goes unconfirmed."* Same
mechanism as Module 1's barred-verb example, applied to perception instead of
action.

## Why grounding is hard: it's regression, and an 8B model is bad at it

`locate()` asks the model to output raw pixel coordinates. That's a
**regression problem** — predicting a continuous number — and it's exactly
the kind of task small vision models are weak at: close is easy, *exact* is
not, and a UI click needs to land inside a ~20px button, not "near" it.

cuse's answer isn't a better model. It's **turning the regression problem
into a classification problem it doesn't have to be good at**: enumerate the
*real* controls on screen (from the OS, not guessed), number them, and ask
the model to pick a number. Choosing 1 of 40 labeled options is a much easier
question than predicting two continuous coordinates, and — crucially — the
coordinates that come back are **exact**, because they came from the OS, not
from the model at all.

```
regression: "where is the search box?"  →  (x=512.3, y=88.7)   ← model must be precise
classification: "which of these 40 numbered boxes is the search box?"  →  12
                                                                   ↑ OS supplies the exact box
```

This reframing — the general pattern, not the cuse-specific implementation —
is called **set-of-marks** grounding, and it's a technique you'll see in
other GUI/vision agents too, not just here.

## `agent/marks.py`: where the numbers come from

`enumerate_elements()` walks the foreground window through **Windows UI
Automation** (a Win32 accessibility API — every real desktop app exposes a
tree of its controls through it, originally built for screen readers), keeps
only clickable control types (`CLICKABLE` — buttons, edit fields, checkboxes,
links, list items...), and returns them as `Element` objects carrying a real
bounding rectangle. `annotate()` draws a numbered box over each on the actual
screenshot; `vision.pick_mark()` shows the model that annotated image plus a
text listing and asks for one index.

Three config constants that exist only because someone measured a failure,
not because they're sensible defaults:

| Constant | Value | The failure it fixes |
|---|---|---|
| `MARK_LIMIT` | 80 | A Google results page has ~98 controls; pagination sits around rank 55. At a limit of 45, "Next" was truncated out of the list and the agent could never reach page 2. |
| `MARK_MAX_DEPTH` | 25 | Google's search box is a `ComboBox` at UIA tree depth ~20. At depth 14, the walk never reached it. |
| `MARK_MIN_SIZE` | 12px | Drops zero-area and off-screen elements from the list before they ever reach the model. |

Both fixes are the same shape: a numeric limit tuned against a *specific
observed miss*, not a guess. That's the empirical culture Module 7 covers in
depth — it starts here.

## The browser-chrome disambiguation problem

A browser window mixes two things in one UIA tree: the *page's own* controls
and the *browser's* controls around it (address bar, tabs, back button).
`describe_elements()` tags every entry `(web page)` or `(browser chrome)`
when both are present, and `vision.pick_mark()`'s prompt spends four
paragraphs disambiguating them — because without it, a small model reliably
confuses a site's own search box with Chrome's address bar (`docs/jev/02-
cuse-today.md` calls this out directly as diagnosable evidence of a deeper
issue: the planner's intent gets flattened into an English phrase, and that
phrase has to be *re-derived* by a second model call that never saw the
planner's original reasoning — translation loss between two separate
decisions. Module 8 covers the architecture that removes this step entirely.)

**Chromium needs a flag.** Chrome and Edge expose *only* their window chrome
through UIA until launched with `--force-renderer-accessibility` — without
it, a full webpage looks like seven window buttons and nothing else. This
single flag is the difference between marks-based grounding working at all
in a browser and falling back to raw pixel guessing on every click.

## The fallback, and when it fires

`primitives.locate_by_marks()` returns `(None, None)` whenever a window
exposes no usable controls (a canvas app, a remote desktop session, an
un-flagged Chromium window whose page content is opaque). The caller then
falls back to `vision.locate()` — the regression path this whole module
exists to avoid, used only when there's genuinely nothing better available.
`marks.enumerate_elements()` also actively **gives up and returns `[]`** if a
browser window has a document node but nothing clickable inside it: that
state means renderer accessibility is off, and forcing marks anyway would
make the model choose between a close button and an address bar for
something that's actually on the page — worse than not using marks at all.

## Check yourself

1. Why is `still_true`'s third answer (`"not shown"`) necessary, and what
   would break if it only returned `yes`/`no`?
2. `MARK_LIMIT` and `MARK_MAX_DEPTH` were each raised in response to one
   specific, named failure. What's the risk of raising both far higher "just
   to be safe," and where in Module 1 did you already meet the cost of
   sending a model more than it needs?
3. `locate()` and `pick_mark()` solve the same problem (where's this
   thing?) two different ways. Name one situation where `locate()`'s answer
   can be *more* useful despite being less reliable.

## Connects to

Grounding turns the planner's English description of a target into a real
click point. Module 3 covers what decides *what to click* in the first
place — the agent loop itself.

---

Next: **Module 3 — What makes something an agent** (`03-agent-loop.md`).
