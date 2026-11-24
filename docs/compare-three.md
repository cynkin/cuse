# cuse, DSH and Hermes compared

Read-only comparison from the source code, 24 Nov 2026. Nothing was run.

- **cuse**: this repo. Paths start at `E:\PROJECTS\cuse\`. Today's designs are counted as built where
  the code has them (`looser-limits.md`, `cache-forks.md`, `keep-awake.md`) and as designed only for
  `run_code` (`docs/designs/run-code.md`, being built now).
- **DSH**: the DeepSeek harness, TypeScript. Paths start at `C:\Users\Lohith\DSH\node_modules\@deepseek-ai\`.
  Most DSH findings come from `docs/compare-dsh.md` (cited as "cd §N"), which cites DSH file:line.
  I re-checked only the new DSH claims made here.
- **Hermes**: Hermes agent, Python. Paths start at `C:\Users\Lohith\AppData\Local\hermes\hermes-agent\`.
  Only source code was read. No config, session, memory, log or credential file was opened.

Hermes is very large (hundreds of `*_topic.py` sibling files). Its own `AGENTS.md` files describe the
rules; where I cite one of them I also checked the code it points to, unless I say otherwise.
Where an `AGENTS.md` and the code disagree, I give the code.

## 1. Agent loop

**cuse** (`cuse/loop.py`):
- `_go()` 469-503: pause, stop check, compaction, budget, one model call, then the tool calls.
- A reply with no tool call is "silent": a reminder, and three in a row end the run (`MAX_SILENT`, 46; 490-495).
- A run ends only through `finish`, which is checked: code checks, a quick pass, then a forked review
  on the driver's own cached conversation (`review_finish`, 1245; cd §8).
- Parallel: neighbouring calls whose tool is `parallel_safe` run together (`act` 814, 853).
- Plan-first is now optional (`looser-limits.md` §6). Stall detection watches views and repeated calls (`watch`, 1287).

**DSH** (cd §1): a turn is a loop of steps; all tool calls of a reply run as one batch up to
`maxParallelToolCalls`; the turn ends when a reply has no tool call. No finish tool, no step cap.

**Hermes**:
- `agent/conversation_loop.py:1751-1765`: loop while `api_call_count < max_iterations` and the iteration
  budget remains, plus one "grace call". Each phase is its own `agent/turn_*.py` file.
- The turn ends on a reply with no tool calls (`agent/AGENTS.md:25-36`).
- Step cap: `run_agent.py:241` defaults `max_iterations` to `sys.maxsize` ("unlimited");
  `agent/iteration_budget.py:3-5` says 500. The default config leaves `max_turns` unset
  (`hermes_cli/config_defaults.py:66`). So in practice: no cap unless set.
- Parallel: a batch runs in a thread pool when all calls are on a safe list or are path-scoped reads/writes
  on different paths (`agent/tool_dispatch_helpers.py:30-50, 204-207, 261`; `agent/tool_executor.py:246-253`).
- Finish/verification: "stop gates" can push the turn back with a user-role nudge: late LSP errors,
  verify-on-stop, a `pre_verify` plugin hook, a kanban guard (`agent/turn_stop_gates.py:134-200`).
  Verify-on-stop is **off by default** (`agent/verification_stop.py:62-69`). There is no reviewer
  that judges whether the goal was met.

## 2. Prompt prefix stability and prompt cache

**cuse**: fixed `SYSTEM` text, working folder in the first user message (`cuse/prompts.py:54-59`),
reminders appended at the end (cd §2). Tool lists: hosted models get every tool up front up to 40k
tokens, a fixed stubbed list above that, so `use_tools` no longer breaks the cache
(`cuse/tools/registry.py:77-96`; `cache-forks.md` B3). The driver's own cache is reused by the
compaction summary and the finish review.

**DSH** (cd §2): ordered system prompt with volatile parts moved to diff-gated runtime-context messages,
in-history system prompt updates, and `tool_addition`/`tool_removal` messages so tools change without
a cache break. Best of the three on mechanism.

**Hermes**: cache stability is its first rule: "Per-conversation prompt caching is sacred"
(`AGENTS.md:18-22`). The system prompt is byte-stable for a conversation; anything new rides a user
message or a tool result (`agent/AGENTS.md:57-63`). Memory enters as a frozen snapshot; mid-session
writes reach disk but not the prompt (`tools/memory_tool.py:2-4`). Slash commands that would change
the prompt wait for the next session unless `--now` (`AGENTS.md:21-22`). Explicit Anthropic
`cache_control` breakpoints, four by default (`agent/prompt_caching.py:1-5`). Lazy tools go through
three fixed bridge tools (`tool_search`/`tool_describe`/`tool_call`), so the tool array does not
change (`tools/tool_search.py:1-7`). The computer-use schema is "byte-frozen" for cache parity
(`tools/computer_use/schema.py:1-3`).

Verdict: DSH and Hermes are both strong. Hermes has the widest provider support for caching
(Anthropic breakpoints, OpenRouter, Qwen and others, `agent/prompt_caching.py:23-35, 137-176`).
cuse is now cache-safe in normal runs but has no explicit breakpoints for Anthropic-style APIs.

## 3. Context management

| | cuse | DSH | Hermes |
|---|---|---|---|
| Cap per result | 40,000 chars, head+tail, full text to a file (`cuse/config.py:41`) | 12,500 tokens, spill with retrieval hint (cd §3) | 100,000 chars per result, 200,000 per turn, 1,500-char preview, 50,000 for MCP (`tools/budget_config.py:13-20`); full text to `cache/spillover` (`tools/tool_result_storage.py:1-6`) |
| Pruning old results | Stage 1 at the limit: old observations stubbed, old long results trimmed outside the newest 12 (`cuse/context.py:22, 54-80`) | Middle-cut of results over 8192 chars, only under pressure (cd §3) | Old tool results pruned first, no LLM call (`agent/AGENTS.md:85-86`; `agent/context_compressor_prune.py:28-37`) |
| Compaction trigger | 256k tokens, or 0.8 of a smaller window (`cuse/config.py:41`; `loop.py:686-698`); no early stubbing (`loop.py:663-666`) | 0.8 of window minus output, 1M window (cd §4) | 50% of the window by default (`agent/context_compressor.py:2800`), per-model overrides; the gateway also compacts at 85% (`agent/AGENTS.md:83-84`) |
| Method | Summary on the driver's cached conversation, helper as fallback (`loop.py:674-679`) | Summary on the live prefix, verbatim tail 16% (cd §4) | Summary by an auxiliary model, first 3 and last 20 messages kept, summary target 20% (`agent/context_compressor.py:2800-2801`); stall fallback to a deterministic summary (`agent/AGENTS.md:86-90`) |
| Reasoning replay | Kept; old turns' reasoning dropped only inside a compaction (`cuse/context.py:83-96`, probe in cd §5) | Replayed with signatures (cd §5) | Stored per message (`agent/AGENTS.md:48-49`); per-provider carriers (`agent/reasoning_carriers.py:1-12`); rejected Anthropic signatures filtered request-by-request (`agent/anthropic_thinking_replay.py:1-11`) |
| Images | Never in the driver's history: a separate vision call (cd §3) | Image offload (cd §3) | Native vision images stay in history; size and repeat caps (`tools/AGENTS.md:111-117`) |

Verdict: cuse is the most token-frugal (result cap, no images in history, measured triggers).
Hermes compacts earliest (50%) and so breaks the cache more often than the other two, but it has
the most failure handling around compaction. DSH lets context grow longest.

## 4. Sub-agents

**cuse** (`cuse/tools/agents.py`): `delegate` makes a fresh child (`prepare`, 85) or, new today, a
**fork** that starts from the parent's log and shares its cached prefix, with the parent's restricting
gate memory and provenance copied (`prepare_fork`, 196-255). Depth 1 only (90, 209). Git worktree
per child (61). Budgets are shared out from the parent (`budget`, 181). Background tasks through
`task_start`/`task_result` (`cuse/tools/tasks.py:320-328`).

**DSH** (cd §7): fresh spawn and in-process fork, one-shot, depth-limited.

**Hermes** (`tools/delegate_tool*.py`):
- Fresh child with isolated context and its own terminal session (`tools/AGENTS.md:148-150`). Single or
  batch, foreground or background.
- Roles `leaf` (no delegate, clarify, memory, send_message, cronjob) and `orchestrator`
  (`tools/AGENTS.md:156-159`; `tools/delegate_tool_toolsets.py:14`).
- Defaults: depth 1, 10 children at once, 250 iterations each, result cut at 24,000 chars with the
  rest spilled, no time cap (`hermes_cli/config_defaults.py:1345-1365`).
- Opt-in git worktree per child; dirty work archived, not lost (`tools/subagent_worktree.py:1-8`).
- "Prefix stagger": siblings wait for the first child's first token so they hit its cache
  (`tools/delegate_tool_prefix_gate.py:1-9`).
- No fork for delegated tasks. The only fork is the post-turn memory/skill review
  (`agent/background_review.py:1-6`).

Verdict: Hermes is broadest (batches, roles, background, routes to other providers). cuse and DSH
have the cache-sharing fork; cuse's fork also carries the gate's provenance, which neither other does.

## 5. Tools

| Area | cuse | DSH | Hermes |
|---|---|---|---|
| Shell | `shell_run` with gate (`cuse/gate.py:1039`) | bash, pwsh, persistent shells (package list) | `terminal` with local, docker, ssh, modal, daytona backends (`tools/AGENTS.md:102-103`) |
| Files | read, write, edit, move, find, search, with backups (`cuse/undo.py:1-5`) | fs tools, patch, sandboxed fs | read, write, patch, search; shadow-git checkpoints (`tools/checkpoint_manager.py:1-6`) |
| Web | `web_search`, `web_fetch`, `download` | search + fetch (`dsh-web/src/index.ts:1-7`) | `web_search`, `web_extract`, SSRF guard (`tools/url_safety.py:1-9`) |
| Browser | `browser_*` over CDP, the person's everyday Chrome (`cuse/tools/browser.py:125-211`) | none for the agent that I found | `browser_exec`: Python over CDP; cloud, local, or the consented real profile (`tools/AGENTS.md:79-92`) |
| Desktop apps | `app_*` (UI Automation), `screen_*` (sight ladder) (`cuse/tools/app.py:1-18`; `tools/screen.py:1-19`) | CUA, macOS only, experimental, off by default (`dsh-cua-bundle/README.md:12, 40`) | `computer_use` via cua-driver, macOS/Windows/Linux (`tools/computer_use_tool.py:13-25`); Bot Desktop for Linux (`tools/bot_desktop/__init__.py:1-4`) |
| MCP | stdio client (`cuse/mcp.py:1-5`) | client + manager (package list) | stdio, HTTP, SSE, OAuth (`tools/mcp_tool.py:1-4`; `tools/mcp_oauth*.py`) |
| Code calling tools | `do_steps`, `replay`, `run_plan`; `run_code` designed (`run-code.md` §2-4) | PTC, off by default (cd §6) | `execute_code` (PTC) on: a Python script calling 7 tools over RPC, 50 calls, 5 min, 50 KB stdout (`tools/code_execution_tool.py:1-11, 43-51`) |
| Lazy loading | hosted: all up front to 40k, then fixed stubs (`registry.py:77-96`) | `defer_loading` (cd §2) | bridge tools, fixed array (`tools/tool_search.py:1-7`) |
| Other | clipboard, processes, tasks, memory, skills, session search | office, todo, workflow, schedule | image/video gen, TTS, voice, Discord/Feishu, kanban, cron, send_message (`toolsets.py:11-36`) |

Verdict: Hermes is broadest. cuse is deepest on Windows desktop apps and the person's own browser.

## 6. Safety

**cuse**:
- One gate in front of every call, strictest first: hard deny, rules, kinds worked out by code, mode,
  then a checker that may only raise (`cuse/gate.py:1-16`; `HARD_DENY` 151; `Gate.check` 1732).
  A gate error is a deny (`gate.py:14`).
- Provenance: every result's text is stored by source; before a call that leaves the PC the gate asks
  where its arguments came from; the person's own words win (`cuse/loop.py:1071-1076`;
  `cuse/gate.py:1382-1394`; `cuse/provenance.py`). Note: the header of `provenance.py:7-9` still says
  "Not wired yet", which is stale.
- Outside text wrapped as `<data>`, with a closing tag inside it defused (`cuse/prompts.py:44-52`).
- Secrets: vault types passwords into the page itself, never into a model or log (`cuse/vault.py:1-5`);
  credential paths and stores hard-refused (`gate.py:269-294`).
- Sandbox: Windows AppContainer in a job object (`cuse/sandbox/windows.py:1-11`).
- Trust store: project hooks, plugins, MCP entries stay off until the person approves their exact hash
  (`cuse/trust.py:1-5`).

**DSH**: approval policy `ask` or `never` (`dsh-user-approval/src/index.ts:64-71`); permission presets
over sandbox mode and approval policy (`dsh-permission-presets/src/index.ts:1-10`); a Windows ACL
write-restricted sandbox (`dsh-sandbox-windows-acl/src/index.ts:1-9`); experimental per-call LLM
auto-review (cd §8); per-application consent for CUA (`dsh-cua/src/application-access.ts:1-18`).

**Hermes**:
- Approval is built around **dangerous shell commands**: hardline blocks, pattern detection, then a
  prompt (`tools/approval.py:1-9`; `tools/approval_floors.py:1-7`). Default mode `smart`: an auxiliary
  LLM judges a flagged command, with shell comments stripped and the command fenced against injection
  (`hermes_cli/config_defaults.py:1657`; `tools/approval_smart.py:1-8`). Cron denies by default (1660).
- Other tools reach the human gate only through a plugin hook (`tools/approval.py:1246-1255`).
  `execute_code` scripts are approved as a whole, and a local headless session approves them
  (`tools/approval.py:1345-1358`).
- File write guards are "defense-in-depth, NOT a security boundary" (`agent/file_safety.py:1-5`).
- `/yolo` turns prompts off per session (`tools/approval_yolo.py:1-8`); it also lifts computer-use to
  "unrestricted" (`tools/computer_use/tool.py:131-153`).
- Prompt injection: results of web, browser and MCP tools are wrapped in untrusted delimiters, which are
  defused inside (`agent/tool_dispatch_helpers.py:484-493, 566-590`). A threat-pattern scan runs on
  them but is advisory: it "never blocks" (545-563; `tools/threat_patterns.py:1-8`).
- Secrets: regex redaction of logs and output (`agent/redact.py:1-5`), per-profile secret scope that
  fails closed under multiplex (`agent/AGENTS.md:136-141`); SSRF guard (`tools/url_safety.py:1-9`);
  static scan of installed skills (`tools/skills_guard.py:1-7`).
- Sandboxing: by terminal backend (docker, ssh, modal); the local backend has none (`tools/AGENTS.md:102-103`).

Verdict: cuse is strongest: every tool is gated by code, data flow is tracked, and the default is safe
without asking much. Hermes is wider (many surfaces, redaction, SSRF, skill scanning) but its gate
covers shell commands; with `/yolo` or headless runs, most of it is off.

## 7. Retries, timeouts, budgets

**cuse**: 3 retries on the same model, jittered, Retry-After honoured (`cuse/llm.py:34-53`); chain
fallback; 300 s silence timeout (`llm.py:281`); "context too long" caught and compacted
(`loop.py:737, 1694`). Budget: cost by default, $2 a run, steps and seconds off, tokens counted as new
tokens (`cuse/config.py:40-45, 101-110`). Paused and asleep time not counted (`loop.py:463-516`;
`keep-awake.md`).

**DSH** (cd §9): 5 retries with jitter and provider delays, 300 s idle watchdog, per-tool timeouts.

**Hermes**: jittered backoff with Retry-After and quota-reset parsing (`agent/retry_utils.py:1-5, 30, 121`);
3 API retries by default (`agent/agent_init.py:1292`); fallback providers and credential pools
(`hermes_cli/config_defaults.py:24`; `agent/credential_pool.py`); a cost-aware empty-reply guard
(`config_defaults.py:133-141`); a sleep-aware clock for watchdogs (`agent/sleep_clock.py:1-7`).
Budgets: iterations and an optional wall-clock budget with an 80% wrap-up notice
(`config_defaults.py:70-73`). I found **no per-run USD cap**.

Verdict: Hermes has the most retry machinery. cuse is the only one with a money cap per run.

## 8. Memory, skills, scheduling, channels, UI

| | cuse | DSH | Hermes |
|---|---|---|---|
| Memory | `MEMORY.md`, read at run start; `remember`, `memory_rewrite` (`cuse/skills.py:1-7`; `tools/memory.py:1-8`) | none found | `MEMORY.md` + `USER.md`, frozen snapshot (`tools/memory_tool.py:2-4`); memory-provider plugins (`agent/AGENTS.md:124-128`) |
| Learning | model chooses to save | none | after every turn a forked agent asks "should a skill or memory be saved?" (`agent/background_review.py:1-6`); a curator archives and merges skills when idle (`agent/curator.py:1-7`); optional write approval (`tools/write_approval.py:1-9`) |
| Skills | `skills/<name>/SKILL.md`, `skill_save` | provider registry (`dsh-skill/src/index.ts:1-9`) | skills, a hub with several sources, a static guard (`tools/skills_hub*.py`; `tools/skills_guard.py:1-7`) |
| Session search | index of past runs (`cuse/tools/memory.py:3-4`) | experimental package | SQLite FTS5 (`hermes_state_fts.py:1-2`) |
| Scheduling | Windows Task Scheduler / systemd, no approver, refused asks reported (`cuse/schedule.py:1-7`) | durable reminders, interval and cron (`dsh-schedule/src/types.ts:46, 100`) | cron ticker every 60 s in the gateway (`cron/scheduler.py:1-3`); global pause (`agent/estop.py:1-6`) |
| Channels | none built (`docs/designs/mobile.md` only) | remote access to the host over its gateway (`dsh-api-remote-access/src/index.ts:1-7`) | about 25 messaging platforms (`plugins/platforms/`: Telegram, Discord, Slack, WhatsApp, Signal, e-mail, SMS, Matrix, Teams and more); per-platform approvals (`config_defaults.py:1659`) |
| UI | Tauri app, terminal UI (`desktop/`, `cuse/tui/`) | web app, desktop, ACP | CLI, TUI, Electron desktop, web dashboard, ACP (`AGENTS.md:12-14`; `agent/AGENTS.md:79-81`) |

Verdict: Hermes is far ahead here. It is built to be a personal assistant reachable anywhere that
learns between sessions.

## 9. Computer use

**cuse** is built for it, on Windows:
- Native apps through UI Automation: reads have no side effects, input goes in the background
  first (pattern, then window message), the real pointer only when both fail, and the result says so;
  only windows the run opened are closed (`cuse/tools/app.py:1-18`).
- Windows without structure: capture one window, then structure, OCR, numbered marks, and pointing,
  cheapest first; no image leaves the PC when sending is off or a password field may be present; the
  window under the point is checked before input (`cuse/tools/screen.py:1-19`).
- Browser: the person's everyday Chrome over CDP or an extension, so sign-ins work (`cuse/tools/browser.py:125-211`).
- Vision is a separate call; the driver never carries images (cd §3).

**DSH**: CUA only on macOS, only in PTC sessions, experimental and off by default
(`dsh-cua-bundle/README.md:12, 36, 40`). Per-app consent (`dsh-cua/src/application-access.ts:1-18`).
No agent browser tool found.

**Hermes**: one `computer_use` tool through an external driver (cua-driver, MCP over stdio) on all
three OSes, "background" so it does not take the cursor (`tools/computer_use_tool.py:13-25`;
`tools/computer_use/cua_backend.py:1-7`). Capture modes `som` (numbered overlays, default), `vision`,
`ax` (accessibility tree) (`tools/computer_use/schema.py:45-49`); click by element number
(79). Hard-blocked keys such as log-out (`tools/computer_use/tool.py:41-61`). Screenshots go into the
driver's history (`tools/AGENTS.md:111-117`). Browser over CDP with an optional consented real profile.

Verdict: cuse is the most careful and the most Windows-native. Hermes is the most portable and its
one-tool design is simple for any model. DSH is behind.

## 10. Who is best per dimension

| Dimension | Best | Why |
|---|---|---|
| Loop and finish | cuse | checked finish with a cached review; others stop when the model stops |
| Prefix stability | DSH, then Hermes | tool changes without a cache break; Hermes treats the cache as a hard rule |
| Context per token | cuse | small results, no images, late compaction |
| Compaction robustness | Hermes | fallbacks, cooldowns, deterministic summary |
| Sub-agents | Hermes | batches, roles, background, prefix stagger; cuse has the provenance-carrying fork |
| Tool breadth | Hermes | |
| Code calling tools | Hermes | on by default; cuse's is designed, DSH's is off |
| Safety | cuse | every call gated by code, provenance, sandbox, vault |
| Retries | Hermes | credential pools, provider fallback, quota parsing |
| Budgets | cuse | only one with a USD cap per run |
| Memory and skills | Hermes | automatic learning loop, curator, hub |
| Scheduling | Hermes | in-process cron, pause switch, delivery to channels |
| Channels | Hermes | about 25 platforms; cuse has none |
| UI surfaces | Hermes | five surfaces |
| Computer use | cuse (Windows), Hermes (portability) | |

## 11. Ranked list: what cuse should adopt from Hermes

Estimates, not measurements.

1. **A learning pass after each run.** After `finish`, fork the run (cuse now has forks on the cached
   prefix) and ask once: "is there a memory or skill to save or fix?" Writes go through `skill_save` /
   `remember` and the gate; optionally staged for the person. Hermes: `agent/background_review.py`,
   `tools/write_approval.py`. Files: `cuse/loop.py` (`end`), `cuse/tools/agents.py` (`prepare_fork`),
   `cuse/skills.py`, `cuse/tools/memory.py`, a design file. Effort: medium (2-3 days). Benefit: high;
   it is the main reason Hermes gets better with use. Cost: one cached call per run.
2. **One messaging channel for asks and results** (Telegram first). Start a goal, receive the answer,
   answer the gate's questions from a phone. Hermes: `gateway/platforms/base.py`,
   `plugins/platforms/telegram/`, `gateway/platforms/base_exec_approval.py`. Files: `docs/designs/mobile.md`,
   `cuse/approve.py`, `cuse/app/server.py`, new `cuse/app/channels/`. Effort: large (1 week); touches the
   approval path, so Fable reviews. Benefit: high for real use; scheduled runs could then ask instead of
   refuse.
3. **A skill curator and a guard on imported skills.** Idle-time pass that archives unused skills and merges
   duplicates, never deletes; a static scan of skills from outside. Hermes: `agent/curator.py`,
   `tools/skills_guard.py`. Files: `cuse/skills.py`, `cuse/schedule.py`, `cuse/trust.py`. Effort: medium.
   Benefit: medium, grows with item 1.
4. **Accessibility tree and numbered marks in one `look`.** Hermes offers `som`/`ax`/`vision` in one
   capture and clicks by number. cuse has the same parts across `app_read` and `screen_*`; one entry
   point with a mode would save a step on mixed windows. Hermes: `tools/computer_use/schema.py:45-80`.
   Files: `cuse/tools/screen.py`, `cuse/tools/app.py`. Effort: small-medium. Benefit: medium (fewer steps).
5. **Prefix stagger for parallel children.** Hold sibling children until the first child's first token
   so they hit its cache. Hermes: `tools/delegate_tool_prefix_gate.py`. Files: `cuse/tools/agents.py`
   (`_slots` 34), `cuse/tools/tasks.py`. Effort: small. Benefit: small-medium, only for parallel delegation.
6. **Global pause switch** for scheduled runs (a file that stops new work, never kills running work).
   Hermes: `agent/estop.py`. Files: `cuse/schedule.py`, `cuse/cli.py`. Effort: small. Benefit: small, safety.
7. **Cost-aware empty-reply retry.** Fewer retries when one empty reply was expensive. Hermes:
   `hermes_cli/config_defaults.py:133-141`. Files: `cuse/loop.py` (`ask`). Effort: small. Benefit: small.
8. **Repetition guard on streamed output.** Stop a reply that loops on one fragment. Hermes:
   `agent/repetition_guard.py`. Files: `cuse/llm.py`. Effort: small. Benefit: small, mostly local models.
9. **Explicit cache breakpoints for Anthropic-style providers.** Hermes: `agent/prompt_caching.py`.
   Files: `cuse/llm.py`. Effort: small. Benefit: high only if a Claude-family driver is used; none on DeepSeek.
10. **More terminal backends (docker, ssh).** Hermes: `tools/environments/`. Files: `cuse/tools/shell.py`,
    `cuse/sandbox/`. Effort: large. Benefit: low for a one-PC harness; cuse's AppContainer covers the main case.

Not worth taking: Hermes's 50% compaction trigger (worse for cache than cuse's 256k), screenshots in
history (more tokens), and its shell-only approval model (weaker than cuse's gate).

## 12. What cuse does that neither other does

1. A checked `finish`: code checks, then a review on the driver's own cached conversation (`loop.py:1245`).
2. A gate in front of every tool, decided by code, where the model checker may only raise
   (`gate.py:1-16`).
3. Provenance: the gate knows which argument came from a web page or a private file, and a fork
   inherits that (`provenance.py`; `tools/agents.py:196-255`). `run_code` is designed to carry it into
   programs (`run-code.md` §4).
4. A USD cap per run as the default guard (`config.py:44-45`).
5. Windows UI Automation with background input first, and a sight ladder that keeps images on the PC
   when needed (`tools/app.py:1-18`; `tools/screen.py:1-19`).
6. The person's everyday browser with a vault that types passwords without the model seeing them (`vault.py:1-5`).
7. A trust store by content hash for anything a project brings that can run (`trust.py:1-5`).

## 13. Where cuse is behind

- No channels: it cannot be reached away from the PC. Hermes has about 25.
- No automatic learning: memory and skills grow only when the model decides.
- Code calling tools is not built yet; Hermes has it on by default.
- Fewer providers, no credential pools, no explicit cache breakpoints.
- Windows-first: no Linux or macOS desktop control.
- One person, one PC: no profiles served from one process, no kanban of agents, no hosted rooms.
