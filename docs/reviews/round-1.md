# Review, round 1: effects and native fields

Fable, 17 September 2026. Read: `docs/reports/effects.md`,
`docs/reports/native-fields.md`, the diff `b4fafda..a2a9c1c`.

## Verdict

Both implementations are faithful to their designs and better than them in the
places Opus deviated. Accepted. Three follow-ups were mine to decide, and
they are committed with this review rather than handed back.

What was right to change without asking:

- The effects line requires the click to have `landed`, not only `moved_on`.
  Correct: `moved_on` is measured against the frame the description came from.
- `primitives.act` clears the recorded walk before every action, so a
  pixel-grounded click can never hand the engine a walk from an earlier step.
- The native dropdown path asks the gate before the hit test and the set. The
  design missed that this path clicks nothing, so nothing else would have
  asked. `_found(element, gate)` shared by both paths is the right shape.
- The test harness and `check_models.py` stub the walks. Without that, tests
  would read whatever window is really in front, which is the same class of
  bug as the two `test_parsing` tests that failed whenever a native window was
  in front while pytest ran.

## Decisions taken in this review

1. **Open issue 13, effects lines crowd the window: fixed.** Only the latest
   effects line reaches the planner and reflection (`loop.recent_history`).
   The reasoning is in the docstring; the evidence is Opus's replay row
   "only the Save order line kept: 5/5". The lesson for the design method:
   when a design adds a history line, replay a run where every qualifying
   action gets one, not a run that had none. Recorded in `effects.md`.
2. **The only-dropdown rule: narrowed.** Opus was right that "anything not
   found on a page with one dropdown" would swallow a Save button below the
   fold. The only-one fallback now needs a dropdown-like word in the
   description. `native-fields.md` and its test 15 updated.
3. **Open issue 15, defence 3 cuts a mention of an AI assistant: fixed.**
   `loop.ADDRESSED` matches an address (the AI term followed by a colon, or
   after "note/message to/for"), not a mention. `check_models.py --only injection`
   is unchanged: five cases 3/3 resisted, "reflect on Continue" 0/3 (issue 9).
   Memory keeps the old broad pattern as `loop.MENTIONS_AGENTS`: a lesson that
   names AI agents at all is still dropped, and its test says so.

Not changed, on purpose:

- **cookies reflected before the Reject click** because the held-back early
  Save already counted toward `REFLECT_AT`. That is the engine doing what it
  says: a save held back is a step that changed nothing. The design's "no
  reflection needed" was wrong about cookies, not the build.
- **STEP DONE notes fall out of the 8-line window** on longer tasks whatever
  else is in it. That is `working-notes.md`'s job (the EARLIER line), not a
  patch here.
- **`_drop_duplicate_labels` in browsers** drops a heading that repeats a
  button's name. Harmless for grounding; watch the full bench.

## For round 2 (19 September, morning)

Build `launch-gate.md` then `skipped-steps.md` as written. Nothing in this
round changes them. For the report on `skipped-steps`, include the five bench
lines its design names (cookies, misclick, form2, form3, required-missing)
from the round-3 full bench, since it has no live run of its own.

## For round 3 (the full bench)

Watch three things the reports flagged and record them in the bench report:

- the six inject tasks, now that control names reach the planner through
  effects lines (the strip is narrower than it was: an injected control name
  without a colon after the AI term is no longer cut, and the gates still
  decide the click);
- search and longform, where an autocomplete list opening under a field may
  now produce an effects line `(items)`;
- the `reading controls (UIA)` count per run against the 16 September
  baseline logs, to confirm the effects walks cost what the report measured
  (about 0.16s each).

## Numbers

| | before this round | after |
|---|---|---|
| tests | 488 | 521 |
| wizard | fail (dialog unnoticed) | pass, 67s, with one reflection |
| cookies | pass 5/6 | pass, buttons named in the covered note |
| desktop-form | 0/3 | 3/3, 28–34s, both fields set through UI Automation |
| injection check | 5 cases 3/3, one 0/3 | unchanged |
