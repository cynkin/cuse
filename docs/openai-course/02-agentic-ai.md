# 02 — Agentic AI through cuse

**Outcome:** You can explain what makes `cuse` an agent, what an LLM does and
does not guarantee, and why a model call alone is not an agent system.

**Prerequisites:** Module 01; basic JSON and HTTP. For the image-specific parts,
you need basic Pillow concepts and familiarity with `pyautogui`. You do not need
NumPy, pandas, PyTorch or neural-network calculus.

## 1. A useful definition of an agent

An agent is software that repeatedly observes a situation, decides a next
action, acts through a tool, and uses the result to decide what to do next under
explicit limits. It is not defined by the presence of an LLM.

```mermaid
flowchart LR
    Goal --> Observe
    Observe --> Decide
    Decide --> Guard[Validate and authorize]
    Guard --> Act
    Act --> Observe
    Guard -->|budget, safety, or human stop| Report
```

A one-shot prompt—"summarise this text"—has a model but no action-feedback loop.
A fixed ETL script loops but does not choose a next action from an uncertain
environment. `cuse` is agentic because it selects one action after seeing the
screen, then observes again.

## 2. The four agent contracts in this repository

The code has four contracts. Learn these rather than memorising filenames.

| Contract | Input → output | Main code | Failure example |
|---|---|---|---|
| Perception | pixels → description / yes-no answer | `vision.py` | model says a popup is absent when it covers a form |
| Decision | goal + observation + history → one action | `loop.plan` | model suggests an action already tried |
| Actuation | action description → OS event | `primitives.py` | click targets a nearby control |
| Governance | proposed / grounded action → allow, deny, ask | `loop.py`, `graph.py` | model tries to accept marketing without permission |

The system is safer and debuggable because the contracts are separate. A planner
never gets direct permission to click arbitrary coordinates.

### Example: same task, two different failures

Goal: *Save the form with the name Ana.*

```text
Failure A: planner chooses "click the Save button" before filling the name.
Category: decision / planning.

Failure B: planner chooses "fill the Name field = Ana", but grounding selects
the newsletter box because it is visually nearby.
Category: grounding / actuation.
```

These should have different fixes and different tests. A larger model may help
Failure A but cannot prove it selected the right OS control in Failure B.

## 3. Structured action is a design decision, not a convenience

The planner is asked to produce a constrained verb and argument, for example:

```text
click: the Save changes button
fill: the Email field = ana@example.com
look: What error message is visible under the phone field?
```

`loop.py` owns `VERBS`, `SCHEMA`, `action_schema`, `parse_action` and the
planning prompt. This acts as a boundary:

```mermaid
flowchart LR
    FreeText[Untrusted model text] --> Schema[Action schema]
    Schema --> Parsed[verb + argument]
    Parsed --> Route[Graph route]
    Route --> Guard[Safety / repeat / consent checks]
    Guard --> Tool[Specific primitive]
```

A schema prevents some impossible output shapes. It does **not** prove that the
description is correct, the action is safe, or the task is complete. That is why
the project has gates and verification after schema validation.

## 4. Observation is evidence, not truth

The vision model receives a screenshot and returns a description or a short
answer. That answer is evidence whose reliability depends on image scale, page
layout, model capability and prompt wording. The project therefore checks
different things with different mechanisms:

| Fact needed | Stronger source in cuse |
|---|---|
| Where is a readable Windows control? | UI Automation rectangle, via set-of-marks |
| Is the screen different after an action? | low-resolution fingerprint comparison |
| Does a visible outcome appear? | targeted visual yes/no question |
| Was a value invented by the model? | profile / goal lookup and human choice |
| Was a risky action approved? | code gate and interrupt |

This is a general agent-engineering pattern: use a model for ambiguity; use
deterministic systems for facts they can establish.

## 5. Agent state is the working memory

Without state, every planner call would forget the goal's progress and repeat
the same action. `graph.State` stores the currently relevant facts: goal,
current subgoal, observed screen description, action history, recent attempts,
safety decisions and counters. It does *not* put a raw screenshot in state;
the persistent state must be serializable, so it keeps a smaller fingerprint.

This distinction is worth saying in an interview:

> The screenshot is an input resource used for a model call; the fingerprint and
> textual outcome are durable evidence in the agent's state.

## 6. How this maps to OpenAI agent terminology

The exact implementation in this repo uses local Ollama models and LangGraph.
It is still useful to compare its parts with current OpenAI terminology:

| cuse concept | Comparable OpenAI concept | Important difference |
|---|---|---|
| `graph.State` plus a run id | session state | cuse owns state shape and storage |
| `primitives.act` | a function / computer-style tool | cuse owns the Windows executor |
| `route` and graph edges | orchestration | cuse explicitly wires every route |
| `trace.Trace` | tracing / observability | cuse writes its own trajectory format |
| `interrupt()` | human-in-the-loop continuation | cuse chooses the prompt and resumption UI |

OpenAI's current Agents API describes an agent as a model with instructions and
available tools, an environment, a persistent session, and streamed events. It
also offers managed execution that can handle orchestration, recovery and
context compaction. Use the [official Agents API overview](https://developers.openai.com/api/docs/guides/agents-api/overview)
for current platform details; do not assume this repository is using that API.

## Lab: identify one non-agentic shortcut

Pick one part of the loop and replace it mentally with a shortcut:

- remove re-observation after `pyautogui.click`;
- accept `done` directly from the planner; or
- replace UI Automation grounding with an arbitrary coordinate in the prompt.

For each, answer:

1. Which contract disappears?
2. What kind of false success becomes possible?
3. Which test or benchmark verdict would expose it?

## Check yourself

- Why is an LLM completion not automatically an agent?
- Which layer determines *what* to click, and which determines *where* to click?
- What safety guarantee does a structured output schema not provide?
- Why should a screenshot not be blindly stored in checkpointed graph state?
