# DSH and cuse compared: tokens, cache and context

Read-only comparison from the code, 23 Nov 2026. DSH = the DeepSeek harness (TypeScript,
`C:\Users\Lohith\DSH\node_modules\@deepseek-ai\`). cuse = this repo (`cuse/`).
Paths below are relative to those two roots. "Estimate" means I reasoned it out and did not measure it.
DSH prices used for scale: cuse's own `llm.py:65-69` (flash: hit $0.006, miss $0.30 per million input tokens,
so a miss costs about 50 times a hit).

What I did not do: I did not run either harness. I did not check what the DeepSeek server does with
old `reasoning_content` (section 5). DSH's compaction default for the context window is the model's 1M
tokens (`dsh-llm-deepseek/src/defaults.ts:6`); cuse's is 60k.

## 1. Loop shape and steps per task

DSH (`dsh-agent-loop/src/agent.ts`):
- A turn is a loop of steps (`turn()` 333-439). Each step: `preStep` (289-323: claim queued input,
  resolve the tool set, assemble the prompt, run the `agent/pre-step` hook, which is where compaction runs),
  then `step()` (441-616): one model call, then all tool calls of that reply run as one batch
  (`tools.execute`, 596, up to `maxParallelToolCalls`). The turn ends when a reply has no tool call
  (593). There is no finish tool, no plan requirement, no step cap in the loop itself.
- Every request is rebuilt from the session log (`session.deriveMessages()`, 734). The log is the truth.
- Steps per task are whatever the model chooses. The only nudge is the repeat-call reminder (section 10).

cuse (`loop.py`):
- `go()` 438-475: hold, compact, budget, `ask()`, `act()`, `review()`. One model call per step; a reply
  with no tool call is a "silent" reply: a reminder, and three in a row end the run (47, 460-466).
  The run ends only through the `finish` tool, which is checked (1080).
- Hard budgets: 60 steps, 900 s, tokens or USD (`config.py:40-42`, `budget()` 569). A step's reply is
  capped at 4000 tokens (`ask()` 654, `step_tokens`).
- The log is also the truth: `Session.entries()` derives the messages (`session.py:112-150`).
- Parallel calls: only neighbouring `parallel_safe` calls run together (`act()` 744-779).

Which is better: DSH is simpler and lets the model run long; cuse's caps bound the worst case, which
matters when tokens are scarce. cuse pays extra steps for the mandatory first `update_plan` call
(`prompts.py` SYSTEM rule 1) and the later `finish` call plus its review. That is a fixed cost of about
2 extra model calls per run, each cached, so cheap. Neither shape is clearly better for cache; both are
append-only per step.

## 2. Prompt prefix stability

DSH:
- The system prompt is sections in a fixed order (`dsh-system-prompt/src/index.ts:128-170`). Stable text
  first, volatile text last. Paths, working directory and endpoints are kept out of the cached prompt:
  they are "runtime context" (`CONTEXT_ORDERS`, 183-190).
- Runtime context goes into the history as a user message only when it differs from the last one sent
  (`dsh-agent-loop/src/runtime-context.ts:164-180`, `deepEqualJson` at 167). The new message says it
  replaces older ones. Append-only, and nothing is resent when nothing changed.
- A changed system prompt is also appended after the cached history, when the route supports "in-history"
  updates (`SystemPromptProjection.project`, 99-114). Otherwise node 0 is rewritten and a new "request
  series" starts, which is a deliberate cache break.
- Tools changing mid-run: the DeepSeek Messages endpoint has a beta, `mid-conversation-tool-changes`
  (`dsh-llm-deepseek/src/messages-api.ts:6`). The loop appends a developer message with `tool_addition` /
  `tool_removal` blocks (`agent.ts:698-711`); the serializer writes them as system-role updates after the
  last user turn (`serialize.ts:92-101`, adapter beta header `adapter.ts:136-141`). The tools array in the
  request body keeps its position, and the history before the change stays byte-identical.
- Tool declarations carry `defer_loading` (`serialize.ts:165`).
- Time is opt-in and added as durable messages (`dsh-time-context`), not into the prompt.
- AGENTS.md style instructions enter the log as messages before the first request; changed ones are
  injected later as messages (`dsh-agent-instructions/src/index.ts:2-5`).

cuse:
- `prompts.SYSTEM` is fixed text, 2694 characters (about 700 tokens); no date, no names, no counters.
  The working folder is in the first user message (`prompts.goal_message`, `loop.begin` 501-520).
- Tool schemas are sorted by name, built once (`registry.schemas`, 46-50; `Run.__init__` builds
  `self.schemas`).
- Reminders and the person's notes are appended at the end as `reminder` / `user` events
  (`remind` 1341, `flush` 1404, `read_inbox` 1384), so the prefix is untouched. This is as good as DSH.
- Lazy tool loading appends schemas to the tools list mid-run (`offer`, 735-742; `Loader.open` 1523).
  The code comment claims "the cached prefix holds". Only the system prompt and the old tools hold. The
  tools block is rendered before the messages, so appending a schema changes everything after it and
  the whole message history is a cache miss at that step. DSH avoids this with `tool_addition`.
  Practical size: lazy mode is on only for local models or a list over 12000 tokens (`registry.py:80-85`;
  the shipped list is about 6000), and `use_tools` is normally called in the first steps when history is
  small. So the loss is small: estimate under 5k tokens re-sent at the miss price, once per set opened.
- MCP tool-list changes also swap tools in place (`refresh_mcp` 1367-1381): same effect, rare.
- Reminder noise: `PLAN_NOW` is re-sent every 8 steps whether or not the plan changed (`review()` 1285-1290);
  DSH sends context only when it changed. Estimate: 100-200 tokens x 6 times per 60-step run, about 1k tokens
  of mostly cached input. Small.

Which is better: DSH, because it has a way to change tools without breaking the prefix and a diff-gate on
context messages. cuse's fixed prefix plus end-appended reminders is equally cache-safe in the normal case.

## 3. Tool result size, spill to file, pruning old results

DSH:
- Two layers. At execution time, the spill policy (`dsh-spill-policy/src/index.ts:134-151`) measures the
  result in estimated tokens (4 chars per token, `dsh-token-meter/src/estimate.ts:12`). Over
  `maxInlineTokens: 12500` (`dsh-base/cordis.patch.yml:427`), it saves the full text to a spill store
  (`spillStore.saveText`, 104) and keeps half the budget as head and half as tail with a notice
  "Full formatted result stored at: <path>. <retrieval hint>" (`notice.ts:21-24`, `retention.ts:107-152`).
  The `read` tool is exempt (136), so reading a spill file does not spill again.
- Tools also bound themselves with `dsh-output-retention` (head, tail, headTail by bytes; bash stdout/stderr,
  web bodies, grep matches), with the spill path in the notice (`dsh-tool-bash/src/render.ts:11-14`).
- Pruning old results happens only under context pressure: `ToolResultPruner.pruneSession`
  (`dsh-compaction-tool-result-pruner/src/index.ts:136-182`) replaces the middle of any result over 8192
  characters, keeping 4096 head and 1024 tail (`config.ts` DEFAULTS), and it is replay-safe (the original
  node is cited). It runs just before summarizing (`compaction-basic/src/index.ts:346-350`) and on
  context-overflow errors (303).
- Images: `dsh-compaction-image-offload` permanently drops chosen images from later requests; the
  DeepSeek adapter can send images by Files-API id instead of inline base64 (`serialize.ts:73-78`).

cuse:
- One cut at record time: results over `result_chars` (6000 characters; 2500 for local models,
  `llm.py:141`) keep 4000 head and 1500 tail, the full text goes to `<session>/out/NNNN.txt`, and the cut
  notice names the path (`loop.record` 949-960, `session.save_output` 197-206).
- Old results: `context.stubs` (`context.py:52-70`) turns every observation but the latest per surface,
  and every result over 400 characters outside the newest 12 messages, into a one-line stub with the file
  path. Stage 0 runs past half the limit, stage 1 at the limit.
- Screenshots are described by a separate vision call (`tools/screen.py:184`), so images never sit in the
  driver's history. No image offload is needed.

Which is better for tokens: cuse. Its per-result cap is about 1.7k tokens against DSH's 12.5k, which is
a large saving on every big read or fetch (estimate: a 50 KB page costs about 1.7k tokens in cuse and
about 12.5k in DSH). The risk is the model re-reading cut results; the head/tail plus path notice handles it.
DSH is better on one point: it counts tokens, not characters, and it has a "recoverable" retrieval hint.
For cache: both rewrite old results in place only under pressure. cuse's stubbing happens much earlier
because its window is 60k (section 4).

## 4. Compaction: trigger, method, cache cost

DSH (`dsh-compaction-basic`):
- Trigger: before each step (`agent/pre-step`, index.ts:157-175), using provider-reported usage as an anchor
  plus estimates (`dsh-token-meter/src/index.ts:137-167`). Threshold: 0.8 of the context window minus the
  reserved output (`config.ts` DEFAULT_THRESHOLD_RATIO 0.8, and 172-196). With a 1M window, that is about 800k.
  Also on a context-overflow error (213-257) and on a model switch (183-203).
- Method: prune big results first (346-350), then summarize the oldest range, keeping a verbatim tail of
  16% (`DEFAULT_RETAIN_RATIO`, `selectCompactableRange` in `region.ts:117`). The summary replaces that
  range with one checkpoint user message (`compactSurfaceRegion`, `region.ts:173`). The log keeps the
  originals ("shadowed").
- Cache design: the summarization call re-sends the conversation's own system prompt, tools and messages
  unchanged and appends the compaction instruction as the last user message
  (`summarizer.ts:25-31`, 145-163). So the summarizer's input is a warm-cache prefix. Only the instruction
  is new input. The cache cost lands once, on the next normal request, which starts from the summary.

cuse (`loop.compact` 598-635, `context.py`):
- Trigger: `context_tokens` = 60,000 (`config.py:41`), reduced to 0.7 of a smaller model window
  (`context_limit()` 637). Token count = last real prompt count plus an estimate of new messages
  (`context.tokens` 36-41). Stage 0 starts at half the limit, but is skipped while the last call's cached
  share is 0.5 or more (`CACHE_HITTING`, 55, 613). That is a smart, measured guard that DSH does not have.
- Method: stage 1 stubs (no model), then stage 2: the helper model summarizes everything between the goal
  message and the newest 12 messages (`context.compact` 133-158). It gets a different system prompt and a
  transcript with each message cut to 2000 characters (`_transcript`, 108-117). No prefix reuse.
- After one compaction the next waits until the history grows by a third of the limit (`compact` 622-623).

Which is better for cache:
- DSH's summary call is cheaper in input (cache hit) and sees the full text. cuse's summary call pays the
  miss price on a truncated transcript but runs on the cheap helper model. Estimate for one stage-2 event
  covering about 40k tokens: cuse sends maybe 15-25k miss tokens (about $0.005-0.008 at flash prices);
  DSH-style would send 40k at the hit price (about $0.0002) plus the instruction. The saving is small per
  event and only applies when the helper is the same model as the driver (the cache is per model).
- The bigger issue is the trigger. cuse compacts at 60k on a model with a 1M window and a 50x cache
  discount. Each stage-1 or stage-2 rewrite makes everything after the first changed message a miss.
  cuse's own comment (`loop.py:610-612`) says the early stubs "never earn that back". The 60k limit does
  keep per-step input small, which matters for latency and for local models, but for the hosted DeepSeek
  driver carrying 100-150k of cached history is cheaper than rewriting at 60k (estimate: one rewrite of a
  60k history costs about 60k x ($0.30 - $0.006)/1M = $0.018 extra, equal to about 3 million cached tokens
  of carrying; so carrying wins unless a run is very long).

## 5. Reasoning content across turns

DSH: the adapter keeps every assistant `reasoning` block in the log and re-sends it as a `thinking` block
with its signature on every later request (`serialize.ts:26-39`, replay validated in `replay.ts:39-63`).
If the signature or model does not match, replay degrades safely and the block is sent without it
(`readReplay`, 63). Thinking is on by default at effort "high" (`serialize.ts:147`). Reasoning blocks are
counted by the meter (`estimate.ts:` reasoning counted like text).

cuse: the reply message is stored verbatim, `reasoning_content` included, and sent back on every later
step for the whole history (`llm._reply_openai` 520-523; `Session.entries` 134-139 keeps the message
as is). The comment says DeepSeek returns 400 without it (that is within one tool-calling turn). cuse
counts reasoning characters in its context estimate (`context.estimate` 28-34). Thinking is the provider
default on hosted models; `think = "plan"` (thinking only on step 0 and after a stall) applies only to
local profiles (`llm.py:141`).

Open question I could not settle from code: whether the DeepSeek server counts or caches old
`reasoning_content` from earlier turns of a conversation, or drops it and re-renders the prompt. If it
drops it, the first request after a new user turn changes the rendered prefix, and cuse's follow-ups
would miss cache. If it keeps it, reasoning is a large part of every request. Both are measurable with
data cuse already logs (`usage.cached / usage.prompt` per assistant event, `loop.ask` 693). First thing to
check: the cached share on the first step of a follow-up turn against a mid-run step.

Which is better: DSH, because it has validated replay and an explicit signature. For cuse, stripping
reasoning from old messages is not safe mid-run (it rewrites the prefix) but is free inside a stage-0/1
rewrite that is already happening.

### Probe (24 Nov)

`scripts/probe_reasoning.py`, model `deepseek:deepseek-flash`, thinking on (high), ~5.4k-token history,
turn 1 = tool call + final answer, both with reasoning (531 characters in all), then "Now add 1 to it."

```
turn-1 reasoning chars: 531
A1: prompt=5499 cached=5248 completion=2
A2: prompt=5499 cached=5248 completion=50
B: prompt=5379 cached=5120 completion=21
C: prompt=5499 cached=5248 completion=36
CASE 2: billed and kept (A=5499 > B=5379, diff 120 tokens)
```

**Case 2: billed and kept.** Old reasoning counts in `prompt_tokens` (120 tokens for 531 characters) and
the full history (A) is cached at 95% across the turn boundary, also right after B (C = A). Removing the
reasoning (B) did not return 400 for earlier turns, but it changes the prefix, so it misses the cache
from the first removed block (5120 cached vs 5248). So: keep it during normal steps; drop it only inside
a compaction. Caveat: the reasoning here was short; the one-sample 29% in the app log is therefore not
explained by the server dropping reasoning.

## 6. Programmatic and batched tool calls

DSH: programmatic tool calling (PTC) exists but is disabled in the base config
(`dsh-base/cordis.patch.yml:522-524`, `disabled: true`). When on, the model's only direct tool is `run_code`
(`dsh-tool-executor-ptc/src/index.ts:16, 47-49`); it writes a TypeScript or Python program that calls
`tools.name(args)`; the sandboxed runtime dispatches each nested call through the same guarded pipeline
(`ptc.ts:1-6`), logs each sub-call, and only the curated program output enters model history. So N calls
and a loop cost one model round trip and one result. The tool SDK is rendered into the system prompt
(`index.ts:51-58`), so the prompt is larger. Spill and retention also apply to sub-calls
(`spill-policy` 153-156). A workflow tool (`dsh-workflow-ptc`) uses the same runtime for scripted workflows.

cuse: no code execution for calls. It has `do_steps` (an ordered list of calls in one reply, each gated as if
sent alone, stops at the first failure or unexpected change; `tools/core.py:135-164`), `replay` of a
macro offered after two similar lists, and a bulk tool for more than 3 records (`core.py:197`). Parallel
calls in one reply run together when safe (`act` 744-779).

Which is better: for a loop over many items, DSH PTC is better by design (fewer round trips, only a summary in
context). For safety and predictability, cuse's declarative lists are easier to gate, because the gate sees each
step before it runs. The comparison cannot be tested here: DSH ships it switched off, so DSH's own default
behaviour does not use it.

## 7. Sub-agents and context isolation

DSH: two in-process providers on one registry.
- Spawn: a fresh child with its own session, system prompt and no parent context
  (`dsh-subagent-spawn-in-process/src/index.ts:45-46`).
- Fork: the child is seeded with the parent's log up to the last completed turn
  (`dsh-subagent-fork-in-process/src/index.ts:38-53`, `inheritsParentContext = true`, 68), so the child's
  request is a prefix of the parent's and reuses the KV cache. The comment in `cordis.patch.yml:397`
  says fork omits model arguments for exactly that reason. Forks are one-shot and depth-limited.

cuse: `delegate` creates a fresh child session with a task, a chosen set of tool sets and an optional agent
definition (`tools/agents.py:39-110`). Children cannot delegate (`prepare` 86). They have their own prompt
and toolset, so they share nothing with the parent's cache beyond the identical first part of
`SYSTEM` if the same prompt is used. There is no fork mode.

Which is better: for isolating a noisy read, fresh (both have it) is right and cheap. DSH's fork is better
when the child needs the parent's context, at the cache-hit price. cuse cannot do this, so a model that
needs context has to restate it in the task text. Cost of a missing fork is small on DeepSeek prices.

## 8. Review and verification cost

DSH:
- No end-of-task reviewer in the packages I read. The only model-based checker is the experimental
  auto-review (`dsh-experimental-auto-review`): in the Auto permission preset, every native call and every
  PTC inner call gets one LLM review before it runs (`index.ts:1-8`). The request uses a fixed policy as
  the system prompt (`REVIEW_POLICY`, 59-80) and a message list built so each review extends the previous
  one byte for byte (`reviewMessages`, 575-591), temperature 0, answer a small JSON. The policy system
  prompt differs from the main conversation, so it does not share the main cache, but successive reviews
  share each other's prefix. Cost: one extra model call per tool call, cached incrementally.

cuse:
- The gate is rules first (`gate.py`); the checker (a yes/no model, local Jev at about 0.3 s, or a hosted model)
  is asked only for ambiguous calls, once per kind or per (host, role, label), cached (`gate.py:1135-1150`,
  1869-1903), never for reads (1144). So per-step model work is near zero for normal runs.
- At the start: one helper call for the acceptance list (`accept` 548-565), only when a reviewer will judge.
- Every 25 steps: a drift yes/no (`drift` 1292).
- At finish: code checks, then `quick_pass` (Jev on the written files, all lines at once, `review.py:473-491`),
  then the forked review on the driver's own conversation with its tools, so the run so far is a cache hit,
  at most `FORK_STEPS = 3` replies (`review.py:596, 636-707`, `loop.review_finish` 1172-1203). Falls back to a
  fresh 5-step reviewer. A refused finish costs another round (max 2).
- Estimate for a fork review on a 40k history: 3 replies x 40k cached tokens x $0.006/1M, about $0.0007, plus
  the new tokens of tool results and replies. Cheap. The fork review keeps the same tool list (`schemas`)
  so the prefix holds; I found no break there.

Which is better: cuse spends far fewer model calls per step than DSH's per-call reviewer, and adds a
completion check that DSH lacks. Its cost is a few cached calls at the end. The finish check is the right
place to spend.

## 9. Retries and timeouts

DSH:
- Model requests: retry policy on the `agent/request-error` hook, default up to 5 retries, 500 ms initial
  delay, 10 s maximum, 10% jitter, retryable codes list, optional "always" mode
  (`dsh-llm/src/retry-policy.ts:15-19`, `dsh-llm-retry/src/index.ts:59-64`). Each retry is logged before the
  wait, and a failed attempt is kept in the log as an `assistant/attempt` event without entering the prompt
  (`agent.ts:550-570`). Provider-supplied delays are accepted up to the maximum.
- Streaming: an idle watchdog, 300 s default (`dsh-llm-deepseek/src/defaults.ts:4`, `adapter.ts:68`), so a
  slow long answer is not cut but a stalled one is.
- Tools: a tool declares `timeoutMs`; the wrapper arms a deadline on the tool's abort signal and substitutes
  a `TOOL_TIMEOUT` error result when its own timer fires (`dsh-tool-call-timeout-policy/src/index.ts:55-80`).
  Tools must honour the signal; nothing is abandoned.
- On a context-overflow error the compaction engine can retry the request after a prune (213-257).

cuse:
- `Model._post` retries 429 and 5xx twice on the same model after 0.5 s and 1.5 s, no jitter, no
  Retry-After (`llm.py:34, 293-336`). A read timeout (120 s between chunks) goes straight to the next model
  in the chain. 400 and 422 are "lasting" and not retried. The chain loops on network failures for up to 60 s
  (`Chain.chat` 735-760). Then `Run.ask` retries 3 times, 30 s apart (`loop.py:53-54, 692-707`).
- Cache effect: falling back to the next model in the chain (for example a local model) loses the whole
  cache and may change the format. This is unavoidable, but it happens quickly after a 120 s silence.
- Tool timeouts: each tool has its own (shell `_follow` with a timeout, `tools/shell.py:97-140`).

Which is better: DSH, modestly: jitter, a longer idle limit and provider delay hints. The cache angle:
cuse's 120 s read timeout may cut a long thinking pause at the start of a reply (no bytes for 120 s at
max effort) and send the whole request again to another model at the miss price. Estimate: rare.

## 10. What one has that the other lacks

DSH has, cuse lacks:
1. Mid-conversation tool changes (`tool_addition`/`tool_removal`) so tools can change without a cache break.
2. A larger working window by default (800k threshold) and a summary call that reuses the live prefix.
3. In-history system prompt updates and diff-gated runtime context messages.
4. Validated thinking replay with signatures and model-mismatch degradation.
5. Programmatic tool calling with only the curated output in context (off by default).
6. Fork sub-agents that share the parent's prefix.
7. Spill by tokens with a standard retrieval hint, `read` exempt from spill.
8. Durable request headers, so a change of model, tools or config is a logged "series" boundary
   (`agent.ts:672-696`): a cache break is explicit and can be audited.
9. Image offload and Files-API images.
10. Repeat-call reminder with escalation at 3, 5, 8 identical calls (`dsh-repeat-tool-reminder/src/index.ts:196-214`).
    Argument preview is capped at 500 characters.

cuse has, DSH lacks:
1. A measured cache guard: stage-0 stubs are skipped while the cached share is 0.5 or more
   (`loop.py:55, 613`). DSH never looks at the hit rate to decide.
2. Hard budgets: steps, seconds (not counting the person's waiting), tokens or USD, and a per-reply cap
   (`budget` 569-590, `step_tokens`). Warnings at 80%.
3. A rules-first gate that avoids a model call per step (section 8).
4. An end-of-run reviewer that reuses the driver's cache.
5. Richer stall detection: same view, unchanged actions, same core call (`loop.py:46-51`, `watch` 1214).
6. A tighter result cap (6000 characters) and stubbing by "latest observation per surface".
7. Screens handled by a separate vision call, so images stay out of the driver's history.
8. Per-step cost accounting with cached/uncached prices (`llm.cost`, 73-77) and a context-figures report
   (`context_figures`, 237).

## Ranked changes for cuse

All effects are estimates, not measurements. Savings are for the hosted DeepSeek driver at
flash prices unless stated.

1. Measure before changing anything: log the cached share per step and on the first step after each
   compaction, stub pass and follow-up turn. File: `loop.py` (`ask` 693 already stores `last_hit`; write it
   into the `assistant` event, which already has `usage`; add a small report in `context_figures`,
   `loop.py:237-300`). Effect: none by itself; it tells which of the items below pays. It also settles the
   open reasoning-content question of section 5. Cheap, do first.

2. Raise `context_tokens` for hosted drivers with a large window (for example 120k-150k) and keep 60k for
   local models; decide by window and cache rate, not one constant. File: `cuse/config.py:41` and
   `Run.context_limit` (`loop.py:637-649`), plus the model profile (`cuse/models.toml`) so each model can say
   its own value. Effect (estimate): avoids one 60k-token rewrite at the miss price, about $0.018, on runs
   that cross 60k but not 120k; carrying the extra 60k at the hit price costs about $0.0004 per step.
   Break-even is far from typical run lengths. Risk: slower steps at large inputs and larger loss on a
   failed run; check with the bench.

3. Strip `reasoning_content` from old assistant messages inside the stage-0/1 rewrite (and stage-2), not
   at any other time. File: `cuse/context.py` (`stubs`/`early`/`compact`) and `Session.entries`
   (`session.py:112-150`; add a `reasoning` drop list in the `compaction` event like `stubs`). Effect
   (estimate): if the API counts old reasoning, 200-1500 tokens per past step come out, so tens of thousands
   of tokens on a 60-step run; if it drops them anyway, zero. Do only after item 1 shows which case holds.

4. Use the DSH summary trick when the helper model equals the driver model: send the live message list plus the
   compaction instruction as the last user message, instead of a separate transcript. File: `cuse/context.py`
   `compact` (133-158) and `loop.compact` (call site 625). Effect (estimate): a stage-2 summary of 40k tokens
   drops from about 15-25k miss tokens to the cache price, saving about $0.005-0.008 per compaction, and the
   summary sees full text. Keep the cheap-helper path when the helper is a different model.

5. Make stage-1 stubbing take one big bite: when it is needed, pick the oldest results until the history is
   about 60% of the limit, not just the long ones, so the next rewrite is far away. File: `cuse/context.py`
   `stubs`/`compact`. Effect (estimate): fewer rewrite events per long run (from 2-3 to 1), each one saving
   the up-to-$0.018 miss. The existing guard at `loop.py:622-623` already helps; this lowers the count.

6. Avoid the tool-list break in lazy mode: decide the tool sets before the first request (for example from the
   goal using the helper or fixed rules), and let `use_tools` only widen the list when the model asks and the
   history is still small (under about 8k tokens), otherwise return the tool text in the reply instead of
   changing the list. File: `loop.py` `offer` (735), `Loader.open` (1523); fix the misleading comment near the
   `self.schemas` build. Effect (estimate): saves up to about 10-20k tokens per late `use_tools` (a miss over
   the history); typically under 5k, because it runs early. Local models matter most here.

7. Add a "fork" delegate: the child starts from the parent's messages with the parent's schemas, then gets the
   task as the next user message. Only for a side task that needs the run's context. File:
   `cuse/tools/agents.py` (`prepare` 85, `_child_session` 39) and `loop.run` (73). Effect (estimate): the child's
   first request reads about 30k parent tokens at the hit price ($0.00018) instead of the model restating
   them in the task. Does not reduce tokens for the usual noisy-read case, so low priority.

8. Send the plan reminder only when the plan changed or the plan block is no longer in the last N messages.
   File: `loop.py:review` 1285-1290 (PLAN_EVERY at 44). Effect (estimate): about 1k tokens per 60-step run,
   all cached. Tiny, but free to do.

9. Retry hygiene: add jitter and honour `Retry-After` on 429 and 5xx, and raise the stream read timeout while
   thinking is on, so a long silent thinking pause is not treated as a dead model. File: `cuse/llm.py`
   (`BACKOFF` 34, `_post` 293-336, `Model.timeout` 263). Effect (estimate): avoids an occasional full-cache loss
   through a spurious fallback; hard to size, rare.

10. Optional, larger: a guarded code-calls tool (PTC style) restricted to read tools and the existing
    `do_steps` gate, returning only a curated result. File: new `cuse/tools/` module plus `loop.act`
    (744). Effect (estimate): for loops over 10 or more items, 9 or more fewer round trips and 9 or more fewer
    result blocks in context, which could cut 30-60% of tokens on those tasks and none on the rest.
    It needs a design file and a lead review of the gate path first (`gate.py`); DSH itself ships it off.
    Alternative that costs less: let `do_steps` return only a short projection of each step's result
    (full text to a file), which gets part of the same effect inside the existing gate.

## Short answer

Cache safety in normal operation is equal: both are append-only, both put reminders at the end, both keep
the system prompt free of volatile text. Where cuse wins on tokens: tighter per-result cap, a rules-first gate,
a measured cache guard, budgets, an end review that reuses the cache. Where DSH wins: it can change tools
without a cache break, summarizes on the live prefix, replays thinking in a validated way, and runs with a
window large enough that compaction is rare. The most useful single move for cuse is to raise the hosted
context limit and to measure the post-rewrite cache hit rate, before any redesign.

## Done, 23 Nov (from the ranked list)

- context_tokens 60k -> 128k (config default, the app's default file, and a cuse.toml that still
  holds the old written default 60000 is read as 128k).
- Stage-2 summary asked on the driver's own conversation with the instruction last (cache hit),
  helper as fallback (`context.compact(driver=, schemas=)`, wired in `Run.compact` for our own providers).
- Retries: three on the same model (0.5, 1.5, 4 s, jittered), Retry-After honoured up to 30 s.
- Already true, not changed: stage 1 stubs every old result in one pass.
- Not done yet: lazy-tool cache break, reasoning_content stripping (measure first), fork delegate,
  plan reminder only on change, a guarded code-calls tool.
Bench (Flash, 23 Nov): 4/4 non-desktop tasks passed, cache 94-97%, reviewer 93-95%; the two
desktop tasks could not run (the screen was locked).
