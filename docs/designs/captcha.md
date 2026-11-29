# CAPTCHAs and bot checks: solved by the agent when the person turns it on

The owner's decisions of 24 Nov 2026, in two steps:

1. **First step.** cuse may solve CAPTCHAs and bot checks. It is opt-in, and handing the check to
   the person stays the default.
2. **Second step, the same day:**
   - It solves every kind: tick, picture choice, click order, drag and slider, rotate, text.
   - One switch turns it on for every task.
   - It works in the hidden browser and in sub-agents too.
   - It asks the person only for a one-time code, an e-mail or phone verification, a payment, or a
     sign-in that is not saved in the vault.

## What changes, and what is lost

- **Before:** a CAPTCHA was always the person's.
  - In the harness this was a prompt rule: `SYSTEM` rule 7 and `ask_user`'s description.
  - The retired engine had `agent/loop.py` `BLOCKED` and `is_blocked`, which ended the run or
    handed over.
- **Now, with it on:** every agent of the run solves the check itself. This covers the main agent,
  fresh and forked sub-agents, hidden, scheduled and phone-driven runs.
- **Lost when it is on:**
  - the guarantee that cuse never completes a bot check;
  - the first step's limits: visible runs only, the main agent only, no scheduled or remote runs,
    and a per-task tick never remembered.

  The owner asked for each of these. With it off (the default), nothing changes.
- **Unchanged:** `agent/loop.py` `BLOCKED`. It serves the retired engine and the bench's handover
  task.
- **The person's risk,** shown beside the switch: sites use these checks to keep automation out.
  Solving them may break a site's terms, and the site may block the account or the address.

## Turning it on

- **The switch:** Settings › Workspace › Bot checks, "Solve CAPTCHAs and bot checks in every task".
  - It saves at once as `[limits] bot_checks = 1`.
  - Its default is 0 (`config.DEFAULT_LIMITS`).
  - `store.save_settings` accepts 0 and 1.
- **The per-task tick:** "Solve CAPTCHAs and bot checks in this task" on the new-task form. It sends
  `bot_checks: true` (`runs.OPTIONS`) and sets `state["bot_checks_auto"]`. When the switch is on,
  the tick shows checked and greyed, "On for every task".
- **Badges:** the start event records `bot_checks`. The task strip and the technical view show
  "Bot checks on" for a ticked task.
- **Organization lock:** `bot_checks` (bool) in `policy.LOCKS`. An organization file that cannot be
  read locks it off. The lock is the only refusal left (`cuse/bot_checks.py` `may_solve`).
- **Sub-agents:**
  - a fresh child gets `bot_checks_auto` in its seed state (`tools/agents.py` `prepare`);
  - a fork has the parent's first message, line included, in its history;
  - the switch is in the shared config.

## What the model is told

- `SYSTEM` is unchanged, so the cache prefix holds with it on or off.
- When it applies, `Loop.begin` adds `prompts.BOT_CHECKS` to the first user message, and the log
  gets a `bot_checks` event. The line tells the model:
  - to solve every kind itself, naming the kinds;
  - which tools to use;
  - to look again after answering, because a check may have a second round;
  - to ask for a new challenge rather than guess;
  - to ask the person only for a one-time code, an e-mail or phone verification, a payment, or a
    sign-in `browser_sign_in` cannot do;
  - as a last resort, to ask when a check is still unsolved after five fresh challenges;
  - never to use an outside solving service.

## Tools (`cuse/tools/browser_sight.py`)

Both tools are general: they also serve canvas pages, maps and pictures. They know no site and no
kind of check (`no-hardcoding.md`).

- **`browser_look(question)`**
  - It takes a screenshot of the run's tab through CDP, which works headless and includes frames
    from other sites.
  - The vision model (`models.vision`) answers the question.
  - The shot is saved under `<workdir>/.cuse/shots/`.
- **`browser_point(target, action, to)`**
  - `action` is click, double, hover or drag.
  - `target` and `to` are words, which `agent.vision.locate` finds in the shot, or "x,y" in page
    pixels.
  - Device pixels are divided by `devicePixelRatio`.
  - The input is CDP `Input.dispatchMouseEvent`. The browser routes it into frames from other
    sites, and it never moves the person's pointer.
  - Pointer moves follow an eased path with a small sideways wobble, so a slider or a puzzle piece
    that follows the pointer gets every point.
  - It returns the page read afterwards.
  - Its gate facts are the page's (`_page_facts`), as for `browser_scroll`.
- **Desktop windows:** a check in a desktop window uses the existing `screen_click` and `screen_drag`.

## Vision model

`models.vision` may name an Ollama model or a hosted one that reads images (for example
`deepseek:deepseek-flash`). The first usable entry of the role is the one used (`system.vision_choice`);
the role is read on its own, never falling back to the driver.
- **Ollama:** unchanged (`ollama.generate`, `agent.vision.locate`).
- **Hosted:** `browser_look` sends the shot and the question through cuse's own model layer
  (`llm.Model`, one image part plus one text part). `browser_point` with words asks for the target's
  centre as exactly `x,y` in the picture's pixels and states the picture's size in the prompt (width
  capped at `sight.model_width`). The reply is parsed strictly; anything else, or a point outside the
  picture, is refused with a line telling the agent to rephrase or give `x,y`. The point is scaled back
  to the shot, divided by the device-pixel ratio, and goes down the same eased pointer path.
- The picture goes to that one model only, never down a chain to another provider.
- `system.available()` counts a hosted vision model as ready without pinging a host. The desktop
  `look` tool uses the same choice.

## What it does not do

- No paid or outside solving service, and no human-solver farm. Nothing about the check leaves
  the PC except through the driver and vision models the person already uses.
- No change to `vault`, the gate or the provenance rules. A password or code in a check is still
  governed by tick A and the vault.

## Tests

`tests/harness/test_bot_checks.py` covers:
- `may_solve`;
- the lock;
- the switch's default and saving;
- the line in the first message, with the prefix unchanged, for hidden and scheduled runs;
- no line when the feature is off or locked;
- the line's content;
- the drag path;
- "x,y" targets.

No live third-party CAPTCHA is used in tests or the bench. The local `tests/fixtures/captcha/` page
is the optional live check.

## Done when

- The tests and the suite pass.
- The switch and the tick show in the app.
- `CLAUDE.md`, `docs/status/harness.md` and the handoff say the rule changed.
- The work is pushed.

The owner runs any live check on real sites himself.

## Live local check (29 Nov)

The first live run of the local fixtures. Run with `python scripts/captcha_live.py` (one run per page,
`--steps 25`, hidden browser on a seeded profile, the bot-checks tick on through the new CLI flag
`--bot-checks`, which sets `state["bot_checks_auto"]` as the app's tick does). Driver DeepSeek, vision
`deepseek:deepseek-flash`. Pages: `tests/fixtures/captcha/{grid,slider,text}.html`, `?seed=3`, served
from 127.0.0.1. BadPasswordAttempts was 0 before and 0 after (also 0 after my own repro runs).

| page   | status        | title reached            | steps | seconds | cost    |
|--------|---------------|--------------------------|-------|---------|---------|
| grid   | done          | `[cuse] Saved: name=Ada` | 7     | 17      | $0.0020 |
| slider | gave_up       | `[cuse] Check: slider`   | 25    | 377     | $0.0198 |
| text   | out_of_budget | `[cuse] Saved: name=Ada` | 25    | 176     | $0.0144 |

Total $0.036. Sessions: `20261129-232048-230340-0311` (grid), `20261129-232105-890221-a4d2` (slider),
`20261129-232725-951530-caeb` (text).

**Grid: passed.** Read once with `browser_look`, picked the two circle tiles, Verify, name, Save.

**Text: solved, but the run is marked out_of_budget.** The task was done (title `Saved: name=Ada`) on
the 25th step, so the budget ran out in the same step as the finish; the status is the loop's, the page
outcome is a pass. Why it took 25 steps:
- The hosted vision model misreads distorted text and gave a different answer on nearly every look
  (`7RISY`, `7RPSX`, `7RfSX`, `7RISX`, `7RPSY`). The first guess was wrong; the page offered a new
  challenge, which was read right (`4KSHY`) and accepted. The "ask for a new challenge" line in
  `prompts.BOT_CHECKS` worked here.
- Roughly half the `browser_look` calls failed with "the page was busy changing (timed out in 15.0s)".
  Each costs a step and a retry.
- Two steps were wasted on a zoom attempt (`ctrl+plus`, `ctrl+=` are not valid key names for
  `browser_key`), and one on opening the root page.

**Slider: failed.** Two separate causes, both found in the session log and reproduced by hand:
1. **The hosted vision model gave the handle's position wrong.** `browser_look` said the handle was at
   about `x=114, y=210`; in the page it sits at `x 97-153, y 158-206` (centre y=182). The model dragged
   from y=210 to 240, 28 to 58 px below the handle, so nothing was grabbed. A drag from the true centre
   (`125,182` to `520,182`) solves the page (`[cuse] Solved: slider`). The fixture is fine; the tool took
   `x,y` from the look's text answer and the look was off by tens of pixels vertically. The agent never
   corrected it, because every later look also reported "handle at the far left" (true after a failed drag
   too, as the page resets).
2. **A long drag is too slow in the hidden browser, and then times out half done.** In my repro, held
   `Input.dispatchMouseEvent` moves normally take 15-50 ms but stall for about 1.0 s every so often
   (4 stalls in about 20 events). A 400 px drag is 40 moves, and `browser_point` took 26 s for it. Calls
   over 15 s end in `PageChanged` ("busy changing"), which happened for the long drags in the run (seq 27,
   70, 108). When that happens in `browser_point`, the `mouseReleased` is never sent, so the button stays
   down in the page for the next call.

**Causes outside my files, and the fixes I would make** (I did not touch `gate.py`, `loop.py`,
`bot_checks.py` or `browser_sight.py`):
- `browser_sight.browser_point` drag: wrap the press, glide and release in `try/finally` so the release
  is always sent; and bound the glide by time (fewer steps when the events are slow, at least the
  fixed few the design needs) so a drag stays under the 15 s call limit.
- `agent/web/hidden.py` launches Chrome with `--headless=new --disable-gpu` only. The 1 s stalls and the
  15 s `captureScreenshot` timeouts look like background throttling of a tab nobody sees. I would try
  `--disable-renderer-backgrounding --disable-backgrounding-occluded-windows
  --disable-background-timer-throttling`, then repeat this check. Not tested; it is a guess.
- `browser_look`: on a "busy" failure retry the screenshot once inside the tool instead of costing the
  agent a step. When the question asks for a position, say in the tool description that coordinates from
  a hosted model are approximate and should be checked with a `hover` or a small `click` before a drag
  (or ask `browser_point` for the target in words, which asks the model for an `x,y` of the target itself).
- A position taken from the answer to `browser_look` is a weaker route than `browser_point` with the
  target in words; the slider run used the first. Worth one line in `prompts.BOT_CHECKS`.

**What it shows.** Picture choice works end to end with the hosted vision model. Distorted text works
but is slow and unreliable on one reading. A drag-type check does not yet work in the hidden browser,
and the cause is the pointer path and the browser's speed, not the check logic.

Also added: `cuse --bot-checks` (`cuse/cli.py`, test `tests/harness/test_cli_bot_checks.py`).

### After the fixes (29 Nov, 23:49)

Fixes: the hidden browser starts with `--disable-renderer-backgrounding`,
`--disable-backgrounding-occluded-windows`, `--disable-background-timer-throttling` and
`--disable-features=CalculateNativeWinOcclusion` (screenshots went from 15 s timeouts to 0.03 s);
a drag's glide has a 6 s budget and always releases the button; BOT_CHECKS says positions from a
look are approximate. Measured: the first held drag after a page load can still cost about 1 s per
move event (Chrome's input ack waiting on a frame); the budget keeps such a drag inside the call limit.

| page | status | title reached | steps | s | cost |
|---|---|---|---|---|---|
| slider | done | `[cuse] Solved: slider` | 7 | 23 | $0.0026 |
| text | done | `[cuse] Saved: name=Ada` | 18 | 116 | $0.0072 |

BadPasswordAttempts 0 before, 0 after. Open: the slider run solved the check but its last title is
Solved, not Saved: