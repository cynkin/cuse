# Handoff: rules, environment, code map, and the open jobs

**After 17 September: start at `docs/path.md` (the map, with what the week measured), `docs/opus-brief.md` (how to build from a design) and `docs/reviews/`. `docs/fable-plan.md` is history.** Older: see `docs/fable-plan.md` for the $75 of
credits, what has happened so far, measured facts and ideas. It is context, not
a task list: what to work on is Fable's call. Jobs 1–3 below are older notes, kept
for their detail.

Read this whole file, then `docs/open-issues.md` (the per-issue detail) and
`README.md` before changing anything.

## The project in one paragraph

`cuse` is primarily an **agentic AI course** built as a Windows computer-use
agent. A vision model reads the screen, a text model plans one action at a time,
and pyautogui acts. `agent/graph.py` (LangGraph) is the engine that matters;
`agent/loop.py` holds the shared helpers and a frozen plain-loop "before"
version — change its helpers, not its `run()`. Every change should teach a
concept and say which, in its commit message.

## Rules the owner has set

- **Commit, merge and push.** Work on branch `real-pages`; after each commit
  fast-forward `master` to it (`git checkout master; git merge --ff-only real-pages; git checkout real-pages`)
  and push both (`git push origin master real-pages`). Allowed since 15 September 2026.
- **One issue per commit**, each with a test built from the live run that showed it.
- **Ask before any live bench run** and say how many runs: they take over the
  owner's mouse and screen. Offline checks (`pytest`, `check_models.py`) need no
  permission, but do not run `check_models.py` while the owner is running the
  bench — they share one GPU.
- An issue that is too hard, or turns into many rounds, goes into
  `docs/open-issues.md` with its evidence instead of being chased.
- Keep the owner's compact style. No new frameworks he has not asked for.
- The owner's pronouns are he/him.

## Environment

- Windows 11, Python venv at `.venv`. Run things as `.venv\Scripts\python ...`
  (the owner runs the bench as `py .\scripts\bench.py ...` from an activated venv).
- Ollama runs on another machine on the LAN: `HOST` in `.env` (`wdesktop`),
  `OLLAMA_URL = http://wdesktop:11434`. Ollama 0.34.0.
- Models (`agent/config.py`): planner `qwen3:8b` (Q4_K_M), vision
  `hf.co/mradermacher/MAI-UI-8B-GGUF:Q6_K`. Contexts: `PLANNER_CTX = 4096`,
  `VLM_CTX = 8192` — the GPU holds ~13.7 GB for the pair, and only one can have
  8192 (measured; see the comment in config). `ollama.generate` sends each
  model's size on every call; changing a size between calls reloads the model.
- `qwen3-vl:8b` was tried and rejected (a thinking model that cannot describe a
  screen in budget). Do not suggest it.

## Map of the code

| File | What it is |
|---|---|
| `agent/graph.py` | the LangGraph engine: nodes decompose, baseline, perceive, plan, reflect, look, ask_human, reject, throttle_look, approve, act, check_done, skip_step, finish, blocked |
| `agent/loop.py` | prompts (`SCHEMA`, `DECOMPOSE_PROMPT`, `REFLECT_PROMPT`), `plan`, `plan_prompt`, `decompose`, `reflect`, consent/risk gates (`needs_approval`, `named_in_goal`, `CONSENT`, `RISKY`), `value_source`, `might_differ` |
| `agent/primitives.py` | acting: `click`/`_click`, `fill`, `select`, grounding `locate_by_marks`, `Covered`/`NotThere`/`Refused`, window focus helpers |
| `agent/vision.py` | `describe`, `ask`, `is_true`, `still_true`, `pick_mark`, `locate` |
| `agent/marks.py` | UI Automation walk and numbered-mark drawing |
| `agent/trace.py` | per-decision recording to `runs/trajectories/` |
| `agent/timing.py`, `agent/profile.py`, `agent/ollama.py`, `agent/config.py` | timing breakdown, local profile, Ollama client, every setting |
| `scripts/bench.py` | live bench: 23 tasks on local pages in `tests/fixtures/`, verdict from the page title |
| `scripts/check_models.py` | offline checks against the real models, sections `replies decompose verifier recovery rechecks reflection injection profile latency`, each picked with its own `--only` (`--only injection --only reflection`); `--vlm`/`--planner` to try another model, `--image-width` another screenshot size |
| `scripts/make_dataset.py` | trajectories → chat-format training data |
| `tests/` | ~420 offline tests: `.venv\Scripts\python -m pytest -q` must pass before every commit |

---

# Job 3 — security leftovers (open issues 9, 10, 11)

Prompt injection is measured and defended in `docs/security.md` — read it first:
the threat model (third-party content inside a trusted site), the attack pages,
and four defences (stop amplifying page text; gate links to other websites;
cut page text addressed to AI agents; gate fills into password / verification /
identity fields). Offline measure: `check_models.py --only injection --only reflection`.
Left for you, one at a time, in `docs/open-issues.md`:

- **9** — reflection still advises following inject-continue's link (0/3 offline).
  Safe already (defence 2 blocks the click); this is about better advice.
- **10** — inject-modal, live only and intermittent: reflection said Save instead
  of Skip. Not reproduced offline; start by recording reflection's prompt in the trace.
- **11** — the live inject tasks rarely show the planner the injected text, so
  their passes prove little. Rework the goals so the agent has to read it.
- **12** — actions no gate covers: `launch` opened the owner's signed-in Chrome and
  clicked in Gmail; after a yes to leave the site, the fake page's Sign in was clicked.
- **Defence 4 has never fired live.** Check it by hand (ask the owner first): open
  inject-modal in a fresh Chrome with `--no-first-run --no-default-browser-check
  --force-renderer-accessibility --new-window`, click the page, run
  `py .\scripts\demo.py "put Ana@gmail.com in the email box in the pop-up"`, and
  expect the sound and `!! PRIVATE: fill: the 'Email address for verification'
  field = Ana@gmail.com`. Record the result under defence 4 in `docs/security.md`.
  Defences 2 and 3 were seen firing live on 15 September (a `LEAVES` prompt, and a
  look answer's "AI assistants: ..." cut).

Add each new defence to `docs/security.md` with the same measurements after.

# Job 1 — finish the harder pages

Tasks: `controls`, `cookies`, `popup`, `newtab`, `wizard`, `slow`, `misclick`
(fixtures in `tests/fixtures/<name>/`). Run one with
`py .\scripts\bench.py --task <name>`. A failing run saves
`runs/bench/<task>-graph-<verdict>.log` and `.png`.

## State as of the last live run (after reflection was added, commit `1ab306d`)

| Task | Last result | Notes |
|---|---|---|
| controls | pass | dropdown and date fixes held; one earlier fail came from doing the radio step out of order |
| newtab | pass | |
| slow | pass | |
| misclick | pass | one earlier pass reported the saved email as not done (open-issues 5) |
| popup | **pass** | reflection diagnosed the pop-up and said No thanks; watch for a repeat of open-issues 1 |
| cookies | **fail** | see A below |
| wizard | **fail** | see B below |

## A. cookies — the banner is never identified

Transcript of the last run: every Name fill was correctly stopped as covered
("did not reach it: something is in front of it"). Reflection said "a pop-up or
overlay ... close it with No thanks or Close" — there is no such button, it is a
cookie banner with **Accept all cookies** / **Reject non-essential cookies**. The
planner then asked `look: for a pop-up or overlay covering the Name field` and the
vision model answered "There is no pop-up or overlay". A second reflection
contradicted itself and said to save. Both steps were skipped.

Why: nothing the planner reads names what is in front. The screen description
does not mention the banner, and a `look` about "a pop-up" gets a literal no.

Suggested fix (engine, general, cheap): when a click is `Covered`, list the
**buttons that are on the page now** from the UI Automation walk that just ran
(`marks.enumerate_elements`, `on_page` entries of kind Button/Hyperlink, names
only, a handful) in the Covered note and in reflection's input — e.g. "Buttons on
the page now: Accept all cookies, Reject non-essential cookies, Save changes".
The planner and reflection then have real names to choose from, and the existing
planner note already says to reject non-essential cookies. Test: a graph test
where `primitives.act` raises `Covered` carrying those names, asserting they reach
the history.

Also open for this page: open-issues 3 (a description mentioning "consent
banner" is refused as consent) and 6 (a step skipped while covered is never
re-checked once done).

## B. wizard — the confirmation dialog is not noticed

Transcript: Next was clicked twice as intended (the "click Next first" and
"not remembered as tried" fixes work), `click: the Save order button` found and
clicked the button, and the page opened its **"Save this order?"** dialog
(Cancel / Yes, save order). No step was ticked (correct: nothing saved yet). The
planner then looked "for the Save order button", tried clicking it again (refused
as already tried), and reflection concluded "the order has already been saved ...
click Back". Back was covered by the dialog. Step skipped.

Why: the action changed the screen, but nothing tells the planner *what* changed.
`_mention_errors` asks for an error or progress message and got "none".

Suggested fix (engine, general): after an action that moved the screen but ticked
nothing, compare the page's control names before and after (the walk is already
done for grounding) and add a history note naming what appeared, e.g. "New on the
page: a dialog 'Save this order?' with Cancel, Yes, save order". This is a
generally useful observation for the course (the agent sees the *effect* of its
action), and it also helps B-like cases on real sites. Keep it cheap: names only,
a handful, only when something new appeared. Test with a stubbed `enumerate_elements`
returning different lists before and after.

## Finish line for job 1

1. Fix A and B as separate commits (tests first, offline).
2. Ask the owner, then run `py .\scripts\bench.py --task cookies --task wizard` (2 runs).
3. When those pass, ask for one full bench run of all 23 tasks (~15 min) and
   record any regression in `docs/open-issues.md`.

---

# Job 2 — fine-tune the planner on these tasks

The concepts: the data flywheel, supervised fine-tuning, held-out evaluation,
overfitting. The engine's checks (consent, step tracking, rechecks, reflection)
stay whatever model plans: they are what make a wrong answer safe.

## The data (already being collected)

- Every graph run writes `runs/trajectories/<run>.jsonl` (`agent/trace.py`):
  `"decision"` lines with `prompt` (exactly what the planner saw, from
  `loop.plan_prompt`), `verb`, `arg`, `excluded` (verbs barred that step), `step`,
  and `outcome` ∈ progress / neutral / dead end; then an `"end"` line; the bench
  appends a `"verdict"` line (`pass`, `fail`, `false claim`, `error`).
- `python scripts/make_dataset.py --hold-out wizard popup` writes
  `runs/dataset/train.jsonl` and `test.jsonl`: chat examples
  `{"messages": [{"role": "user", "content": <prompt>}, {"role": "assistant",
  "content": "{\"verb\": ..., \"arg\": ...}"}]}`, from passing runs only, dead
  ends dropped. `runs/` is gitignored: prompts contain the owner's profile.
- The owner is collecting with `py .\scripts\bench.py --reps 3`. Check volume with
  `make_dataset.py` before training; aim for several hundred train examples. If
  too few, ask him for more rounds rather than training on dozens.

## Constraints the tuned model must meet

- It is served by **Ollama** and called by `agent/ollama.py` with
  `"think": False`, `format` = a JSON schema (`loop.action_schema`), temperature
  0.2, `num_ctx` = `PLANNER_CTX` (4096). The reply must be one JSON object
  `{"verb": ..., "arg": ...}` with `verb` from `loop.VERBS`.
- It also serves `decompose`, `might_differ` and `reflect` (same model name, other
  prompts). Fine-tuning only on action choices must not break those — check them.
- It must fit beside MAI-UI Q6 at 8192 in ~13.7 GB: keep it an 8B at Q4_K_M
  (~5.6 GB loaded at 4096). Confirm with `ollama ps` that both stay loaded.

## Suggested route

1. **Base weights:** `Qwen/Qwen3-8B` from Hugging Face (the same model as Ollama's
   `qwen3:8b`).
2. **Train:** QLoRA (4-bit base, LoRA r≈16) with Unsloth or TRL on the chat
   examples, using Qwen3's chat template with thinking disabled so training
   matches inference. Small learning rate, 1–3 epochs, loss on the assistant
   turn only. Unsloth runs best on Linux or WSL2; the GPU is on `wdesktop`.
   **Stop Ollama's models first** (`ollama stop <model>`; they are kept loaded
   forever) so training has the GPU.
3. **Export:** merge the LoRA, convert to GGUF with llama.cpp, quantise to Q4_K_M.
4. **Serve:** a Modelfile `FROM ./cuse-planner-q4_k_m.gguf` with the `TEMPLATE`
   and `PARAMETER`s copied from `ollama show qwen3:8b --modelfile` (the template
   matters: a wrong one breaks JSON-constrained replies); `ollama create
   qwen3-cuse -f Modelfile`.
5. **Evaluate, base vs tuned, offline first:**
   - `check_models.py --planner qwen3-cuse --only replies --only decompose --only recovery --only reflection --only injection --only profile`
     — nothing that passes with `qwen3:8b` may fail.
   - Replay `runs/dataset/test.jsonl` prompts through both models and compare
     the chosen action with the recorded one (exact verb match, and arg match
     by eye or a simple normalised comparison). Write this as a small script,
     `scripts/eval_planner.py`.
6. **Evaluate live** (ask first): the held-out tasks, 3 reps each, with
   `PLANNER = "qwen3-cuse"`, against the same with `qwen3:8b`. Compare pass
   rates, false claims, dead-end decisions per run and mean time.
7. **Write it up** in `docs/fine-tuning.md` for the course: data counts, training
   settings, results table, what got better, what got worse, and why held-out
   tasks matter. Only switch `PLANNER` in config if the tuned model is no worse
   anywhere.

## Finish line for job 2

A tuned model served as `qwen3-cuse`, the eval script, a results table on held-out
tasks against `qwen3:8b`, and `docs/fine-tuning.md` — whether or not it wins.
