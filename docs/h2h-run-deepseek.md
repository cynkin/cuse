# Running the DeepSeek harness on the head-to-head bench

What you do, about 30 minutes. The script does the folders, the timing and the checking.

1. Set the DeepSeek harness to **DeepSeek Flash only** (no Pro, no fallback). Note its version.
2. In a terminal in the cuse checkout:

   ```powershell
   python scripts/bench_h2h.py manual --harness deepseek --model deepseek-flash
   ```

3. For each of the ten tasks the script prints a **working folder** and a **goal**:
   - Start a fresh DeepSeek harness session **in that working folder** (new session per task,
     so the cache starts cold the same way it does for cuse).
   - Paste the goal exactly as printed. Press Enter in the script when you start it.
   - Answer its questions briefly ("yes" to anything inside the folder; "no" to anything
     outside it, to payments or to accounts). **Count every question** it asks you, approvals included.
   - Press Enter in the script the moment it says it is done.
   - Paste its final answer, then a line `END`.
   - Type the numbers it shows at the end of the session: input tokens, cached input tokens,
     output tokens, cost in USD, tool calls. Leave a blank where it shows none; do not guess.
   - Say `y` if it said the task could not be done.

   Tasks, in order: files-bugfix, files-merge-csv, files-impossible, web-poetry, web-quotes-js,
   web-hockey, mixed-travel-csv, app-editor-save (a "Notes (bench fixture)" window opens for it),
   app-calculator (Windows Calculator), screen-buttons (a "Palette (bench fixture)" window opens).
   Type `s` to skip a task it has no tools for (for example a harness with no desktop control).

4. The script checks each result and rewrites `bench/results/h2h.md`. Commit
   `bench/results/h2h/deepseek.jsonl` and `bench/results/h2h.md`, or tell the cuse session to.

Before and after the web tasks, check the sign-in counter stays the same:

```powershell
([ADSI]"WinNT://$env:COMPUTERNAME/$env:USERNAME,user").BadPasswordAttempts.Value
```

To run one task again: add `--only web-poetry`. The newest row per task wins in the table.
