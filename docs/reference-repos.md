# Seven computer-use repos, and what cuse takes from each

Read on 23 September 2026 from shallow clones of each repo's default branch.
The question: cuse passes its browser fixtures over CDP (24/24) but struggles in
the person's everyday browser, where it reads pages through UI Automation, and
every live run there has needed another site-specific fix. What do the
projects that work do instead, and what fits Windows 11, a 16 GB GPU, Jev
credits and DeepSeek credits?

## The one-line answer

Every project that is good at the web reads the **DOM**; every project that is
good everywhere else reads **pixels with a strong grounding model**. None of them
reads web pages through the OS accessibility tree, which is where cuse's live
failures came from (`docs/jev/06-live-runs.md`: depth limits, nameless panes,
text in fragments, values React never saw). So cuse now reads the everyday
browser's DOM through a small extension — no CDP — and keeps UI Automation for
native apps, where it is the best source there is.

The second half of the hard-coding problem is what happens when the decision
model stops. cuse wrote a rule per stuck situation. typesafe-computer-use asks a
writing model for one move and lets the classifier choose again. cuse does that
now too (`agent/advisor.py`).

## The repos

### browser-use/browser-use — the DOM agent, as a whole product

- **Perceive:** CDP only. A DOM + accessibility + layout snapshot, serialised as
  an indexed tree (`[33]<button aria-label=Submit />`), new elements since the
  last step starred, paint order used to drop occluded nodes. Optional
  screenshot with boxes.
- **Decide:** one big LLM call per step (any provider, DeepSeek and Ollama
  included), returning evaluation / memory / next goal and up to several
  actions. A judge model can grade the finished run.
- **Act:** CDP input on the indexed node.
- **Windows / everyday browser:** runs anywhere Chrome does, but only over CDP,
  either launching Chrome or attaching by `cdp_url`.
- **For cuse:** its perception is what `observe.js` already is (both descend from
  the same idea as JEV's snapshot). Its "big LLM every step" loop is the design
  cuse moved away from for speed: cuse's `graph.py` did that and took a median
  62.8 s per task against 2.3 s for the Jev engine. Used whole it would also
  drop cuse's consent, injection and approval gates. **Not adopted; nothing it
  does is missing from the engine.**

### browser-use/jev-ultrafast — the design cuse's engine is built on

Covered in `docs/jev/01-architecture.md`. Indexed action space, speculative
fan-out of typed questions in one Jev request, per-element freshness guard,
bounded settle. Chrome over CDP only. **Already adopted** (the engine, 24/24).

### awlevin/typesafe-computer-use — the closest cousin, and it has a Windows adapter

- **Perceive:** on the desktop, OCR (Windows.Media.Ocr on Windows) merged with
  the accessibility tree into one numbered list of items, each tagged `ocr`,
  `ax` or `ax+ocr`; a duplicate label gets its row ("in the row of 'Coldplay'").
  Dates in text get "(in 27 days)". A separate opt-in browser backend reads the
  DOM over CDP.
- **Decide:** one Jev request with three or four Choices (kind, item, site,
  off-screen control). Options the loop cannot execute are never offered.
- **When Jev stops** (done, none, confidence under 0.4, a stall): a writer model
  (Anthropic, or any OpenAI-compatible endpoint: DeepSeek, Ollama, LM Studio)
  reads the screen and answers `{achieved, answer, focus, question}`. A *focus*
  is one move in the screen's words; it joins Jev's state and Jev decides again.
  A *question* goes to the person. "The writer never picks a click."
- **Stalls** are found generically: a screen signature, three actions in a row
  that changed nothing, or two already tried on this same screen.
- **For cuse:** the hand-off is the missing generic mechanism. cuse's engine
  had grown `recover()`, the dismiss list, NotThere's `onward`, and "ask the
  person what to do". **Adopted as `agent/advisor.py`**, with DeepSeek (which
  it names as a supported writer) or the local planner. Its OCR+AX merge is the
  right idea for native apps UI Automation leaves blank; cuse's
  `native/window.py` already asks the vision model for those regions, so it is
  noted, not ported. Its Windows adapter is marked untested by its author.

### simular-ai/Agent-S (S3) — pure vision, a planner plus a grounding model

- **Perceive:** screenshot only (plus OCR for text spans).
- **Decide:** a generalist multimodal model (GPT-5 recommended) writes one action
  as code — `agent.click("the Save button")` — with a reflection model reading
  the trajectory every step. S3 adds a code agent and best-of-N rollouts.
- **Ground:** a separate model (UI-TARS-1.5-7B recommended) turns the description
  into coordinates. pyautogui acts. Runs on Windows.
- **For cuse:** this is exactly `graph.py`'s shape (planner writes words, a VLM
  grounds them), and cuse measured why it hurts on local hardware: 3–5 model
  calls per step, and the English phrase between planner and grounder loses
  information (`docs/jev/02-cuse-today.md`). Agent S gets its 72% on OSWorld
  with GPT-5; DeepSeek cannot see a screenshot, and qwen3:8b is not GPT-5.
  **Not adopted.** What it shows is that a vision path should be the *fallback*
  for what no tree can read, which is where cuse already uses MAI-UI.

### bytedance/UI-TARS-desktop — one native VLM does everything

- **Perceive and decide:** a screenshot and the history go to UI-TARS (1.5 or 2),
  which answers `Thought: … Action: click(start_box='(x,y)')`. No tree, no
  separate grounding. Operators: nut.js for the desktop (Windows included), a
  Puppeteer browser operator (CDP), ADB.
- **For cuse:** UI-TARS-1.5-7B runs in 16 GB at Q8 and would make a
  browser-agnostic arm — but every step is a multi-second image call, it has no
  notion of consent or injection, and cuse chose MAI-UI after measuring
  (MAI-UI Q4/Q6 10/10 on grounding; qwen3-vl rejected). **Not adopted;** worth a
  bench arm later if a canvas-heavy app becomes a target.

### trycua/cua — infrastructure, and the other way into an everyday Chrome

- **What it is:** sandboxes and VMs (Windows included), a computer server, an
  agent SDK with a loop per model family (UI-TARS, OpenAI CUA, Anthropic,
  OmniParser composed with any LLM, …), and `cua-driver`, a Rust driver for
  native apps that speaks MCP.
- **The part that matters here:** `cua-driver` attaches to a person's
  **existing, logged-in Chrome or Edge profile** on Windows. Chrome 144+ lets a
  running browser enable remote debugging per instance from
  `chrome://inspect/#remote-debugging`; the driver toggles it, proves the
  endpoint belongs to that browser's process, and clicks Chrome's own "Allow
  remote debugging?" prompt under a grant the person gave once. It is CDP, but
  into the everyday browser, with no restart and no second profile. Your Chrome
  is 153, so this route is open.
- **For cuse:** a real alternative to the extension (compared below). Its
  sandboxes are the right answer for unattended runs; not needed for a person
  watching their own machine. **Not adopted, documented.**

### NandhaKishorM/laya — an open-weights Jev

Measured in `docs/jev/07-laya.md`: same request shape, 3 of 24 first operations
agreeing with Jev, `finished` at 0.57 on untouched pages, and 3 s per request
because the playground's torch is a CPU build. The questions are written for
Jev. **Kept as a switch (`CUSE_DECIDER=laya`),** best used as a cheap guard
beside Jev rather than in its place.

## What was built

```
your Chrome / Edge (everyday profile)
  └─ extension/  (MV3: tabs + scripting, no debugger permission)
       offscreen.js  ── ws://127.0.0.1:17891 ──  agent/web/bridge.py
       background.js runs page.js in the tab's isolated world
       page.js = agent/web/page.py's SCRIPTS (observe.js, ACT, settle watch)
                                                  │
                            agent/web/tab.py: Tab — the engine's surface
                              eyes: the DOM, same table as over CDP
                              hands: real clicks and typing (SendInput),
                                     at the control's centre mapped to screen
                                     through Chrome's render-widget window
```

- **The same reader, not a copy of it.** `page.py`'s scripts became one table,
  `SCRIPTS`, that the CDP `Page` evaluates and the extension ships as `page.js`
  (generated; a test fails if it falls behind). Every one of the 25 fixture
  pages reads identically through the extension in a plain Chrome as over CDP
  (`tests/test_tab.py`).
- **No CDP in the agent's path.** The extension has no `debugger` permission, so
  Chrome shows no "is being debugged" bar. Input is real OS input, so the page
  sees trusted events — the reason UI Automation's `ValuePattern` fills were
  invisible to React never arises.
- **Only the extension can connect.** The bridge accepts only the extension's
  pinned origin (its id comes from a public key in the manifest whose private
  key was discarded). A web page can open a socket to localhost but cannot forge
  its Origin (tested). Each browser profile is its own connection.
- **Falls back cleanly.** A page no extension may script (the new tab page,
  settings, the web store) and a browser without the extension are read through
  UI Automation as before. cuse's own CDP Chrome still works.
- **Advisor:** BLOCKED, or DONE refused three times, asks `agent/advisor.py` for
  one move; it becomes `focus` in Jev's state, cleared when the page changes,
  at most `ADVISOR_LIMIT` (3) per run and once per page. A question goes to the
  person only when no move was given. DeepSeek when `DEEPSEEK_API_KEY` is set,
  otherwise the planner on the Ollama host; `CUSE_ADVISOR=off` restores the old
  behaviour.

## Ways to reach the everyday browser, compared

| | Extension bridge (built) | CDP attach to the running profile (cua's way) | UI Automation (cuse before) | Pure vision (UI-TARS / Agent S) |
|---|---|---|---|---|
| What the agent reads | the DOM, `observe.js` | the DOM, `observe.js` | OS accessibility tree | pixels |
| Same table as the 24/24 CDP engine | yes, tested on all 25 fixtures | yes | no: depth, panes, fragments | no table |
| Input | real OS clicks and keys | CDP events (no mouse) | posted messages, SendKeys | real OS clicks and keys |
| Uses CDP | no | yes | no | no |
| One-time setup | load unpacked extension | toggle remote debugging per browser launch | none | a grounding model on the GPU |
| Every run | nothing | Chrome asks "Allow remote debugging?" per new connection | nothing | nothing |
| Person can use the mouse meanwhile | no (paused while they do) | yes | no | no |
| Chrome's own pages (new tab, settings) | falls back to UIA | yes | yes | yes |
| Cost per step | ~2 ms read + one Jev call | same | 20–100 ms read + one Jev call | 2–5 s VLM call |
| Measured on the fixtures | **23/24, 0 false claims, 4.4 s median** (23 Sept); reads 25/25 identical | not built | ~14/24, 3 false claims (22 Sept) | graph.py, 11/12 at 62.8 s median |

The extension wins for the requirement as stated — the everyday browser,
without CDP — and costs one "Load unpacked" per browser. The CDP-attach route
is the one to reach for if a run must go on while the person uses the mouse;
it needs no new perception code (the `Page` class works as it is), only the
attach-and-consent steps cua documents.

## Not done yet

- **The `ext` arm's one miss.** First live run, 23 September, all 24 browser
  tasks: 23 passed, no false claims, median 4.4 s, 4.4 model calls a run (log:
  `runs/ext-bench-1.log`). `captcha` was handed over correctly, but the bench's
  stand-in could not tick the box: that Chrome had not been started with
  `--force-renderer-accessibility`, as the `uia` arm's is. Fixed in the bench;
  that one task has not been re-run. The advisor was asked once in the whole run.
- **Your Chrome.** `chrome://extensions` → Developer mode → Load unpacked →
  `extension/`. For local `file://` pages also switch on "Allow access to file
  URLs" on the extension's details page.
- **DeepSeek.** `DEEPSEEK_API_KEY=` in `.env`. Until then the advisor is the
  local qwen3:8b: 0.5–0.7 s a call, and its moves on three fixture states were
  right once the prompt asked for a verb and a quoted control.
- **Frames.** Like the CDP engine, the extension reads the top frame only.
