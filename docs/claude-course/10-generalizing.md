# Module 10 — Generalizing beyond this repo

**Prereqs:** all prior modules. This one is deliberately light on code —
it's where you separate "how agents work" from "what cuse decided," so you
can build something that isn't a computer-use agent at all.

## The pattern underneath everything you've read

```
GOAL → OBSERVE → DECIDE (one bounded action) → GATE → ACT → VERIFY → loop
```

cuse observes via screenshots, a DOM, or a UIA tree because its environment
is a GUI. That's the one genuinely project-specific choice in the whole
diagram. **Observation is whatever medium exposes the environment's true
state** — an API response, a database row, a log line, a document's text, a
sensor reading. Swap the medium and every other box still applies: decide
one bounded action, gate it against what's allowed, act, verify the result
against ground truth (not the model's own claim), loop until done or stuck.
If you remember one sentence from this whole course, make it this one:
**cuse is one instance of that loop; it is not the loop.**

## cuse-specific choices vs. the general principle behind each

| cuse's choice | The general principle | How you'd re-decide it elsewhere |
|---|---|---|
| Set-of-marks grounding (Module 2) | Turn a regression problem into classification wherever the environment can supply a closed, exact set of options | Picking "the right customer record" from a search: don't generate a customer ID from scratch, list the real candidates and classify among them |
| One action per model call, schema-constrained (Module 3) | The granularity you loop at is the granularity you can verify and recover at | A data-entry agent should commit one field, one record, one API call at a time — not a whole batch it can't partially undo |
| Sub-goal decomposition + independent verification (Module 5) | Decompose a goal into ground-truth-checkable claims before trusting "done" | A report-generation agent's "done" should be checked against the actual output file's contents, not its own summary of what it did |
| Word-overlap consent check, not a model call (Module 6) | If a question is a fact about the input, not a judgment, answer it deterministically — a model call is slower *and* less reliable for it | "Did the customer explicitly request a refund?" — check for it in their literal message before asking any model to infer intent |
| Code-level link-address gate, immune to page wording (Module 6) | For any check whose defeat would be serious, make it depend on ground truth the untrusted input cannot fabricate, not on the model resisting persuasion | An agent reading incoming emails should verify a "reset your password" link's real domain in code, never trust the model to notice it's suspicious |
| Freshness guard before every action (Module 8) | Re-verify a precondition immediately before any side effect separated from its decision by time or a round trip | A workflow agent approving a payment should re-check the invoice hasn't changed between decision and execution, not trust a stale read |
| Unattended defaults to refuse (Module 6) | The safe default for autonomous operation is "don't," not "sure" | Any agent running without a human watching should fail closed on ambiguity, not guess |

## When an agent is the right tool, and when it's a worse script

This distinction is the single most practically important thing in this
module, and it maps directly onto evidence you already have from Module 8's
benchmark.

**Use a deterministic script / API integration when:**
- the steps are always the same, regardless of input (a fixed ETL pipeline,
  a scheduled export)
- the input is already structured (a webhook payload, a database row) —
  there's nothing to *interpret*
- correctness must be exact and provable, and the space of valid actions is
  small and known in advance

**An agent earns its cost when:**
- the input is unstructured or highly variable (a free-text support ticket,
  an arbitrary web page, a scanned document) and needs judgment to interpret
- the exact sequence of steps can't be hard-coded because the environment
  varies run to run (a form that sometimes shows a cookie banner, sometimes
  doesn't; different vendors' portals with no shared API)
- a human doing the task would make small in-the-moment judgment calls
  (which of two near-identical buttons, whether this counts as consent) that
  aren't worth writing exhaustive rules for by hand

Module 8's own benchmark is direct evidence for this framework, not just an
analogy: the fastest, cheapest arm (`indexed`/`jev`, closer to "classify and
act" than "reason about") won on **cooperative, structured tasks** and lost
badly the moment something genuinely needed judgment — a form the goal never
fully specified, a consent decision with no clean rule. `graph`'s extra cost
bought exactly the judgment and recovery those tasks needed. **If your task
looks like `form`/`inject-text` (clean, structured, one obvious path), you
may not need an agent at all — a script with a few conditionals is cheaper,
faster, and more predictable. If it looks like `cookies`/`popup`/`wizard`
(the environment fights back in ways you can't fully enumerate ahead of
time), that's where the agent's cost starts paying for itself.**

## Practical concerns, and where cuse already answers each one

| Concern | cuse's answer | The transferable question to ask of any agent |
|---|---|---|
| **Reliability** | False claims scored worse than honest failures (Module 7); ground-truth verification, never self-report | Does your agent know when it's failed, or does it just say "done" and move on? |
| **Permissions / least privilege** | Unattended defaults to refuse; every risky/consent/private action is individually gated (Module 6) | What's the blast radius of one wrong action, and is every irreversible one gated separately? |
| **Security** | Prompt injection defended with code-level checks independent of model behavior, not prompt warnings (Module 6) | Does *any* untrusted text your agent reads (an email, a ticket, a scraped page) get treated as data, never instructions? |
| **Privacy** | Screen cropped to the task's own window; personal details never sent to a hosted decision core in the `jev+` design; memory has its own poisoning filter | Where does sensitive data actually flow, and does anything untrusted get to write to your agent's persistent memory? |
| **Cost / latency** | Model call count and image size are treated as a real budget, measured with `scripts/payload.py`/`check_models.py --only latency`, not assumed | Do you know your actual cost per run, or are you guessing from the model's list price? |
| **Observability** | Every decision traced with its exact prompt, labeled by outcome (Module 5, 7) | If this agent does something wrong in production next week, can you reconstruct *exactly* what it saw and why it chose what it chose? |
| **Human oversight** | Interrupt-based HITL, resumable from anywhere, not a blocking prompt (Module 4) | Can a person intervene without restarting the whole run, and does the agent know the difference between "no answer yet" and "no"? |

## Business shapes this pattern fits, and one it doesn't

Good candidates, each mapping to something you've already seen: internal
workflow automation across systems with no shared API (grounding);
processing incoming customer messages that may contain adversarial or
malformed content (injection defense); any task where "did this actually
work" has to be checked against a system of record, not the agent's own
narration (ground-truth verification); repetitive multi-step browser or
desktop tasks a person currently does by hand across tools that don't talk
to each other.

A poor candidate: anything where the correct action is a pure function of
structured input with no ambiguity — an agent there is a slower, less
predictable, harder-to-audit version of code you could just write. This
isn't a hedge; it's the same lesson Module 8's benchmark demonstrated with
real numbers on `form` and `inject-text`, the two tasks *every* arm passed
regardless of architecture.

## Check yourself

1. Pick a repetitive task you or your team does by hand. Using the
   framework above, argue explicitly for *or against* building an agent for
   it — name which specific condition (unstructured input? no fixed step
   sequence? judgment calls?) makes the call.
2. For that same task, walk the practical-concerns table and identify the
   one row you'd get wrong first if you skipped it — and what evidence from
   cuse tells you it's the one that bites hardest.
3. `named_in_goal()` (Module 6) answers a *fact* about a sentence with code,
   not a model call. Find one decision in your chosen task that's similarly
   a fact rather than a judgment, and design the deterministic check for it.

## Connects to

You now have the vocabulary to make every decision cuse made, deliberately,
for a problem of your own. That's the capstone.

---

Next: **Module 11 — Capstone: build your own agent** (`11-capstone.md`).
