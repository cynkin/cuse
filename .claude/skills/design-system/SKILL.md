---
name: design-system
description: The cuse app's visual and interaction rules (v4, "One black page"). Use before writing or changing anything in cuse/app/ui/ — CSS, views, components, copy or motion — and when reviewing a UI diff or screenshot.
---

# The cuse design system

The full design is `docs/designs/app-v4.md`. Read it before building. This file holds the
rules that apply to every change, however small.

## The standard

Apple-grade means every state is designed and nothing looks unfinished. It is a standard, not
a look: never imitate macOS, Claude Code, Cursor or DeepSeek's harness.

## Hard rules

1. **Monochrome; colour means state.** True black page, white and greys. Amber (`--needs`) only
   when the person must act. Red (`--bad`) only when something stopped or failed. No accent
   colour, gradient, glow, glass or blur.
2. **Tokens only.** Every colour, easing and duration comes from `cuse/app/ui/tokens.css`. The
   hook `.claude/hooks/ui_token_lint.py` refuses edits that add raw values elsewhere. Need a new
   value? Add a token, then use it. Never work around the hook.
3. **Type.** Segoe UI Variable; Cascadia Mono for the prompt glyph, step lines, commands, paths
   and module numbers. Scale 12/13/15/17/22/28. Weights 400 and 600 only. Tabular numbers.
4. **Hierarchy by type and space, not boxes.** Prefer a hairline or a surface step to a border
   around everything. One white primary button per view at most.
5. **Motion is physical.** Springs (`--spring-snappy`, `--spring-smooth`, `--spring-bouncy`,
   the last for the capsule only). Transitions or the Web Animations API so motion is
   interruptible; `@keyframes` only for loops. Animate transform and opacity; FLIP for layout.
   Respect reduced motion.
6. **The conversation is the hero.** Reading column 560–720 px; nothing may push it narrower.
   Technical depth lives in modules the person arranges, never on screen by default unless
   their saved layout says so.
7. **Every state.** A component is done only with: empty, loading or running, done, error,
   very long content, keyboard focus, light and dark.

## Copy

- Sentence case. Plain words. Short model names (`flash`), never raw ids.
- Errors: what happened in one plain sentence, then what to do; the real error below in mono.
  Never a raw exception as the headline.
- No "successfully", no "please", no exclamation marks, no "Nothing here yet" (say what will
  appear there).

## Process for any UI change

1. State the layout and hierarchy in 3–5 sentences before coding.
2. Build.
3. Run the `ui-check` skill: screenshots of every affected state, dark and light.
4. Name three specific flaws in the screenshots against this file and `app-v4.md`, fix them,
   and shoot again. Never call UI work done without having looked at it.
