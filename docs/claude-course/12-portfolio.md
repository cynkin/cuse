# Module 12 — Portfolio & applying this at work

**Prereqs:** all prior modules, ideally including a capstone attempt.

## What's generic here, and what's actually differentiated

Be honest about this distinction — it's the difference between a resume
line an interviewer has heard a hundred times and one they'll ask a follow-up
question about.

**Generic (a common, undifferentiated claim):** "I built an agent that uses
an LLM to control a computer." This alone is an API-integration story. Most
candidates who say it can't answer "how do you know it works," "what happens
when the model is wrong," or "what stops it doing something dangerous" —
because those weren't the hard part of what they built.

**Genuinely differentiated (what this repo actually demonstrates, and what
your capstone should too):**

- **A measured, honest evaluation discipline** — ground-truth verification,
  a tracked false-claim *rate*, not just a pass rate (Module 7). Almost
  nobody's side project has this; it's the single most credible signal of
  real engineering rigor in an agent project.
- **A named threat model with measured defenses** — prompt injection isn't
  hand-waved as "we tell it not to," it's six specific defenses, each with a
  before/after number, including two that were tried and shown *not* to
  work (Module 6). Showing a failed defense you measured and discarded is
  more credible than only showing the one that worked.
- **An architecture comparison with real numbers**, not an assertion that
  your design is "the right one" (Module 8's four-arm benchmark). If you
  only ever built one architecture, you have an implementation. If you
  compared two and can say precisely why one wins on which task shape, you
  have engineering judgment on display.
- **The prompt-vs-code-guarantee distinction, applied consistently** — every
  place a fact could be checked deterministically instead of asked of a
  model (Module 6's `named_in_goal`, Module 6's `leaves_site`) is a specific,
  defensible engineering choice, and being able to explain *why* you chose
  code over a model call in a given spot is a strong signal.

## Extensions that would raise the bar further

Ranked roughly by how much additional engineering they demonstrate, all
traceable to explicitly unbuilt work named in this repo's own roadmap:

1. **Fine-tune the planner on collected trajectories** (`docs/roadmap.md`
   item 2, unbuilt) — the data pipeline (`agent/trace.py`,
   `scripts/make_dataset.py`) already exists; running the LoRA/QLoRA step
   and measuring the tuned planner against held-out tasks with
   `check_models.py` is a real, completable extension that touches Module
   0's flagged research topic directly.
2. **Merge the two architectures** — `docs/jev/04-rework.md`'s own stated
   next step: put the indexed action space inside `graph.py`, keep the
   vision model for verification only. This is explicitly *not done* in the
   repo as it stands — completing it and re-running Module 8's benchmark
   against your merged version is a concrete, gradeable project with a
   built-in comparison baseline.
3. **A critic/planner split** (`docs/roadmap.md` item 7) — reflection is
   already a separate *prompt*, using the same model; making it a genuinely
   separate role (a smaller/cheaper model, or a different prompt discipline
   entirely) and measuring whether it improves recovery over the current
   single-model reflection is a real multi-role-agent experiment, done with
   evidence rather than assumed to help.

## Four directions to take this

**1. A strong portfolio project.** Take your Module 11 capstone and apply
this exact rigor to it: a benchmark with a false-claim rate, a short threat
model for whatever untrusted input it reads, and a design doc in the
evidence-first style of `docs/designs/`. The project itself doesn't need to
be large — the discipline around it is what's being evaluated.

**2. A more advanced agentic AI project.** Pick one of the three extensions
above. Each has a built-in way to prove it worked (a held-out eval, a
benchmark comparison), which is exactly the credibility gap most "I fine-
tuned a model" claims are missing.

**3. A practical internal automation.** Use Module 10's decision framework
on a real repetitive task at your job. Scope a small pilot with the same
gates and verification discipline — and be honest, using that same
framework, if the answer turns out to be "this should be a script, not an
agent." Correctly identifying *that* is itself a stronger engineering signal
than building an agent where a script would do.

**4. A project that demonstrates real AI engineering, not API-calling.**
The differentiator, concretely: does your project have (a) a measured
evaluation loop, (b) an adversarial/security section specific to your
domain, and (c) at least one place where you deliberately chose a
deterministic code check over a model call, and can explain why? A project
with all three is meaningfully different from "I prompted an LLM to do X,"
regardless of how impressive X sounds.

## Talking about it in an interview

Pick one real case study — yours from the capstone, or one of Module 5-8's
worked examples from this repo, correctly attributed as *"I studied this in
an open-source project"* if you're citing cuse's own rather than your own —
and be ready to walk it as a real debugging story: what you observed, what
you tried that didn't work and *why it didn't* (this is the part most
candidates skip, and it's the part that shows real understanding), how you
isolated the cause, what you measured to confirm the fix, and what general
principle you took away. The barred-verb-schema story (Module 1, Module 6)
or the consent-substitution saga (Module 6, `docs/conditional-steps.md`) are
both strong examples of this shape if you want a rehearsed one ready:
concrete failure → multiple genuine attempts, most of which failed → a
measured fix → a stated, transferable lesson. That structure, not the
specific technology, is what a good interviewer is actually listening for.

## Final self-check — the course's own definition of done

| You should now be able to... | Where it was built |
|---|---|
| **Understand** | Explain cuse's full architecture and why each engine exists (Modules 0, 3-5, 8) |
| **Implement** | Build the core loop from scratch, unscaffolded (Module 11) |
| **Debug** | Diagnose a failing agent using replay-based isolation, not guessing (Module 7) |
| **Modify** | Swap a model, add a verb, add a gate, with tests (Module 9) |
| **Generalize** | Build an agent for a problem that isn't computer-use (Module 10, 11) |
| **Evaluate** | Design a ground-truth eval harness with a false-claim metric, not just a pass rate (Module 7) |
| **Engineer** | Reason about cost, latency, reliability, security as first-class constraints (Modules 1, 6, 10) |
| **Apply** | Recognize a real agent opportunity vs. one that should stay a script, at work (Module 10) |
| **Build** | Ship a small, complete, evaluated capstone (Module 11) |
| **Communicate** | Tell one real failure-to-fix story with the structure that makes it credible (this module) |

If any row feels shaky, that module is the one to reread — not from the
start; you don't need to re-derive the ladder, just the one rung.

---

That's the course. Everything from `agent/config.py`'s first line to a
System-One classifier's calibrated probabilities is now something you can
point to, explain, and rebuild — deliberately, not by memorizing this
repository's specific choices.
