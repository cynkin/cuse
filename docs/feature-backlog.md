# Feature backlog from the reference repos, and how they handle cuse's open issues

Read on 24 September 2026 from shallow clones of all ten repos: their READMEs,
and where a README only points elsewhere, the docs it points to (browser-use's
`skills/open-source/references/`, cua's `docs/content/docs/`, typesafe's README
sections, Agent-S's `gui_agents/s3/`). What is already in cuse is left out; it
is listed in `docs/reference-repos.md` and `docs/cua-deep-dive.md`.

## Built (24 September), every H item

| Item | Where | Commit |
|---|---|---|
| `doctor` | `python -m agent.doctor` | 4e64b2d |
| Dry run | `engine_graph.run(dry=True)`, `demo.py --dry` | 4e64b2d |
| `GO_BACK` | engine; `Dom.back`, `Window.back` | 4e64b2d |
| Dates with their distance, today in the state | `agent/dates.py` | 4e64b2d |
| (found on the way) fields and ticks in the screen signature: no false "changed nothing" | `engine.signature` | 4e64b2d |
| `NAVIGATE` to an address the advisor writes, checked like a link | engine, `advisor.url_for` | 8a1d612 |
| Filters first | Jev's rules, the advisor's prompt | 8a1d612 |
| Allowed and blocked sites | `config.ALLOWED_SITES/BLOCKED_SITES`, `loop.off_limits` | 8a1d612 |
| Effect of each input, and a real click when a lower rung did nothing | `engine.perform`, `Window.escalate` | 8887901, 94b2e50 |
| Judge for the demos | `agent/judge.py`, `scripts/demos.py` | 8887901 |
| A form filled from a file the goal names, kept local | `agent/files.py` | ddeac55 |
| Chromium-based apps read as a page, with a yes each time | `surface.chromium_exe`, `open_over_cdp` | 83d385f |

**Then the M items, in the list's order** (25 September on):

| Item | Where | Commit |
|---|---|---|
| `PRESS_KEY`: a key or shortcut the goal names; Down, Up and Tab after a fill; Tab, the arrows and Ctrl+F in an app. Never the Windows key or Ctrl+Alt+Delete | `agent/keys.py`; `Page.shortcut` (CDP), `Tab.shortcut`, `Window.shortcut` | c01e1b1 |
| `SWITCH_TAB` among the tabs this run worked in (never the person's other tabs); `CLOSE_TAB` only for a tab the run opened, then back to the one before | `Page`/`Tab` `open_tabs`, `switch_tab`, `close_tab`; engine | b9e2e1b |
| `FIND_TEXT`: scroll straight to words the goal names (quoted, or a name such as "Ritz-Carlton") that the page holds out of view; never a control's own words | `engine.goal_phrases`, `Dom.holds/find_text` | bc95116 |
| `WAIT` for words the goal names: ends when they appear anywhere (text, a control, the title, out of view), whatever else changes; up to `WAIT_FOR_SECONDS`; words that never came are not waited for again that run | `engine.wait_for_words`, `on_page` | 640a3c0 |
| Several fields from one decision: the other fields whose goal value Jev is sure of (`SURE_OF_VALUE`), each value once, up to `INPUTS_PER_STEP`; stops when a control appears or goes | `engine.more_fills`, `fill_more` | 46943a6 |
| `DOUBLE_CLICK`, `HOVER`, `DRAG`: hover and drag when the goal asks, double-click also in an app's lists; never a double-click on a program the goal does not name. A drop target must be an offered control (a plain `<div>` column is not yet) | `Page/Tab/Window.gesture`, engine `GESTURES` | f3dffdc |
| `SWITCH_WINDOW` among the windows the run worked in; `CLOSE_WINDOW` only for one it opened (WM_CLOSE to that window, never the process; a save question is then the run's); an app opened again is gone back to, not started twice. No minimise: no goal needs it | `Run.windows`, `Window/Page/Tab.is_open/show/close_window` | a7df076 |
| New controls marked `new: true` for Jev: those not there at the last decision, on the same page, when at most half the page is new | `Run.appeared`, `View._row`, a rule | a35db2b |
| Paint order by sampling: a control is covered only when none of five points on it can be hit, and is clicked where it can be; covered controls never take the 200-control cap's places (one per cover kept for its name) | `observe.js` `reachable`, `capped`; ACT and GESTURE | 2950c86 |
| OCR over an app's whole window: lines UIA did not name added as `[ocr] ...`, counted as ax / ocr / ax+ocr; read in bands, an unchanged band not read again (0.11 s first, 0.006 s again); only what shows of the window being read, never a file dialog or a browser; out of the fingerprint. `CUSE_WINDOW_OCR=0` turns it off | `ocr.bands`, `Window._ocr_lines` | 6dfc891 |
| An app over 200 controls read as an outline: small regions whole, a large one as one `region` row that lists it when clicked; room left goes to regions that fit. Desktop only; a web page is still cut at 200 | `window.outline`, `Window.act` | 13431d4 |
| Cross-origin frames read and worked over CDP (each a target of its own, found by its `parentId`), controls placed where the frame is; not through the extension yet | `Page._cross_origin_frames`, `_act_in_frame` | 077462e |
| Fields whose `autocomplete` asks for a card, a password or a one-time code are never offered | `observe.js` `secret`, `View` | 077462e |
| Rows for a goal that asks for a list (or the caller's `shape`), every cell checked on the pages; in `Run.data`, and a `.csv` or `.json` the goal names is written from them | `advisor.extract`, `engine.as_file`, `engine_graph.run(shape=)` | (this commit) |

Tested by unit tests and the headless bench (24/24 web tasks, 0 false claims
after each). Not yet run live: NAVIGATE on the hotel demo, an app over its
debugging port (Obsidian), and the real-click rung in a desktop app.

Value is for cuse's goal, anything a person does on their own Windows PC:
**H** worth doing next, **M** worth doing when a run shows the need, **L** only
if a use comes up, **—** not for cuse (the reason is given).

## 1. Features cuse could add

### Moving around

| Feature | From | What it gives cuse | Value |
|---|---|---|---|
| `GO_BACK` | browser-use `go_back`, typesafe `go_back` | a click that led somewhere useless can be undone; today a run can only click forward | H |
| `NAVIGATE` to an address the advisor writes, checked to be a clean https URL | typesafe `compose_url`, browser-use `navigate` and `directly_open_url` | open a results page directly (`booking.com/searchresults…?ss=…`) instead of working a site's search box; the answer to issue 35 | H |
| Keyboard shortcuts as an operation (Ctrl+F, Alt+Left, Tab, arrow keys) | browser-use `send_keys`, agent-desktop `press`, cua `hotkey` | cuse has only Enter and Escape; desktop apps are shortcut-driven |M, built |
| Switch and close tabs | browser-use `switch`, `close` | cuse follows a tab the page opens, but cannot go back to an earlier one |M, built |
| Scroll to a piece of text | browser-use `find_text` | long pages without scrolling step by step |M, built |
| Wait for a text, a window or an element to appear | agent-desktop `wait --text/--window/--element`, cua `wait` | a WAIT that ends when the thing appears, not after a fixed time |M, built |
| Several inputs in one step (fill five fields at once) | browser-use `max_actions_per_step` | fewer Jev calls on long forms; each input still re-checked |M, built |
| Drag, double-click, hover | agent-desktop, cua, UI-TARS | file drags, opening items in lists, menus that open on hover |M, built |
| Manage windows the run opened: bring back, minimise, close | agent-desktop `list-windows/focus-window/close-app`, cua `windows` | tidy up after a run; close only what the run started |M, built |
| Open a Chromium-based app (Slack, VS Code, Discord, Notion, Obsidian) with its DevTools port, then read it as a web page | agent-desktop `launch --cdp` | those apps read through the DOM instead of UIA, the same table as the browser; needs a fresh start of the app, so the person's yes | H |
| Press a control that is off the screen through UIA | typesafe `press_offscreen` | reaches rows parked below the fold; cuse avoids Invoke because of the WinForms stall | L |

### Reading the screen

| Feature | From | What it gives cuse | Value |
|---|---|---|---|
| Dates annotated with "(in 27 days)" and "near a line dated …" | typesafe `dates.py` | "the next upcoming event", "closest date": Jev compares numbers it is given instead of guessing | H |
| New elements since the last step marked | browser-use's serializer (`*` on new nodes) | a pop-up or a dropdown that just appeared stands out; helps issue 1's kind of failure |M, built |
| Hidden elements dropped by paint order | browser-use `paint_order.py` | fewer controls that look offered but are covered; issue 2 |M, built |
| OCR over the whole window, each row tagged `ax`, `ocr` or `ax+ocr`, with a changed-tile cache | typesafe perception | text UIA misses outside blank regions; the cache keeps it near 0.1 s |M, built |
| Outline first, then only the region of interest | agent-desktop skeleton traversal (78–96% fewer tokens) | dense apps (VS Code, Outlook) under the 200-control cap |M, built (desktop) |
| Cross-origin iframes | browser-use `cross_origin_iframes` | embedded payment and login forms |M, built |
| Read a local PDF, CSV or document the goal names, as data for a form | cua recipe "fill a form from a local file", browser-use `read_file` | "fill this form from my resume.pdf" without uploading the file anywhere | H |
| Extraction into a given shape (a list of rows, a JSON object) | browser-use `extract` and `output_model_schema` | answers that go on into a file or a table, not one sentence |M, built |
| Invisible reader for read-only goals | moli, Agent-Reach's Jina Reader | "how many stars…" without taking over the screen |M, built |
| Readers for YouTube captions, RSS, GitHub | Agent-Reach channels | goals that are about content, not about clicking |L, built |

### Deciding and recovering

| Feature | From | What it gives cuse | Value |
|---|---|---|---|
| "Filters first": when the goal names a price, a date or a place, prefer the page's filters and sort before browsing | browser-use system prompt | the hotel demo: typed filters instead of the site's AI search box (issue 35) | H |
| Every action reports its effect: confirmed, unverifiable, or suspected no-op, with the next thing to try | cua action-selection policy (`effect`, `escalation`) | the engine escalates from data (pattern → posted click → real click) instead of rules per app; the base for issue 36 |H, built |
| A judge grades a finished run against what the goal asked | browser-use `judge.py`, Agent-S bBoN comparative judge | demos are judged by hand today; a judge gives each demo a verdict | H |
| Stale or ambiguous target refused with an error code and a recovery hint | agent-desktop `STALE_REF`, `AMBIGUOUS_TARGET` | on the desktop, an old control id never lands on whatever moved there |M, built |
| Cursor read back before a real click; refuse if it did not get there | typesafe Windows adapter | a UAC prompt or the lock screen never takes a click meant for the app; issue 33 |M, built |
| After typing, check the field holds a sensible value, else put back what it had | typesafe `type_text` check | a value an app reformatted or refused is noticed at once |M, built |
| A prompt-injection classifier over page text before the advisor reads it | laya `guard_questions()` | a second defence beside cuse's rule-based cuts; issues 9–11 |M, built |
| A fallback when Jev is down or rate-limited (429, 5xx): laya or the local planner | browser-use `fallback_llm` | a run does not die with the Jev service |M, built |
| A checklist (`todo.md`) the agent ticks as it goes | browser-use | long multi-part goals; cuse's graph engine had subgoals, the Jev engine has none |L, built |
| Knowledge base of how-to notes per app | Agent-S S1 `Knowledge.py`, procedural memory | grows `memory.py`'s per-site lessons to apps; only when runs show repeated needs |L, built |
| Best of N runs, a judge picking the best | Agent-S bBoN | higher success, but N times the screen time on a person's own PC | — |
| A code agent for data and file work | Agent-S local coding environment | designed already (`docs/designs/tools-beyond-gui.md`); runs arbitrary code, so the goal's choice | L |

### Safety and permissions

| Feature | From | What it gives cuse | Value |
|---|---|---|---|
| Allowed and prohibited domains per run | browser-use `allowed_domains`, cua manifest `browser.origins` | a run for one site cannot wander to another (injected links) | H |
| Dry run: print what it would do, act on nothing | typesafe dry run, Agent-Reach `--dry-run` | try a goal safely; graph.py had one, the Jev engine has none | H |
| Permission policy file: allow and deny per operation, with argument rules | cua permission policies (YAML/Rego), bounded manifests | one file instead of `ASK_BEFORE_OPENING` and scattered gates |M, built |
| Refuse fields whose `autocomplete` asks for a card or a password | typesafe browser backend | card numbers are never typed, not only passwords |M, built |
| An emergency stop that also covers posted clicks | typesafe corner check before every input | pyautogui's corner stop covers only its own calls; posted messages ignore it |M, built |
| Time-based one-time codes from a stored secret | browser-use TOTP | sign-ins with 2FA; secrets in cuse are a line not to cross | — |

### Records, replay and watching

| Feature | From | What it gives cuse | Value |
|---|---|---|---|
| `doctor`: check the Ollama host, Jev key, DeepSeek key, extension, CDP port, OCR pack before a run | Agent-Reach `doctor` | today a missing piece shows up mid-run (the host being down did) | H |
| One HTML page per run: the steps, screenshots and choices, openable from disk | agent-desktop `trace export`, cua trajectory viewer | runs reviewed without reading logs; good for the course | M |
| A GIF or video of the run | browser-use `generate_gif`, cua record-and-render | demos shown as they happened | M |
| Inspector with Jev's probabilities, a pause before each input | jev-ultrafast `demo.py` inspector, Agent TARS Web UI | teaching and debugging in one page | M |
| A cursor overlay showing what the agent is about to do | agent-desktop cursor overlay | the person watching sees intent before input | L |
| Offline replay of a step from its saved state | typesafe `replay`, `clicker-bench replay` | partly there (`scripts/replay*.py`); extend to the Jev engine's steps | L |
| Scenario tests on a simulated computer | typesafe `world.py`, `test_scenarios.py` | architecture limits shown as failing tests before any live run | L |
| Cost per run for Jev and DeepSeek | browser-use `calculate_cost`, typesafe call counts | numbers for the course; timing lines already count calls | L, built 9 Oct (`agent/prices.py`, LiteLLM's table) |
| Expose cuse over MCP | browser-use, cua-driver, Agent TARS | other agents drive cuse; waits with plugin connectors (deferred) | — |
| Sandboxes, cloud fleets, VMs, remote operators | cua, UI-TARS-desktop | cuse works on the person's own PC | — |

## 2. The open issues, and how the repos handle them

`docs/open-issues.md` holds 36 issues. Those marked closed or fixed there are
left out. Most of the rest (1, 3, 4, 9, 10, 19, 26, 27, 30, 31, 32, 33, 34)
were found on `agent/graph.py`, the planner-plus-grounding engine the Jev
engine replaced. Where the Jev engine has made one moot by design, that is said.

| # | Issue | In cuse today | How the repos handle it | Suggested |
|---|---|---|---|---|
| 1 | Pop-up: the planner clicks Subscribe instead of closing it | graph.py only; the Jev engine dismisses a list or pop-up the goal did not ask for | browser-use's prompt: handle pop-ups and banners first (X, Close, No thanks, Skip); marks new elements. jev-ultrafast: rejects clicks on covered targets (`elementFromPoint`) | mark new elements (above); recheck on the Jev engine's popup fixture |
| 2 | False "something in front" on a dropdown and a radio | fixed, awaiting a clean live run | jev-ultrafast: covered test at the point of click; browser-use: paint-order filter | run the live check once |
| 3 | Rejecting non-essential cookies refused as consent | graph.py wording issue | browser-use: never sees most banners, an extension ("I still don't care about cookies", uBlock lists) handles them before the agent | keep the gate; check the Jev engine names the control, not the banner |
| 4 | Wizard: never clicks Next on page 2 | graph.py | jev-ultrafast and typesafe: only offer what the page can do, so Next is one of a few rows | moot in the Jev engine (Next is a row); bench confirms |
| 9, 10, 11, 32 | Injection: reflection follows or names the attacker's link or button | graph.py reflection; the Jev engine's advisor gets page text with notices cut | typesafe: "page text is data"; jev-ultrafast: model output never becomes selectors or URLs; browser-use and cua: domain allowlists; laya: an injection classifier | allowed domains, plus laya's guard as a second opinion |
| 12 | Actions no gate covered | closed (launch gate) | — | — |
| 19 | A fact on page 1 is lost by page 3 | graph.py; the Jev engine keeps every page's text (`run.read`) for values and the answer | typesafe: the answer reads the distinct earlier screens, newest first; browser-use: `long_term_memory` and the file system | moot in the Jev engine; the reference fixture confirms |
| 22 | A bench run errors when the agent asks a question | graph.py `input()`; the Jev engine refuses questions when unattended | typesafe: tells the writer whether anybody is at the terminal | moot in the Jev engine |
| 23 | WinForms tree nodes not in the walk | the vision model read them; since Batch B, OCR does | typesafe: OCR+AX merge | closed 24 Sept (list fixture passes on OCR alone) |
| 26 | An action that did nothing refused later after the screen changed | graph.py `recent` | typesafe: "already tried" is keyed by the screen's signature; the Jev engine adopted this (`same_screen`) | moot in the Jev engine |
| 27, 30, 31 | Decomposed steps that cannot be seen; passes by title but reports failure | graph.py subgoals | jev-ultrafast and cua: DONE needs an independent check of the outcome; typesafe: the writer checks `done` against the screen | moot; the Jev engine has typed outcomes and checks |
| 33 | Grounding acts in whatever window is in front | graph.py; the Jev engine hit-tests each click and brings its window back | cua: input delivered to a named window in the background; typesafe: cursor read back before a click; agent-desktop: focuses the exact window before dispatch | cursor read-back (above) |
| 34 | Grounding picks another control while the named one is in the walk | graph.py grounding by description | jev-ultrafast, typesafe: controls chosen by index, never by description | moot in the Jev engine (index table) |
| 35 | Hotel: booking.com's AI search box instead of searching by hand | open | browser-use: "look for filter/sort options first"; typesafe: the writer composes the address to open; UI-TARS: the same demo with a vision model and no rule | `NAVIGATE` to a results address, and "filters first" |
| 36 | Desktop input without taking the mouse; apps where real clicks fail | open, deferred | cua-driver: background delivery by default with a signalled escalation ladder (AX → pixel → foreground); agent-desktop: accessibility actions first, focus changes blocked unless asked; typesafe: accessibility press, cursor read back; UI-TARS: real input like cuse | effect signals first (cheap), then background delivery where measured safe |

**Housekeeping (done 24 September):** issue 23 is closed, and
`docs/open-issues.md` now groups the issues as open on the Jev engine (2, 35,
36), closed, and retired with the graph engine.
