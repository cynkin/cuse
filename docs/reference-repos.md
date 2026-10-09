# Ten computer-use repos, and what cuse takes from each

## Where each repo stands

"Analysed" is a rough share of the repo read closely enough to judge, not
of its lines: a README-level reading is about 20-30%, a reading of its code
paths about 50-60%, and a repo measured in cuse's own bench about 80%.

| Repo | Useful? | Included in cuse | Pending features to include | Analysed |
|---|---|---|---|---|
| browser-use | yes | numbered page elements, settle before acting, following new tabs, CDP first (into the person's own Chrome) with extension then UIA fallback, file upload (UPLOAD_FILE, only files the goal names by path), download detection, shadow DOM and same-origin iframes, answer extraction (ANSWER), stars demo, several tabs at once (a plan step goes back to an earlier step's tab), profile values masked for hosted models (sensitive_data) | cross-origin iframes | 60% |
| jev-ultrafast | yes, core | Jev decider, one request per step, freshness guard before clicks, capped settle; godel and flights demos | its capped combobox wait (200 ms) checked against cuse's | 80% |
| typesafe-computer-use | yes, core | advisor hand-off (focus/question) on BLOCKED, p < 0.4 and stalls; its stall rules and screen comparison; row context for repeated labels; the helper seeing the screen (MAI-UI); writer model for text; OCR beside UIA (winocr) for blank regions and nameless buttons | OCR over the whole window, not only blank regions, if runs show text UIA misses there; its Windows adapter | 75% |
| Agent-S | partly | planner plus grounder shape (already cuse's), verified "done", reflection after each input by rule (three moves that changed nothing, the same move three times, the same screen three times → advisor; a typed field that ended empty); web search when stuck in a desktop app | a knowledge base beyond memory.py's per-site lessons, when runs show the need | 50% |
| UI-TARS-desktop | partly | action list, real OS input, hand back to the person; weather and hotel demos | nothing: 2B models measured 23 Sept and rejected (MAI-UI-2B and UI-TARS-2B-SFT, Q6: each failed verifier checks MAI-UI-8B passes; 0.6 s against 0.8 s a call; UI-TARS-2B answers in coordinates, not moves) | 35% |
| cua | yes | cua-driver installed; checklist demo; its route into the everyday Chrome (chrome://inspect), rebuilt in cuse with the person ticking the box and answering Chrome; Computer.open (files and folders the goal names), typed outcomes, a run budget; visual regions as OCR rows; an opened app's window found by its process or app id (docs/cua-deep-dive.md) | nothing more from cua-driver: measured 23 Sept on the WinForms menu fixture, `invoke_menu` took 64 s and its element click 255 s to open a modal dialog (the same UIA stall cuse avoids with real clicks, only moved to its process), and the Notepad save it was for is now WRITE_FILE; CUA-S1: form-filling only; the 4B needs PyTorch with CUDA on the GPU host (it reads option logits, which Ollama does not expose), the nano runs on CPU but only on forms | 45% |
| laya | small | switch `CUSE_DECIDER=laya` | nothing further until a GPU torch build | 80% |
| agent-desktop | ideas only (macOS) | snapshot-stamped refs for desktop controls; outline-first reading of big windows (8 Oct) | error codes with recovery hints | 45% |
| Agent-Reach | yes, for search | a free search (DuckDuckGo) for the stuck-desktop case, details masked | backup lists per capability; a `doctor` check; its page reader | 25% |
| moli | yes | the hidden reader's shape (9 Oct): a page read in a browser no one sees, measured on `scripts/bench_reader.py`; moli itself is used when installed ([reader] browsers) | moli measured against headless Chrome once installed | 30% |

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

- **Missed in the first reading: CUA-S1** (`libs/cua-s1/`). cua's own
  "System 1" models, the same idea as Jev: every (element, action) candidate
  on a screen scored in one forward pass. Checkpoints: `cua-s1-nano-0.1`
  (~855K parameters, text only) and `cua-s1-4b-0.1/0.2` (LoRA on Qwen3.5-4B,
  fits 16 GB beside MAI-UI's smaller builds). MIT code, runs locally. A
  candidate for a free, local decider beside Jev and laya; not yet measured.
  cua's README names no link to Jev: CUA-S1 is its own model, not Jev.

### lahfir/agent-desktop — refs that survive a changed screen

- **What it is:** a Rust CLI (58 commands: snapshot, find, click, type,
  set-value, expand, toggle, press, drag, launch, list-windows, clipboard,
  wait, batch) over the OS accessibility tree, with C bindings for Python.
  **macOS only**; Windows and Linux are on its roadmap.
- **Ideas for cuse, none needing its code:**
  - *Refs carry their snapshot* (`@s8f3k2p9:e1`): an action on a ref from an
    old snapshot is refused rather than landing on whatever moved there.
    cuse's page guard does this in the browser; `native/window.py` does too
    since 8 Oct (`snap` on each control, the last 3 reads kept).
  - *Skeleton traversal:* read the window's outline first and expand only
    the region of interest; it reports 78-96% fewer tokens on dense apps.
    Built 8 Oct: a region outlined once is not walked again until opened,
    and its row names its first and last controls.
  - *Structured errors with a recovery hint* per error code, for the model
    to act on instead of a free-text failure.
  - *Headless-by-default:* accessibility patterns first, focus changes
    blocked unless asked for. cuse avoids Invoke because of the WinForms
    modal stall, so this one is taken only where measured safe.
- **Not adopted as a component** (no Windows). The first two ideas go on
  the desktop list.

### Panniantong/Agent-Reach — web reading and search, routed with backups

- **What it is:** not an agent but a capability layer for one (MIT). It
  installs, health-checks and routes existing free tools so an agent can read
  the web: Jina Reader for any page, Exa for search, yt-dlp for YouTube
  captions, feeds, GitHub through `gh`, and social sites (Reddit, X, Bilibili,
  Xiaohongshu…). Each platform has a first choice and a list of backups tried
  in order; `agent-reach doctor` diagnoses what is broken. Exposed over MCP.
  Windows is not documented (Unix paths, file modes).
- **For cuse:** the "web search" half of Agent-S's knowledge. When a desktop
  run is stuck ("how do I export a PDF in this app?"), a page read through a
  reader service or a search result is text, fed to the advisor as a focus.
  Two ideas without its code: *first choice plus backups* per capability
  (the same shape as cuse's CDP → extension → UIA order), and a *doctor*
  command that checks every backend before a run. **Candidate for the light
  web-search step;** the social-site integrations are out of scope.

### lexmount/moli — a headless browser built for agents

- **What it is:** a browser kernel in Rust, not a Chromium wrapper
  (Apache-2.0/MIT), for Linux, macOS and Windows. V8, DOM, CSS, fetch and
  storage, but layout and pixels only on request. Speaks CDP, WebDriver and
  WebDriver BiDi from one binary; the CLI writes HTML, Markdown, JSON, a
  semantic text tree or PDF. It reports 81.9% success on 1,308 tasks of its
  own benchmark at about 13% of Chrome's peak memory and 15% of its CPU.
- **For cuse:** a fast, invisible reader for goals that only need to *know*
  something ("the number of stars of…"): it runs without taking over the
  screen or the person's browser, and since it speaks CDP, cuse's `Page`
  could drive it with little change. It has no logins and is not a real
  Chrome, so sites with bot checks will differ. **Candidate, to be measured
  on the bench's read-only tasks** before it gets a place in the order.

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

## Desktop apps on Windows

The same seven repos, read again for native apps. browser-use and jev-ultrafast
are browser-only, and Laya is a model, so four have something to say.

| | typesafe-computer-use | Agent-S | UI-TARS-desktop | cua (cua-driver) | cuse |
|---|---|---|---|---|---|
| What it reads | UIA walk (4000 nodes / 0.6 s cap) merged with Windows.Media.Ocr into one list, each item tagged `ax`, `ocr` or `ax+ocr` | S1: pywinauto's UIA tree plus OCR. S2/S3: the screenshot only | the screenshot only | UIA, and window captures; an optional local perception model | UIA walk; OCR, then the vision model, for the regions UIA leaves blank |
| Who chooses | Jev, over the numbered list | a big multimodal LLM writes the action as code; UI-TARS-1.5-7B turns the words into a point | UI-TARS answers with coordinates | the calling agent, over MCP | Jev, over the numbered list |
| How it clicks | UIA Invoke or the legacy default action first; else a real click, cursor read back first | pyautogui at a point | nut.js at a point | UIA pattern first, works on a background window; a point hit-tested through UIA; exact refusals when neither can be proven | Toggle/Select/Expand patterns; otherwise a click posted to the window, or a real click for XAML |
| How it types | SendInput, Unicode events; ValuePattern first when the element takes it, then checks the value | pyautogui | clipboard paste, clipboard restored | UIA value, or keys | ValuePattern where it holds, else keys; long text pasted |
| Beyond the GUI | a writer model for free text and for the final answer | a code agent (Python/Bash) for work faster done as code | — | sandboxed VMs | — |
| Tested on Windows | not tested there, its README says | WindowsAgentArena 50–57 % | yes, as a product | 122/122 rows on WPF, WinUI3, Electron, Tauri, WebView2 | 4/5 desktop fixture tasks (22 Sept) |

### Taken

- **Typing as Unicode `SendInput` events** (typesafe). cuse typed through
  SendKeys' own syntax, and its escape for braces held a control character
  where `\1` was meant, so `{` and `}` were typed wrong. Now the characters
  themselves go, on the desktop and in the extension's tabs.
- **Free text the goal describes** (typesafe's writer, bounded). "Write a
  checklist with milk, eggs and bread, one per line" was left empty, because
  the value was not spelled out as one string. A value may now be the goal's
  own words laid out, in order, adding none; nothing with an `@` or a digit
  counts, so an address or a number is never assembled from loose words.
- **An answer at the end** (typesafe). A goal that asks to know something ends
  with the answer read off the pages the run saw, every number in it checked
  against them.
- **The window in the way is named with its process**, and given one chance to
  go before a click is refused.
- **OCR as a second source** (typesafe's OCR+AX merge, cua's visual regions).
  A region UIA leaves blank is read by Windows.Media.Ocr first, each piece of
  text a row clicked at its centre; a nameless button is labelled by the text
  on it. The vision model reads only regions with no text. The list fixture's
  tree now passes with no vision call (agent/native/ocr.py).

### Not taken, and why

- **Invoke first** (typesafe, cua). cuse measured the cost on WinForms:
  invoking a control that opens a modal dialog stalls *every* UI Automation
  call to that app until the dialog closes (`native/window.py`'s header), and
  a worker thread does not help, since the stall is in the app. The posted
  click, with a real click for XAML, stays.
- **OCR over the whole window** (typesafe). Taken for the blank regions and
  nameless buttons only (agent/native/ocr.py, 24 Sept); merging it into every
  row waits until a run shows text UIA misses outside them.
- **A code path** (Agent-S3). "Save it in a Notepad file" could be one file
  write. `docs/designs/tools-beyond-gui.md` already designs it; it skips what
  the person watches, so it should be the goal's choice, not the agent's.
- **cua-driver as a whole.** The most thoroughly tested Windows layer of the
  seven, and a Windows wheel exists (`cua_driver-0.28.2-py3-none-win_amd64.whl`,
  26.8 MB, PyPI). It would replace `native/window.py`'s hands wholesale, which
  is a bench arm to measure first, not a swap. Needs a yes to download.
- **Pure vision** (UI-TARS, Agent-S2/3). For apps with no tree at all (canvas,
  remote desktop), where cuse's vision fallback already sits.

## The READMEs' demo tasks, run in the person's own Chrome and Notepad

`scripts/demos.py` runs the demos the READMEs show, adapted where they end in
booking or paying (they stop one step short) or in a chart cuse cannot draw:
browser-use's GitHub stars, jev-ultrafast's Gödel article and Zürich→London
flights, typesafe's TechCrunch tickets, UI-TARS's LA hotel and Hangzhou
weather, cuse's own "search for raft consensus", and cua's checklist, in
Notepad instead of Apple Notes. Agent-S's "Close VS Code" is left out: it
would close the person's editor. Nobody answers anything during a run.

- **First batch, 0 of 8.** Chrome's window was minimized, and a minimized
  tab's page has no viewport, so every page read as empty. Fixed: a tab's
  window is restored before it is read. The Notepad run stopped on the
  checklist text, left empty (fixed above), and on the advisor, whose reply
  `deepseek-flash` had spent on reasoning (reasoning is now off).
- **Second batch, 1 of 8.** The GitHub stars run reached the repo and was done
  in 2 s. Every other run met the **lock screen**: the machine had locked, and
  each click was refused as "covered by 'Backstop Window'", which is
  explorer's lock-screen frame. The engine now stops at once with "the screen
  is locked" instead of spending its decisions on clicks that cannot land.
- **Third batch, unlocked: 4 of 8.** Done and right: GitHub stars (answer
  "116k stars", checked against the page), the Gödel article, Hangzhou's
  14-day forecast, the DuckDuckGo search. Not done:
  - *tickets* reached TechCrunch Disrupt's ticket options and chose Buy Now to
    reach the checkout, which the gate refused: money needs a person's yes, and
    nobody was there. That is the design, not a miss.
  - *hotel* left the destination empty, then went round "Show all 20 filters" /
    "Show fewer filters" until it ran out of steps. Fixed: a click is not offered
    again on a page it already led away from, and field text is written by
    DeepSeek ("Los Angeles airport", which passes the goal check).
  - *flights* typed "Zurich" and Google's autocomplete left "Tiruchirappalli";
    the date was left empty. Google Flights is JEV's own tuned demo; not fixed.
  - *checklist* typed milk, eggs and bread on three lines, then clicked File
    twice with nothing it could see. Added: SAVE_FILE, Ctrl+S, for a goal that
    saves in an app. The File menu itself is not understood yet: the screen had
    locked again before it could be looked at.
- **Fourth batch, through the extension: 4 of 8.** Flights passed for the
  first time; raft ended "unsure" on its results page; hotel and checklist ran
  out of steps; tickets stopped at Buy Now as designed. Ollama reloaded its
  models 22 times in the Notepad run: planner and vision model do not fit in
  GPU memory together.
- **Fifth batch, over CDP into the person's own Chrome: 5 of 8,** the best so
  far. Every browser demo took the new first route (`agent/web/everyday.py`,
  the port opened at chrome://inspect). Done and right: stars (2.8 s),
  Gödel, flights (answer quotes British Airways and SWISS fares for 20 Oct),
  weather, raft (3.7 s). Not done: tickets (Buy Now refused, by design);
  hotel clicked "Find properties" six times in a row; checklist pressed
  Ctrl+S seven times with nothing changing. Both loops are what reflection
  now catches: the same move three times in a row goes to the advisor, and
  a Ctrl+S that changes nothing is not offered again on that screen.

## Not done yet

- **The `ext` arm's one miss.** First live run, 23 September, all 24 browser
  tasks: 23 passed, no false claims, median 4.4 s, 4.4 model calls a run (log:
  `runs/ext-bench-1.log`). `captcha` was handed over correctly, but the bench's
  stand-in could not tick the box: that Chrome had not been started with
  `--force-renderer-accessibility`, as the `uia` arm's is. Fixed in the bench;
  that one task has not been re-run. The advisor was asked once in the whole run.
- **A real task in your own Chrome.** The extension is loaded there and the
  advisor is DeepSeek (`deepseek-flash`, the name the API lists; `deepseek-chat`
  missed the cookie banner that `deepseek-flash` named). No goal has been run
  on a real website through it yet; the fixtures are local pages.
- **Frames.** Open shadow roots and same-origin iframes are read and acted on
  (observe.js, `tests/fixtures/frames`), over CDP and the extension alike.
  Cross-origin iframes are not: browser-use reaches them as separate CDP
  targets, which cuse does not attach to yet.
- **Sensitive-data masking** (browser-use's `sensitive_data`): the profile's
  values still reach Jev and the advisor as page text. cuse never types a
  password, so the risk is smaller, but the placeholders idea is not built.
