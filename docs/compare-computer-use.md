# Computer use compared: cua-driver and cuse (24 Nov 2026)

How each one sees and operates Windows desktop apps and the browser. Read from source only.
Nothing from the cua repository was built, installed or run.

**Sources and short names used in citations**

- `CD/` = `C:\Users\Lohith\cua\libs\cua-driver\` (shallow clone of trycua/cua, commit 0c4e933,
  workspace version 0.61.2, `CD/rust/Cargo.toml:22`).
- `CW/` = `CD/rust/crates/platform-windows/src/` (the Windows backend).
- `CC/` = `CD/rust/crates/cua-driver-core/src/` (shared core).
- `CB/` = `C:\Users\Lohith\cua\blog\` (Cua's published bench write-up), `CDB/` =
  `C:\Users\Lohith\cua\libs\cua-driver-bench\`.
- `H/` = `C:\Users\Lohith\AppData\Local\hermes\hermes-agent\` (how Hermes uses cua-driver).
- Paths with no prefix are in `E:\PROJECTS\cuse`.

cua-driver is one Rust binary for macOS, Windows and Linux. This file is about its Windows
backend. Its macOS backend is the most mature (private SkyLight calls, `H/tools/computer_use/cua_backend.py:1-4`);
its Linux backend refuses most background input to Chromium/Electron on X11 (`CB/cua-driver-bench.md:105`).

---

## 1. Perception

### cua-driver

- **One call returns tree and picture.** `get_window_state` walks one window's UI Automation
  tree and always returns the tree and a screenshot together, and tells the model to cross-check
  them because "the tree lies on some surfaces" (`CW/tools/get_window_state.rs:304-308`).
- **Tree format.** Compact Markdown by default; each actionable row tagged `[N]`; structured
  `elements` (token, frame, parent, value, actions) on request (`CW/tools/get_window_state.rs:261-270`).
  Display-only text goes in a separate `observations` list with no handle (`:211-243`).
- **Limits.** 250 elements per read by default, depth 25; up to 5,000 with `full_output`
  (`CW/tools/get_window_state.rs:271-276`, `CW/uia/mod.rs:44-46`). The response says when it was cut.
  `query` projects the tree to matching rows plus ancestors (`:297-302`).
- **Fast walk.** One `IUIAutomationCacheRequest` with `TreeScope_Subtree` fetches every property in
  one COM round trip (`CW/tools/get_window_state.rs:317-319`, `CW/uia/mod.rs:357`). A walk has a
  time budget (`CW/tools/get_window_state.rs:507-515`).
- **Diff reads.** `since: <snapshot_id>` returns only added, changed and removed rows
  (`CW/tools/get_window_state.rs:277-284`). The batch tool `run_steps` ends with a diff read by
  default (`CC/batch_tools.rs:276`).
- **MSAA fallback** for LibreOffice/VCL windows where the UIA bulk cache hangs; it also keeps the
  drop-down half of split buttons (`CW/msaa.rs:4-17`).
- **Screenshots.** PrintWindow first; if black (DirectComposition), Windows.Graphics.Capture
  (reads occluded windows), then a WARP device, then a screen-region BitBlt (`CW/capture.rs:4-30`).
  Long edge capped at 1568 px by default on Windows (`CW/tools/impl_.rs:601-608`), Lanczos resize
  (`CC/image_utils.rs:268-300`). `zoom` returns a region at native resolution, at most 500 px wide
  (`CW/tools/zoom.rs:31-37`).
- **No marks, no OCR** in the default driver. `capture_mode: som` is deprecated and ignored
  (`CW/tools/set_config.rs:38`). OCR and icon detection exist only in the optional `cua-perception`
  extension, which is frozen and whose icon detector (OmniParser) is AGPL-3.0 (`CD/README.md:8-25`).
- **Passwords.** An `Edit` that is a password field is marked, and its value is never echoed
  (`CW/tools/get_window_state.rs:107-140`, `CW/uia/mod.rs:957`). The screenshot itself is not
  redacted (no blackout code in the capture path, `CW/capture.rs`).
- **Into model history.** The driver returns an MCP image block; what happens next is the host's
  choice. Hermes puts it in the model's context as a multimodal tool result
  (`H/tools/computer_use/tool.py:714-721`), skips an unchanged frame (`:703-710`), caps the long edge
  at 1456 px and the listed elements at 100 (`H/hermes_cli/config_defaults.py:2534-2549`,
  `H/tools/computer_use/tool.py:579-580`), and keeps vision images in history
  (`H/tools/AGENTS.md:111-117`).
- **Cost of a look (estimate).** A 1568x882 picture is about 1,800 image tokens at the common
  w*h/750 rate, plus a 250-row Markdown tree (several thousand tokens). Every look goes to the
  driving model and, in Hermes, stays in its history.

### cuse

- **Two tool families.** `app_*` reads a window's controls through UI Automation
  (`cuse/tools/app.py:1-18`); `screen_*` works a window by looking at it, for windows whose
  structure says little (`cuse/tools/screen.py:1-19`).
- **Tree walk.** Python `uiautomation` over comtypes, property by property (`agent/native/window.py:41`).
  Limits: depth 14 (30 inside a web document), 200 controls; past 200 an app is read as an outline
  of regions, a region opened when needed (`agent/native/window.py:99-127`). Off-screen controls are
  kept, at most 20 a read and 10 per region (`:105-113`). Ids are stable by runtime id
  (`cuse/tools/app.py:14-16`).
- **Screenshots.** One window by PrintWindow (PW_RENDERFULLCONTENT), so what covers it is not in the
  picture; a screen crop when PrintWindow cannot draw it (`agent/native/sight.py:188-208`,
  `agent/primitives.py:247-259`). Every field the system marks as a password is blacked out before the
  image exists for anyone; if that check fails, no image is sent (`agent/native/sight.py:5-8`,
  `cuse/tools/screen.py:159-167`).
- **OCR.** Windows' own OCR (winocr), about 0.2 s for a screen, no model call
  (`agent/native/ocr.py:1-13`).
- **Numbered marks.** OCR boxes, accessibility boxes and edge/contrast regions merged and numbered,
  at most 60 (`agent/native/sight.py:9-11, 32, 331-380`).
- **Cheapest route first.** Structure, then OCR text, then marks (a vision model answers a number),
  then pointing (`cuse/tools/screen.py:5-11`). An unsure mark with a rival is not acted on
  (`:197, 219-223`).
- **Into model history: no pictures.** The vision model is a separate role, one picture at most
  1280 px wide, answer at most 64 tokens (`cuse/tools/screen.py:32-36, 176-195`). The driving model
  only ever gets text: a listing of at most 40 regions (`:34, 376`). `docs/compare-three.md:221` agrees.
- **Cost of a look.** For the driver: text only. For a sight click: one vision call (one image plus
  a short reply), often to a local model.

**Verdict.** cua-driver's tree read is faster and richer (bulk cache, diff reads, MSAA fallback,
WGC capture). cuse is far cheaper in the driver's context, never puts pixels in history, redacts
passwords in the picture, and can see windows with no tree (OCR, marks), which the free cua-driver
cannot.

---

## 2. Actions

### cua-driver

- **Two modes per call.** `background` (default): UIA patterns or PostMessage, never brings a window
  forward. `foreground`: a brief SetForegroundWindow plus SendInput, the prior window restored
  (`CW/input/delivery.rs:4-23`). The model is told never to pick foreground first
  (`CW/input/delivery.rs:79-96`).
- **Known silent drops are refused, not tried.** A table of window classes (Chromium
  `Chrome_WidgetWin_*`, GTK, VCL) returns `background_unavailable` before sending
  (`CW/input/delivery.rs:98-120`, `CW/input/mouse.rs:392-405`).
- **Click by element** (`element_token` = snapshot id + index): UIA Invoke, no cursor move
  (`CW/tools/click.rs:167-196`). **By pixel**: PostMessage to the deepest child window under the
  point, so the top-level frame does not activate (`CW/input/mouse.rs:4-8, 99-163`). Modifier clicks
  need foreground (`CW/tools/click.rs:394-410`).
- **Typing.** WM_CHAR one character at a time, or ValuePattern for an element
  (`CW/tools/type_text.rs:39-46`); `set_value` also selects native combo options
  (`CW/tools/set_value.rs:33-40`).
- **Keys.** PostMessage WM_KEYDOWN/UP to the top-level window (`CW/tools/press_key.rs:38-44`);
  `hotkey` for chords.
- **Scroll.** WM_VSCROLL/WM_HSCROLL (`CW/tools/scroll.rs:30-36`). **Drag.** Interpolated
  WM_MOUSEMOVE, 20 steps, to the deepest child (`CW/tools/drag.rs:60-66`, `CW/input/mouse.rs:279-290`);
  title-bar drags need the real pointer.
- **Off-screen.** ScrollIntoView over UIA, then the live centre is re-read; still off-screen is a typed
  refusal (`CW/tools/impl_.rs:105-117`).
- **Multi-monitor/DPI.** Per-monitor-v2 DPI per thread (`CW/dpi.rs:25-50`); SendInput uses
  virtual-desktop coordinates, tested for monitors left of or above the primary (`CW/virtualdesk.rs:4-18`).
- **Launch without stealing.** LockSetForegroundWindow during a background launch
  (`CW/input/inject.rs:74-85`).

### cuse

- **The quietest way that works, read back, then louder** (`docs/designs/background-input.md:8-23`):
  the control's own message or pattern in the background; then a pattern with the person's window
  put back ("front kept"); then real input "borrowed" after the person pauses, pointer and front
  window put back (`agent/native/window.py:536-561`).
- **Chosen by trying, never by app or class names** (`docs/designs/background-input.md:25-30`). A
  window that dropped a posted click starts at the pattern for the rest of the run.
- **Per input** (`docs/designs/background-input.md:57-77`): click by pattern or BM_CLICK or a posted
  click; fill by ValuePattern or WM_SETTEXT, read back; keys posted to the focused window; a shortcut
  pressed as the control whose AcceleratorKey it is; right-click as ShowContextMenu; scroll by
  ScrollPattern.
- **Off-screen controls** pressed where they are by their pattern, no scrolling and no pointer
  (`docs/designs/off-screen-press.md:9-25`).
- **Sight clicks** on the person's desktop move the real pointer, read it back, and check the window
  under the point first (`cuse/tools/screen.py:645-650`, `agent/primitives.py:474-490`). On cuse's own
  desktop they are UIA or a posted click (`cuse/tools/screen.py:637-639`, `agent/native/posted.py:36-86`).
- **DPI/monitor.** A point is refused if the window moved, resized or changed monitor scale since the
  look (`agent/native/sight.py:211-228`).

**Verdict.** About equal in reach. cua-driver has more typed paths (MSAA split buttons, drag by
messages, chord routing) and better multi-monitor math. cuse's ladder reads back and climbs on its
own, without a class table, and borrows real input politely instead of failing. cua-driver puts the
foreground decision on the model; cuse makes it itself.

---

## 3. Speed

- **cua-driver.** Chrome's ~5,000-element tree in about 2-3 s with the bulk cache
  (`CW/tools/get_window_state.rs:317-319`). Hermes measured on macOS: a 1,444-node Chrome window
  540 ms to 83 ms, a Finder window 6.9 s to 0.6 s, when capped at 200 elements
  (`H/hermes_cli/config_defaults.py:2540-2549`). An opt-in "fast path" acts on cached targets with
  act-time guards instead of a full read before each action; off by default (`CC/fast_path/mod.rs:4-17`).
  No per-click latency for Windows is published.
- **cua-driver bench (pass rates, not speed).** Windows, Claude Sonnet 5.5, run by Cua: 11 of 40
  full background passes (28%); 26 of 40 completed but 15 disturbed the user; 25 of 25 on the
  single-app background tasks; drag 5 of 5 (`CB/cua-driver-bench.md:61, 87`). macOS 23 of 40 (58%),
  run by Scale (`:61`). `CDB/README.md:116` says raw rows are not published in the repo yet.
- **cuse.** Sight bench: 29 of 30 on its own desktop, 30 of 30 on the person's, median 0.7 s per
  click (`docs/status/harness.md:136-137`). Excel with 413 cells: a read 1.4 s, 0.8 s with outlines
  (`docs/status/features.md:58`). After an action, a settle of up to 2.5 s until two reads agree
  (`cuse/tools/app.py:51-53`).

**Verdict.** cua-driver is faster at reading big trees (one bulk COM call against cuse's per-property
calls). No like-for-like number exists for either.

---

## 4. Robustness

| Point | cua-driver | cuse |
|---|---|---|
| Stale elements | A new snapshot of a window stales the old tokens and lists them (`CW/tools/get_window_state.rs:285-290`) | Each control carries the read it came from; the last 3 reads kept (`agent/native/window.py:124-128`); browser ids checked before input (`cuse/tools/browser.py:10-12`) |
| Re-grounding | Model re-reads; optional act-time guards (`CC/fast_path/mod.rs:11-17`) | A sight click that changed nothing is not repeated blind; the next tries another place (`cuse/tools/screen.py:663-667`) |
| Verify after action | Windows adapter does not watch for window changes after an action (`CC/post_action_wait.rs:19-21`); Hermes takes a capture after each action (`H/tools/computer_use/tool.py:742-760`) | Settle, then report what changed, new windows, new controls and which rung worked (`cuse/tools/app.py:468-495, 633-694`); sight: look, act, look (`cuse/tools/screen.py:468-491`) |
| Dialogs | Chromium permission bubbles outside the window flagged (`CW/tools/get_window_state.rs:325-330`); bench: answering a dialog brought the app forward on Windows (`CB/cua-driver-bench.md:17`) | A modal blocker found and named on read (`agent/native/window.py:674-681`); a dialog at the click point gets nothing and is named (`cuse/tools/screen.py:439-451`) |
| UAC / elevated | UAC is on the secure desktop; credential prompts "not checked yet" (`CC/security_prompt.rs:28-29`). The Windows autostart task runs the daemon **elevated** (RunLevel Highest) so it can read Store apps (`CD/scripts/install.ps1:797-805`) | Refuses on a UAC prompt, a locked screen, or an elevated window; never elevates (`cuse/tools/app.py:370-386`) |
| Canvas / games | Pixel clicks off the screenshot plus `zoom`; OCR/icons only in the AGPL extension | OCR, marks, grounding, and a "drawn window" hint that turns guessing into sight (`cuse/tools/app.py:886-893`) |
| Hangs | Walk time budget; MSAA for VCL | Pattern calls on a thread with a 3 s limit (`agent/native/window.py:134-137`) |

Note: cua-driver claims a medium-integrity process sees ~1 element in Calculator
(`CD/scripts/install.ps1:799-801`). cuse, unelevated, drove Calculator 5 of 5
(`docs/designs/background-input.md:100`). Worth one check before believing either.

**Verdict.** cuse is more robust in the loop (read-back, refusal at the point, no elevation).
cua-driver is more robust at the OS layer (WGC capture, MSAA, typed refusals).

---

## 5. Safety

### cua-driver

- **Permission modes, fixed at launch.** `standard` (no prompts), `bounded` (only what a reviewed
  manifest lists), `unrestricted` (needs `--dangerously-bypass-approvals`) (`CD/README.md:79-91`,
  `CC/authorization.rs:4-9`).
- **What it gates is the tool type, not what a click does.** Desktop input is "routine" in every mode
  (`CC/authorization.rs:484-498`). Attaching to an existing browser profile needs a launch grant
  (`CC/authorization.rs:23-47, 432-447`). Unbounded browser scripts only in unrestricted
  (`:535-549`); shell and network denied (`:685-699`); OS permission prompts never
  (`:587-601`); security prompts refused except in unrestricted (`CC/security_prompt.rs:4-19`).
  A click on "Delete" or "Buy" is not looked at by the driver.
- **Telemetry on by default.** PostHog EU (`CD/rust/crates/cua-driver/src/telemetry.rs:6-10, 28-29`);
  precedence env, then saved setting, then on (`:215-244`); `DO_NOT_TRACK` wins (`:219-224`).
  Content-free by design: fixed event names and buckets, never prompts, arguments, text,
  screenshots, trees, app names, URLs or paths (`:12-15`). Sent: install id, OS family, arch
  (`:2097-2123`), tool name, success, duration bucket, refusal codes, session counts (`:375-425`).
  Hermes turns it off in every child unless the user opts in (`H/hermes_cli/config_defaults.py:2524-2526`).
- **Update check** to GitHub at start of `mcp`/`serve`, opt-out by env or config
  (`CD/rust/crates/cua-driver/src/version_check.rs:3-31`).
- **No isolated desktop on Windows** in the driver (no CreateDesktop/SetThreadDesktop in `CW/`).
  Cua offers VMs and Windows Sandbox separately (`CB/windows-sandbox.md`).
- **Approval boundary is the host's.** Hermes asks per action and per mode, foreground asked
  separately (`H/tools/computer_use/tool.py:382-403`) and hard-blocks log-out/lock keys and some
  shell text (`:41-61`).

### cuse

- **The gate judges consequence.** Purchase, delete, account, install, system, credentials are asked
  or refused whatever tool does them (`cuse/gate.py:41-63, 73-75`). Elevation commands are hard-denied
  (`cuse/gate.py:157-160`). The first sight action in an app is asked in `ask` mode (`cuse/gate.py:57-58,
  1581-1585`); screen tools give the gate the OCR words next to the target (`cuse/tools/screen.py:35, 924-950`).
- **No telemetry.** Images go only to the configured vision role, and not at all with
  `[screen] send = "never"` or a possible password field (`cuse/tools/screen.py:12-13, 159-167`).
  Local-only apps are never read for a hosted model (`cuse/tools/app.py:387-391`).
- **Own desktop.** `[desktop] own = "on"` runs apps on a second Windows desktop; the person keeps
  screen, pointer and keyboard (`cuse/tools/own_desktop.py:1-14`).
- **Person first.** Nothing is sent while the person has the PC or the screen is locked
  (`agent/native/window.py:548-549`); borrowed input waits for a pause.

**Verdict.** cuse is safer for the person's own PC: consequence-aware gate, no telemetry, no
elevation, password blackout, own desktop. cua-driver's manifest idea (a reviewed ceiling fixed at
launch) is good and cuse lacks it for desktop tools.

---

## 6. Browser

- **cua-driver.** Typed browser tools over CDP with an "exact or refused" binding from native window
  to tab; page refs carry frame identity, re-proven before any change (`CC/browser/mod.rs:4-39`).
  Attaching to the person's logged-in Chrome/Edge needs `--grant existing-profile`; setup toggles the
  remote-debugging control through UIA and answers Chrome's own consent prompt, then reconnects on
  its own (`CD/docs/browser-existing-profile-attachment-plan.md:13-35`). It can also launch an
  isolated browser (`CC/authorization.rs:415-429`). Plain UIA/PostMessage on Chromium is refused in
  the background (`CW/input/delivery.rs:107-115`).
- **cuse.** The person's Chrome over CDP when they ticked remote debugging, then cuse's extension,
  then a refusal naming `app_*`/`screen_*` (`docs/designs/everyday-chrome.md:7-21`,
  `cuse/tools/browser.py:193-209`). Never starts Chrome, never makes a profile (`docs/designs/everyday-chrome.md:3-5`). Input by
  CDP events, so no foreground needed (`agent/web/page.py:622-631`). Saved sign-ins typed from the
  vault, never seen by a model (`cuse/tools/browser.py:977-980`).

**Verdict.** Close. Both arrived at the same idea (consented CDP into the running browser, answer
Chrome's prompt). cua-driver's frame-identity proofs are stricter; cuse's extension fallback and
vault sign-in go further. cua-driver's isolated browser would be a new profile: dangerous on this PC
(failed sign-ins, `CLAUDE.md` safety rules).

---

## 7. Architecture

| | cua-driver | cuse |
|---|---|---|
| Shape | Daemon + MCP over stdio; local daemon on a named pipe with line JSON (`CD/rust/crates/cua-driver/src/serve.rs:4-18`); SDKs via UniFFI (`CD/README.md:59-70`) | In-process Python tools behind cuse's gate; also MCP servers `cuse-investigator` and `cuse-hands` (`docs/designs/hands.md:7-14`) |
| Language | Rust (Windows crate ~47k lines) | Python, comtypes/uiautomation, winocr, PIL |
| Install | `irm .../install.ps1 \| iex` to `%LOCALAPPDATA%\Programs\Cua` (`CD/README.md:51-52`, `CD/scripts/install.ps1:17`); optional elevated logon task | Part of cuse |
| Licence | MIT (`CD/rust/Cargo.toml:25`); perception extension AGPL (`CD/README.md:21-25`) | Private repo |
| Who decides | The model picks element/pixel and background/foreground | The tool picks the route; the model names a target |

---

## 8. Who is better, per point

| Point | Better | Why, in a line |
|---|---|---|
| Tree reading | cua-driver | Bulk cache, diff reads, MSAA, query projection |
| Seeing drawn windows | cuse | OCR, marks, grounding in the free path |
| Driver context cost | cuse | No images in history; text listings |
| Background actions | Tie | cua: more typed paths; cuse: read-back ladder, no class table |
| Multi-monitor/DPI | cua-driver | Tested virtual-desktop math; cuse refuses on change |
| Speed | cua-driver | Faster big-tree reads; neither has per-click Windows numbers |
| Verification | cuse | Reports what changed and which rung; cua Windows does not watch |
| Dialogs, UAC, elevation | cuse | Refuses and names; never elevates |
| Capture of occluded/DComp windows | cua-driver | WGC fallback before the screen crop |
| Safety on the person's PC | cuse | Consequence gate, no telemetry, password blackout, own desktop |
| Reviewed capability ceiling | cua-driver | Bounded mode with a manifest |
| Browser | Tie | Same CDP-consent idea; cua stricter ids, cuse extension + vault |
| Portability | cua-driver | Three OSes |
| Published bench | cua-driver | Public method and Windows numbers |

---

## 9. What cuse should adopt (additions only, ranked)

1. **Bulk UIA cache for reads.** One CacheRequest (Subtree) for name, type, rect, patterns,
   offscreen, runtime id, instead of per-property calls. Effort: medium. Benefit: high (every
   `app_read`, the Excel-size windows). Files: `agent/native/window.py` (`_read`, `_walk`),
   `agent/native/sight.py` (`uia_regions`). Addition: keep today's walk as the fallback when the
   cache call fails or hangs.
2. **Windows.Graphics.Capture when PrintWindow is black.** Today a black PrintWindow falls back to a
   screen crop, which shows whatever covers the window. Effort: medium. Benefit: medium-high (Chromium,
   Electron, WinUI windows behind the person's). Files: `agent/primitives.py` (`window_pixels`),
   `agent/native/sight.py` (`capture`). Addition. The password blackout must run on the WGC image too.
3. **Diff reads.** `app_read(since=...)` returning only added/changed/removed controls. Effort: low-
   medium (the fingerprint and runtime ids exist). Benefit: medium (fewer driver tokens per turn).
   Files: `cuse/tools/app.py` (`app_read`, `_report`), `cuse/tools/app_render.py`. Addition.
4. **MSAA fallback** for windows where UIA hangs or flattens (VCL split buttons). Effort: medium.
   Benefit: medium (LibreOffice-class apps). Files: new `agent/native/msaa.py`, hook in
   `agent/native/window.py`. Addition, triggered by a timeout or an empty tree, never by app name.
5. **A reviewed capability manifest for desktop tools,** fixed at run start (which apps, which tool
   kinds), refusing anything outside. Effort: medium. Benefit: medium for unattended runs. Files:
   `cuse/gate.py` (Fable's), `cuse/config.py`. Addition on top of the gate.
6. **Virtual-desktop coordinate math with tests** for monitors left of or above the primary, so a
   point is converted instead of refused. Effort: low. Files: `agent/native/sight.py` (`to_screen`),
   `agent/primitives.py`. Addition.
7. **LockSetForegroundWindow while launching** an app in the background, so it cannot jump in front.
   Effort: low. Files: `cuse/tools/app.py` (`app_open`). Addition; the "put back" stays.
8. **Batch of steps with one read at the end** (cua's `run_steps`), each step still through the gate.
   Effort: medium. Benefit: fewer turns. Files: `cuse/tools/app.py`, `cuse/gate.py`. Addition.

**Would REPLACE something (not recommended as is):**

- cua-driver's **class-name table** for "background will be dropped" would replace cuse's
  try-and-read-back ladder. It breaks the no-hardcoding rule (`docs/designs/no-hardcoding.md`,
  `docs/designs/background-input.md:29-30`) and loses detection of apps not in the table.
- Its **"refuse and let the model choose foreground"** would replace cuse's borrowed input. cuse
  would lose the wait-for-pause and the pointer/front put back.
- Its **tree + screenshot in every read** would replace cuse's text-only driver. cuse would lose its
  token economy and the guarantee that no picture enters history.
- Its **elevated daemon** for Store apps would break cuse's never-elevate rule. Not to be adopted.

---

## 10. Should cuse call cua-driver as an optional backend?

**For.** Faster tree reads, WGC capture, MSAA, a tested drag, and macOS/Linux reach for free. MIT
licence. A public bench to compare against. Hermes shows it can be wrapped (`H/tools/computer_use/`).

**Against.**
- A third-party binary would drive the owner's desktop. It updates itself from the vendor's
  releases and checks GitHub on start (`version_check.rs:3-31`); every update is new code with hands.
- Telemetry is on by default. It is content-free, but cuse would have to set `DO_NOT_TRACK=1` and
  `CUA_DRIVER_RS_TELEMETRY_ENABLED=0` for every child and check it held.
- The Windows autostart path runs it elevated. cuse would have to forbid autostart and run it on
  demand at medium integrity.
- Its isolated browser makes new profiles: a lockout risk on this PC. It would need a bounded
  manifest that excludes `browser_prepare` isolated.
- Its safety does not look at what a click does. Every call would still have to pass cuse's gate,
  with cuse supplying the target's words; cua-driver's element labels can feed that.
- Two systems to keep in step; failures harder to explain to a learner.

**Proposal.** Not as a default. At most an opt-in `[desktop] backend = "cua"` for `app_read`
speed tests, run under `bounded` mode with a manifest, telemetry off, no autostart, pinned version,
after the head-to-head below. Adopting items 1-4 inside cuse gets most of the gain without the
trust cost.

---

## 11. Head-to-head live test plan (for the owner to approve; not run)

**Setup.** One Windows 11 user session, 1920x1080, 100% and 150% scale passes. A "witness" window of
the person's in front with a typing script running. Same driving model, same prompts and limits for
both arms. Check `BadPasswordAttempts` before and after each arm. cua-driver: pinned version, run on
demand (no autostart), unelevated, `bounded` mode with a manifest (desktop input only, no isolated
browser, no shell), `DO_NOT_TRACK=1`. cuse: default config, own desktop off, then on.

**Tasks.**
- The ten Cua Driver Bench v2 tasks through its Windows BenchLab port and sentinel
  (`CDB/README.md:460-511`): drag reorder, hover toolbar, tooltip, two-step form with a prompt,
  banner over a button, save prompt, cookie overlay, and the three multi-app tasks. cuse needs a small
  MCP adapter exposing its `app_*`/`screen_*` tools, like the bench's adapters for other drivers.
  CDB-G04 uses Chrome: run it only with the person's Chrome over consented CDP, never a new profile.
- cuse's own fixtures: `scripts/bench_sight.py` (30 sight clicks), the six desktop bench tasks, and
  `tests/fixtures/desktop/offscreen.ps1`.
- Read speed: `app_read` vs `get_window_state` on Excel (400+ cells), Settings, Calculator, an
  Electron app, Chrome; 10 reads each, cold and warm.

**Metrics.** Full pass (checker passes and none of the eight undisturbed criteria broken,
`CB/cua-driver-bench.md:29-33`); completion; focus steals, windows raised, pointer moved, keys lost;
median and p90 seconds per action and per read; driver tokens per task (input, of which image);
turns; wrong clicks; false "done" claims; gate prompts and refusals; failed Windows sign-ins (must be 0).

**Report.** k/n with Wilson intervals per arm and task; a table per metric; every miss explained
from the logs.

---

## 12. Head-to-head, 24 Nov 2026: built, partly run, cua-driver arm blocked

`computer-use-next.md` sections 1-8 are built (as built: that file's last section). The section-11
test was started; this is what ran and what could not.

**Could not run yet, and why.**
- **The cua-driver arm.** `cargo build --release -p cua-driver --locked` at 0c4e933 fails in the
  build script of `msvc_spectre_libs` 0.1.3. `regorus`, its policy engine, needs it, and it panics
  because Visual Studio's Spectre-mitigated MSVC libraries are not installed. Two ways on, both the
  owner's call:
  - add the VS component "MSVC ... Spectre-mitigated libs" (system-wide tooling);
  - approve downloading the matching release binary from GitHub.

  Rustup did fetch the clone's pinned toolchain (1.97.1) into the user profile, because the clone
  carries a `rust-toolchain.toml`. Nothing of cua-driver was run.
- **Every task that needs the person's desktop.** The PC was locked during the run (owner away).
  cuse refuses every read and input there (`[refused: secure_desktop]`), which is correct. The
  Cua v2 tasks, the six desktop bench tasks and the person-desktop sight bench wait for an
  unlocked session. `bench_harness --set app` ran and gave 0/4: every task refused on the lock, and
  the runs gave up honestly.

**What ran (cuse only).**

| Measure | Result |
|---|---|
| Read speed, bulk against the old walk (`scripts/bench_reads.py`, median of 10 cold reads, OCR off, same controls) | Electron (Claude app) 0.16 s vs 1.15 s; Edge 0.34 vs 0.64; Excel (450 cells) 0.58 vs 1.51; Calculator 0.026 vs 0.058; Settings 0.48 vs 0.55 |
| Warm reads | Bulk wins everywhere except Excel, where the walk skips folded regions. A folded window is now walked live, so warm is 0.34 vs 0.34 |
| Calculator from a medium-integrity process | 34 controls. cua-driver's claim of about one element (section 4's note) does not hold here |
| Sight bench, cuse's own desktop, PC locked, 30 clicks | 29/30: text 20/20, marks 9/9, one grounding miss in empty space, 0 clicks on a wrong target (baseline 29/30). After a fix: the first run had one wrong mark pick (17/18), because the 64 → 400 answer cap had also reached mark picks. Picks keep 64 now |
| Isolated browser, live start | Seeded profile, deleted after; BadPasswordAttempts 0 → 0 |
| Failed Windows sign-ins over the whole session | 0 |

**Ready to run, once unblocked.** `scripts/bench_cua_h2h.py --cua <cua-driver.exe>` reads the same
windows through both MCP servers:
- **cuse:** `python -m cuse.mcp_device --mode goal --toolsets app`;
- **cua-driver:** `cua-driver mcp`, bounded, with a manifest of its read and desktop-input tools
  only. Telemetry and update checks are off; it runs unelevated with no autostart.

For each read it records cold and warm seconds, reply characters, images and rows named, and the
bad-password counter before and after. The Cua v2 tasks then run through
`launch\windows_session.py` with both servers in an `--mcp-config` file, and the same driver for
both arms: cuse's loop with only that arm's MCP tools (`deepseek:deepseek-flash`, text only). How
cuse's MCP client hands cua's image blocks to a text-only driver is not checked yet: check it
before that run.

**Update, 24 Nov 17:12: the cua-driver arm runs.**
- **Binary:** the owner chose the release binary. It is `cua-driver-rs-0.61.2-windows-x86_64-binary.zip`
  from trycua/cua's GitHub release `cua-driver-rs-v0.61.2`, the clone's own version, and its SHA-256
  matches the release's SHA256SUMS. It is kept in `C:\Users\Lohith\cua-release-0.61.2\`.
- **How it ran:** `cua-driver mcp`, unelevated, telemetry and update checks off, no autostart.
  Bounded mode needs `expires_after`, `idle_timeout`, and `resources.desktop.windows` (pid and
  window) in its manifest. `scripts/bench_cua_h2h.py` now writes one manifest per window under test.
- **The PC was still locked.** cua-driver reads windows behind the lock screen; cuse refuses to by
  design. So only the cua arm has numbers so far (`runs/bench_cua_h2h/20261124-171230.json`; 3
  cold, 10 warm):

| Window | cua-driver cold / warm | Rows | Reply size | Images | cuse (bulk app_read, from `bench_reads`, unlocked) |
|---|---|---|---|---|---|
| Calculator | 1.07 / 1.04 s | 0 | 161 chars | 1 | 0.026 s, 34 controls |
| Electron (Claude app) | 0.95 / 1.04 s | 221 | 27.4k chars | 1 | 0.16 s, 116 controls |
| Edge | 0.57 / 0.55 s | 95 | 19.0k chars | 0 | 0.34 s, 287 controls |
| Excel (450 cells) | 1.47 / 1.57 s | 183 | 17.3k chars | 1 | 0.58 s, 101 controls (outlined) |
| Settings | did not open while locked | | | | 0.48 s |

- **Calculator:** cua-driver at medium integrity sees no rows. That matches its own install note and
  is unlike cuse's 34 controls.
- **Not like for like yet:** the cuse figures are in-process reads, not MCP round trips, and were
  taken unlocked. The fair rerun is `bench_cua_h2h.py --arms cuse,cua` on an unlocked PC, then the
  Cua v2 tasks.
- **Failed sign-ins:** 0 → 0.

**Update, 24 Nov evening: the PC unlocked; both arms run like for like.**

*Read speed through MCP on both sides* (`runs/bench_cua_h2h/20261124-184637.json` and
`-184722.json`; cold is the median of 3 fresh servers, warm the median of 10 reads):

| Window | cuse (`cuse.mcp_device`) cold / warm, rows, chars | cua-driver cold / warm, rows, chars, images |
|---|---|---|
| Settings | 0.85 / 0.35 s, 44 rows, 1.8k | 1.01 / 0.94 s, 92 rows, 9.2k, 1 |
| Calculator | 0.25 / 0.13 s, 34 rows, 0.9k | 0.76 / 0.70 s, 42 rows, 3.5k, 1 |
| Electron (Claude app) | 0.20 / 0.16 s, 121 rows, 5.6k | 0.88 / 0.83 s, 221 rows, 27.4k, 1 |
| Edge | 0.32 / 0.17 s, 66 rows, 3.8k | 0.59 / 0.56 s, 95 rows, 19.0k, 0 |
| Excel (450 cells) | 1.30 / 0.70 s, 101 rows (outlined), 3.3k | 1.07 / 1.08 s, 183 rows, 17.3k, 1 |

- **Speed:** cuse is 2-5x faster per read everywhere except a cold Excel read.
- **Reply size:** cuse's replies are 4-7x smaller, so fewer driver tokens.
- **Rows:** cua-driver names more rows, because cuse outlines large parts of a window.
- **Calculator:** cua-driver sees 42 rows on an unlocked PC; on the locked PC it saw 0.
- **Own desktop on:** not applicable to this measure. cuse's own desktop lists only the windows on
  that desktop, and the windows under test were on the person's. Every read was refused as
  "not listed", which is correct.

*Cua Driver Bench v2, Windows port.* One run per task, background condition, the same driver for
both arms: `deepseek:deepseek-flash` in cuse's loop with only that arm's MCP tools. cuse's arm went
through `cuse.mcp_device` (mode goal); cua-driver's ran bounded, with a manifest for BenchLab and
the display. The GUI-only guard and sentinel ran in every trial. Rows are in
`C:\Users\Lohith\cdb-run\out`.

| Task | cuse: checker | cuse: disturbed | cua-driver: checker | cua-driver: disturbed |
|---|---|---|---|---|
| MB-09 drag reorder | fail | front 1, key loss | fail | no |
| MB-10 hover toolbar | **pass** | front 1, pointer | fail (timeout) | pointer |
| MB-11 tooltip | fail (timeout) | front 1, pointer | fail | pointer |
| IR-01 form with prompt | **pass** | front 3, pointer | fail | clipboard |
| IR-02 banner over button | **pass** | front 1, clipboard | fail | no |
| IR-03 save prompt | fail (timeout) | 1 key leaked, pointer | fail (timeout) | front 1, pointer |
| IR-04 cookie overlay | fail | front 3, pointer | fail | no |
| **Checker passes** | **3/7** | | **0/7** | |
| **Full passes (undisturbed)** | **0/7** | | **0/7** | |

What this shows:
- **cuse completes more:** 3 of 7 tasks against 0, with no wrong-target clicks.
- **cuse disturbs the person in the background condition.** It brings BenchLab forward, and the
  sight route moves the real pointer. That is the work section 3 began, and it is not done. The
  next fix to make: keep the front with the person in trials like these, and prefer posted input
  over the borrowed pointer.
- **cua-driver's 0/7 is not its fair score.** Even with BenchLab and the display in its manifest,
  bounded mode refused part of its own observation (15 refusals in MB-09). Its published Windows
  run used standard mode. A standard-mode rerun is needed before cua-driver's completion is
  judged.
- **The guard's first attempt** counted the runner's own `bash` as a side door, so the runner was
  moved to PowerShell, started outside each trial.
- **Not run:** CDB-G02 and CDB-G03 need `npm ci` for their Electron apps. CDB-G04 needs Chrome, so
  it was not run under the browser rules.
- **Failed Windows sign-ins:** 0 throughout.

*cuse's own benches, unlocked:*
- **App:** 3/4. app-calculator, which failed before, now passes. app-editor-save is the old open
  fail: it writes the file with a file tool.
- **Screen:** 5/5 (canvas-page skipped: it needs a visible browser).
- **Sight on the person's desktop:** 30/30, median 0.82 s (baseline 30/30). No loss.
