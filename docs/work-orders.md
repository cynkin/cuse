# Work orders (16 Nov 2026)

Every job that is left, written so it can be handed to an Opus builder at low effort as it
stands. Whoever leads (Fable while it lasts, then Opus) starts them in the order given, at most
five at once, never two that share a file, and after each: re-run its tests, read the diff of
anything touching `gate.py`, commit only that job's files, push, tick it here.

## How to hand one out

Paste the **Preamble**, then the order. Agent settings: model `opus`, effort `low`.
If a builder is cut off by a usage limit, resume it with a message; do not start a new one.

**Preamble (paste first, every time):**

> You are building in the `cuse` harness at E:\PROJECTS\cuse (Windows, Python, branch
> `harness`). Use `.venv\Scripts\python.exe`. Read `CLAUDE.md` first. Other builders may be
> editing other files: edit only the files your order lists; use Edit, never Write, on a file
> that already exists. No git command that changes the index or working files. Never start
> Chrome or Edge without `agent.web.hidden.seed_profile`, never more than one browser, never
> stop a process by name. Live model calls cost money: only what the order allows. Read only
> the files the order names. Build each step with its unit tests before the next. At the end
> run `python -m pytest tests/harness -q`, update the design file to match what you built,
> write the status file named, and report: what was built per step with test names, live
> results, changes needed in files you do not own, departures from the order and why.

## State (16 Nov, evening)

Full harness suite: 1182 passed, 6 skipped (run by the lead after the sandbox attack pass).

Done and committed: hooks, follow-ups, MCP client, terminal interface, session search, app
controls and Harness views, app catch-up, parity audit and the cheap parity items, security
check (W10), streaming (W1), profiles and constrained calls (W2), Ubuntu (W3), savings (W4),
sessions and modes (W5), lazy tool loading (W6, off for hosted models), the trimmed compiled
release build (W8; installers built by the owner: NSIS 31.4 MB, MSI 47.0 MB), and the shell
sandbox on Windows: runner, gate rule, packages, 32 attacks with no escape (W12 steps 1, 2, 3, 6).
The sandbox is OFF by default (`[sandbox] shell`); see `docs/status/sandbox.md` for why.

In flight: W9 skills the agent writes, W11 scheduled runs.

Waiting for the owner: W7 and the local-model measurements need the Ollama host (`wdesktop`);
W14 needs his domain and signing key; the licence decision; running the installer once.

Next: sandbox step 4 (Linux, bubblewrap) and step 5 (first-run check, then decide the default);
W13; the rest of `parity.md`; W15 (phone) last.

Small items to fold into the next job that touches the file:
- `loop.py`/`prompts.py`: after an `unasked_change` refusal the message must say "ask the
  person or stop", not "take another way" (a refused app click was redone through the shell).
- `loop.py`: mask the `text` argument of a `goal_secret` call in the `assistant` and `tool`
  log events.
- `doctor.py`: rate "home writable by Authenticated Users" low, not high, when the PC has one
  real user account.
- `app`: show `mcp.status()` and hooks read-only in Settings; `/context` and `/compact` in the
  app; search snippets in the session list; the run header's clock should not count paused time.
- `tools/agents.py`: add "mcp" to `TOOLSETS`.
- Native-app bench tasks: three of four passed once, not twice running; re-run the `app` set.
- Finish check: Jev passed two wrong answers on local-model runs (p 0.83, 0.90); look at what
  facts it was shown before changing any threshold.

## Order of work

| # | Order | Needs first | Files it holds |
|---|---|---|---|
| 1 | W1 Streaming | local-models job done | `llm.py`, `loop.py` (ask), `tui/render.py`, `app/runs.py` |
| 2 | W2 Model profiles and constrained calls | W1 | `llm.py`, `models.toml`, `loop.py` (ask, prepare) |
| 3 | W3 Ubuntu | gaps job done | `agent/surface.py`, `agent/web/tab.py`, `tools/registry.py`, `tools/shell.py`, `config.py`, `app/store.py` |
| 4 | W4 File and web savings | gaps job done | `tools/files.py`, `tools/web.py`, `tools/browser.py` |
| 5 | W5 Sessions and modes | app-controls job done | `cli.py`, `session.py`, `gate.py`, `tui/commands.py` |
| 6 | W6 Fewer tools at a time | W2 | `tools/registry.py`, `tools/core.py`, `loop.py` |
| 7 | W7 Planner, executor, escalation | W6 | `loop.py`, `tools/agents.py`, `prompts.py` |
| 8 | W8 Compiled release build | nothing | `packaging/`, `desktop/build.ps1` |
| 9 | W9 Skills the agent writes | W5 | `skills.py`, `loop.py` (end), `app/server.py`, UI Skills page |
| 10 | W10 Security check | nothing | `cuse/doctor.py` (new), `cli.py` |
| 11 | W11 Scheduled runs | W10 | `cuse/schedule.py` (new), `cli.py` |
| 12 | W12 Shell sandbox | W3 | `cuse/sandbox.py` (new), `tools/shell.py` |
| 13 | W13 Custom commands, agent types, worktrees | W7 | `tui/commands.py`, `tools/agents.py` |
| 14 | W14 Updater | W8, the owner's domain | `desktop/` |
| 15 | W15 Phone app | all above | `app/remote.py`, `mobile/` |

W1, W3, W4, W8, W10 can run together. W2 after W1. Then W5, W6. Then W7, W9, W11, W12.

---

## W1 Streaming (parity O1)

**Read:** `docs/designs/parity.md` row O1; `cuse/llm.py` whole; `cuse/loop.py` `Run.ask` and
`_wait`; `cuse/session.py` `listener`; `cuse/tui/render.py` spinner part; `cuse/app/runs.py`
where events go to the stream.

**Steps:**
1. `llm.py`: `Model.chat(..., on_delta=None, cancel=None)`. When `on_delta` is given, send
   `stream: true`. OpenAI kind: read SSE lines `data: {...}` until `[DONE]`, ask for usage with
   `stream_options: {"include_usage": true}`; assemble `content`, `reasoning_content` and
   `tool_calls` (arguments arrive as string pieces per index) into the same `Reply` the
   non-stream path returns. Ollama kind: NDJSON lines until `done: true`. Call
   `on_delta({"kind": "text"|"reasoning"|"tool", "text": piece, "name": tool name or ""})`.
   If `cancel` (a `threading.Event`) is set, close the response and raise `_Failed("stopped")`.
   A stream that breaks mid-way with nothing usable is retried once without streaming.
   `Chain.chat` passes both through. Jev is unchanged.
2. `loop.py` `Run.ask`: pass `on_delta` from `ctx.state.get("on_delta")` and `cancel=ctx.cancel`.
   Deltas are never written to the session log.
3. `tui/app.py` and `render.py`: the spinner line shows the last 60 characters of streamed text
   or "calling <tool>"; `/verbose` prints reasoning as it arrives.
4. `app/runs.py`: forward deltas on the stream as `{"type": "delta", "session", "kind", "text"}`,
   at most 20 per second per session (coalesce). UI: show streamed text in the live row
   (`views/run.js`), replaced by the logged event when it arrives.
5. `cuse.toml`: `stream = true` under a provider (default true for `openai` and `ollama`).

**Tests:** fake HTTP responses for both kinds (text only; one tool call in five pieces; two
tool calls; reasoning then text; usage at the end; a broken stream falls back; cancel stops
reading). The `Reply` from streaming equals the non-stream `Reply` for the same content.
**Live:** one files-only run in a scratch folder with streaming on; cost and steps must match a
non-stream run within noise. **Status file:** `docs/status/streaming.md`.

## W2 Model profiles and constrained tool calls (local-harness 1, 2)

**Read:** `docs/designs/local-harness.md` sections 1 and 2; `docs/status/local-models.md`
(what failed in the logs); `cuse/llm.py` `_chat_ollama`; `cuse/loop.py` `ask`, `prepare`,
`schema_fault`.

**Steps:**
1. `cuse/models.toml` (shipped) and `[profiles."pattern"]` in `cuse.toml`; `llm.profile(spec,
   config) -> dict` (fnmatch on the model name, the person's entries first; defaults: hosted
   providers `tier="large", calls="native"`; kind ollama `tier="small", calls="native",
   parallel_calls=false, temperature=0.2, think="plan", result_chars=2500`). Ship entries only
   for models measured in the status file.
2. `calls = "constrained"` for kind ollama: do not send `tools`. Put a compact tool list in the
   system message (name, one line, parameters) and send `format` = JSON schema
   `{"thought": string, "tool": enum of names, "args": object}`. Parse; if `args` fails that
   tool's schema, make a second call with `format` = that tool's own parameter schema and the
   message "Give the arguments for <tool>". Build the same `Reply` with one `ToolCall`, and
   store the assistant message in the OpenAI shape so history stays provider-neutral.
3. Repair message: in `loop.prepare`, a schema fault answers with the field, what was expected,
   what was given, and the tool's schema, once per call.
4. `think = "plan"`: thinking on for the first step of a run, the step after a stall reminder,
   and the step after a refused finish; off otherwise. `parallel_calls = false`: if a reply has
   several calls, run the first and tell the model to send the rest one at a time.

5. Three loop faults the local runs showed (`docs/status/local-models.md`, "Code versus model"):
   (a) stall detection must also count the same failed call with the same arguments repeated
   three times, for tools that report no signature (shell, files); (b) a reply that is empty
   but used completion tokens is answered "your tool call could not be read; only these tools
   exist: ..." and not "you called no tool"; (c) when native Ollama calling returns an empty
   reply twice running, switch that run to constrained calls.

**Tests:** profile matching and precedence; the body sent in constrained mode; the two-call
argument path with a fake Ollama; the repair message; the thinking switch per step; hosted
behaviour byte-for-byte unchanged (compare bodies before and after).
**Live:** if an Ollama host answers, the files set once on the best measured local model, native
against constrained; add both rows to `docs/status/local-models.md`. Then the files set once on
`deepseek-flash` to show nothing changed. **Status file:** `docs/status/local-models.md`.

## W3 Ubuntu

Done 16 Nov (`docs/status/ubuntu.md`). The rest of Linux (Ubuntu, Arch, WSL: the gate's Linux
folders, the browser, desktop apps over AT-SPI, the services, packages) is planned in
`docs/designs/linux.md`, section 9 for the order.

**Read:** `docs/status/terminal.md` section "Ubuntu" (the eight changes, with file and line).

**Steps:** make exactly those eight changes. `registry.load()` keeps `{module: reason}` for a
module that failed to import and `cuse doctor` prints it. `config.home()` off Windows:
`$XDG_CONFIG_HOME/cuse` or `~/.config/cuse`. `tools/shell.py`: `/bin/bash` on Linux, the
`shell` parameter's choices follow the platform. `seed_profile` is a no-op off Windows.
**Tests:** `tests/harness/test_tui_portable.py` extended: import `cuse.loop`, every tool module
and `registry.tools_for(all)` with `winreg`, `uiautomation`, `pyautogui`, `ctypes.windll`
blocked; the `app` toolset is absent, the others present. Run the harness suite under WSL
Ubuntu in a venv (`wsl -l -v` shows the distro; nothing installed system-wide).
**Live:** under WSL, one files-and-shell goal with `--plain`. A browser run only if Chromium is
already installed there. **Status file:** `docs/status/ubuntu.md`.

## W4 File and web savings (parity O8, O13, O14, F15)

**Read:** `docs/designs/parity.md` rows O8, O13, O14, F15; `cuse/tools/files.py`; `cuse/tools/web.py`;
`cuse/tools/browser.py` `browser_fill` only.

**Steps:**
1. O8: `read_file` keeps `{path: (mtime, size, hash, step)}` in `ctx.state`; a second read of
   the same range of an unchanged file returns "Unchanged since you read it at step N" unless
   the first result has been stubbed by compaction (then send it again).
2. `move_file(source, destination)` (rename or move inside the working folder; same gate
   facts as a write plus a delete of the source); `edit_file`'s description says it edits text
   contents only. Local models invented `rename_file` for want of it.
2b. F15: `edit_file` accepts `edits: [{old, new}]` applied in order, all or nothing.
3. O14: `web_fetch(url, question)`: when `question` is not empty, the helper model answers it
   from the page (page text wrapped as data), the full text is saved to the session folder and
   the result gives the answer plus the file path. Empty question: as today.
4. O13: `browser_fill_form(fields: [{index, text}])` fills several fields in one call; each
   field goes through the same gate facts as `browser_type` (a secret field is still refused).

**Tests** for each, including the gate on a password field inside a form fill.
**Live:** two bench tasks already in the web set, before and after: steps and tokens.
**Status file:** `docs/status/savings.md`.

## W5 Sessions and modes (parity F7, F9, F10)

**Read:** rows F7, F9, F10; `cuse/cli.py`; `cuse/session.py`; `cuse/gate.py` only the mode
handling (grep `mode`); `cuse/config.py` `load`.

**Steps:**
1. F7: `cuse -c` continues the newest session of this working folder; `cuse --fork <id>`
   forks it (`Session.fork`) and opens the conversation on the fork; `/fork` in the terminal.
2. F9: mode `edits`: file writes, edits and creations inside the working folder are allowed
   without asking; everything else is as `ask`. Hard denies unchanged. `/allow <rule>` adds an
   allow rule for this conversation only (same grammar as `policy.toml`), and it can never
   cover a kind in the hard-deny list.
3. F10: `<workdir>/.cuse/cuse.toml` is read after the home file and may only narrow: remove
   tool sets, set a stricter mode (`plan` < `ask` < `edits` < `goal` in strictness order is
   plan strictest), lower limits, add `deny` and `ask` rules. Any key that would widen is
   ignored and named in a line at run start.

**Tests:** each; a project file that tries `mode = "goal"`, an `allow` rule, a new MCP server
or a hook is ignored and reported. **Live:** one run in `edits` mode. **Status:** `docs/status/modes.md`.

## W6 Fewer tools at a time (local-harness 3, parity O3)

**Read:** `docs/designs/local-harness.md` section 3; `cuse/tools/registry.py`; `cuse/loop.py`
`run` and `ask`.

**Steps:** `use_tools(set)` and `tool_search(words)` in `tools/core.py`. When the profile's
`max_tools` is set, or the tool list is over 6000 tokens, the model first gets core tools plus
one line per tool set; `use_tools` adds a set's schemas for the rest of the run (appended, so
the cached prefix before them is untouched). `tool_search` returns up to five matching tools
by name and description and offers them. A call to a tool not yet offered is answered with
"open its set first: use_tools('<set>')". **Tests:** the lists sent before and after; cache
prefix unchanged; the hint. **Live:** files and web sets on `deepseek-flash` with the rule
forced on: pass rate must hold, prompt tokens must fall. **Status:** `docs/status/tool-loading.md`.

## W7 Planner, executor, escalation (local-harness 4, 7)

**Read:** `docs/designs/local-harness.md` sections 4 and 7; `cuse/loop.py` `watch`, `review`,
`advise`, `finish`; `cuse/tools/agents.py`.

**Steps:** for `tier = "small"`: the plan is made by the `strong` role, each step with a
`check` sentence; each step runs as a child run (the existing delegate path) with only that
step, the facts so far and the tool sets it names; the parent marks the step done when the
checker says its check holds. Escalation: after a stall reminder, a refused finish, or two
repairs in a row, the `strong` model drives the next three steps, logged as
`{"type": "escalation"}`. Two tries at `finish` and at any call the gate marks irreversible:
ask twice, and if the calls differ let the checker choose. **Tests** with fake drivers for
each path. **Live:** files and hard sets on the best local model, before and after.
**Status:** `docs/status/local-models.md`.

## W8 Compiled release build

**Read:** `docs/designs/distribution.md`; `docs/app-build.md`; `packaging/`; `desktop/build.ps1`.
**Steps:** as its "Work" section: `packaging/build_server_nuitka.ps1`, `packaging/minify_ui.ps1`
(esbuild single binary), `desktop/build.ps1 -Release`. Do not remove the PyInstaller path.
**Checks:** its "Done when" list, on the built installer; record size and start time.
**Status:** `docs/status/release-build.md`. Do not publish anything.

## W9 to W15

Each is fully specified in its design; the order adds only files and checks.

- **W9 Skills the agent writes:** `docs/designs/next-features.md` 4. Proposal call uses only
  plan, tool names, arguments and reminders. Bench pair as its "Done when".
- **W10 Security check:** `next-features.md` 8. `cuse doctor --security`; five planted faults
  in a temp home as the test.
- **W11 Scheduled runs:** `next-features.md` 5. Test with a schedule one minute ahead; remove
  the scheduled task afterwards, by its own name.
- **W12 Shell sandbox:** `docs/designs/sandbox.md` (it replaces `next-features.md` 9), in its
  own order of building, one step per builder run: the spike first, and stop for the lead if
  S5 or S7 fails. The lead reads all of `cuse/sandbox/` and the gate change. A second builder
  runs the attack list before it is on by default.
- **W13 Custom commands, agent types, worktrees:** `parity.md` F2, F3, F16. A sub-agent can
  never have more tools or a looser mode than its parent; test that.
- **W14 Updater:** `next-features.md` 10. Needs the owner's domain and his signing key made on
  his PC; the private key never enters the repo.
- **W15 Phone app:** `docs/designs/mobile.md`, in its own build order. A second builder does a
  security review of `remote.py` before it ships.

## What the lead must do itself, not hand out

- Read every diff that touches `cuse/gate.py`, `cuse/approve.py`, `cuse/hooks.py`,
  `cuse/mcp.py`, `cuse/sandbox.py`, `cuse/app/remote.py` before committing. These are where a
  mistake costs the owner something real.
- After W2, W6 and W7: compare bench numbers on `deepseek-flash` with the last ones. A fall of
  more than one task is a stop.
- Keep `docs/handoff-harness.md` true after every commit.

## State, 17 Nov

Built and committed since the 16th: W9 (skill proposals), W11 (scheduled runs),
`conversation.md` (turns, context panel, effort), `live-view.md` A (live shell) and B (browser
pointer). Agents now work in four tiers (`CLAUDE.md`).

Open from those jobs:
- No new app screen has been looked at in the app (turn dividers, meter, Context tab, effort
  pickers, Proposed list, schedule icon, terminal block, Terminal tab, Stop command).
- W9's pair run proved nothing: the trap was too easy. Make it harder and run the pair again.
- The installed app cannot schedule (no command-line launcher).
- Pointer: the app's Reduce motion is not passed on; native-layer captures do not hide it.
- The Details tab still has the old context block beside the new Context tab.

Local model, measured 16 Nov night (`qwen3:14b`, files set, profiles + constrained + lazy): **0/8**,
every run out of budget; before these changes it was 3/8. Seen in
`runs/sessions/20261116-231343-450745-2238`: (1) `use_tools {"set": "shell"}` was refused and the
model never opened `files`, so it had no file tool at all; (2) it then sent the same `note`
call fifteen times and stall detection did not stop it. Both are harness faults to fix before
anything else local: check which sets the Ollama profile offers and what the first message
lists; make an identical repeated call count as a stall whatever the tool; consider opening
the sets the goal plainly needs before the first call. Needs `wdesktop` on to re-measure.

## Orders from `docs/designs/platform.md` (in this order, one at a time)

- **W16 Policy layers, locks, schema, provenance, the trust store** (sections 0 and 2). The
  lead writes the merge function and the `Decision` change in `gate.py` / `approve.py` and the
  property test; an Opus lead does the schema module, the commands and the UI.
- **W17 Typed hooks** (section 3). After W16. The lead reads the diff of `hooks.py`.
- **Sandbox steps 4 and 5**, then the host-list proxy (section 1).
- **W18 Run profiles** (section 7); the bench moves to the `benchmark` profile.
- **W19 Agent definitions** (section 4), replacing W13's agent-types part.
- **W20 MCP finished** (section 8). The lead reads the pinning code.
- **W21 Tasks, board, teams** (section 5). After W19.
- **W22 Plugins** (section 6). Last: it packages everything above.

## Orders from `docs/designs/bridge.md` (17 Nov; these come before W16's remainder)

- **W23 Seeing the screen** (section 1). An Opus lead.
- **W24 Long work** (section 2). The lead writes the journal of things that cannot be repeated.
- **W25 Interactive speed** (section 3). After W24.
- **W26 Sign-ins, codes, administrator helper** (section 4). The lead writes the vault and
  `sign_in`'s checks and reviews the helper before it is ever run.
Done by the lead on 17 Nov: the policy-layer core and the trust store (`platform.md`, "As built").
