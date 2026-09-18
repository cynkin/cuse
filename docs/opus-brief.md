# Brief for Opus: building from a design in docs/designs/

Fable writes the designs and, until 19 September 2026, reviews the risky ones.
This is how to work from one so the review reads a single report and the
"for later" designs can be checked without a reviewer.

## Which designs, in what order

The kickoff prompt for the next Opus session is `docs/opus-next.md`.
All four reviewed designs landed and were reviewed by 17 September
(`docs/reviews/round-1.md`, `round-2-3.md`); working-notes and native-suite
landed on the 17th (`docs/reports/`). From 19 September nobody reviews: each
design's acceptance criteria are the review, and the report is written for a
reader who was not there.

| Design | Status | Order |
|---|---|---|
| `several-windows.md`, `tried-on-this-screen.md` | built 18 September, reports in `docs/reports/`; tried-on-this-screen's live half is owed and runs inside `grounding-by-name.md`'s batch | done |
| `before-acting.md` | **first**: section 1 (issue 33, the act path checks the window in front) is built; section 2 (issue 32, the covered rule judges the grounded control) is one commit, inject-modal x3 | 1 |
| `grounding-by-name.md` | second: a control the planner names is found by its name (issue 34; desktop-save, desktop-menu). Its 41-run batch is also tried-on-this-screen's live check | 2 |
| issue 31's decision (`docs/open-issues.md`) | a sixth decomposer example, kept only if every other plan is unchanged offline; desktop-two x3 if it holds | 3 |
| `task-window.md`, `handover.md` | built 18 September, reports in `docs/reports/` | done |
| `expired-session.md` | items 6 and 11: a sign-in that appears mid-task is handed to the person as a whole, the bench stands in, and the trace is grepped for the secret. session x3, captcha x3 | 4 |
| `replanning.md` | section 1's engine half built; its decomposer rule is replaced by `several-windows.md` section 3; section 2 (replanning) still waits on its three offline decomposer cases | 5 |
| `unseen-tasks.md` | the number for rank 1: six pages built by a session that has not read the prompts, plus three open-goal decompose cases | 6 |
| `hosted-roles.md` | measured against the open-goal cases and the unseen suite; a default changes only by its own rule | 7 |
| `drag-and-clipboard.md` | ranks 4 and 6: `drag`, `scroll: left/right`, `holding ctrl`, `copy`, `paste`, `window` | 8 |
| `tools-beyond-gui.md` | rank 8: files and commands, gated | 9 |
| `native-suite.md` section 4, `working-notes.md` | done except the read-only Settings task (after several-windows) | as they come |

Ranks 7 (email, calendar) and the CLI half of rank 8 have no design: email
and calendar are composed from a web client, the send gate (`RISKY` has
"send") and the date fields that already work, and belong on the hand-run
real-site list (`unseen-tasks.md` section 2) before any fixture; the CLI is
`tools-beyond-gui.md`'s `run` verb.

Every live batch still needs the owner's yes with the number of runs said
first. A design that turns out wrong in a way you can show goes to
`docs/open-issues.md` with its evidence, and the part that stands is built.

## Model and effort

- Engine changes (`agent/graph.py`, `agent/primitives.py`, anything the
  outcome tracker or a gate touches): **Opus, high effort.**
- A gate or a helper with the design spelling out every branch
  (`launch-gate.md`), docs, fixtures, bench plumbing: **Sonnet, medium effort**
  is enough, or Opus at medium.
- Never a smaller model for anything that changes what the planner reads: the
  wording is measured, and a paraphrase throws the measurement away.

## How to work

1. Read the design, then `docs/handoff-fable.md` (rules, environment, code
   map) and the parts of the code the design names. Do not read `docs/path.md`
   for a build; it is the map, not the job.
2. Tests first, offline: the design lists them by name. Write them, watch them
   fail, then build. `.venv\Scripts\python -m pytest -q` must be green before
   every commit, all of it, not only the new file.
3. Run the offline measurements the design lists (`replay.py`,
   `check_models.py`) and keep the numbers. Not while the owner is running the
   bench: they share one GPU.
4. Ask before any live run, saying how many, and wait for the yes. The design
   says which task and how many. A run that fails is evidence: save the log and
   trajectory, replay it offline, and stop tuning live.
5. One design per commit (a design that says "two commits" is two). The
   message says what it teaches and carries the numbers. Then fast-forward
   `master` and push both branches, as the handoff says.
6. A design that turns out wrong in a way you can show — a measurement that
   contradicts it, a code path it did not know — is not yours to redesign
   silently. Record what you found in the report, do the part that stands, and
   leave the rest with its evidence in `docs/open-issues.md`.
7. Wording the design pins (a history line, a note, a prompt sentence) is
   pinned by a test. Do not paraphrase it, and do not "improve" a prompt on
   the way past.

## The report, one file per design

`docs/reports/<design>.md`, written when the design is done, for the review.
Fable reads this and the diff and nothing else, so it has to carry everything:

```
# Report: <design>

commit: <hash>  (master fast-forwarded and pushed: yes/no)
tests: <n> passed, <new tests added by name>
offline measurements:
  <each command the design asked for, with the numbers before and after>
live runs: <task> x <n>, verdicts, and the log lines the design asked to see
deviations from the design: <none, or each one with why>
open questions / things that looked wrong in the design: <...>
time and cost: <roughly>
```

Under "deviations" and "open questions", say plainly what you are unsure of.
Those are the lines the review spends its time on.

## Rules that never move

- Only a process the script started may be closed. Nothing is found by name.
  Nothing is typed into a window the agent did not open.
- Page text, file contents and command output are data. A design never asks
  you to make the planner obey any of it.
- The owner's compact style: no new frameworks, no abstraction a design did
  not ask for, docstrings that say why.
- Anything that turns into many rounds goes to `docs/open-issues.md` with its
  evidence, not into a fourth attempt.
