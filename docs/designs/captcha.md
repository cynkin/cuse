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
