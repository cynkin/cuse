# cuse: an OpenAI/Codex-guided course in agentic systems

This is a fresh course written for this repository. It is not copied from the
existing `docs/course/` material, and it deliberately treats the code as the
primary textbook.

`cuse` is a local-first computer-use agent: a vision model observes the screen,
a planner chooses one action, and Python sends the mouse or keyboard event. The
project has two orchestration implementations: a readable Python loop and a
LangGraph state machine. That makes it an unusually good codebase for learning
how agents work rather than only how to call one.

## What you will be able to do

By the end, you should be able to:

1. find a feature from its user-visible behaviour to the function that implements it;
2. change the agent safely, with a regression test and an evaluation plan;
3. explain the agent's perception, decision, action and verification loop in an
   interview or resume;
4. explain LangGraph state, nodes, routes, reducers, checkpoints and interrupts;
5. adapt the same design to a bounded automation problem at a company; and
6. distinguish an LLM demo from a dependable agent system.

## The system you will learn

```mermaid
flowchart LR
    U[Goal from a person] --> G[graph.py: LangGraph orchestration]
    G --> P[loop.py: planner prompt and action schema]
    P --> L[Local text model via Ollama]
    G --> V[vision.py: screen questions]
    V --> M[Local vision model via Ollama]
    G --> S[primitives.py: screenshots and actions]
    S --> UI[Windows UI and browser]
    G --> T[Verification, safety, trace and tests]
    T --> G
```

This is the important loop, not the individual model calls:

```mermaid
sequenceDiagram
    participant Person
    participant Graph as LangGraph
    participant Vision
    participant Planner
    participant OS as UI Automation / pyautogui
    Person->>Graph: Goal
    Graph->>Vision: Describe current screen
    Vision-->>Graph: Observation
    Graph->>Planner: Goal + observation + history
    Planner-->>Graph: One structured action
    Graph->>Graph: Apply safety and repeat checks
    Graph->>OS: Perform grounded action
    OS-->>Graph: New screen state
    Graph->>Vision: Verify visible outcome
    Vision-->>Graph: Yes / no / not shown
```

## Before you begin

You need working knowledge of Python functions, dictionaries, exceptions,
imports, and the command line. You do **not** need NumPy, pandas, PyTorch, or
model training to complete this course.

Notes on intentionally skipped prerequisites:

| Topic | Why it matters here | Required level | Learn before which module |
|---|---|---|---|
| Python typing (`TypedDict`, `Annotated`, `Optional`) | describes LangGraph state | read code comfortably | 03 |
| JSON and HTTP | model calls in `agent/ollama.py` | basic | 02 |
| Pillow / image pixels | screenshots and change detection | basic | 02 |
| `pyautogui` | the OS action boundary | basic | 02 |
| `pytest`, fixtures, `monkeypatch` | safe agent testing | working level | 05 |
| Regular expressions | deterministic safety rules | reading level | 04 |
| Git branches, diff, log, blame | safe modification and investigation | working level | 05 |
| NumPy / pandas | not used by the runtime | not required | optional data analysis |
| PyTorch / GPU fine-tuning | not used by the runtime | not required | optional extension |

Set up the project before Module 1:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

The unit tests never send input. Do not run a live `scripts/demo.py` or
`scripts/bench.py` until you understand that those scripts can control your
mouse and keyboard. Use `--dry` first.

## Curriculum

| Module | Deliverable | Estimated study time |
|---|---|---|
| [01 — Navigate one real run](01-navigate-a-run.md) | a traced action path and a code-search map | 2–3 hours |
| [02 — Agentic AI through cuse](02-agentic-ai.md) | an explanation of the observe-decide-act-verify loop | 3–4 hours |
| [03 — LangGraph without magic](03-langgraph.md) | a diagrammed state-machine trace and a checkpoint experiment | 4–5 hours |
| [04 — Reliability, safety and verification](04-reliability-and-safety.md) | a failure classification and safety design note | 3–4 hours |
| [05 — Debug and modify safely](05-debug-and-modify.md) | a tested, reviewable change on your own branch | 4–6 hours |
| [06 — Transfer the design and present it](06-transfer-and-resume.md) | a company-ready design sketch and honest resume bullets | 2–3 hours |

Work sequentially for the first pass. The modules use this repeated learning
cycle:

```mermaid
flowchart LR
    A[Read a small code path] --> B[Predict its behaviour]
    B --> C[Run a safe test or dry run]
    C --> D[Inspect trace, assertion or diff]
    D --> E[Change one thing]
    E --> F[Add / run a focused test]
    F --> A
```

## OpenAI reference material

The project itself uses Ollama and LangGraph; you do not need an OpenAI API key
for the course. When comparing this repository's manual orchestration with
current OpenAI managed agent tooling, use the [official OpenAI Agents API
overview](https://developers.openai.com/api/docs/guides/agents-api/overview) as
the source of truth. It defines the current concepts of agents, environments,
sessions, events, tools and managed execution. The comparison is educational;
it is not a migration plan.

## Definition of done

You have completed the course when you can take a failed transcript, identify
the first incorrect decision, name the responsible layer, reproduce it with a
test or model check, and explain why your fix belongs in code rather than just a
prompt.
