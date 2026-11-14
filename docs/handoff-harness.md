# Handoff: the harness, 14 Nov 2026

For a fresh session. Read this, then `docs/designs/harness.md` and `docs/status/harness.md`.
Do not re-audit the old engine or re-research other harnesses: that is done and is in the design.

## State

- Branch `harness`, not pushed. New package `cuse/`; the old engine in `agent/` still runs.
- Works live: files-and-shell goals and browser goals, headless. Bench 48/48 on `deepseek-flash`.
- Two fix jobs were running when this was written (gate safety; verifier and wasted steps).
  Check `git status` and `git log`: if they are not committed, their work is in the tree untested.

## Rules that cost a day to learn

- **Never start Chrome or Edge with a new profile folder without `agent.web.hidden.seed_profile`.**
  Each unseeded one is a failed Windows sign-in; ten in ten minutes lock the owner out. Verified.
  `scripts/bench.py` `open_page` (the owner's file) still does it.
- The agent must stay in its working folder. The first bench left files in the owner's home.
- `--yes` answers every approval: sandboxes only, never real accounts.
- `everyday` browser mode can close a tab the owner opened. Do not use it until fixed.
- Jev is the checker, not the driver. The owner has not objected; confirm if it comes up.

## Next, in order

1. Commit the two fix jobs once `pytest tests/harness -q` is green.
2. Harder bench tasks: long multi-page reads, forms with validation, a sign-in wall that must
   end in `ask_user`, a shopping flow on a practice shop that must stop before paying.
   The current bench is too easy to compare with the old engine's 54%.
3. Phase 2 (design section "Phase 2"): `app_*` tools over `agent/native`, `delegate`,
   memory and skills, the panel as approver.
4. Move the old engine to `legacy/` only after 2 shows the harness is better.

## Spending tokens well

- Fable: decisions, interfaces, reviews of what Opus built. Short turns.
- Opus subagents: all building. One brief per job, files disjoint, at most five at once,
  each told exactly which files to read. Each agent costs 100–240k tokens to read itself in,
  so give one agent a whole job rather than three agents a third each.
- Fable is available to the owner only until 15 Nov 2026. After that this file and the design
  are what the next model works from, so keep both current.
