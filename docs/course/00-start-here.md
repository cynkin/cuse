# Start here: agentic AI, by building a computer-use agent

This course teaches agentic AI through one real project: **cuse**, an agent that
reads your screen, decides what to do, and uses the mouse and keyboard to do it,
running entirely on local models.

By the end you should be able to:

- explain how an LLM agent works, from tokens and context windows up to planning,
  verification, recovery, safety and evaluation;
- find your way around this codebase, read a run's transcript, and track a bug
  down to the function that caused it;
- change the agent with confidence: add an action, a safety rule, a test page, a
  model check, a graph node;
- describe the project well on a resume and in an interview.

It assumes you know some Python and nothing about AI.

## How to read it

Read the chapters in order the first time. Each one has:

- **Prerequisites**: what you should know first. Where the course skips a topic, it
  names it here so you can learn it elsewhere. A high-level idea is often enough
  to keep reading, so do not stop for every item.
- **Concepts**: the ideas, from the ground up.
- **In this codebase**: where each idea lives, by file and function name. To find a
  function, search for `def name(` in your editor (Ctrl+Shift+F in VS Code or
  PyCharm). Line numbers are not given because they move with every change.
- **Try it**: something to run or change.
- **Check yourself**: questions you should be able to answer before moving on.

Keep the code open beside the text. The goal is not to read about the code but to
read the code.

## The whole thing on one page

```
 you: "fill in this form with my details, then save"
          |
          v
 +----------------------- the agent (agent/graph.py) --------------------------+
 |                                                                               |
 |  decompose  -> split the goal into outcomes you can see on screen             |
 |  baseline   -> tick off any that are already true                            |
 |                                                                               |
 |  repeat:                                                                      |
 |    perceive -> screenshot -> vision model describes the screen               |
 |    (reflect)-> if stuck: "what is really in the way?"                        |
 |    plan     -> text model picks ONE action: fill / click / select / ...      |
 |    route    -> repeats, refusals, questions, looks, "done"                   |
 |    approve  -> safety gates: risky? consent? made-up value? save too early?  |
 |    act      -> find the control on screen, click/type with pyautogui         |
 |    check    -> did the screen change? is the current outcome now true?       |
 |                                                                               |
 |  finish     -> report what was done and what could not be                    |
 +-------------------------------------------------------------------------------+
          |                          |                          |
          v                          v                          v
   Ollama host (LAN)          Windows UI Automation        pyautogui
   planner: qwen3:8b          (the real controls and       (mouse and keyboard)
   vision:  MAI-UI-8B         their names and positions)
```

Two engines do the same job:

- `agent/loop.py` is a plain `for` loop you can read top to bottom. It is the
  reference version.
- `agent/graph.py` is the same agent as a LangGraph state machine, plus step
  tracking, recovery and human-in-the-loop questions. This is the one that runs.

## Chapters

| # | Chapter | You will learn | Time |
|---|---|---|---|
| 01 | [Python foundations](01-python-foundations.md) | The Python features and libraries this code leans on | 2–6 h |
| 02 | [LLMs from zero](02-llms-from-zero.md) | Tokens, parameters, quantization, context, KV cache, VRAM, sampling, structured output, Ollama | 4–6 h |
| 03 | [Seeing the screen](03-vision-and-grounding.md) | Vision models, screenshots as tokens, grounding, set-of-marks, UI Automation, change detection | 3–4 h |
| 04 | [Agents and the ReAct loop](04-agents-and-the-react-loop.md) | What makes something an agent, actions, observations, history, budgets; `loop.py` line by line | 3–4 h |
| 05 | [LangGraph: agents as state machines](05-langgraph.md) | State, nodes, edges, reducers, checkpoints, interrupts, runtime config; `graph.py` mapped | 4–5 h |
| 06 | [Planning, verification and recovery](06-planning-verification-recovery.md) | Decomposition, outcome tracking, stuck detection, recovery, Reflexion, credit assignment | 4–5 h |
| 07 | [Safety and humans in the loop](07-safety-and-human-in-the-loop.md) | Guardrails in code, consent, approvals, questions, privacy, prompt injection | 2–3 h |
| 08 | [Evaluation and debugging](08-evaluation-and-debugging.md) | Unit tests with fakes, model checks, the live bench, reading transcripts, a debugging playbook | 4–5 h |
| 09 | [Codebase map and cookbook](09-codebase-map-and-cookbook.md) | Every file's job, the life of one step, recipes for common changes | 2–3 h, then as reference |
| 10 | [Mastery, projects and your resume](10-mastery-and-resume.md) | Skill ladder, graded exercises, resume bullets, interview questions, what to learn next | ongoing |
| 11 | [Glossary](11-glossary.md) | Every term, in a sentence | reference |

## Prerequisites across the course

You do not need all of this before starting. Chapter 01 covers what matters most.

| Topic | Needed for | How deep | Where to learn it |
|---|---|---|---|
| Python: functions, classes, dicts, exceptions, modules | everything | solid | The official Python tutorial; Real Python |
| Python typing: `TypedDict`, `Optional`, `Annotated` | ch. 05 | reading level | Python `typing` docs |
| Regular expressions (`re`) | ch. 04, 07 | reading level | regex101.com, with its explanation pane |
| JSON and HTTP requests (`json`, `requests`) | ch. 02 | basic | `requests` quickstart |
| Images as pixel arrays (Pillow/PIL) | ch. 03 | basic | Pillow tutorial |
| `pytest`: tests, fixtures, `monkeypatch` | ch. 08 | working | pytest "Get started" and "How to monkeypatch" |
| git: log, diff, blame, commit | ch. 08, 09 | working | Pro Git, chapters 1–3 |
| Command line (PowerShell) | everything | basic | any intro |
| How neural networks learn (weights, training) | ch. 02 | intuition only | 3Blue1Brown, "Neural networks" videos |
| Transformers and attention | ch. 02 (KV cache) | intuition only | Jay Alammar, "The Illustrated Transformer"; Karpathy, "Intro to Large Language Models" |
| State machines | ch. 05 | intuition | any "finite state machine" explainer |
| Windows accessibility / UI Automation | ch. 03 | intuition | Microsoft "UI Automation overview"; Chrome DevTools accessibility pane |
| numpy / pandas | not used here | none | skip, unless you do the fine-tuning module |
| PyTorch / GPU training | the roadmap's fine-tuning module only | later | Hugging Face LLM course, Unsloth docs |

## Set up to follow along

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
pytest                          # about 420 tests, no GPU or screen needed
```

`pytest` never touches your mouse or screen. Anything under `scripts/` that says it
takes over the screen will: read its docstring first.

Other documents in the repo worth knowing:

- `README.md`: the design notes, with the reasoning behind most choices.
- `docs/conditional-steps.md`: a case study of eight live failures on one form,
  and what finally fixed them. Read it after chapter 06.
- `docs/open-issues.md`: known bugs, with evidence and suggested fixes.
- `docs/roadmap.md`: what is left to build, by what it teaches.
- `docs/handoff-fable.md`: a self-contained brief for the harder pages and fine-tuning,
  handy as an example of handing an agent project to another developer.
- `git log`: every commit message says what broke and why the fix is right. It is
  the project's lab notebook (chapter 08 shows how to search it).
