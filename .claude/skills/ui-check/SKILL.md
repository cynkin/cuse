---
name: ui-check
description: Screenshot the cuse app's UI in every relevant state, dark and light, from the mock server, then critique and fix. Use after any change to cuse/app/ui/, when building docs/designs/app-v4.md, or when the owner asks to see how the UI looks.
---

# Look at the UI before calling it done

## 1. Start the mock server

```
.venv/Scripts/python.exe cuse/app/ui/dev/mock_server.py --port 8770
```

Run it in the background and note its process id. Stop it later **by that id only**
(CLAUDE.md: never stop a program by name). The page is `http://127.0.0.1:8770/?token=dev`.
The mock serves canned runs: finished, long (600 steps), running, waiting on an approval,
waiting on a question, failed, plus background processes and sub-agents.

## 2. Take the screenshots

- **Browser safety first (CLAUDE.md):** never start Chrome or Edge with a fresh profile folder
  unless it is seeded with `agent.web.hidden.seed_profile`. Each unseeded start is a failed
  Windows sign-in. Read the counter before and after:
  `([ADSI]"WinNT://$env:COMPUTERNAME/$env:USERNAME,user").BadPasswordAttempts.Value`.
  If it went up, stop and tell the owner.
- Use the repo's own hidden browser (`agent.web.hidden`) or a Playwright browser launched with a
  seeded profile. Window 1280×800, device scale 2 for anything the owner will see.
- Shoot each affected state in **dark and light**: empty (new task), running (capsule),
  needs you (approval card), paused, done, failed, the 600-step run, two modules docked,
  and the Screen module live, taken and on the stage (the mock may need a fake frame stream).
  For a change to one component, shoot only the states that show it.
- Save to `work/ui-check/<date>-<state>-<theme>.png` (never commit them).

## 3. Critique, fix, repeat

For each screenshot, write three specific flaws against `.claude/skills/design-system/SKILL.md`
and `docs/designs/app-v4.md`. Be concrete ("step line wraps at 560 px", "amber used on a
non-action chip"). Not "looks off". Fix them, then shoot again. Repeat until a pass finds
nothing that breaks a rule.

Also check:
- Text contrast AA (4.5:1 body, 3:1 for 17 px and up).
- Nothing overflows or truncates mid-word at 1280×800 and at the minimum window size.
- Tab through the page: every control is reachable and its focus is visible.

## 4. Report

Show the owner the final screenshots of the states that changed, with one line each on what
changed. Then stop the mock server by its id.
