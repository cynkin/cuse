# Module 11 — Capstone: build your own agent from scratch

**Prereqs:** everything. This module is exercises, not exposition — read it,
then go write code away from this repo.

## The rule

**No copying from `cuse`.** Open its files to check a concept, never to
paste code. Pick a problem cuse never solved — not a GUI, not a browser.
Three that fit well, pick one or substitute your own:

- **A repo-triage agent** — reads real GitHub issues via the API, decides a
  label and whether to comment, verified against your repo's actual label
  rules (a real system of record, exactly like cuse's fixture page titles).
- **An inbox/file organizer** — reads a folder of loose files or emails,
  decides where each belongs, verified by checking the filesystem/mailbox
  afterward, not by trusting its own summary.
- **A log-triage agent** — reads application error logs, decides which are
  worth paging someone about, verified against a labeled set of "should have
  paged" incidents you construct yourself.

All three share what matters: **structured, checkable input** (an API, a
filesystem, a log line) — so you're building the *loop*, not fighting a
GUI's unreliability, which is a different problem cuse spent most of its
effort on.

## The ladder — each stage removes scaffolding and adds one real decision

### Stage 1 — The bare loop

Write your own `observe → decide → act` cycle, calling a real LLM (local via
Ollama, or a hosted API) with a plain text prompt. No schema constraint yet
— parse the reply with regex or `startswith`, the way cuse's `is_true` used
to. **You must decide:** what exactly counts as "the observation" for your
problem, and how much of it fits in context.

*Cuse concept:* Module 3's ReAct shape, at its most primitive — before any
of the guarantees Module 1 layered on top.

### Stage 2 — Structured output and a closed tool vocabulary

Define your action space as a small, named, enumerable set — not "do
whatever seems right." Force the model's output through a JSON Schema
(most local/hosted APIs support this the same way Ollama's `format` does).
**You must decide:** what your verbs are, and where the line falls between
"one action" and "too coarse to verify independently" — Module 3's exact
question, for your own domain this time.

*Cuse concept:* Module 1's structured-output mechanism; Module 3's "the
granularity you loop at is the granularity you can verify."

### Stage 3 — Verification against ground truth, and your own eval harness

Never trust the agent's own "done" claim. Build a small script — your own
`bench.py` — that runs a handful of fixed test cases against your real
target system (a test repo, a scratch folder) and checks the *actual*
resulting state, the way cuse checks a page title. Track a false-claim rate
separately from a pass rate. **You must decide:** what "ground truth" even
means for your problem, and how to construct test cases that don't depend
on your agent's own account of what happened.

*Cuse concept:* Module 7 in full — `judge()`, the false-claim distinction,
offline vs. live testing tiers.

### Stage 4 — Safety gates and human-in-the-loop

Identify which of your agent's actions are irreversible or consequential
(closing an issue, deleting a file, sending a message) and gate them —
in code, not with a prompt warning. Default to refuse when unattended.
**You must decide:** which actions actually need a gate (not all of them
do — over-gating a harmless action is its own cost), and what the safe
unattended default is for each.

*Cuse concept:* Module 6 — `needs_approval()`'s shape, `RISKY` vs.
`RISKY_TICK`'s narrower carve-out, unattended-defaults-to-refuse.

### Stage 5 — Recovery and observability

Add one recovery mechanism for when the agent gets stuck (a different
question asked of the model, like Reflexion — not just "try again"), and log
every decision with enough detail (the exact prompt, the choice, the
outcome) that you could reconstruct *why* a specific wrong action happened a
week later without rerunning anything. **You must decide:** what "stuck"
means for your problem, and what your trace format needs to capture that a
plain log line wouldn't.

*Cuse concept:* Module 5's Reflexion pattern and credit-assignment trace
format.

## The capstone itself

Combine all five stages into one small, complete system, and write a short
design doc (a page, in the terse, evidence-first style of `docs/designs/` —
state a decision, state why, state what you measured) covering every row
below. This table *is* the grading rubric — it's the exact list the course
brief specified, made concrete:

| Requirement | The question your design doc must answer |
|---|---|
| Model selection | Which model, and *why that one* — cost, latency, or capability trade-off, measured or reasoned, not defaulted |
| Prompt design | What's in the prompt, and what's deliberately left out (and why) |
| Observation/state design | What does your agent actually know at each step, and what did you decide *not* to carry forward |
| Tool design | Your action vocabulary, and why each verb is atomic enough to verify |
| Action representation | How a decision becomes a schema-constrained, unambiguous instruction |
| Agent loop | Plain loop or state machine — and a real reason for the choice, not just "because LangGraph exists" |
| Verification | How you know it worked, independent of the agent's own claim |
| Error handling | What happens on a malformed model reply, a tool failure, an unreachable API |
| Evaluation | Your own bench harness: pass rate, false-claim rate, on cases the agent hasn't seen |
| Logging/observability | Could you debug a real failure from your logs alone, the way Module 7's replay workflow does? |
| Practical constraints | Cost per run, latency, and one security concern specific to *your* domain (what untrusted input does your agent read, and is it treated as data or instructions?) |

## Definition of done

You're finished when you can hand someone your design doc and your eval
results and they could not poke a hole in "how do you know it actually
works" — because you've already answered it with a number, not an
assurance.

---

Next: **Module 12 — Portfolio & applying this at work** (`12-portfolio.md`).
