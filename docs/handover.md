# Handover: 28 Sept 2026

The state of cuse at the end of the file-management chat, for a new chat that builds
the next feature. Read `docs/status/` (features, pending, untested, issues) next;
it is kept current with every commit.

## Where things are

- Branch `everyday-browser`, last commit `59a4c4c`, pushed.
- The main checkout is `E:\PROJECTS\cuse`. Run everything with `.venv\Scripts\python.exe`: the
  system Python lacks `langgraph`.
- Ollama runs on host `wdesktop` (`http://wdesktop:11434`). Installed: MAI-UI-8B Q8_0 (vision),
  qwen3:14b (shell), qwen3:4b, deepseek-r1:8b, UI-TARS-2B, MAI-UI-2B/Q6.
- DeepSeek flash is the hosted fallback (`DEEPSEEK_API_KEY`).

## Just finished: file management (closed)

- `agent/shell.py` is the command-line agent: a ReAct loop, one command a turn,
  PowerShell or Git bash, scripts, ssh, and `web`/`fetch`/`download` through
  `agent/webtools.py`. It runs qwen3:14b and hands over to DeepSeek after the first failed command.
  Design: `docs/designs/cli-agent.md`.
- Safety:
  - `agent/commands.py` gates each command by the words it contains.
  - The goal's own words are the yes.
  - The person's real folders are append-only: read and add, never move, rename, overwrite or delete.
  - `agent/sandbox.py` is a made-up home with a before-and-after snapshot of the real folders.
- Installers come only from a site the goal names, a site this PC's details name, or a link on a page the
  run read. Never from an aggregator.
- In plans, `agent/planner.py` has a `shell` tool. Browser steps read a value
  and a shell step writes the files.
  - An `app` step that says "go to X" opens X, not a blank tab.
  - A kept shell value is answered as the value alone.
- `agent/ollama.py` has `ensure()`: a model is loaded before its first call.
  qwen3:14b gets the GPU alone; MAI-UI and qwen3:4b share it.
- Run it:
  - A mixed goal: `python scripts/demo.py "goal"` (add `--plan` to force a plan).
  - Commands only: `--shell`, plus `--sandbox` or `--fresh-sandbox`.
- Benches:
  - `scripts/bench_shell.py` (12 sandboxed goals, `--budget` 20 min): 12/12.
  - `scripts/bench_planner.py`: 20/20.
  - Live mixed plans: 3 of 4.

## Loose ends

- The planner model in config, `qwen3:8b`, is not installed on wdesktop. Install it or point config at
  qwen3:4b.
- `tests/test_bench.py` has 4 failures from the owner's uncommitted `scripts/bench.py`, not from
  committed code.
- The owner must delete these by hand:
  - `Downloads\617.14-desktop-...exe` (a wrong NVIDIA driver);
  - `Downloads\Driver Installers` (copies only).
  - `Downloads\Mixed Tests` holds test files, and can go too.
- Known weak spots:
  - The NVIDIA driver lookup works in 2 of 4 runs.
  - qwen3:4b plans sometimes keep several values where one is meant.
  - The sandbox is a fence of words, not an OS jail.

## Candidates for the next feature (from `docs/status/pending.md`)

1. Replanning when a plan step fails. Today the run stops and names the step.
   LangChain plan-and-execute's replanner; `docs/designs/planning.md`.
2. A GIF or HTML page per run: steps, screenshots, choices, cost. The owner asked for it "later".
3. Zoom into a screen region, and free mouse paths (press, move, release) for sliders and drawing.
4. Deletes to the Recycle Bin, for tidying real folders.

## The owner's standing rules

- cuse is a learning project (an agentic AI course), so steer toward teachable concepts.
- The owner uses he/him.
- Commit only your own files. His uncommitted files stay his:
  - README.md
  - agent/advisor.py
  - agent/native/window.py
  - agent/policy.py
  - policy.toml
  - scripts/bench.py
  - docs/designs/signed-out.md
  - docs/openai-course/
  - tests/fixtures/mouse/
- Update `docs/status/*` in the same commit as each feature. Push to `everyday-browser`.
- Write files with Write/Edit. Bash commands over about 8K characters fail; run scripts by path.
- Never kill apps by name; close only processes a script started.
- Live runs on his screen:
  - They need a yes; say how many runs first.
  - Stay quiet while they run, as chat output raises the Claude window.
- Benches need no yes, but cap them at 20 minutes, since they load the GPU.
- Autonomy over approvals: the goal's own words are the yes. Nothing is ever permanently deleted without him.
- Hard problems go to `docs/open-issues.md`, one at a time.
- One-off errors are not worth fixing; test across varied cases instead.
