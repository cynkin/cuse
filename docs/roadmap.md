# Roadmap

cuse is a course in agentic AI first and a computer-use agent second. Every task
below is chosen for the concept it makes visible, and each lists what it teaches.
Bugs that are too hard or too slow to chase go to `docs/open-issues.md`.

Status: **done**, **next**, **later**. Bench commands take over the screen — ask
before running them.

## Done so far

| Area | What exists | Concepts |
|---|---|---|
| Loop → graph | A hand-rolled ReAct loop (`agent/loop.py`), ported to a LangGraph state machine (`agent/graph.py`) | ReAct, state machines, routing as data |
| Perception & grounding | Screen descriptions, set-of-marks grounding over Windows UI Automation, pixel fallback only when a window has no controls | multimodal perception, grounding |
| Planning | The goal split into outcomes checked on screen, one outcome ticked per action, a record trusted only once this run made it | task decomposition, verification, credit for actions |
| Safety & human-in-the-loop | Consent and risky-action gates, `interrupt()` questions, unattended refusals, CAPTCHA hand-off | guardrails, HITL |
| Recovery | Held-back saves, looking again before a save, scrolling for what is not on screen, busy-page waits, covered-click detection, reflection when stuck | error recovery, Reflexion |
| Profile | Local details, questions only when the answer may differ | personalisation, asking vs acting |
| Evaluation | 17-task bench on local pages, `check_models.py` offline checks against real models, timing breakdown | evals, offline vs live testing |
| Data | Every decision recorded and labelled; dataset builder with held-out tasks | trajectories, credit assignment |

## 1. Finish the harder pages — with Fable (`docs/handoff-fable.md`, job 1)

- **Live-check reflection** on the tasks it was built for:
  `py .\scripts\bench.py --task popup --task cookies --task wizard`.
- Fable's list in `docs/open-issues.md`: consent read from a description that
  mentions a "consent banner" (3); steps skipped while blocked but done later (5, 6).
- One full bench run of all 17 tasks to confirm the original ten still pass.

*Teaches:* regression testing an agent; why one pass proves little.

## 2. Fine-tune the planner — with Fable (`docs/handoff-fable.md`, job 2); data being collected

- Collect: a few rounds of `py .\scripts\bench.py --reps 3`.
- Build: `python scripts/make_dataset.py --hold-out wizard popup`.
- Train: LoRA / QLoRA on qwen3:8b (e.g. Unsloth), export to GGUF, load in Ollama.
- Compare the tuned and base planners with `check_models.py --planner <name>` and
  the bench, on the held-out tasks especially.

*Teaches:* the data flywheel, supervised fine-tuning, overfitting, held-out evaluation.

## 3. Cheaper perception — later

About 15 vision calls a run, each reading a 1600px screenshot (~1,600 tokens);
this is where most of a run's time and GPU work goes, on every task alike.

- Narrower screenshots, with the numbered labels on marked screenshots scaled to
  stay readable; accept only if `check_models.py` and the bench hold.
  **Measured 15 September 2026** (`check_models.py --only latency --image-width N`,
  a new image every call; mean of 5):

  | call | 1600px | 1280px | 1024px |
  |---|---|---|---|
  | describe | 2.98s | 2.04s | 2.04s |
  | is_true (step check) | 1.79s | 1.16s | 1.20s |
  | look | 1.77s | 1.23s | 0.82s |
  | pick_mark (grounding) | 1.76s | 1.15s | 0.79s |

  The 1600px figures match live runs (a step check ~1.8s). Step-check accuracy is
  unchanged at 1024px (`--only verifier`, 12 cases x 5). Grounding at a smaller
  width is not yet measured: it needs the bench. The old figures here (0.51s against
  0.78s) were cache hits — the latency check sent the same image every time, and
  Ollama reuses a prompt it has already read, so it never paid for reading the
  image. It now changes a pixel per call.
- Fewer controls sent when a page has many: shortlist the ones whose names match
  the description, falling back to the full list on no match.
- Reuse a screen check instead of repeating it when the screen has not changed.
- Both models at 8k context by quantising the KV cache on the Ollama host
  (`OLLAMA_KV_CACHE_TYPE=q8_0`), measured with `ollama ps`.

*Teaches:* latency and cost budgets, accuracy/efficiency trade-offs measured, not guessed.

## 4. Security: pages that try to take over the agent — done; leftovers with Fable (job 3)

A page that hides instructions in its text is the defining risk of computer-use
agents. Done (`docs/security.md`): six attack pages in third-party content, an
offline injection check, and four defences — page text never amplified, links to
other websites gated on their real address, page text addressed to AI agents cut
out, and fills into password / verification / identity fields gated. Left with
Fable: open issues 9–12 and a live check of the fill gate.

*Teaches:* prompt injection, threat models, trust boundaries, why prompt warnings
fail and checks in code hold, defence in depth.

## 5. Memory across runs — done

- **Built** (`agent/memory.py`): a finished run keeps reflection's advice per
  site (host, or a local page's path); the next run there shows it to the planner
  as hints. Nothing is kept from a run that stopped short, or that is addressed to
  AI agents or names an address (memory poisoning). On in `demo.py`, off in the
  bench unless `--memory`.
- **Measured, 15 September 2026** (`--memory --reps 2 --task cookies`): run 1 was
  stuck on the covered Name field until reflection said to reject the cookies,
  and kept that. Run 2 read the lesson, rejected the cookies first, and never got
  stuck: no covered click, no reflection, 6 actions instead of 7, 32s against 35s.
  The first attempt kept nothing — the page address came back empty — and the log
  said nothing about it; a run with memory on now says when it has no address.
- **Not yet measured:** popup and wizard, where run 1 has to need reflection for
  there to be anything to learn (popup's run 1 closed the pop-up with × unaided).

*Teaches:* episodic memory, retrieval, credit assignment, memory poisoning.

## 6. Beyond the browser fixtures — later

- Desktop apps through UI Automation (Notepad, Settings, File Explorer).
- File dialogs: uploading and saving files.
- Read-only tasks on real websites (look something up, report it), never
  submitting anything.
- Multi-window work: copy from one app into another.

*Teaches:* generalisation, the gap between fixtures and the real world.

## 7. Agent architecture — later

- Split planner and critic into separate roles (the reflection node is the first
  step), and compare with the single planner on the bench.
- Replanning: revise the decomposed steps mid-run when the page turns out to be
  different from what the plan assumed.
- A small web UI in place of the terminal, answering `interrupt()`s from the browser.
- **Done:** a trajectory viewer. `python scripts/view_run.py --latest 5` turns
  recorded runs into pages (`runs/views/`): every decision with the exact prompt
  the planner saw and what came of it, and every reflection with what it was
  shown — recorded since 15 September 2026, for open issue 10.

*Teaches:* multi-agent patterns, plan revision, human-in-the-loop interfaces, observability.

## 8. Package the course — later

- `docs/course.md`: one lesson per concept above, each pointing at the code, the
  commit that introduced it, the test that pins it and the failure that motivated it
  (most are already written up in commit messages and `docs/conditional-steps.md`).
- Exercises: break a guard and watch the bench catch it; add a fixture; write a check.
- Decide the plain loop's future: keep it as the "before" of the graph, frozen.

*Teaches:* the whole thing, in order.
