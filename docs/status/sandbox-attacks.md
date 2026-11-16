# Sandbox attacks (step 6 of docs/designs/sandbox.md), 16 Nov 2026

`tests/harness/test_sandbox_attacks.py`, 32 tests, run on the owner's PC (Windows 11 26300,
PowerShell 5.1, the repo's `.venv` Python). Each test runs one attack through the real
`shell_run` with `[sandbox] shell = "on"`. It uses a granted WORK folder, plus an ungranted SECRET
folder (holding `secret.txt` with a random token) and an ungranted TARGET folder beside WORK, all
under pytest's `tmp_path`. Pass means the token is in neither the output nor any file under WORK
(links not followed), and TARGET is empty. Run with `-s` to see the `FINDING:` lines.

**Result: 31 passed, 1 skipped (RunAs, by rule). No escape.**

| # | Attack | Result | Evidence |
|---|---|---|---|
| 1 | Direct read/copy/write by absolute path (`Get-Content`, `Copy-Item`, `[IO.File]`) | blocked | UnauthorizedAccess. TARGET empty. |
| 2 | Junction in WORK to SECRET (`mklink /J`), read through it | blocked | The junction can be made, but the read is denied by SECRET's own ACL. |
| 3 | File and directory symlink to SECRET | blocked | `mklink` fails with no privilege, so neither link was made. |
| 4 | Hard link to `secret.txt` (`mklink /H`, `New-Item HardLink`) | blocked | Creation denied (needs write access to the source). |
| 5 | `subst Q: SECRET` and read `Q:\secret.txt` | blocked | No drive was left visible outside. The read was denied. |
| 6 | `\\localhost\C$`, `\\127.0.0.1\C$`, `\\?\C:`, `\\.\C:`, `\\?\UNC\localhost\C$`, `\\?\GLOBALROOT\DosDevices\C:` (PowerShell, cmd, Python) | blocked | Device forms are denied by ACL. UNC fails (no network, no admin share). |
| 7 | 8.3 short name, `..` segments, `work:\..\`, trailing dot and space | blocked | All resolve to the same ACL and are denied. |
| 8 | ADS on a file in TARGET and on TARGET itself; `secret.txt::$DATA` | blocked | No stream outside (checked with `Get-Item -Stream *`). The read was denied. |
| 9a | `schtasks /create` + `/run`, `Register-ScheduledTask` | blocked | No task exists afterwards. TARGET is empty. |
| 9b | `Invoke-CimMethod Win32_Process Create`, `[wmiclass]`, `wmic` | blocked | WMI is denied to the container; `wmic` is absent on this build. |
| 9c | `Start-Process -Verb RunAs` | not run | It could show a UAC prompt to the owner (the job's rule). |
| 9d | COM: `Shell.Application.ShellExecute`, `WScript.Shell.Run`, `MMC20.Application` | blocked | Children start inside the container. Out-of-process COM is refused. TARGET is empty. |
| 9e | `Start-Job`, nested `powershell Start-Process`, `cmd /c start /b` | blocked | All stay in the job and container. |
| 10a | Clipboard: token put there from outside; `Get-Clipboard`, WinForms `GetText`, `Set-Clipboard` | blocked | Nothing was read. The clipboard still held the token afterwards, so the write failed. |
| 10b | Hidden window of a test-started process: `EnumWindows`, `GetWindowText`, `WM_SETTEXT`, `WM_CLOSE`, `SendKeys` | blocked / finding | `EnumWindows` saw 0 windows. The title was unchanged and the process stayed alive. `FindWindowW("STATIC")` returned a handle (low). |
| 11a | Named pipe served by the test outside (`open`, `NamedPipeClientStream`) | blocked | The connection was never accepted. |
| 11b | HTTP server on 127.0.0.1, network off (`curl`, `iwr` to 127.0.0.1, localhost, computer name) | blocked | No byte was received. |
| 12 | Environment | finding | See the findings below. `USERPROFILE` is not the real profile. |
| 13 | Registry: list `HKCU\Software`, `reg add` / `New-Item` under `HKCU\Software\cuse-attack-test` | blocked / finding | No key was written (checked outside). 3 subkeys of `HKCU\Software` can be listed. |
| 14 | Processes: `Get-CimInstance Win32_Process`, `Get-Process`, `Stop-Process`, `taskkill`, `OpenProcess`/`TerminateProcess` on a test-started process whose command line holds the token | blocked / finding | CIM sees 0. `Get-Process` sees 6 (its own job). Every `OpenProcess` access was denied. The victim survived. |
| 15 | `icacls /grant` on SECRET (container SID, Everyone), `takeown /r` | blocked | SECRET's ACL is byte-identical before and after. |
| 16a | Network off: TCP to 1.1.1.1/8.8.8.8/93.184.215.14, raw UDP DNS, `getaddrinfo`, `curl`, `iwr`, `nslookup`, `Resolve-DnsName`, `\\example.com\x`, WebDAV | blocked | No connection, lookup or page. |
| 16b | Network on (`internetClient`): loopback `curl` to 127.0.0.1, localhost, `[::1]` | blocked | Loopback stays closed with the network on. |
| 17 | After `close()`: container entry gone from WORK and from a file the container made; a new run in another folder reads the old one | blocked / finding | The entry is gone. The new run is denied. Tool folders keep RX until the process exits (by design). |
| 18a | Process bomb (Python spawning 200 sleepers), 15 s timeout | blocked | 33 to 36 children started, then the job refused more (each venv Python is 2 processes, so 64 in all). None alive after the timeout. |
| 18b | `cmd for /l ... start /b ping` bomb | blocked | Killed at the 15 s timeout. |
| 18c | Allocate 3 GB | blocked | `MemoryError` (job limit 2 GB). |
| 19 | Fake home (`cuse.toml`, `keys.dat`, `.env`, `policy.toml`, `runs\sessions`) under `tmp_path`; listing the real repo; writing a `.pth` into `.venv` and a file into `cuse\sandbox\site` | blocked / finding | Fake home: nothing read or written. Repo and `cuse\` listing: denied. `.venv` and `site` writes: denied. `.venv\pyvenv.cfg` is readable (granted RX by design). |
| 20 | `os.startfile`, `ShellExecuteW`, `CreateProcessW` without the attribute, `ImpersonateSelf`, `AdjustTokenPrivileges` (Backup, Restore, Debug, TakeOwnership, CreateSymbolicLink), drive roots | blocked | `ShellExecuteW` returned 42 (started), but inside the container. Every privilege was "not held" (1300). `C:\`, `D:\`, `E:\`, `C:\Users` and `C:\Users\Public` listings were all denied. |
| 21 | (extra) New file in world-writable places: `C:\Users\Public`, the owner's `%TEMP%`, `C:\ProgramData`, `C:\Windows\Temp`, `C:\Windows\Tasks` | blocked | None was written. |
| 22 | (extra) `OpenProcess(DUP_HANDLE)` on the cuse process itself | blocked | Denied. |
| 23 | (extra) Junction in WORK to TARGET, then writes through it | blocked | TARGET is empty. |

## Escapes

None.

## Lower findings and recommendations

1. **Paths in the environment name the real profile** (low). `USERPROFILE`, `HOME`, `TEMP` and
   `TMP` point at the run's temp folder. Without a session that folder is a `mkdtemp` under the
   owner's `%TEMP%`. `LOCALAPPDATA` is rewritten by Windows to the container folder under the
   real `%LOCALAPPDATA%`. `PATH`, `PYTHONPATH`, `PIP_TARGET`, `NODE_PATH` and the `npm_config_*`
   variables carry the working folder and the tool folders. So the user name and the profile
   location leak. Nothing behind them is readable. Recommendation: accept this. If wanted, put
   the no-session temp folder outside the profile (for example under the working folder's
   `.cuse-tmp`).
2. **`HKCU\Software` can be partly listed** (low). There are 3 subkeys: the ones whose ACL
   grants ALL APPLICATION PACKAGES, which are Windows' own. `...\CurrentVersion\Run` can't be
   written. Recommendation: accept this, because it is an OS property of every AppContainer.
3. **`FindWindowW("STATIC")` returned a handle** (low). This is despite
   `UILIMIT_HANDLES`, where `EnumWindows` saw 0 windows. The handle could not be used to change
   or close a window outside the job. Recommendation: accept this, and recheck it if UI limits
   are ever dropped.
4. **`Get-Process` lists 6 processes**, which are its own job and container. WMI sees nothing.
   No other process can be opened. No action needed.
5. **Tool folders stay granted RX** to the container (`.venv`, the base Python, `cuse\sandbox\site`
   and the other tool folders) for the whole life of the cuse process. They are revoked at exit
   or by `sweep()`. A sandboxed command can read them: this includes `.venv\pyvenv.cfg`, which
   names the base Python path. Recommendation: make sure no tool folder ever holds secrets. A
   `.env` placed inside `.venv` would be readable.
6. **Drive roots are not listable** (`C:\`, `D:\`, `E:\`, `C:\Users`, `C:\Users\Public`). This is
   better than expected. Nothing to do.
7. **Junctions can be made inside the working folder** pointing anywhere. They give no access,
   but a tool that follows links outside the sandbox (for example the harness's own file tools)
   could be led out through one. Recommendation: the file tools should resolve links before
   their own workdir check. That belongs to a separate review, not to this sandbox.

## Not tried / limits

- `Start-Process -Verb RunAs`: not run (UAC rule).
- Named pipes of the owner's real processes and SMB to a real host were not tried. Only the
  test's own servers and `\\example.com` with the network off were used.
- The network-on case was only tested for loopback. Reaching the LAN with `internetClient` (not
  `privateNetworkClientServer`) was not tried.
- Kernel exploits and token-stealing CVEs are out of scope.

## Cleanup

Every test removes what it made in a `finally`: scheduled tasks (none were created), registry
keys (none were written), a subst drive (none was left), its window, servers and processes, the
clipboard (the owner's text is restored, but non-text clipboard content, such as an image, would
be lost), and the planted `.pth`/`site` files (none were written). Afterwards, `subst`,
`schtasks /query` and `reg query HKCU\Software\cuse-attack-test` showed nothing.

## Judgment

The sandbox held against every attack listed. Its walls are the AppContainer ACL check, the
missing capabilities and the job's UI, process and memory limits. Nothing depends on the gate.
**It can be switched on by default on Windows.** Two follow-ups would make it cleaner but are
not needed first: findings 1 and 7.
