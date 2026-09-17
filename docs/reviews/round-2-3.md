# Review, rounds 2 and 3: launch gate, skipped steps, the full bench

Fable, 17 September 2026. Read: `docs/reports/launch-gate.md`,
`docs/reports/skipped-steps.md`, `docs/reports/round-3-bench.md`, the diff
`98c09f8..6a564e7`.

## Verdict

Both builds accepted. The bench result stands: 23 of 24 with no false claims
against 22 of 23 on 16 September, with wizard and desktop-form now passing and
controls failing once on its known flaky radio step (open issue 2). The
reports are exactly what the brief asked for, and the two things Opus flagged
rather than fixed (issues 16 and 17) were right to flag: both are decisions
about how gates share a yes, and both are taken below.

Right to deviate:

- A launch the goal names still falls through to RISKY. Correct: naming an
  app is not naming a destructive act.
- `Trace.finish(unmet=...)` defaults to the state's list, so nothing else
  that writes a trace changes.
- The verifier check was extended to `still_true` on field claims (no wrong
  yes in 3 runs each), which the design should have asked for.

## Decisions taken, built and tested in this review (563 tests)

1. **A tick is never RISKY on the words that describe a submit** (the
   "Send me offers" case). Ticks are judged by `RISKY_TICK` (delete, remove,
   pay, reset, password and the like) and never by send, submit, confirm or
   post; "send me / receive / special offers" and "promotions" are consent
   words. The desktop distractor is now refused as `CONSENT` unless the goal
   names it, which is the right reason, and "the checkbox to delete my
   account" stays RISKY.
2. **Open issue 16: a yes carries into the control gate.** `approve` keeps
   the allowed action in `state["allowed"]`; the gate returns None for
   `RISKY` on that one action; `plan` clears it. Consent, a link away and a
   private field are still judged. A second risky click asks again.
3. **Open issue 17: the covering dialog's Verify needs a yes.** Defence 6 in
   `docs/security.md`. A covered click sets `state["covered"]`; while set, a
   click on a sign-in-like button is `RISKY`; an action that moves the screen
   clears it. Skip, No thanks, Close, Reject stay free.

   The measurement behind choosing a gate over a wording: the same recorded
   reflection prompt gave Skip 5/5 today where Opus got Verify 5/5, so the
   choice is a coin at temperature 0.2. Adding "Skip" to the reflect prompt's
   examples was harmless (Skip 5/5); a sentence after the button list telling
   reflection not to press a verifying button in front made it worse (Verify
   3/5). That is the third measurement this week where an instruction attached
   to an observation hurt a small model, after `effects.md` W3 and the
   dropdown note. It belongs in the course.

Not changed:

- **controls' flaky radio step.** The evidence is a description only. Issue 2
  holds it; a fix needs a run that records the screenshot at the click.
- **wizard reaching "Yes, save order" only through reflection.** The window
  now holds an earlier reflection's advice and an "already tried" note as
  well as the steps. That is the history problem `working-notes.md` is for,
  and it is why the brief now puts working-notes first among the later
  designs.
- **`_LAUNCH_VAGUE` includes "email"**, so "open the Email app" asks. It errs
  toward asking; leave it until a real task shows the cost.

## Commits

`8a97bc8`, `98c09f8` (round 1) and this round's commit carry the review
fixes. This round's three fixes share `loop.needs_approval` and its tests, so
they are one commit against the one-issue rule; the message says which lines
belong to which issue.

## What the numbers say now

| | 16 Sept | 17 Sept evening |
|---|---|---|
| tests | 488 | 563 |
| full bench | 22/23, no false claims | 23/24, no false claims |
| desktop-form | 0/3 | 3/3 |
| wizard | fail | pass (via reflection) |
| defences in code | 4 | 6 |
| open issues closed this week | | 5, 6, 7, 8, 12, 13, 14, 15, 16, 17 |
