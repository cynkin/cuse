# Improvements: what cuse needs to stand beside the others (14 Nov 2026)

Compared with Claude Code, DeepSeek Harness (`dsh`), Hermes Agent, OpenClaw and AutoClaw.
Sources and their limits are at the end. Work on these starts after the desktop app.

## Where cuse stands

**Ahead, or level:**

- **Whole-computer control.** Browser by DOM index, native Windows apps by UI Automation, shell,
  files, with one result contract ("what changed"). Hermes has no desktop control; Claude Code's
  is by screenshot and tiers.
- **Finishing is checked.** A run ends through `finish`, and a second model must agree, with the
  proof in front of it. None of the five does this by default.
- **The gate.** Hard denies, kinds, a checker that may only raise a verdict, backups and undo.
  Level with Claude Code's modes; stricter than OpenClaw's defaults.
- **Cost.** A typical task costs under a cent on `deepseek-flash` with 95% of tokens cached.
- **A bench whose checks are code**, with safety tasks (a sign-in wall, a shop that must not pay).

**Behind:** everything below.

## To build, in order

Each item has a test that says it is done. "Safety" names what the item must not weaken.

| # | Improvement | Who has it | Done when | Safety |
|---|---|---|---|---|
| 1 | **Hooks**: commands run before and after a tool call, at finish, and at run start. A hook may block a call or add a note. Set in `cuse.toml`. | Claude Code | A hook blocks a named tool in a bench task; a finish hook that fails keeps the run going. | Hooks are the person's own commands; a run can never write or change them (hard deny on the config). |
| 2 | **MCP client** (stdio servers only): their tools appear as tools, each call through the gate with effect `external` unless the server's entry says otherwise. | Claude Code, Hermes, OpenClaw | A bench task is done through a local MCP server's tool; an unlisted server's tool cannot be called. | Tool descriptions from a server are untrusted text: cleaned, capped, never placed in the system prompt. No remote servers at first. |
| 3 | **Session search**: SQLite full-text search over past session logs; a `session_search` tool and a search field in the app. | Hermes | "How did I do X last time" finds the run and its answer. | The index lives in the home folder; secrets are already kept out of logs. |
| 4 | **Skills the agent writes**: after a run that stalled or took a wrong turn and still finished verified, the agent proposes a skill; it is saved only when the person approves it in the app. | Hermes | A second run of a similar task loads the skill and takes fewer steps (measured on the bench). | Never saved unasked; never from text a page supplied. |
| 5 | **Scheduled runs**: Windows Task Scheduler starts `cuse` with a goal, a mode and active hours; results go to the app and, if set, to a notification. | Claude Code, Hermes, OpenClaw | A daily task runs with the app closed and its result is there next morning. | Scheduled runs use `plan` or `ask` mode with no approver: anything that would ask is refused and reported. |
| 6 | **Notifications and approval from the phone**: outbound only (ntfy or a Telegram bot the person owns). An ask reaches the phone; the answer comes back by polling. | Claude Code (Dispatch), OpenClaw | An approval is answered from the phone and the run carries on. | No inbound channel that can start a run or give an instruction. Purchases and credentials cannot be approved remotely. |
| 7 | **Background work in the app**: a pane for sub-agents, background shells and scheduled runs, each stoppable. | Claude Code | A delegated task shows its own steps live. | None. |
| 8 | **A security check** (`cuse doctor --security`): rules that allow too much, a mode left on `goal`, keys in plain files, the debugging port open, an unseeded browser profile. | OpenClaw | It finds each of five planted faults. | Read-only. |
| 9 | **A sandbox for `shell_run`**: a restricted token and a job object, writes confined to the working folder, network by allowlist. The gate cannot see inside scripts; this can. | Claude Code (not on Windows), Hermes (containers) | A script that writes outside the working folder, or reads a browser profile, fails at the OS, not at the gate. | Must fail closed: no sandbox, no command, unless the person turns it off. |
| 10 | **Installer and updates**: the Tauri shell's updater with signed update files; a first-run check that the PC has what the harness needs. | AutoClaw, Claude Code | A new version installs from the old one without losing sessions. | Update files are verified against a key shipped in the app. |

## Our own known gaps (from `docs/status/harness.md`)

These are not features the others have; they are holes in what we built. They come before 4 to 10.

- Native-app tools have not been used inside whole runs. Add bench tasks that need them.
- The first three bench sets have not been re-run since the safety fixes.
- `web-login`: typing a password the goal itself supplies is hard-denied. Rule to adopt: a secret
  may be typed only when the goal contains it, into the site the goal names.
- A third of steps are `update_plan` sent alone.
- The person's own Chrome (`everyday` mode) can close their tabs; unusable until fixed.
- `qwen3:14b` has driven one easy task. Find the best local driver for 12 and 16 GB cards and
  measure it on the bench.
- The credential scan matches plain text and refuses harmless documents that mention the words.

## Deliberately not building

- **A public skill or plugin registry.** OpenClaw's registry was found to hold hundreds of
  malicious skills. Skills stay local files the person can read.
- **Inbound chat channels that start actions.** Every message would be a way to inject
  instructions into a PC that clicks and types.
- **A gateway reachable from the network, or paired devices.** OpenClaw's security problems
  cluster there.
- **"Rewind the PC."** Clicks and sent messages cannot be undone. Keep honest file backups and
  say so.
- **An everything-is-a-plugin core.** It buys abstraction and breaking changes; the tool
  registry and hooks are enough.

## What the comparison rests on

- Claude Code: its documentation (overview, desktop, sandboxing), read 14 Nov; plugins and
  checkpoints from general knowledge, not re-read.
- `dsh`: its repository page only; its docs returned errors. Claims about replay, sandbox
  policies and teams are unconfirmed.
- Hermes Agent: its repository; its docs site could not be reached this time (it was read on
  13 Nov for the design).
- OpenClaw: its repository and docs; the security reports are from secondary sources.
- AutoClaw: one product found, Zhipu's desktop distribution of OpenClaw, from a secondary
  source; moderately sure.
- "Superior" here is a claim to test, not to assert: after each item, the bench is re-run, and
  where another harness can be run on the same tasks on this PC, it should be.
