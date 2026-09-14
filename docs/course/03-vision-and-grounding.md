# 03 · Seeing the screen: vision models and grounding

> **Prerequisites:** chapter 02; chapter 01 on Pillow, pyautogui and uiautomation.
> **Intuition only:** image coordinates (origin top-left, x to the right, y downwards);
> what an accessibility tree is (open Chrome DevTools → Elements → Accessibility pane
> on any page and look).

An agent that uses a computer has to answer two questions all the time: **what is on
the screen?** and **where exactly is the thing I want?** The first is perception. The
second, turning "the Save button" into the pixel (843, 512), is called
**grounding**, and it is the hardest part of computer use.

---

## 1. Vision-language models (VLMs)

A VLM takes an image and text and replies with text. The image is cut into patches,
each turned into tokens, so an image is a long prompt. At 1600×1000 pixels it is about
1,600 tokens. Smaller images mean fewer tokens and faster calls, but blurrier text.

This project's VLM is **MAI-UI-8B**, a model trained on graphical interfaces. It is
asked six kinds of question, all in `agent/vision.py`:

| Function | Question | Reply |
|---|---|---|
| `describe(img)` | "Describe this screen in 3 short lines" | prose, given to the planner |
| `ask(img, question)` | the planner's `look:` question | prose |
| `is_true(img, claim)` | "Is this true right now: …?" | `{"answer": true/false}` |
| `still_true(img, claims)` | the same, for several claims at once | `"yes"`/`"no"`/`"not shown"` each |
| `pick_mark(marked, listing, description)` | "Which numbered control is …?" | `{"index": n}`, 0 = none |
| `locate(img, description)` | "Where is …?" | an (x, y) point, the fallback |

## 2. Getting a screenshot to the model

```
primitives.screenshot()         full-resolution grab, e.g. 3200×2000
   -> ollama._encode(img)       shrink to MAX_IMAGE_WIDTH (1600), JPEG quality 85, base64
   -> ollama.generate(..., image=img)
```

Settings that trade speed against accuracy, all in `agent/config.py`:
`MAX_IMAGE_WIDTH`, `IMAGE_FORMAT`, `IMAGE_QUALITY`. Measure payload sizes with
`python scripts/payload.py`. A narrower image measured 0.51 s per call against 0.78 s,
but shrinks the text the model has to read. That trade-off is on the roadmap, and
must be measured before it changes.

## 3. The grounding problem

The planner writes an action like `click: the Save changes button`. The mouse needs
coordinates. Two ways to get them:

### Strategy A: ask for pixels (pixel regression)

`vision.locate` asks the model to output a point directly. MAI-UI answers on a
0–1000 grid, which the code scales to the image. Models are mediocre at this. It is
a regression problem: a few pixels off is a missed click, and nothing tells you it
happened.

### Strategy B: set-of-marks (classification)

Do not ask where. Ask **which**:

1. **Enumerate the real controls.** Windows UI Automation (UIA) lists every
   control in the front window with its type, name and rectangle
   (`marks.enumerate_elements`).
2. **Draw numbered boxes** on the screenshot (`marks.annotate`).
3. **List them in text** (`marks.describe_elements`):
   ```
   1. Name  [Edit]  (web page)
   2. Email  [Edit]  (web page)
   3. Save changes  [Button]  (web page)
   4. Address and search bar  [Edit]  (browser chrome)
   ```
4. **Ask the model for a number** (`vision.pick_mark`). Choosing from a list is a
   classification problem, which models are much better at.
5. **Click the centre of the chosen control's rectangle.** The coordinates come from
   the operating system, not the model, so they are exact.

The chosen control also comes back with its *real* name and type. That matters for
safety: the consent gate judges the control actually found, not the words the
planner used (chapter 07).

**Where:** `locate_by_marks` and `_click` in `agent/primitives.py` tie it together;
`config.GROUNDING = "marks"` selects it; `MARK_LIMIT = 80` caps the list.

### UI Automation, and the Chrome flag

UIA is Windows' accessibility interface, what screen readers use. Chrome only
exposes a web page's contents through it when started with
`--force-renderer-accessibility`. Without the flag, a whole web page is one opaque
element. The bench starts Chrome with it; for your own runs, see the README's
"Chromium needs a flag". Check what UIA sees with:

```bash
python scripts/ground.py --marks-only       # saves runs/pred.png with the boxes drawn
```

## 4. When grounding goes wrong, and how the code notices

Each failure below happened on a live run. Each has a specific signal and a specific
response.

| What happened | Signal | Where | Response |
|---|---|---|---|
| The field was below the fold, so the model picked nothing | `pick_mark` returns 0 while controls exist | `locate_by_marks` raises `NotThere` | scroll down and look again; or, if the page has a Next button, say to click it |
| A predicted pixel landed in the wrong field | (none; this is why pixels are only a fallback) | `locate_by_marks` | pixels used only when a window has no readable controls |
| A pop-up or cookie backdrop was in front of the field | after clicking a text box, keyboard focus is not inside it | `_reached` / `_click` raises `Covered` | type nothing; tell the planner something is in front |
| A native date field typed into the wrong segment | the date stays empty | `fill` clicks a date near its left edge | `DATE_LIKE` regex decides |
| The planner used `select` on radio buttons | grounding found a `RadioButtonControl` | `select` | click the named option instead |

The focus check is worth understanding. After clicking a text field, the code asks
UIA which control has keyboard focus. If it is not inside the field's rectangle,
something intercepted the click. It only checks text fields: dropdowns and radio
buttons moved focus in ways that caused false alarms.

## 5. Coordinates: image space and screen space

A screenshot may be scaled relative to the real screen, for instance on a high-DPI
display. `primitives.to_click_space(x, y, img)` converts a point on the image to a
point pyautogui can click. `SCREEN_W` and `SCREEN_H` come from `pyautogui.size()`.
The code keeps the agent's own clicks one pixel in from the screen edges, so it never
triggers the corner fail-safe by accident.

## 6. Cheap perception without a model

Not every question needs a model. `agent/loop.py` has four pixel tools:

- `fingerprint(img)`: a 160×90 greyscale thumbnail, as bytes. Small enough to keep
  in the graph's state.
- `differs(a, b)`: compares two fingerprints. "Changed" means more than 0.2% of
  pixels differ by more than 20 grey levels, so a ticking clock does not count.
- `changed(before, after)`: the same test on two full images.
- `changed_near(before, after, point)`: looks at full resolution around the click.
  Shrinking the whole screen erased a text caret, so every click into a text box
  had read as a miss.

They answer "did my action do anything?" and "is the old screen description still
valid?" in milliseconds. The graph also uses them to wait until the screen stops
changing (`_settle` in `agent/graph.py`).

Know their limits: new text in a field can be as few pixels as a clock update, so a
fill is never judged by change detection alone. The step check (`is_true`) reads the
field.

## 7. Verification is perception too

After acting, the agent asks the VLM whether the current step's outcome is now
visible (`is_true`). Some claims are hard for a model:

- **A stale record.** "The form shows that it has been saved" is true of a save made
  *before* the last change. The screen cannot say when, so the engine judges records
  by the order of its own actions (chapter 06).
- **A substitution.** Asked whether "the marketing checkbox is ticked" on a form that
  only has a *newsletter* box, models tend to say yes. This is why consent is decided
  by code, not by the model (chapter 07).

`python scripts/check_models.py --only verifier` tests these claims against real
screenshots kept in `tests/fixtures/screens/`, with correct answers read off by hand.

---

## Try it

1. `python scripts/ground.py --marks-only` with a browser in front (5-second delay),
   then open `runs/pred.png`.
2. `python scripts/ground.py "the Images tab"` on a Google page: which strategy was
   used, and where did it click?
3. Read `enumerate_elements` in `agent/marks.py`: find why page controls are sorted
   before browser chrome, and why controls smaller than `MARK_MIN_SIZE` are dropped.
4. Read `_click` in `agent/primitives.py` from top to bottom and list, in order,
   every way it can end: return, `NotThere`, `Refused`, `Covered`.

## Check yourself

- Why is choosing a numbered box easier for a model than predicting a pixel?
- Where do set-of-marks coordinates come from, and why does that make them trustworthy?
- What does `NotThere` mean, and what two things can the engine do about it?
- How does the code detect that a pop-up swallowed a click, and why only for text fields?
- Why keep a fingerprint in the state instead of the screenshot itself?
