---
name: new-design
description: Write a design file for a new cuse feature in docs/designs/ before any code, in the project's house shape with a "Done when" section, and register it. Use when the user asks for a new capability, says "write the design", or when work is about to start on something that has no design file yet.
---

# A design before code

Every cuse feature has `docs/designs/<feature>.md` before code (CLAUDE.md). The design is the
contract another model builds from without this conversation, so it must stand alone.

## First

- Check it does not exist already: Grep `docs/designs/` for the feature's key words; read
  `docs/work-orders.md` and `docs/improvements.md` for a queued brief.
- Read the code it touches, enough to name real files and functions. Never design against
  imagined code.

## Shape (copy the headings)

```
# <Feature> (<date>)

<Two or three sentences: what the owner asked for, in his terms, and why.>

## The rule that shapes everything      (the one decision the rest follows from)
## Where things stand                    (what exists, with file paths)
## <Sections, one per part>              (each: what, where in the code, how it fails safe)
## Safety                                (gate verdicts, what is asked, what is never done)
## Not doing                             (non-goals, so a builder does not wander)
## Build order                           (jobs with files that do not overlap, tier per job)
## Done when                             (checkable: tests named, a live run or bench set, numbers)
```

House style: plain words, short sentences, no marketing. Measurements over adjectives. No rule may
name a site, an app or a bench task (`docs/designs/no-hardcoding.md`). Anything that loses an
existing feature or default is called out for the owner, never done silently.

## After writing

- Add the file to the design list in `CLAUDE.md` ("Read first", item 4).
- Add a line to `docs/work-orders.md` if it queues jobs.
- Commit the design on its own before building, so the build can be compared to it.
- When the behaviour later changes, the design changes in the same commit, with an "As built"
  note under the section.
