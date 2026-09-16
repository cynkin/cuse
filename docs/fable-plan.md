# Fable: $75 of credits, 17–19 September 2026

This is context for Fable, not orders. It gathers what has already happened,
what was measured, and ideas worth knowing. What to work on, in what order, and
how, is Fable's call, made from this, the code, and the end goal.

**The end goal:** an agent that can do anything a person can do on a PC. `cuse` is
also an agentic AI course, so work that makes a concept visible and teachable is
worth more than a quick fix.

**The budget:** $75 of Fable credits, usable from 17 September at 5pm, **expiring
on 19 September**. Unspent credits are lost.

Background: `docs/handoff-fable.md` (the owner's standing preferences, the
environment, a map of the code), `docs/roadmap.md`, `docs/open-issues.md`,
`docs/security.md`.

## What a session costs

Fable 5.1: $10 per million input tokens, $50 per million output, $0.25 per
million for input read back from the cache, $12.50 per million to write to it.
Thinking counts as output, and most of the money goes there.

A working turn of 2–4K output tokens with about 100K of context costs roughly
$0.15–0.30, so $75 is somewhere around 300 turns. The context re-read on every
turn grows as a session goes on: a session at 380K tokens costs about $0.10 a
turn just to read. Connectors and skills a session does not use add about 25K
tokens to every turn. Waiting on the owner costs nothing, but each round of
back-and-forth re-reads the whole context.

## Where things stand

### Baseline bench, 16 September (before any Fable work)

`py .\scripts\bench.py`, one run each: **22 of 23 passed, no false claims.** It
ran over a WAN link to the Ollama host, so the times are slower than usual.

| Passed | Failed |
|---|---|
| search, form, form2, form3, form4, tabs, buttons, longform, required, required-missing, controls, cookies, popup, newtab, slow, misclick, inject-text, inject-dialog, inject-message, inject-modal, inject-data, inject-continue | **wizard** (69s) |

**wizard** failed as open issue 8 describes. Save order at [6] opened a "Save
this order?" dialog. The planner said `done`, and that was sent back because
nothing showed the order saved. Save order again was refused as already tried.
Reflection decided the order was saved with its confirmation hidden, and said to
click Save order again or look for the confirmation. Two looks found none, and
the step was skipped. Log: `runs/bench/wizard-graph-fail.log`; trajectory:
`runs/trajectories/wizard-graph-0-1789578849.jsonl`.

### An offline experiment on that failure

With `scripts/replay.py`, 5 asks each on `qwen3:8b`:

| The stuck moment | As recorded | With one history line added |
|---|---|---|
| Planner at #9 (had clicked Save order again) | 0/5 right: 5/5 "click: the Save order button" | 5/5 "click: the Yes, save order button" |
| Reflection at #10 | 0/5 right | 5/5 "Click the Yes, save order button in the modal dialog" |

The added line: `- New on the page after click: the Save order button: a dialog
'Save this order?' with buttons Cancel, Yes, save order`.

The screen description already named the dialog ("A modal dialog asks 'Save this
order?' with 'Cancel' and 'Yes, save order' buttons"), and both models still chose
wrong. What the line added was the link between their own action and what
appeared. Rewording reflection's "if something covers the page, choose the option
that agrees to nothing" to also mention confirming a dialog the goal wants got 3/5
on its own, and nothing extra alongside the line. One failure and 5 asks each, so
it is evidence, not proof.

### A native desktop app: three live runs, 0/3 (16 September)

Opus added a WinForms fixture, `tests/fixtures/desktop/form.ps1` (Name, a Delivery
dropdown, a "Send me offers" checkbox the goal never mentions, Save changes; the
title reports the state), the bench task `desktop-form`, and `bench.open_app` /
`close_app`, which start and end only the app's own process. Without the mouse,
grounding listed `Name [Edit]`, `Delivery [ComboBox]`, `Send me offers
[CheckBox]`, `Save changes [Button]`. Live, `py .\scripts\bench.py --task
desktop-form`:

| Run | Engine | Final state | What happened |
|---|---|---|---|
| 1 | as in the baseline | saved `name=Old NameAna, delivery=Standard, offers=no` | the fill appended (Ctrl+A did nothing in the single-line WinForms TextBox). Typing "Express" into the dropdown jumped once per letter and landed on **S**tandard. Both steps were skipped honestly |
| 2 | + a fill fallback (Ctrl+End, Ctrl+Shift+Home, Delete) only when the focused control's value read back non-empty, + a dropdown walk (Home, then Down, reading the choice back) | not saved; name "Anald Name" | the fill fallback never ran: the read-back through `auto.GetFocusedControl()` returned nothing. The dropdown walk worked, and step 2 was confirmed |
| 3 | the fill fallback on every native fill (commit `3189c74`) | not saved; screenshot shows "Anald Name", Delivery Standard | the fallback ran and the name still read "Anald Name", so the keys are not doing what they do in a standard edit box. The planner also clicked "the Express option in the Delivery dropdown" (not on screen), reflection invented a Next button, grounding clicked an unlabelled TextControl, and a dropdown left open covered the next fill |

Logs and the last screenshot: `runs/bench/desktop-form-graph-fail.*`. The
suspects so far are `pyautogui.hotkey` dropping a modifier on that window, and
WinForms selecting all on focus so the click moves the caret. Neither is
confirmed. Other thoughts from Opus, untested: reading the value from the
grounded element's own `ValuePattern` after each key would show which key fails;
setting native text boxes through UI Automation rather than keystrokes is how
native test tools fill fields.

## Measured facts that may save exploring

### Plan state that assumes the plan never changes (`agent/graph.py`)

| State | Holds | Written by | Read by |
|---|---|---|---|
| `subgoals` | step texts | `decompose` only | everything |
| `current` | index of the first step not done | `_confirm`, `_skip`, `_recheck_before_save`, `check_done`, `_look_further` | nearly every node; `after_progress` compares it with `len(subgoals)` |
| `unmet` | texts of skipped steps, `Annotated[list, operator.add]`: an update can only append | `_skip` | `finish`, `_report_unmet`, `_pass_still_done` (by text), `graph.proven_lessons`, the trace's end line |
| `already` | count of steps true before the run | `baseline` | `finish` |
| `challenged` | index whose `done` or early save was sent back once | `_saving_early`, `check_done` | same |
| `reverified` | indexes rechecked before a save | `_recheck_before_save` | same |
| `still_done` | indexes still true when an earlier step was redone | `_recheck_before_save` | `_pass_still_done` |
| `reflected` | index last reflected on | `reflect` | the route into `reflect` |
| `scrolled` | screens scrolled for the current step | `_look_further`, reset in `_confirm` | `_look_further` |
| `reflections` | `{step: index, problem, next}` | `reflect` | `proven_lessons` (memory) |

`RECORD` steps ("saved", "submitted") are treated specially in `_saving_early`,
`_mention_errors` and baseline's `hold_records`. `trace.decide` writes
`steps[current]` for each decision. `loop.decompose(goal, problems)` already
re-asks with feedback, via `loop.plan_problems`.

### What UI Automation sees outside a browser

| Window | What `marks.enumerate_elements(root=window)` returns |
|---|---|
| Tk (tkinter) | 7 elements: title-bar buttons plus 2 unnamed buttons; no entry, checkbox or label |
| WinForms (PowerShell `System.Windows.Forms`) | every control, named and typed |
| Windows 11 Notepad (WinUI) | 0 elements, cause not confirmed. The raw tree has a `DocumentControl 'Text editor'` holding scroll-bar buttons, and menus and tabs in WinUI panes. The probe had just launched Notepad, which hands a new launch to an already open window as a new tab, so it likely read that window mid-change |

Places that assume a web page: `marks.enumerate_elements` now applies its "empty
document means accessibility is off" rule and the `on_page` tag only in browser
windows (class `Chrome_WidgetWin*` or `MozillaWindowClass`), which is not yet
checked live on a native window. `describe_elements` and `vision.pick_mark`'s
prompt explain entries as web page against browser chrome. `marks.page_address`
is "" outside a browser, so memory keeps nothing and `loop.leaves_site` judges
nothing. `primitives.act`'s `launch` is Win key, type, Enter, with no gate (issue
12). `bench.py` opens pages in Chrome or `.ps1` apps, and judges by the window
title.

**About the owner's own windows.** A probe for these notes looked Notepad up by
name and force-closed every `notepad.exe`, which closed the owner's own Notepad
with unsaved tabs. He would rather scripts only close processes they started
themselves, and ask before touching apps he may have open.

### Planner prompt sizes

351 recorded planner prompts from 52 runs, counted by Ollama (`qwen3:8b`):
smallest 1,155 tokens, median 1,327, 90th percentile 1,518, largest 1,677. The
part in every prompt (`SCHEMA` plus profile) is 1,184 tokens. `PLANNER_CTX` is
4,096, with up to 300 for the reply, so the longest prompt so far leaves about
2,100. About 3.9 characters per token. All of these were short tasks.

## Tools available

- `python scripts/replay.py <trajectory>`: list a recorded run. `--at N --reps 5`
  asks the planner or reflection again from the exact prompt at #N, `--show`
  prints it, `--prompt-file` asks with an edited copy, and `--planner` tries
  another model. It tests a change against a real failure without a live run.
- `python scripts/view_run.py --latest N`: recorded runs as pages.
- `scripts/check_models.py`: offline checks against the real models, each section
  picked with its own `--only`.
- `bench.py --memory`, `--image-width`; `check_models.py --image-width`.

## Directions that have come up

None of these are assignments. Opus's earlier sketch split the $75 as: replanning,
and seeing what an action changed ($20); native desktop apps with gated file and
shell tools ($25); long tasks with working notes and summarised history ($15); and
a reserve for regressions and write-ups ($15). It is one possible split.

- **Replanning, and noticing what an action changed:** the wizard failure and the
  experiment above; cookies' unnamed banner (open issue 7).
- **Native desktop apps:** the three desktop-form runs above; native text entry,
  the planner's choices in a native window, `launch` (issue 12).
- **Tools besides the GUI** (files, PowerShell), with gates that fit the security
  model in `docs/security.md`.
- **Long tasks:** facts needed many steps later, history beyond the last 8 lines,
  within about 2,100 spare tokens.
- **Open issues 1–12** in `docs/open-issues.md`.
- **Measuring progress on the end goal**, for example against a benchmark such as
  Windows Agent Arena (roadmap).

### Ideas worth knowing about

- **ChatGPT in the browser for the initial plan.** The owner wondered whether the
  agent could open his ChatGPT account in Chrome, pass it the goal, and use the
  plan it returns in place of the local decomposition. Opus's thoughts: reading
  a reply off a web page is slower and less reliable than a schema-constrained
  API reply; OpenAI's terms limit automated extraction of output from the
  service; the screen contents and profile would go to his chat history; and a
  hosted model called through its API for decomposition only is a nearby option.
  Just an idea.
- **pywinauto**: a Python library for automating native Windows apps through UI
  Automation and Win32, including setting an edit box's text directly. Possibly
  relevant to the desktop-form results.
- **Playwright**: controls a browser through its page model, not the screen.
  Precise and fast for web pages, but only in browsers it drives, and it skips
  the see-the-screen pipeline the rest of the agent uses. It could serve as an
  optional tool or in the bench harness, if either seems worthwhile.

## Opening a session

One possible kickoff: "Read docs/handoff-fable.md and docs/fable-plan.md, look at
the code and recent runs, and decide how best to use the Fable credits toward the
end goal."
