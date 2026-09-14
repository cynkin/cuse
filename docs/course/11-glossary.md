# 11 · Glossary

Terms used in this course and codebase, each in a sentence or two, with the chapter
that explains it.

| Term | Meaning | Ch. |
|---|---|---|
| **Accessibility tree** | The structured list of a window's controls, with types, names and positions, that screen readers use. | 03 |
| **Action / verb** | One thing the planner can choose per step: `click`, `fill`, `select`, `look`, `done`, … (`VERBS` in `loop.py`). | 04 |
| **Agent** | A model in a loop that picks its own next action from what it observes, until the goal is met or a budget runs out. | 04 |
| **`acted`** | State flag: an action has happened since the last step was ticked, so one more outcome may be ticked. | 06 |
| **Approval** | A yes/no question to the person before a risky action (`interrupt` of kind `approval`). | 07 |
| **Baseline** | The graph node that ticks off steps already true before the run does anything. | 06 |
| **Bench** | The live benchmark: `scripts/bench.py` running tasks on local fixture pages. | 08 |
| **Budget** | A limit that stops runaway behaviour: step cap, stuck limit, look throttle. | 04 |
| **Checkpoint / checkpointer** | LangGraph saving the state after every node, so a run can pause and resume. | 05 |
| **Completion** | The text a model generates in reply to a prompt. | 02 |
| **Conditional edge / router** | A function that reads the state and returns which node runs next. | 05 |
| **Config (runtime)** | Per-run settings passed to nodes: thread id, trace recorder. Not part of the agent's knowledge. | 05 |
| **Consent gate** | The rule that subscription, terms and cookie-accepting actions need the person to have named that control. | 07 |
| **Constrained decoding** | Forcing a model's reply to match a JSON Schema, via Ollama's `format`. | 02 |
| **Context window (`num_ctx`)** | The maximum tokens a model can handle at once, prompt plus reply. | 02 |
| **`Covered`** | Exception: a click on a text field did not reach it, because something is in front. | 03 |
| **Credit assignment** | Deciding which individual decisions deserve credit for an outcome (`trace.py` labels). | 06 |
| **Decompose** | Splitting the goal into ordered outcome steps. | 06 |
| **Dry run (`--dry`)** | Planning without sending any input, to check the first decisions safely. | 04 |
| **Fail-safe** | pyautogui stops everything when the pointer hits a screen corner. | 07 |
| **False claim** | A bench verdict: the agent said it finished, but the page shows otherwise. | 08 |
| **Fingerprint** | A 160×90 greyscale thumbnail as bytes, used to tell whether the screen changed. | 03 |
| **Fixture** | A local HTML page the bench tests the agent on (`tests/fixtures/`). | 08 |
| **Fixture (pytest)** | A function pytest runs to prepare a test, e.g. `harness`. | 08 |
| **GGUF** | The file format for quantized models that Ollama and llama.cpp run. | 02 |
| **Grounding** | Turning a description ("the Save button") into a place on screen. | 03 |
| **History** | The notes the planner reads about what happened so far: its working memory. | 04 |
| **HITL (human in the loop)** | Handing certain decisions to a person during a run. | 07 |
| **Interrupt** | LangGraph pausing a run from inside a node, to be resumed with an answer. | 05 |
| **KV cache** | Stored attention data for tokens already processed; speeds generation, costs memory per token of context. | 02 |
| **LangGraph** | A library for building agents as state machines: state, nodes, edges, checkpoints. | 05 |
| **LLM** | Large language model: predicts the next token of text. | 02 |
| **LoRA / QLoRA** | Cheap fine-tuning that trains small added weights instead of the whole model (QLoRA: on a quantized model). | 10 |
| **Monkeypatch** | Replacing something for the duration of one test. | 08 |
| **`NotThere`** | Exception: the page has controls, but none is the one described. | 03 |
| **`num_predict`** | Maximum number of tokens in a reply. | 02 |
| **Observation** | What the agent sees after acting: here, the screen description and history notes. | 04 |
| **Ollama** | A server that runs local models and serves them over HTTP. | 02 |
| **Outcome step** | A step written as something checkable on screen ("the name field contains 'Ana'"). | 06 |
| **Parameters (weights)** | The billions of learned numbers that make up a model. "8B" means 8 billion. | 02 |
| **Perceive** | The node that turns a screenshot into a description, only when the screen changed. | 05 |
| **Pixel regression** | Asking a model to output coordinates directly; the fallback grounding strategy. | 03 |
| **Planner** | The text model that chooses the next action (`qwen3:8b`). | 04 |
| **Prefix caching** | Reusing the KV cache when a new prompt starts like the last one. | 02 |
| **Prompt** | The text sent to a model. | 02 |
| **Prompt injection** | Content the agent reads (a web page) trying to give it instructions. The known gap. | 07 |
| **Quantization** | Storing weights in fewer bits (Q4_K_M, Q6_K, Q8_0) to save memory. | 02 |
| **ReAct** | The reason-then-act loop pattern: decide, act, observe, repeat. | 04 |
| **Record step** | A step about something being saved, submitted or sent (`RECORD` regex); trusted only if this run made it. | 06 |
| **Reducer** | How LangGraph combines a node's update with the old value, e.g. `operator.add` appends. | 05 |
| **Reflexion** | Self-critique in words, fed back into the agent's context; the `reflect` node. | 06 |
| **`Refused`** | Exception: a safety gate turned down the control that grounding found. | 07 |
| **Set-of-marks** | Grounding by drawing numbered boxes on real controls and asking the model for a number. | 03 |
| **Settle** | Waiting until two screenshots in a row match, instead of sleeping a fixed time. | 06 |
| **State** | The one typed dict holding everything the graph's agent knows. | 05 |
| **Structured output** | A model reply in a fixed JSON shape. | 02 |
| **Stuck** | Consecutive steps with no progress; drives reflection and skipping. | 06 |
| **Temperature** | How random a model's choices are; 0 is nearly deterministic. | 02 |
| **Thinking model** | A model that writes reasoning before answering; `think: false` asks it not to. | 02 |
| **Thread id** | The name of one run's checkpoints in LangGraph. | 05 |
| **Token** | A piece of text (about ¾ of a word) or of an image, as a model sees it. | 02 |
| **Trace / trajectory** | A recorded run: each decision's prompt, action and outcome label. | 06 |
| **UI Automation (UIA)** | Windows' accessibility API, which lists controls with names and positions. | 03 |
| **Unattended** | Mode where nobody is watching: approvals are refused instead of waited on. | 07 |
| **Verifier** | The vision model answering whether a step's outcome is true on screen (`is_true`). | 06 |
| **VLM** | Vision-language model: takes images and text, replies with text (`MAI-UI-8B`). | 03 |
| **VRAM** | The GPU's memory, where model weights and KV caches must fit. | 02 |
