# cuse and Claude Code compared

24 Nov 2026.

## Sources and limits

- **cuse:** this repo, from 24f09c3 on. The comparison uses `docs/compare-three.md` and
  `docs/compare-computer-use.md` for cuse's side.
- **Claude Code:** the desktop app's Code tab and CLI, as they run in this very session. Claude Code
  is closed source, so there are no file:line citations for it. Its side is drawn from the tools,
  settings and rules this session exposes, and from the public documentation as I know it.
- **Bias:** the writer *is* Claude Code. Where the gap is in cuse's favour, the claim is backed by
  cuse's code. Where a Claude Code limit is uncertain, the text says so.

**What cuse is for (the owner, 24 Nov):** not for building big apps. It writes scripts to get a task
done. So Claude Code's big-project tools (LSP, PR review, IDE plugins) count for little here. What
counts is shell and file speed, scripts that call tools, checkpoints, the browser and the desktop.

## 1. Agent loop and finish

| | cuse | Claude Code |
|---|---|---|
| Loop | Model call, then tools; silent replies are nudged and three end the run (`loop.py` `_go`) | Model call, then tools; the turn ends on a reply with no tool call |
| Finish | `finish` is checked: an acceptance list made from the request before work starts, a quick pass, then a review forked on the driver's cached conversation (`review_finish`) | No checked finish. `Stop` hooks can send the model back; `/code-review` is manual |
| Planning | Plan-first optional, `update_plan` task list, replan after compaction | Plan mode (read-only until the person approves), a task list pinned in the UI |
| Parallel tools | Neighbouring calls whose tool is marked `parallel_safe` run together | All independent calls in one reply run together |
| Caps | Steps and time off by default; $2 cost guard | None in the session; the account plan limits usage |

## 2. Models, cache, context

| | cuse | Claude Code |
|---|---|---|
| Models | DeepSeek, any OpenAI-style API, local models, fallback chains | Claude only (Anthropic API, Bedrock, Vertex, or an Anthropic-compatible URL) |
| Cache | Stable prefix; summary, finish review and forks reuse the driver's cache | Anthropic cache breakpoints, 1-hour TTL in this session |
| Compaction | Automatic at 256k or 0.8 of the window; "Compact now" in the app (`compact_asked`) | Automatic near the limit; manual `/compact` |
| Images | Latest screenshot to image-capable drivers | Screenshots in the history |

## 3. Sub-agents and parallel work

| | cuse | Claude Code |
|---|---|---|
| Children | `delegate`: fresh or fork on the cached prefix, agent files with a role, tools and level (`prepare`), worktree per child, depth 1 | `Agent` with built-in types (Explore, Plan, general) and `.claude/agents/*.md`, fork, background, worktree isolation |
| Fan-out | `task_start`/`task_result`, `run_plan` | `Workflow` scripts; side sessions the person can open, steer and split-view |
| Gate carried to children | The fork copies provenance and restricting gate memory | Children run under the session's permission mode |

## 4. Tools

| Area | cuse | Claude Code |
|---|---|---|
| Shell | `shell_run` (PowerShell), gated per call, optional AppContainer | Bash (Git Bash on Windows) and PowerShell as two tools; an OS sandbox on macOS and Linux |
| Files | read, write, edit, move, find, search (a grep), undo backups | Read, Write, Edit, Glob, Grep (ripgrep), notebooks; per-turn checkpoints and rewind |
| Scripts that call tools | `run_code`: sandboxed Python calling tools; `do_steps`, `replay` | None: a script cannot call the agent's tools |
| Web | `web_search`, `web_fetch`, `download` | WebSearch (standard and extended), WebFetch |
| Browser | The person's everyday Chrome over consented CDP or an extension; a vault types passwords; an isolated seeded browser; `browser_look`/`browser_point` | Claude in Chrome (the real Chrome through an extension) and a built-in browser pane with its own sign-ins |
| Desktop apps | UI Automation tree, background input first, sight ladder, WGC, MSAA, elevated windows through the helper | Screenshot-and-click; browsers are read-only and terminals click-only to it |
| MCP | stdio client; HTTP/SSE with OAuth planned (Hermes batch) | stdio, HTTP, SSE, OAuth; a registry; plugins that bundle MCP servers, skills and hooks |
| Output | Files and the app | Artifacts: hosted pages, decks, docs, dashboards with a shared database |

## 5. Safety and freedom

| | cuse | Claude Code |
|---|---|---|
| Who decides | One gate on every call, decided by code; a model checker can only make it stricter | Permission modes (ask, accept edits, plan, auto with a classifier, bypass), allow and deny rules, hooks |
| Data flow | Provenance: the gate knows when an argument came from a page or a private file | A written rule that tool output is data; no tracking |
| Secrets | Vault types passwords without the model seeing them | The model may never type passwords; password-manager tool where available |
| CAPTCHAs | Solved when the person turns it on (`designs/captcha.md`) | Never |
| Elevation | Admin helper after a per-task tick and one UAC click | Never |

## 6. Memory, skills, scheduling, reach

| | cuse | Claude Code |
|---|---|---|
| Memory | `MEMORY.md`, `remember`, session search | `CLAUDE.md` per project and user; file-based auto-memory with an index |
| Skills, hooks | `skills/<name>/SKILL.md`, hooks with a trust store by hash | Skills, hooks, slash commands, plugins and marketplaces |
| Scheduling | Windows Task Scheduler | `/loop`, self-paced wake-ups, cloud routines on cron, local scheduled tasks |
| Reach | Desktop app and terminal; phone remote designed (`mobile.md`) | Desktop, CLI, IDEs, web, Slack, Remote Control from a phone, cloud sessions, Agent SDK |

## 7. Who is better, for cuse's purpose

| Dimension | Better | Why |
|---|---|---|
| Checked finish | cuse | a review before "done"; cost measured in section 8, item 9 |
| Model choice and cost | cuse | any provider, local models |
| Scripts for a task | cuse | `run_code` calls tools from a script; Claude Code cannot |
| Windows desktop apps | cuse | UIA, background input, elevated windows |
| Freedom with safety | cuse | per-call code gate and provenance instead of prompts and refusals |
| Sub-agents and orchestration | Claude Code | typed agents, workflows, sessions |
| Shell and files | Claude Code | two shells, ripgrep, checkpoints and rewind |
| Reach and ecosystem | Claude Code | phone, web, Slack, plugins, artifacts, SDK |
| Scheduling | Claude Code | loops, cloud routines |

## 8. Worth taking from Claude Code, with the owner's list of 24 Nov

Every item is an addition. Effort is an estimate.

1. **Plan mode and the task list.**
   - cuse already has the task list (`update_plan`, plan-first, replan).
   - Add plan mode as an option: the run only reads until the person approves the plan in the app,
     then continues with the same cache.
   - Off by default, because cuse's default is autonomy.
   - Effort: small.
2. **Manual `/compact`.**
   - It is already built in the app as "Compact now" (`Loop.compact_asked`, `conversation.md` §2).
   - Add `/compact [what to keep]` to the terminal UI, calling the same path.
   - Effort: very small.
3. **Claude Code-style sub-agents and parallel work.**
   - cuse has agent files and forks. Add:
     - built-in types: `explore`, read-only on the helper model; `plan`, read-only, returning a
       plan;
     - background children by default, so the parent keeps working and is told when a child ends;
     - several children from one reply;
     - a small `workflow` script runner on top of `task_start` and forks.
   - Effort: medium.
4. **OS sandbox, bash and PowerShell.**
   - Add `bash_run` (Git Bash where installed) beside `shell_run`, under the same gate and the same
     AppContainer.
   - Many scripts and answers online are bash. One shell per call, as Claude Code does.
   - Effort: small.
5. **grep, sed, checkpoints, rewind.**
   - `search_text` exists. Make it ripgrep-backed, with a glob filter, output modes (files, lines,
     counts) and context lines.
   - sed-style edits are already possible through shell; `edit_file` covers exact replacement.
   - Checkpoints: `undo.py` keeps file backups. Add a per-turn checkpoint, so "rewind to turn N"
     restores the files and cuts the conversation to that turn, which the session log makes cheap.
   - Effort: medium.
6. **The real Chrome through an extension, and a built-in browser pane: is it better?**
   - On the real Chrome, the two are about even. cuse already drives the everyday Chrome over
     consented CDP, with the extension as the fallback. The extension avoids the remote-debugging
     consent and works in every profile.
   - The built-in pane is the part worth taking: a browser shown inside cuse's app, separate from
     the person's tabs, that the person can watch and take over.
     - cuse's isolated browser (seeded profile) plus the live view (`live-view.md`) gives most of
       that already.
     - Showing it as a pane in the app window is the missing piece.
   - Recommendation:
     - keep the real Chrome as the default, because sign-ins work there;
     - add the pane as the visible home of the isolated browser, so hidden-browser work can be
       watched.
   - Effort: medium (a Tauri webview showing the isolated Chrome's screencast).
7. **More MCP, skills and hooks.**
   - MCP over HTTP and SSE with OAuth is already accepted (Hermes batch).
   - Add a registry search, and plugins as bundles of MCP servers, skills and hooks in one folder,
     trusted by hash like hooks today.
   - Hook events to match Claude Code's: before and after a tool, prompt submit, stop, session
     start and end, before compaction.
   - Effort: medium.
8. **Artifacts: do they cost more tokens?** Only when one is made. Making one costs output tokens.
   - **A page costs:** a self-contained HTML report is typically 3,000 to 6,000 output tokens. A
     plain text answer is 300 to 800.
   - **In money:** about 4,500 extra output tokens per page. At DeepSeek's $0.42 per million output
     tokens, that is about **$0.002 a page**, close to a quarter of a typical cuse run ($0.008 in
     the bench run measured in item 9).
   - **When no page is made:** a `publish` tool's schema adds about 200 tokens to the prefix, which
     is cached, so about $0.000006 a call. Nothing else.
   - **Verdict:** cheap on DeepSeek. Make it a tool the model or the person asks for, not a default
     output.
9. **The checked finish: what it costs.**
   - **One measured bench run** (`20261124-122659-171723-aa95`, hard-session-search, done):
     - **Tokens:** the run used 186,279 prompt tokens and 4,435 completion tokens. Of those, the
       driver's own replies used 136,966 prompt and 3,619 completion tokens. The rest, about 49,300
       prompt and 816 completion, was the acceptance list, quick pass and review: 26% of the
       tokens.
     - **Cache:** 98% of the review's prompt tokens were cache hits, because it is forked on the
       driver's conversation.
     - **Cost:** at DeepSeek prices the check cost about $0.002 of the run's $0.008, about a
       quarter. It added 6.8 s.
   - **Over all reviewed runs** (`scripts/finish_check_cost.py`, 104 runs, every one with the forked
     review, four with more than one review):

     | Measure | Median | Mean |
     |---|---|---|
     | Checking tokens per run | 49,173 | 56,487 |
     | Share of the run's tokens | 30% | 30% |
     | Checking cost per run, DeepSeek prices | $0.0026 | $0.0033 |
     | Share of the run's cost | 33% | 35% |

     So the check is about a third of a run's cost.
   - **Bench, 24 Nov evening:** DeepSeek Flash, mixed and hard sets, one run each.

     | Set | Check on: pass | Cost | Median s | Check off: pass | Cost | Median s |
     |---|---|---|---|---|---|---|
     | mixed | 7/8 | $0.131 | 55 | 8/8 | $0.062 | 31 |
     | hard | 11/13 | $0.119 | 42 | 13/13 | $0.076 | 26 |
     | both | 18/21 | $0.250 | | 21/21 | $0.138 | |

     - With the check off, the run lost no passes and made no false "done". It cost 45% less and was
       about 40% faster.
     - The three failures with the check on were:
       - mixed-two-categories gave up after 13 asks;
       - hard-form-retry submitted twice;
       - hard-compaction never compacted.

       None of them was a false "done" caught by the check.
     - One run per arm is noisy, but nothing favours the check. Following the owner's decision,
       `[limits] review` now defaults to 0 (off) and stays as a switch.
     - The `search_text` change landed while the bench ran. With no new options used, it gives the
       same output as before.
   - **Is it worth it?** It is the one guard against a false "done", which is the costliest failure
     for a person who is away. At about a quarter of a run that is already cheap, keep it. To lower
     it: skip the forked review when the quick pass is sure, as the code already does, and keep the
     review on the cached fork.
10. **Independent calls in one reply running together: is it better?** Yes, for everything that
    does not touch the one screen.
    - cuse already runs neighbouring `parallel_safe` calls together.
    - Widen it to:
      - every read;
      - shell commands without shared files;
      - web and file tools;
      - sub-agent starts.
    - Keep desktop and browser input in order: one pointer, one focus.
    - Each call still passes the gate on its own.
    - Saving: one model round trip per extra call, typically 1.5 to 4 s each in the bench logs.
11. **Skills, hooks, scheduling and reach from Claude Code.**
    - **Skills:** loaded by name, with the description in the prefix and the body on use.
    - **Hooks:** see item 7.
    - **Scheduling:**
      - a self-paced `/loop` (a run that sets its own next wake-up);
      - cron runs beside Task Scheduler;
      - both under the existing rule that a scheduled run never gets new permissions.
    - **Reach:**
      - the phone remote (`mobile.md`), with the phone password for risky approvals (Hermes
        decision);
      - one messaging channel;
      - a small SDK over the existing one-shot `python -m cuse "goal"` and `cuse.mcp_device`, so
        other programs can drive cuse.
    - Effort: large, in batches.

Order suggested: 2, 4, 5 (search), 10, 1, 3, 7, 11, 6, 8.
