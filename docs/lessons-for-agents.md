# Ten lessons from watching an agent fail

Notes from cuse, but none of them are about cuse. Each one came from a live run
that a green test suite had promised would work. The worked examples are in
`docs/jev/06-live-runs.md`.

## 1. An agent must be able to tell its own actions from the world's

The first bug of the day: the agent asked the person to take over because "you
are using the computer", when nobody had moved. It was reading a clock —
*seconds since the last input* — and comparing it with *when I last acted*. Two
timestamps, and an inference between them.

The fix was to stop inferring. Windows marks synthetic input as **injected**, so
a low-level hook can say *this key came from a program, that one came from a
hand*. Ground truth, not arithmetic.

Agents are full of this shape: did the file change because I changed it? Is this
process mine? Did that page reload because I clicked, or on its own? Whenever the
answer comes from comparing timestamps, look for a flag the platform already
sets. Where none exists, make one — tag your own writes, keep the id of the
window you opened, hash what you wrote.

## 2. Permission belongs to the goal, not to the button

A gate that asks "Send this?" right after the person wrote *send the prompt* is
not safety. It trains them to answer yes without reading, and the one dangerous
prompt in a hundred arrives to a person who has stopped looking.

So: the goal's own words are the yes, for a small set of ordinary acts (send,
submit, post, publish, confirm), never for money, credentials or deletion.

But an allowance without a place attached is a loaded gun. The same rule let the
agent click Send on a page it had never meant to be on, and a message went to a
stranger. **Permission is a pair: what, and where.** The goal named
`chatgpt.com`, so the permission holds on `chatgpt.com` and nowhere else — and
where the agent cannot tell where it is, it asks.

## 3. "It failed" and "it did nothing" are different, and the gap is dangerous

A step reported `not done: None`. The typing had, in fact, landed in the right
box; only the read-back checked the wrong element. The agent retried, and each
retry acted on a screen that was no longer what it thought.

Two rules came out of it:

- A failed action must say **why**, always. `None` is a bug, not a reason.
- After a failed action, assume it may have half-happened. The agent's clock
  moves on either way; the next decision reads the screen again.

## 4. Verify by reading back — then be right about what "the same" means

Reading a field back after writing it is the right instinct. But Notepad returns
its line breaks as `\r`, the clipboard had `\n`, and a paste that had worked
perfectly was reported as failed and retried.

Every comparison an agent makes across a boundary needs a normal form: line
endings, whitespace, Unicode, trailing dots, case. The bug is never in the
comparison you wrote, it is in the one you assumed was trivial.

## 5. Reach is the thing to design, and it is never what you assumed

`Window(pid)` meant "the app I am working in". In Notepad it also meant 40 of the
person's unsaved tabs, one holding a GitHub token. In Edge it meant three windows
at once, including a sign-in form the agent could type into. The process was
never the boundary; the **window** was.

Ask of every handle an agent holds: what is the largest thing this could touch?
Not what it usually touches. A process, a directory, a database connection, an
API key, a browser profile — each is a blast radius, and the default is almost
always wider than the task.

The privacy half is the same question. What an agent *reads* leaves the machine
just as surely as what it writes, and window titles, tab names and file lists are
the classic leaks, because nobody thinks of them as content.

## 6. Never start work on whatever happens to be there

The agent opened Edge, which opened its home feed of news and adverts, and it
clicked one. Nothing was broken — the browser did exactly what a browser does.

Land somewhere known: `about:blank`, a fresh window, an empty directory, a new
branch. Ambient state is someone else's decision about what your agent sees
first, and an agent choosing from a list will choose *something*.

## 7. Tell a confirmation from an interruption by who caused it

Pop-ups get dismissed; that is usually right. But "Leave site?" was the browser
asking whether to finish the thing the agent had just started. Cancelling it
undid the agent's own action, and the run carried on from a page it thought it
had left.

The rule that works is causal, not textual: **a dialog that appeared because of
my last action is part of that action** — answer it. One that was already there,
or arrived unprovoked, is an interruption — dismiss it. Which means recording
what your actions raise, for *every* kind of action. The engine knew this for
clicks and forgot it for Enter, and that single gap is how the message got sent.

## 8. Read the interface the way it is exposed, not the way it looks

The same web page, read two ways, is two different worlds. Over CDP a reply is
one node. Through UI Automation it is `"🔴 "`, `"Red"`, `"\n"` — and copying
"the reply" gave one line of it. Elsewhere in the same tree: the prompt box sat
22 levels deep behind a limit of 14, the browser's own frame posed as a text
field, setting a value skipped the events the page listens for, and one menu
appeared three times under one name.

If you support more than one surface, every capability needs proving on each
one. "It works" is a statement about a path, not a feature.

## 9. Tests protect the code you wrote, not the world you assumed

749 tests passed while all of this was broken, because the tests contained the
same beliefs as the code: that a paragraph is one node, that a process is a
window, that a click is a message.

What actually found the bugs was **reading the real thing, read-only**: walking
the live accessibility tree of the person's own Chrome, Notepad and Edge, and
printing what the agent would have seen. It costs a few seconds, changes nothing,
and cannot lie. Do it before writing the fix, and again after, and keep the
number it produced ("3 windows and 189 controls became 1 and 105") — that number
is the test the unit test cannot be.

## 10. An agent that needs an answer must reach the person

The agent asked its questions into a terminal the person was not looking at, with
a notification sound their machine had muted years ago and a "bring the window
forward" call that raised a hidden pseudo-console window instead of the terminal.
The run sat there, waiting, and looked like a hang.

Whatever the agent's fallback is when nobody answers — wait, refuse, stop — check
it by watching a real session, not by reading the code. Asking is a feature with
a delivery path, and every step of that path can be silently broken.

---

The thread running through all ten: an agent's competence is not in choosing well,
it is in knowing what it just did, where it is, and how far it can reach. The
decision model was almost never the thing that was wrong.
