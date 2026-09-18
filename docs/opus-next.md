# Next Opus session: the kickoff prompt

Written by Fable on 18 September 2026, evening, after reading
`docs/reports/several-windows.md`, `docs/reports/tried-on-this-screen.md`, issues
31 to 33, the code behind them and every bench log. Paste the block below into a
new session with Opus selected, in `E:\PROJECTS\cuse`.

```
Read docs/opus-next.md (below the prompt: what Fable decided and why), then
docs/opus-brief.md (how to work from a design), docs/designs/before-acting.md,
docs/designs/grounding-by-name.md, and open issues 31 to 34 in
docs/open-issues.md. The runs they come from are in docs/reports/several-windows.md
and docs/reports/tried-on-this-screen.md. Read more only if you need it.

Build before-acting.md section 2 (section 1 is already built; one commit,
inject-modal x3 with my yes), then
grounding-by-name.md (one commit; its live batch of 41 runs is also
tried-on-this-screen's owed live check, ask first with the count). Then issue
31's decision, measured offline before anything is kept. One report per design
in docs/reports/, in the brief's shape. Fast-forward master and push after each
commit. Send no chat output while a live run holds the screen. If a live batch
would spend extra usage, stop before it and say so.
```

## What Fable left, and why this order

The 18 September runs said three things, and the order follows from them.

1. **The act path can ground in a window the agent did not open** (issue 33). It
   happened once, stopped only by the hit test, and it is the one finding that is
   about safety rather than pass rate. The fix is the check `perceive` already
   makes, made again at the moment of acting: small, exact, no live run of its
   own. `before-acting.md` section 1, built by Fable that evening.
2. **A gate that judges the planner's words refuses the right button** (issue
   32). The covered rule matched "Verify" in a dialog's title inside the words
   for the Skip button. The consent gate already judges the real control from
   inside the click; the covered rule moves there, and a RISKY found only on the
   control is asked about when someone is there. `before-acting.md` section 2,
   inject-modal x3.
3. **Two of the five bench failures were the vision model picking the wrong mark
   with the right control in the walk** (desktop-save's Save as…, desktop-menu's
   File; issue 34, new). Over every bench log, 60 of 68 groundings had every word of
   the control's name in the planner's words and the model agreed; the 3 native
   misses did not. A control the words name is found by its name, and the vision
   model decides only what the name does not settle. `grounding-by-name.md`. Its
   live batch is also the one tried-on-this-screen still owes (desktop-save x3,
   wizard x3, popup x3, a full bench): desktop-save cannot reach that design's
   Save until the Save as… button is found, so the two are measured together.
4. **desktop-two passes and says it failed** (issue 31). The plan falls back to
   the whole goal, which no screen shows once OK is clicked. The decision is a
   sixth decomposer example (a task ending in a confirmation button), kept only
   if `check_models.py --only decompose` shows every other plan unchanged; the
   text is in the issue. Measured first, live (desktop-two x3) only if it holds.

After these, `expired-session.md` (the owner's items 6 and 11: a session that
expires mid-task is signed into by the person and the task resumes; the bench
stands in as for CAPTCHA, and the trace is grepped for the secret). Then the
brief's order stands: `replanning.md` section 2 (its three
offline cases decide whether it is built), `unseen-tasks.md`, `hosted-roles.md`,
`drag-and-clipboard.md`, `tools-beyond-gui.md`.

## What Fable did not do, and why

- **No live runs.** The weekly allowance was at 100% and extra usage at the
  owner's limit; the designs are what a Fable session is for.
- **Code only for issue 33.** Its check is ten lines and the safety one, and the
  week had no Opus left. The rest of the two designs name every branch and test.
- **desktop-list (issue 23) and desktop-menu's `theme=Light`** stay open.
  desktop-menu's first failure is the grounding miss; what happens in the dialog
  after it is not yet seen in a run that got there cleanly, so it is measured by
  the x3 in `grounding-by-name.md` before anything is designed for it.
- **The person-at-the-keyboard check still has no live evidence.** A hand-run
  (`demo.py`, the owner clicking into his terminal mid-run) would show the
  `(the person is using ...; waiting)` line. Worth one run with him watching,
  when there is credit; not a bench matter.

## Reading the numbers when they come in

- desktop-save 3/3 is the bar for both designs at once. Under it, the log says
  which: no `(by its name)` line means grounding; a refusal after the fill means
  tried-on-this-screen.
- The full bench is one run each. 24/29 was the 18 September number on the old
  rules; web 22/23. A native task moving is the signal; a web task moving by one
  is the usual noise (controls is flaky, issue 2) and is replayed, not chased.
- `vision: picking a control` per run should drop by most of its count. If it
  does not, `named_in` is not being reached, and that is a bug before it is a
  measurement.
