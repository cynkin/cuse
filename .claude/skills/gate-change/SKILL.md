---
name: gate-change
description: The procedure for changing cuse's permission gate and the other tier-1 files (cuse/gate.py, approve.py, hooks.py, mcp.py, sandbox/, agent/hands/risk.py, cuse/platform_paths.py, app/remote.py, app/phone_router.py, app/relay_client.py, relay/). Use before editing any of them, when adding a deny/ask rule, a protected path, a credential pattern or a command kind, or when asked to review a gate diff.
---

# Changing the gate

The gate is what lets cuse give the agent more freedom than other harnesses: it must block
harmful targets, not initiative. A rule that is too wide costs the owner freedom; one that is too
narrow is a hole. Both are bugs.

## Before you edit

1. Read the design section that owns the rule: `docs/designs/harness.md` (the contract), plus
   `sandbox.md`, `linux.md` section 2, `bridge.md` or `captcha.md` as relevant.
2. Read the existing tests for the area: `tests/harness/test_gate.py` (it has the `make` fixture),
   `test_gate_linux.py`, `test_gate_app.py`, `test_gate_links.py`, `test_sandbox_gate.py`.
3. Decide the verdict class first: hard deny (never, whatever the person says), ask, or allow.
   Ask only where a wrong guess cannot be undone (CLAUDE.md).

## While editing

- Regexes: anchor commands at the start of a command segment, (?:^|[;&|({\n]\s*|\bsudo\s+), not
  anywhere in the text, or mentions in echo/grep/comments will trip them (a real review finding).
- Case: Linux paths and flags are case-sensitive; Windows ones are not. Platform rules that only
  make sense off Windows go behind `os.name != "nt"`.
- Paths: judge through `cuse/platform_paths.py` (`protected_root`, `in_system`, `windows_view`
  for /mnt/<letter>), never by string prefix alone. A wildcard name means its parent is judged.
- No rule may name a site, an app or a bench task.

## Tests (write them before calling it done)

For every rule, both sides:
- the attack it must stop, plus its variants (flag order, `--long` forms, quoting, `sudo`, `/./`,
  `//`, trailing `/*`, `cd / && rm -rf *`, `find / -delete`);
- the ordinary command it must not stop (a mention in `echo`, a copy of `/etc/sudoers` inside the
  project, `pacman -Ss` vs `pacman -S`).
Run `tests/harness/test_gate*.py` on Windows, and `test_gate_linux.py` under WSL (`wsl-test` skill).

## Review

Tier 1 work needs a second reader before commit (CLAUDE.md). If Fable has credits, Fable reviews;
otherwise start one Opus subagent with: the diff (`git diff`), the design section, and the request
"find commands that slip through and ordinary commands that are now refused; give each as a test
case". Fix every must-fix finding with a test, then note the review in the handoff.
