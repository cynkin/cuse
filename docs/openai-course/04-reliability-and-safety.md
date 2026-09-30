# 04 — Reliability, safety and verification

**Outcome:** You can explain why an agent must verify outcomes independently of
the planner, and you can choose the correct layer for a safety or recovery rule.

**Prerequisites:** Modules 01–03; reading-level regular expressions. For the
test exercises, learn pytest fixtures and `monkeypatch` before Module 05.

## 1. A plausible transcript is not evidence of success

The planner can say `done` after a click that missed. A page can show an old
"Saved" message after later form changes. Therefore the project distinguishes
action completion from outcome verification.

```mermaid
flowchart LR
    A[Planner proposes action] --> B[Is it allowed?]
    B -->|yes| C[Ground and send action]
    C --> D[Screen settles]
    D --> E[Check visible outcome]
    E -->|yes| F[Advance one subgoal]
    E -->|no / not shown| G[History, recovery or honest report]
    B -->|no| G
```

The graph converts a natural-language task into outcomes that can be checked on
screen: not *"click Save"*, but *"the form shows that it has been saved"*.
`decompose`, `baseline`, `_confirm`, `check_done`, `_skip` and `finish` form
this verification subsystem.

## 2. Why one confirmed outcome per action matters

Suppose a form is saved, then the agent ticks a box it had missed. The old saved
message is still on screen. If the graph ticks every claim that looks true after
the checkbox action, it may falsely attribute the old save to the new form
state.

`_confirm` uses the `acted` flag to confirm at most one outcome per action.
This is **verification by construction**: instead of asking vision to infer a
time relationship pixels cannot reveal, the engine uses the action order it
knows exactly.

| Weak approach | Stronger design used here |
|---|---|
| Ask a model whether the saved message is recent | preserve causal order in state |
| Trust `done` from the planner | check outstanding visible outcomes |
| Count all apparent outcomes at once | one outcome per completed action |
| Treat absence as success | report skipped outcomes explicitly |

## 3. Recovery is controlled, not endless retrying

A loop that keeps guessing is not resilient. It is an uncontrolled system with
an expensive failure mode. cuse tracks `stuck` and routes through bounded
recovery:

```mermaid
flowchart TD
    A[Action has no progress] --> B{Repeat or refused?}
    B -->|yes| C[Record useful reason]
    B -->|no| D[Check screen change and outcome]
    C --> E{stuck threshold?}
    D --> E
    E -->|first threshold| F[reflect: identify obstacle]
    E -->|limit| G[scroll / look further]
    G --> H{outcome visible?}
    H -->|yes| I[continue]
    H -->|no| J[skip and report honestly]
    E -->|not yet| K[plan next action]
```

Key patterns to study in `graph.py`:

| Problem | Recovery code | Why it differs from retry |
|---|---|---|
| Same action keeps failing | `loop.refusal`, `reject` | temporarily bar the verb and explain the failure |
| Popup covers a field | `primitives.Covered`, `act` | tell planner what obstacle exists; do not type |
| Control is below fold / other page | `primitives.NotThere`, `_look_further` | scroll or navigate before declaring it absent |
| Planner declares success early | `check_done` | verify every outstanding outcome and push back |
| Save is premature | `_saving_early`, `_recheck_before_save` | do not create a stale record |
| Screen is busy | `_settle`, `_mention_errors` | wait for a condition rather than a fixed guess |

## 4. Safety is layered because names can be wrong

The action description says what the *model believes* it will click. A grounding
result says which control it *actually found*. Safety decisions must look at both
when needed.

```mermaid
flowchart TD
    P[Planner text: click Subscribe] --> A[Action-level checks]
    A --> G[Grounding selects actual UI control]
    G --> C[Control-level consent gate]
    C -->|allowed| X[pyautogui action]
    C -->|not allowed| R[Record refusal and replan]
```

Study these safety mechanisms:

| Risk | Protection | Code area |
|---|---|---|
| destructive or external effect | explicit approval | `loop.needs_approval`, `graph.approve` |
| unsolicited subscription / cookie consent | goal and control-name consent gate | `loop.consent_target`, `control_gate` |
| invented profile details | person selects or supplies a value | `profile.py`, `_check_fill` |
| CAPTCHA / human verification | hard stop, not approval | `loop.is_blocked`, `blocked` |
| lost control of the desktop | PyAutoGUI failsafe | `primitives.py` |
| adversarial page text | remove / constrain agent-addressed instructions | `loop.strip_addressed` |

No regex list makes an agent safe. The point is to express policy in executable,
testable boundaries and give a person the final decision where it belongs.

## 5. Choose the right fix layer

When a feature request or bug arrives, make this decision first:

```text
Can a deterministic rule establish the fact?
  yes -> rule, schema, state transition or tool gate
  no  -> can an observation answer it reliably?
           yes -> targeted perception / verification request
           no  -> ask a person, narrow the task, or report uncertainty
```

Examples:

| Request | Good first home | Bad first home |
|---|---|---|
| "Never repeat a refused click" | repeat memory and router | prompt warning only |
| "Click all controls called Subscribe" | requires explicit policy and consent rules | raw `pyautogui` loop |
| "Know whether the form actually saved" | visible outcome + action order + page verdict | planner's `done` text |
| "Make VLM distinguish two buttons" | a model check / better grounding evidence | arbitrary graph edge |

## Lab: write a mini failure report

Choose one existing recovery feature. Use comments, tests and git history to
write five short lines:

1. Symptom the person saw.
2. First incorrect internal decision.
3. Contract that failed (perception, planning, grounding, governance or
   verification).
4. Structural change that prevents it.
5. Test that should fail if the change is removed.

This is the exact structure of a strong engineering interview story.

## Check yourself

- Why is a planner's `done` insufficient evidence?
- What uncertainty can the `acted` flag eliminate without a model call?
- How do `NotThere` and `Covered` describe different recovery paths?
- Why must the consent gate inspect the grounded control, not only the planner's
  description?
