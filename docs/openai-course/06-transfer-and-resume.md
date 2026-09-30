# 06 — Transfer the design and present it

**Outcome:** You can design a comparable company automation with bounded scope,
and describe this project honestly on a resume and in an interview.

**Prerequisites:** Modules 01–05. For a production implementation, learn your
company's security, access-control, logging, privacy and incident-response
requirements; this repository cannot supply those policies for you.

## 1. Reuse the pattern, not the mouse clicks

At a company, the right tool might be an internal API, SQL query, ticketing
system or browser automation. The transferable design is the same:

```mermaid
flowchart LR
    Goal[Business goal] --> Plan[Constrained plan]
    Plan --> Policy[Authorization and policy]
    Policy --> Tool[Least-privilege tool]
    Tool --> Evidence[Independent outcome evidence]
    Evidence --> State[State, trace and report]
    State --> Plan
```

Do not start with "an AI agent that can do anything." Start with a narrow
workflow, an allowed action set, an authoritative system of record, and a clear
human escalation path.

### Example: customer-support triage

| cuse element | Company equivalent |
|---|---|
| goal | classify one incoming support ticket |
| `vision.describe` | fetch ticket text and account status through read-only APIs |
| `loop.plan` | choose `answer`, `request-info`, `escalate`, or `draft-refund` |
| `primitives.act` | call one scoped internal API |
| consent / approval | require a human before refund, deletion, or outbound send |
| `_confirm` | verify ticket state through the ticketing system, not model prose |
| `trace.Trace` | auditable action/event log |
| fixture bench | recorded, de-identified tickets with known expected results |

Notice what changed: UI pixels became trustworthy APIs. The need for tool
boundaries, verification, safety, tests and reporting did not disappear.

## 2. Design questions to answer before writing code

Use this canvas for any agent proposal:

| Question | Good answer shape |
|---|---|
| What is the one job? | "Draft a response for tickets tagged billing", not "handle support" |
| What tools can it call? | named, scoped operations with typed inputs and clear side effects |
| What may it do without a person? | read / draft / classify versus send / pay / delete |
| What proves completion? | database field, API response, or page state independent of model text |
| What is the bounded failure behaviour? | ask, stop, or report uncertainty; never retry forever |
| What gets logged? | tool request, policy decision, result, evidence, reviewer identity |
| How is it evaluated? | held-out cases, safety cases, business success and false-success rate |

If any answer is vague, the task is not ready for an autonomous agent. It may be
ready for a copilot that drafts work for a person.

## 3. Your portfolio story

Use a concrete evidence chain:

```text
problem -> design constraint -> implementation -> evaluation -> measured result
```

Example:

> GUI agents often claim a task succeeded after a click that did not take. I
> implemented outcome-based verification in a LangGraph state machine: each
> goal becomes a visible subgoal, the graph checks it after action, and the
> benchmark judges the page independently. I reported false claims separately
> from ordinary failures.

The strongest story names a trade-off. This project deliberately retains a
plain loop next to the graph. That costs duplicate wiring but provides a
framework-free baseline that helps explain whether LangGraph is earning its
complexity.

## 4. Resume bullets you can support

Only include numbers that you have personally rerun and recorded.

- Built a local-first computer-use agent in Python that combines a vision model,
  a planning LLM, Windows UI Automation and PyAutoGUI behind explicit tool
  boundaries.
- Modelled orchestration as a LangGraph state machine with checkpointed state,
  conditional routing and human-in-the-loop interrupts for approvals and
  missing information.
- Implemented visible-outcome verification, bounded recovery and independent
  page-level benchmark verdicts to reduce false-success claims.
- Built a test strategy spanning mocked unit tests, model checks on known
  screenshots and repeatable local browser fixtures.
- Diagnosed failures by separating perception, planning, grounding, policy and
  verification contracts; converted an observed failure into a regression test.

After you run your own evaluation, make one bullet quantitative:

> Ran *N* repeated local benchmark trials across *M* workflows; measured pass
> rate, false-claim rate and median task latency before and after *specific
> change*.

Do not claim production deployment, universal autonomy, a security guarantee or
model accuracy you did not measure.

## 5. Interview drills

Practice answers aloud, then verify them in the source.

**Why LangGraph instead of a while loop?**

The while loop is easier to read. LangGraph makes the agent's state and possible
transitions explicit, allows checkpoints and provides a proper interruption and
resume mechanism. The correct choice depends on whether those operational
requirements outweigh framework complexity.

**How do you know the agent completed work?**

I do not trust `done` from the planner. The task is expressed as visible
outcomes; the system verifies each against the observed screen after action and
the benchmark uses the page's own state as an independent verdict.

**How do you make tools safe?**

The planner may propose actions but it does not directly execute them. Typed
actions pass through policy and consent checks; after grounding, the control
gate can inspect the actual UI element; risky or ambiguous operations interrupt
for a human.

**What would you improve?**

Name a limitation and an experiment: prompt-injection resistance, a stronger
outcome verifier, reduced vision latency, persisted checkpoint storage, or a
production audit backend. State the metric and safety case you would use before
implementing it.

## Final capstone: propose a new bounded agent

Choose a company-relevant task. Write a one-page design that includes:

1. a narrow goal and non-goals;
2. a flowchart with tools, human checkpoints and the verification source;
3. a state table with progress, safety and trace fields;
4. three failure modes and the corresponding recovery policy;
5. five test cases, including at least one false-success and one approval case;
6. an evaluation plan that reports both success and harmful failure rate.

If you can defend that design using the concepts in this course, you have
transferred the project rather than merely memorised it.

## Completion checklist

- [ ] I can locate an action from transcript to tool call.
- [ ] I can explain the agent loop and its contracts without slides.
- [ ] I can read `State`, a node and a conditional route in `graph.py`.
- [ ] I can turn a failure into a focused test before proposing a fix.
- [ ] I can state the safety boundary and its limitations honestly.
- [ ] I can propose a scoped agent at work with independent verification.
- [ ] I have rerun the measurements I include on my resume.
