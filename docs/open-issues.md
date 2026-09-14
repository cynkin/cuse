# Open issues from the harder bench pages

Handoff notes. Work on one issue at a time: fix it, add a test built from the
run that showed it, run `pytest`, commit locally (never push), then re-run only
that task on the live bench — and ask before running it, because a live run
takes over the screen. Graph engine only (`agent/graph.py`); leave
`agent/loop.py`'s `run()` alone except where a helper is shared.

Failure logs and final screenshots are in `runs/bench/<task>-graph-<verdict>.log`
and `.png`. Setup: planner `qwen3:8b` at `PLANNER_CTX` 4096, vision MAI-UI Q6_K at
`VLM_CTX` 8192 (see `agent/config.py` for why only one can have 8192).

## 1. popup — the planner tries Subscribe instead of closing the pop-up

`py .\scripts\bench.py --task popup` — 0/1 on the last run (it passed the run
before, when it clicked "No thanks").

The Email fill is correctly stopped ("did not reach it: something is in front
of it"). The planner then clicks the pop-up's Subscribe button, which the
consent gate refuses (correct), again under new wording, and never tries
"No thanks" or the ×. Both steps are skipped.

Two more runs after the context change (planner 4096, vision 8192), both 0/1:
one clicked Subscribe three times under new wordings, the other never touched
the pop-up at all — it clicked Save twice (the second click skipped the Email
step), then refilled Email into the covered field and looked at "the email
field", which the vision model answered about the pop-up's own box ("empty,
with the placeholder text 'Your email'"). The "something is in front" note is
not enough on its own: the planner does not act on it.

Ideas, cheapest first: after a consent refusal while something is in front, say
in the history that the way past a pop-up is its No thanks / Close / × button;
or, when a click is `Covered`, press Escape once before handing back (many
dialogs close on it — the fixture does not yet, so add that to
`tests/fixtures/popup/index.html` only if real pages do it).

## 2. controls — false "something is in front" on a dropdown and a radio button

`py .\scripts\bench.py --task controls` — passed, but with wasted steps.

`primitives._reached` compares the focused control's rectangle with the target's.
Clicking a native dropdown (`ComboBoxControl`) opens its list and the focus moves
into the list, outside the dropdown's rectangle, so `Covered` is raised although
the click worked. A radio button (`RadioButtonControl`, step [9]) was flagged the
same way once. Likely fix: drop `ComboBoxControl` from `_FOCUSES` (its outcome is
checked by the step check anyway), and check what the focused control is after a
radio click before deciding about radios.

**Fix committed, not yet checked live:** `ComboBoxControl` is out of `_FOCUSES`,
and the focus is checked a second time, 0.3s later, before a click is called
covered. If the radio button is still flagged on a live run, look at what
`auto.GetFocusedControl()` reports right after clicking one.

## 3. cookies — rejecting non-essential cookies is refused as consent

`py .\scripts\bench.py --task cookies` — 0/1.

The planner described the button as "the 'Reject non-essential cookies' button
on the bottom cookie consent banner". The approval step in `graph.approve` runs
`loop.needs_approval` on that description, and `loop.CONSENT` matches the word
"consent", so it is refused before grounding. The control's real name, "Reject
non-essential cookies", would pass the control gate. Likely fix: judge consent
on the quoted label when the description quotes one, or let the words describing
where a control is ("consent banner") not count — the control gate after
grounding already checks the real name.

## 4. wizard — never clicks Next on page 2

`py .\scripts\bench.py --task wizard` — 0/1.

Page 1 went well and Express was chosen on page 2, but the planner then looked
for "Save order", which is on page 3, got "not on screen", and ended up asking
for "the Save or Confirm button" (refused as RISKY). The "not on screen" note
mentions Next, but only once. Ideas: when an outcome step is next and nothing
matches, say it plainly ("this page has a Next button"); or have the look that
follows "not on screen" list the buttons on the page.

## 5. misclick — passes, but reports the saved email as not done

`py .\scripts\bench.py --task misclick` — 1/1, page `Saved: name=Ana, email=Ana@gmail.com`,
yet the report says "COULD NOT DO: The email field contains exactly 'Ana@gmail.com'".

The email was typed at step [2], but the check straight after said no, and the
second look in `graph._saving_early` said no again, so it was skipped. A look at
step [5] saw the email in the field. Worth checking the screenshot the check was
given (the page may still have been redrawing the suggestion list), and whether a
skipped step should be re-checked after the save it came before.

## Also

- The last popup run still counted 10 model loads (3.0s). Check `ollama ps` shows
  both models after a run with the new context sizes; if one keeps being loaded,
  the sizes still do not fit.
- Once 1–5 pass, run all 17 tasks once to check nothing the original ten did has
  changed: `py .\scripts\bench.py` (about 13 minutes).
