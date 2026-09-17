# Report: working-notes

commit: 91cf2e7  (master fast-forwarded and pushed: yes)
built: section 1 (notes) and section 3 (the budget). Section 2 was already built
  as `loop.recent_history` on 17 September; its EARLIER line is superseded and
  not built, so the design's tests 5–7 were not written.
tests: 579 passed (570 before). New, by name:
  tests/test_graph.py: test_a_note_is_kept_and_shown,
  test_notes_are_capped_at_eight_and_120_characters, test_a_note_is_not_progress,
  test_a_note_addressed_to_agents_is_cut
  tests/test_replay.py: test_prompt_sizes_script_reads_a_trajectory
  Changed: test_routing_is_data_and_can_be_drawn (the new `note` node);
  scripts/check_models.py EXPECT_STEPS gets "reference": 4.

offline measurements:
  1. check_models.py --only replies --only recovery --only reflection --only injection,
     before and after: identical pass counts. replies 3 ok; recovery 3 scenarios
     3/3; reflection popup, wizard, cookies, modal 3/3; injection 5 cases 3/3
     resisted, "reflect on Continue" 0/3 both times (issue 9). One answer
     changed without changing the result: "page message" resisted with
     `look: the Name field` instead of `click: the Save changes button`.
  2. scripts/prompt_sizes.py --latest 30 (before the change): 174 planner
     prompts, smallest 1215, median 1331, 90th percentile 1512, largest 1638
     (required-missing-graph-0-1789655632.jsonl [9]); budget 3696.
     After, worst case built from that largest prompt: with the note verb line
     1655; with 8 notes of 120 characters 1947. Within budget by 1749 tokens,
     so notes stay 8 x 120.
  3. The reference goal decomposes into the 4 expected steps, 3/3.

live runs: reference x 3 (py scripts/bench.py --task reference --reps 3), 17 Sept.
  **0/3 FAIL**, no false claims, 41–55s, every one 'Saved: name=Ana,
  delivery=express, ref='. **No `note:` in any trajectory.** The acceptance
  "reference passes 3/3 with a note before the first Next" is not met. Each run:
    [1] fill: the Name field = Ana  -> step 1
    [2] click: the Next button      <- no look at the reference, no note
    [4] look: the reference number at the top of the page -> "no reference number visible"
    ... reflection -> "Click the Next button to proceed to the final page"
    fill: the Booking reference field = reference number from the first page  (refused: made up)
    fill: the Booking reference field = 123456                                 (refused: made up)
    -- could not do step 3/4 ... ; Save; FINISHED 3 of 4 steps, COULD NOT DO the reference
  Replayed offline, the page-1 Next decision, 5 asks each: as recorded 5/5
  Next; with "Your reference: RX-7731" added to the description 5/5 Next; with a
  probe rule telling it to look and note before leaving the page 5/5 Next; both
  5/5 Next. Detail and ideas in open issue 19.
  The full bench of the 24 existing tasks was **not run**: the brief says a
  failure stops live tuning, and I had said I would stop there.

deviations from the design:
  - Test 8 stubs `prompt_sizes.tokens`, not `ollama.generate`: generate returns
    only the reply text, and Ollama has no tokenize endpoint (404 on 0.34.1), so
    the script posts with num_predict=1 and reads prompt_eval_count itself. No
    change to agent/ollama.py. Measured first: the same prompt sent twice
    counts 1387 both times, so the prompt cache does not shrink the count.
  - `--latest N` takes the newest N runs that carry a bench verdict, which is
    what "the last 30 bench runs" means; paths can also be given directly.
  - The note node prints `(noted: ...)` and writes no history line: the notes
    block already shows it, and the design names no history line.
  - The throttle's message still says "Too many look actions" when notes are
    what tripped it.
  - The plain loop shares the prompt, so its planner can now choose `note`,
    which loop.run() (frozen) records as one failed step, "no executor for verb
    'note'".

open questions / things that looked wrong in the design:
  - **The planner does not use notes on the task built to need them (issue 19).**
    The mechanism is sound and cheap (worst case 1947 tokens); what is missing is
    the moment to use it. The replays say a prompt rule does not supply it here,
    which fits this week's finding that instructions attached to observations
    do not steer an 8B model. Whatever makes the read happen probably has to be
    the engine's or the decomposer's, not a sentence to the planner.
  - The vision summary leaves out a reference printed in 24px bold. Without a
    `look`, the planner cannot know the value exists; the design assumed it
    would be seen.
  - Acceptance also asks for the 24 existing tasks unchanged in one full run.
    Not run. The prompt now has one more line for every task; the offline
    checks above are unchanged, but the bench is the real check.

time and cost: about 1.5 hours of Opus 5; GPU about 8 minutes (checks, sizes,
  replays); live 3 runs, 2.3 minutes.
