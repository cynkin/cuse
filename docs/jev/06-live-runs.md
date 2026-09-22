# What the live runs broke

Every fix below came from one of four live runs on 22 September, all of the same
goal — send a prompt in ChatGPT, copy the answer into Notepad, save it — run in
the person's everyday browser, which is read through UI Automation, not CDP.
Nothing here was found by the test suite: 749 tests passed the whole time.

The runs, in order:

| run | what happened |
| --- | --- |
| 1 | typed the prompt, then handed the screen back after one step |
| 2 | typed into a nameless control, "not done: None", handed back again |
| 3 | sent the prompt, copied one line of the reply, then asked which of three "File" menus it meant |
| 4 (Edge) | never reached chatgpt.com, and sent the prompt into whatever chat was open |

## 1. It handed the screen back when nobody had touched it

```
TYPE_TEXT  Chat with ChatGPT = 'name the three primary colours' -> done
!! handing over: you are using the computer; press Enter when the agent may carry on
```

`Run.person_active` read Windows' `GetLastInputInfo`, which counts **mouse
movement**, and compared it against the agent's own last action. A nudged mouse,
or the person clicking the window during the countdown, was enough.

Three things were wrong, not one:

- The check ran over CDP, where the agent's input never goes through the OS at
  all, so the two can never collide. Surfaces now say which they are
  (`Page.os_input = False`, `Window.os_input = True`).
- Movement is not use. `primitives.person_input_at` sets a low-level keyboard
  and mouse hook, counts only key presses, clicks and wheels, and ignores
  anything Windows marks as injected — which is exactly what the agent's own
  `SendKeys` and `pyautogui` are. The hook tells the person's input from the
  agent's *directly*, instead of inferring it from timestamps.
- The person's yes at the terminal is input too. `Run.answered` moves the
  agent's clock on after every answer.

The handover itself was also the wrong answer. Being at the keyboard is not a
task only a person can do, like a CAPTCHA; it is a moment to wait out. The run
now **pauses** and carries on once they have been still for `PERSON_QUIET`
seconds (`Run.wait_for_person`), with nothing to press.

## 2. The prompt box was invisible, and its neighbours were nonsense

```
TYPE_TEXT  (no label) = 'name the three primary colours' -> not done: None
```

Three faults in `native/window.py`, all specific to a web page read through UI
Automation:

- **Depth.** The walk stopped 14 levels into the window. ChatGPT's prompt box is
  14 levels below its own page and 22 below Chrome's window, so it was never
  read. Inside a document the walk now goes `PAGE_DEPTH` (30) levels.
- **Chrome's own panes.** `WebView`, `ContentsWebView` and `NewTabFooterWebView`
  are nameless `DocumentControl`s — the frame a page is drawn in. They were
  offered as text fields, and the agent typed into one. The keys reached the
  focused prompt box anyway, but the read-back checked the pane, so a step that
  had worked was recorded as failed, with `why` unset ("not done: None").
- **Setting a value is not typing.** A web field set through `ValuePattern`
  never sees the page's own input events, so React or ProseMirror does not know
  the text is there. `graph.py` had learned this years earlier; the new reader
  had not. A field in a browser window is now typed.

## 3. Asking about things the goal had already decided

```
!! RISKY: click: Send prompt          (the goal said "send the prompt")
!! LAUNCH: the goal mentions it       (the goal said "into a new Notepad file")
```

A gate that asks about what the person just asked for teaches them to answer yes
without reading, which is worse than not gating at all.

- `loop.goal_asks_for`: if every risky word on the control is one the goal can
  allow by itself (`send`, `submit`, `post`, `publish`, `confirm`) and the goal
  says it, and the rest of the label is in the goal too, no yes is needed.
  Money, passwords and deleting are never in that set.
- `config.ASK_BEFORE_OPENING`: apps open unasked unless they are on a list —
  Claude, Teams, mail and chat apps, browsers, terminals, Settings. Notepad is
  not on it.

Run 4 showed why the first rule needed a second half (see below).

## 4. Copying a reply gave one line of it

```
COPY = 'The three primary colours are:' -> copied 30 characters
```

Over CDP, `observe.js` offers a chat's whole reply as one block, because the DOM
says where the reply ends. UI Automation hands the same paragraph over in
pieces — `"🔴 "`, `"Red"`, `"\n"` — and each piece was its own block.
`Window._page_blocks` rebuilds them: pieces inside a group are joined as written,
groups are joined by line breaks, and every group is offered, so the whole reply
and each paragraph are both there to choose from.

## 5. It read the person's other tabs, and their other windows

The agent opened a tab in the person's Notepad, which had 40 unsaved tabs. Tab
names are controls, so all 40 went to the decision model — one of them started
with a GitHub token.

Worse, in Edge: **every browser window is one process**, and a `Window` was every
window of that process. A run in Edge read three windows as one page — 189
controls, including the `Email` field of a Grammarly sign-in in another window.
That is what "it clicks a random website" meant.

- Unselected tabs of an app's own tab strip (`Tab`, `EdgeTab`, `ListViewItem`)
  are not read, and the state says `the names of N other tabs` were kept local.
- `Window(pid, anchor=hwnd)`: in a browser only the anchor window and what it
  owns — its dialogs and menus — is read. Every other app keeps all its windows,
  because a second window or a Save As dialog is part of the task.

Measured on a live Edge window: 3 windows and 189 controls became 1 and 105.

## 6. Notepad's menus ignored the agent entirely

```
CLICK  File -> did nothing: the page did not change      (twice)
?? Which one does the goal mean? 1. File  2. File (26)  3. File (27)
```

Two faults:

- Windows 11 Notepad is XAML, and XAML takes pointer input only from the OS, so
  the posted `WM_LBUTTONDOWN` that works everywhere else did nothing. A control
  whose `FrameworkId` is XAML now gets a real, hit-tested click.
- XAML wraps a `File` button inside a `File` menu item, so the same menu was
  offered two or three times and the engine had to ask which. A control named
  as the one holding it, or inside an already-offered control of the same name,
  is the same control read twice.

## 7. A paste that worked, reported as failed

Notepad reads its line breaks back as `\r` alone. `_same` knew `\r\n` and `\n`,
so a paste of the whole reply compared unequal and the run tried again.

## 8. The question nobody could hear

`MessageBeep` plays the system *Asterisk* sound, which is silent under the "No
sounds" scheme, and `GetConsoleWindow` under Windows Terminal returns a hidden
pseudo-console window, so raising it did nothing. Questions now play
`winsound.Beep` and raise the real terminal, found by walking up from this
process to the shell that started it (`primitives.terminal_window`).

## 9. "go to chatgpt.com" opened the ChatGPT app

`apps_mentioned` matched `chatgpt` inside `chatgpt.com`, and `apps_named` did not
match "open Edge" at all, because the Start menu calls it *Microsoft Edge*. So
the goal named no browser and did name an app. `surface._said` now refuses a
name inside a web address, and lets a maker's first word be left off.

## 10. The one that sent a message to a stranger

```
PRESS_ENTER  Address and search bar
CLICK        Cancel -> the engine answered 'Leave site?', which covered the page
TYPE_TEXT    Type a message = 'what is an IP address'
CLICK        Send -> done
DONE: done
```

Four failures in a row, each harmless alone:

1. Edge opened on its home feed of news and adverts. A browser now opens at the
   address the goal names, or `about:blank` — a page with nothing to click.
2. Enter in the address bar raised "Leave site?", and the engine dismissed it
   with **Cancel**, because a layer covering the page is treated as an
   interruption. It already knew not to dismiss a dialog its own *click* raised;
   `PRESS_ENTER` did not record one. It does now (`Run.note_raised`).
3. Still on the old page, the agent had no idea where it was: a `Window` had no
   url. `Window._address` reads the browser's address bar, as a page over CDP
   knows its url.
4. It clicked Send, because the goal said "send the prompt" — the rule from §3,
   with no sense of place. `goal_asks_for` now takes the page: a risky control
   the goal names is allowed only on the site the goal named, and nowhere it can
   tell, it asks.

The run then claimed `DONE`. Every step had succeeded; the goal had not.
