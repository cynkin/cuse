# 01 · Python foundations

> **Prerequisites:** basic Python: variables, `if`, `for`, functions, lists and
> dicts. If any of those is shaky, do the official Python tutorial's chapters 3–5 first.

This chapter is not a Python course. It covers the handful of features and
libraries this codebase leans on, so that none of them trips you up later. Each
section names what to learn, shows where the project uses it, and says how deep you
need to go.

---

## 1. Modules and packages

`agent/` is a **package**: a folder of modules with an `__init__.py`. Inside it,
modules import each other relatively:

```python
from . import config, loop, primitives, timing, trace, vision   # agent/graph.py
```

The `.` means "this package". Scripts outside it import it by name
(`from agent import graph`), which works because `pip install -e .` made `agent`
importable from anywhere.

**Where:** the top of every file in `agent/`.
**Depth:** know the difference between `import x` and `from x import y`, and what
`pip install -e .` (an editable install) does.

## 2. Dictionaries as messages

Almost everything in this project passes dicts around: the graph's state, the
update each node returns, the JSON sent to Ollama.

```python
return {"verb": verb, "arg": arg, "steps": step + 1, "denied": []}
```

Get fluent with `d.get("key", default)`, `{**a, **b}` (merge: later keys win) and
dict comprehensions.

**Where:** every node in `agent/graph.py`.

## 3. Type hints: `TypedDict`, `Optional`, `Annotated`

```python
class State(TypedDict, total=False):
    current: int
    screen: Optional[str]
    history: Annotated[list[str], operator.add]
```

- `TypedDict` describes the keys a dict should have. Python does not enforce it at
  runtime; it is documentation that editors and LangGraph can read.
- `total=False` means no key is required.
- `Optional[str]` means `str` or `None`.
- `Annotated[list[str], operator.add]` attaches extra information to a type.
  LangGraph reads that extra `operator.add` as "when a node returns this key, add
  it to the old value instead of replacing it" (chapter 05).

**Where:** `State` in `agent/graph.py`.
**Depth:** reading level. Python `typing` docs.

## 4. Exceptions as signals

The code uses custom exceptions to say *why* something did not happen:

```python
class NotThere(Exception): ...   # nothing on screen matches the description
class Covered(Exception): ...    # the click landed on something in front
class Refused(Exception): ...    # a safety gate said no
```

`primitives.click` raises them, and the `act` node in `graph.py` catches each one
and turns it into a note for the planner. The *order* of `except` clauses matters:
`except Exception` catches almost everything, so the specific ones come first. So
does what gets re-raised. `FailSafeException` (you slammed the mouse into a
corner) and LangGraph's `GraphBubbleUp` must never be swallowed.

**Where:** the classes at the top of `agent/primitives.py`; the `try/except` in
`def act(` in `agent/graph.py`.
**Depth:** solid. You will read and write this pattern often.

## 5. Context managers (`with`)

```python
with timing.timed("typing"):
    pyautogui.write(text)
```

A context manager runs setup code before the block and cleanup code after it, even
if the block raises. Here it measures how long the block took. The project writes
its own with `@contextmanager`:

```python
@contextmanager
def timed(kind):
    t0 = time.perf_counter()
    try:
        yield
    finally:
        _seconds[kind] += time.perf_counter() - t0
```

**Where:** `agent/timing.py`; `profile.use()` in `agent/profile.py` (swaps your
details in for a block, then puts them back); the bench's stdout capture.
**Depth:** understand `yield` inside `try/finally`.

## 6. Decorators, briefly

A decorator wraps a function. The two used here:

- `@contextmanager`, above.
- `@functools.lru_cache`, which remembers a function's result for given
  arguments. `loop.might_differ` uses it so the same question to the model gets the
  same answer when LangGraph re-runs a node after an interrupt (chapter 05 explains
  why that matters).

**Depth:** know what a decorator does; you will not need to write one.

## 7. Regular expressions (`re`)

Regexes do a lot of the safety work, because some decisions have to be exact and
cannot be left to a model:

```python
RISKY = re.compile(r"\b(send|submit|delete|remove|confirm|purchase|buy|pay|...)\b", re.I)
```

`\b` is a word boundary, `re.I` ignores case, `(a|b)` means either. `re.search`
finds a match anywhere; `re.match` only at the start.

**Where:** `RISKY`, `CONSENT`, `BLOCKED` at the top of `agent/loop.py`; `RECORD`,
`SAVE`, `BUSY` in `agent/graph.py`; `_SECRET` in `agent/profile.py`.
**Depth:** reading level. Paste any pattern into regex101.com and read its explanation.

## 8. JSON and HTTP with `requests`

The models are called over HTTP. `agent/ollama.py` is the only file that does it:

```python
r = _HTTP.post(f"{config.OLLAMA_URL}/api/generate", json=payload, timeout=...)
data = r.json()
reply = data["response"]
```

`json=payload` turns a dict into a JSON body; `r.json()` turns the reply back into
a dict. `json.dumps` and `json.loads` do the same with strings.

**Depth:** basic. The `requests` quickstart is enough.

## 9. `pathlib`

`Path` objects replace string paths: `config.RUNS_DIR / "bench" / "log.txt"`,
`path.read_text()`, `path.exists()`.

**Where:** `agent/config.py`, `scripts/bench.py`, `agent/trace.py`.

## 10. Pillow (PIL): images

Screenshots are `PIL.Image` objects. Operations used here:

- `img.resize((w, h))` to make images smaller before sending them to a model;
- `img.convert("L")` to greyscale, for cheap change detection;
- `img.crop(box)` to look near where a click happened;
- `ImageChops.difference(a, b)` for a per-pixel difference;
- `ImageDraw` to draw numbered boxes on a screenshot (set-of-marks).

**Where:** `agent/marks.py` (`annotate`), `agent/loop.py` (`fingerprint`,
`changed`, `changed_near`), `agent/ollama.py` (`_encode`).
**Depth:** basic. An image is a grid of pixels with (x, y) coordinates from the
top-left corner.

## 11. pyautogui: the hands

```python
pyautogui.click(x, y)
pyautogui.hotkey("ctrl", "a")
pyautogui.press("delete")
pyautogui.write("Ana", interval=0.02)
pyautogui.scroll(-600)
```

It sends real mouse and keyboard events to whatever window is in front. Two
settings matter: `pyautogui.FAILSAFE = True` stops everything if you move the
pointer into a screen corner, and `pyautogui.PAUSE` is a sleep after every call.

**Where:** only in `agent/primitives.py`. That is deliberate: one file touches the OS.
**Depth:** basic. Read the pyautogui "cheat sheet".

## 12. uiautomation: reading the controls

Windows exposes every window's controls (buttons, text boxes, checkboxes) as a tree,
with each control's type, name and rectangle on screen. This is the same
information screen readers use. The `uiautomation` package reads it:

```python
root = auto.GetForegroundControl()
for child in root.GetChildren():
    child.ControlTypeName   # "EditControl", "ButtonControl", ...
    child.Name              # "Email", "Save changes"
    child.BoundingRectangle # where it is on screen
```

**Where:** `agent/marks.py` (`enumerate_elements`); `agent/primitives.py`
(`_reached`, `active_window`, `bring_back`).
**Depth:** intuition. Chapter 03 explains why this matters so much.

## 13. pytest, fixtures and monkeypatch

Tests are functions named `test_...` with plain `assert`s. Two tools make this
project testable without a GPU or a screen:

- **fixtures**: functions pytest runs before a test and passes in by name. See
  `harness` in `tests/test_graph.py`.
- **`monkeypatch`**: temporarily replaces something for one test and puts it back
  afterwards, e.g. replacing the vision model with a function that returns a fixed
  string:

```python
monkeypatch.setattr(graph.vision, "describe", lambda img: "screen #1")
```

**Depth:** working. Chapter 08 is built on this. Read pytest's "How to use fixtures"
and "How to monkeypatch".

## 14. Environment variables and `.env`

`HOST=wdesktop` in `.env` tells the agent where Ollama runs. `python-dotenv` loads
the file and `os.getenv("HOST", "localhost")` reads it.

**Where:** the top of `agent/config.py`.

---

## Try it

1. In a Python shell, run `from agent import config; print(config.OLLAMA_URL, config.PLANNER, config.VLM)`.
2. Open `agent/timing.py` and follow how `timed`, `add` and `report` share the
   `_seconds` dict.
3. Paste `CONSENT` from `agent/loop.py` into regex101.com and test it against
   "Accept all cookies" and "Reject non-essential cookies". Only one should match. Why?
4. Run one test by name: `pytest tests/test_timing.py -k waiting -vv`.

## Check yourself

- What does `{**state, **update}` do when both have the key `"current"`?
- Why does `act` in `graph.py` list `except primitives.NotThere` before `except Exception`?
- What would go wrong if `pyautogui` calls were scattered across several files?
- What does `monkeypatch` guarantee that assigning `graph.vision.describe = ...` by hand does not?
