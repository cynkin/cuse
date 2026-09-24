# trycua/cua, read closely (24 September 2026)

The most-starred of the reference repos, read from a full clone at `912a455`
(E:\ref\cua): the `jev-use` skill and RFC 3931, the Python agent SDK
(`libs/python/agent`), the Computer interface (`libs/python/computer`), the
`gui-automation` skill, `cua-driver` (measured live, 23 Sept) and `cua-s1`.

## What cua is

Four layers, each usable alone:

| Layer | What it is | cuse's counterpart |
|---|---|---|
| **Cua Driver** (Rust, MCP/CLI/SDK) | observe and act on any app: UIA/AX tree with element tokens, screenshots, clicks (background by default, foreground as an explicit escalation), typing, menus, windows, browser over CDP into the person's own profile | `agent/native` (UIA, real input), `agent/web` (CDP, extension, `everyday.py`) |
| **Computer** SDK | one interface over a machine (host, VM, container, cloud): mouse, keys, screenshot, clipboard, **files** (read/write/list/delete), **open(target)**, **launch(app, args)**, **windows** (list, activate, move, size, close), **run_command**, accessibility tree | `surface.py`, `primitives.py`, parts of the engine |
| **Agent** SDK | `ComputerAgent`: one loop per model family (Anthropic, OpenAI, Gemini, UI-TARS 1/2, Qwen3.5, OpenCUA, OmniParser+LLM, "composed grounded" planner+grounder...), **callbacks** around every stage | `engine.py` + `engine_graph.py`, one loop with Jev deciding |
| **jev-use** (recipe + skill) | the loop cuse already is: Driver observes, the client builds a bounded table of complete actions, Jev returns one candidate ID, the client validates, acts once, reobserves, verifies | the engine (View → Jev → gates → one input → observe) |

So the answer to "does cua use Jev + cua-driver": yes, as the `jev-use`
recipe (RFC 3931, accepted 18 Sept 2026). Its example is one fixture form with
hand-written candidates; cuse's engine is the general version of the same idea.

## jev-use's rules, against cuse

| jev-use rule | cuse |
|---|---|
| Jev only picks a supplied candidate ID; never tool names, coordinates, text | same: every option is a row the engine built; values are the engine's |
| Candidates are complete actions, built from a fresh observation | same (View) |
| Reserved `reobserve` and `abstain` candidates | WAIT and BLOCKED play these parts |
| Denied candidates removed before the provider sees them | same: refused/stale rows are `not_offered` with a reason |
| Validate the choice (unknown, stale, capture-mismatched) | `decide.check`, the freshness guard in `act` |
| One capture → at most one action → reobserve | same: one input per decision, then observe |
| Background delivery by default, foreground as escalation | **no**: real OS input on the desktop (issue 36: the UIA stall) |
| Verify an independent postcondition, not the model's word | DONE needs `finished` ≥ 0.5; demos judged by hand; bench by fixture title |
| Outcomes: verified / refuted / unknown / abstained / budget_exhausted | (claimed, why): done / blocked / unsure / out of steps / going round |
| Visual regions (OCR text + icons, `parse_visual_regions`) for what no tree has | OCR rows in the engine's table, MAI-UI for regions with no text (Batch B) |

## What cuse does not have yet, and is worth taking

In order of value for cuse's goal (anything a person does on a PC):

1. **Open and launch as first-class moves** (Computer `open`, `launch`):
   open a file the goal names with its default app, open a folder, start an
   app with arguments. cuse opens apps only from the Start menu by name, and
   cannot "open report.pdf". Cheap, no model.
2. **OCR text regions in the desktop table** (Driver `parse_visual_regions`,
   and typesafe's OCR+AX merge): when UIA leaves a window blank or unnamed,
   winocr's lines become clickable text rows beside the UIA controls, bound
   to the screenshot they came from. Local, 0.3 s a screen (measured).
3. **Window management** (Computer windows, Driver `list_windows` with
   z-order): find the window an app opened by process and z-order instead of
   by "the new top window", bring it back, and close only windows the run
   opened. Feeds issue 36.
4. **Typed outcomes** (`verified/refuted/unknown/abstained/budget_exhausted`)
   in the run's result, and a postcondition check where the goal gives one
   (a file written, a title, a URL), so a claim is never the verdict alone.
5. **Callbacks around the loop** (budget manager, image retention, PII
   anonymisation, trajectory saver): cuse has masking and trajectories; a
   **budget** (seconds and model calls per run, stop cleanly when spent) is
   the one missing.
6. **Background input** (Driver's default) for controls that open no modal:
   issue 36, deferred by the owner.

Not worth taking: the per-model loops (cuse's Jev engine is 20x faster than
its big-model loop was), sandboxes/VMs/fleets (cuse works on the person's own
PC), Lume (macOS), the MCP server and cloud trajectory sharing, CUA-S1 (form
filling only; the 4B needs PyTorch CUDA on the GPU host).

## Build order

Batch A (no live runs needed to build; one live check each):
- OPEN operation: a file or folder path in the goal, opened with its default
  app; `launch` with arguments for an app the goal names with a file.
- Typed outcome on every run, with the postconditions cuse can check itself.
- A run budget (seconds, model calls) as a config value.

Batch A was built 24 Sept (commit f0ba2bb).

Batch B, built 24 Sept:
- OCR text rows in the desktop table (agent/native/ocr.py). A gap region is
  read by winocr first; each piece of text (a line split where words are far
  apart) is a row clicked at its centre, no model asked. A nameless button is
  labelled by the OCR text inside it, from one read of the screen per
  observation. The vision model reads only a region with no text. The list
  fixture's nameless tree now passes on OCR alone. Two things found on the
  way: winocr runs its own event loop, which cannot start inside the
  engine's, so it runs on a thread of its own; and upscaling the image read a
  tree's expand box as part of the label ("@Archive").
- Window finding by process (surface._new_window): the new windows are taken
  top of the z-order first, the expected app's before any other. Expected
  means the exe of the browser started, of a file's default app (Windows'
  association), explorer for a folder, or a Store app's id (AUMID), read from
  each window's process. Another app's new window is taken only after 2 s,
  since a Store app's frame belongs to ApplicationFrameHost.

Batch C (issue 36): background input through cua-driver for controls that
open no modal.
