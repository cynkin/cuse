# What cuse does today, and the one real gap

## cuse's step, as it actually runs (graph engine)

```
screenshot ──> VLM: describe the screen          (call 1, image)
           ──> VLM: is subgoal N showing?        (call 2, image)
                        │
            planner qwen3: "what next?"          (call 3, text)
                        │
                 "click: the search box"     ←── natural language
                        │
            UIA walk ──> VLM: which numbered     (call 4, image)
                         mark is "the search box"?
                        │
                     pyautogui click
                        │
           ──> VLM: did that work?               (call 5, image)
```

**Three to five model calls per step**, most of them carrying a screenshot, all
sequential, against an 8B model on a LAN box.

JEV's step is **one** request, plus a second only when typing.

## The gap that matters: the natural-language bottleneck

cuse plans and grounds in **two separate calls, with an English phrase between
them**. The planner says `click: the search box`; a different model then has to
work out which of 80 numbered controls that phrase means.

JEV never does this. Its action space *is* the element table, so the decision
"which operation, on which element" is one choice over a closed set. There is no
phrase to lose information in.

Two consequences, and both are already visible in cuse's own source:

**1. The planner can name things that do not exist.** `primitives.locate_by_marks`
has to raise `NotThere` for "nothing on screen matches {description!r}", and
`_dropdown_meant` exists purely to guess what the planner *probably* meant when
it asked to click an option inside a closed dropdown. In JEV's design this is
unrepresentable — an unlisted element has no index to choose.

**2. Grounding has to re-derive intent from a phrase.** Look at the prompt in
`vision.pick_mark`:

> Entries tagged (web page) belong to the website itself. Entries tagged
> (browser chrome) are parts of the browser around it… In particular a search
> box on a website is NOT the browser's 'Address and search bar'.

Four paragraphs of disambiguation, written to fix a real failure. That entire
prompt exists *only because* the planner's intent was flattened into English and
has to be reconstructed. A planner choosing `[12]` directly cannot confuse the
page's search box with the address bar — they are different indices.

This is the finding the experiment should test: **cuse's biggest available win
is not speed, it is deleting the plan→ground translation step.**

## Where cuse is already equal or ahead

Worth being precise, because it narrows what is actually worth borrowing.

| Idea | JEV | cuse today |
| --- | --- | --- |
| Indexed action space | `snapshot.js` over DOM | `marks.py` over UI Automation — **already there** |
| Choose an index, never a selector | yes | yes (`pick_mark`) — **already there** |
| Occlusion check before input | `elementFromPoint` hit-test | `primitives.Covered` — **already there** |
| Adaptive settle | 50–200 ms ceiling | `SETTLE_POLL/GRACE/MAX`, 3.0 s ceiling — present, **12× slower** |
| Freshness guard on the chosen element | per-element `guard()` + page `marker` | foreground-window check only — **weaker** |
| One decision per step | yes | no, 3–5 — **the gap** |
| Plan and ground fused | yes | no — **the gap** |
| Safety / approval / injection handling | none | `RISKY`, `BLOCKED`, `strip_addressed`, approval gate — **cuse ahead** |
| Independent outcome verification | caller's job | subgoal tracking + `still_true` — **cuse ahead** |
| Works outside a browser | no | yes, any Win32 window — **cuse ahead** |
| Runs locally | no, two cloud APIs | yes — **cuse ahead** |

So the borrowing list is short and specific: **fuse plan+ground into one indexed
choice**, **add a per-element freshness guard**, **tighten the settle ceiling**.
Everything else JEV has, cuse either has already or does not want.

## What this predicts

If the natural-language bottleneck is really the main cost, then an arm that
fuses plan+ground should show up as *both* faster (fewer calls, no images) and
more accurate (no misgrounding) — not one or the other. If it shows up as only
faster, the bottleneck was latency, not translation loss, and the grounding
failures live somewhere else.

That is a falsifiable prediction, and the benchmark should settle it.
