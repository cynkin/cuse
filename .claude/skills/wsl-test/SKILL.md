---
name: wsl-test
description: Run cuse's tests, the Linux installer or a command under Linux on this Windows PC, through the cuse-ubuntu WSL distro. Use for anything touching Linux support (docs/designs/linux.md), platform_paths, the Linux gate rules, OCR engines on Linux, scripts/install-linux.sh, or when asked to "test on Linux/Ubuntu/WSL".
---

# Linux on this PC: the cuse-ubuntu WSL distro

- Distro `cuse-ubuntu` (Ubuntu 24.04, Python 3.12) lives on D:. User `cuse`, no sudo.
  The old `Ubuntu` distro does not start (its disk was on the lost E: drive); do not use it.
- The Windows checkout is `/mnt/d/PROJECTS/cuse`. A test install made by the installer is at
  `~/cuse-test` (its own venv, RapidOCR and Tesseract installed).

## Calling it from the Bash tool

Always prefix, or Git Bash rewrites `/mnt/...` paths and the output comes back as UTF-16:

```
MSYS_NO_PATHCONV=1 WSL_UTF8=1 wsl.exe -d cuse-ubuntu -- bash -lc '<command>'
```

Keep the inner command short. For anything longer, write a script with the Write tool into the
repo or scratchpad and run it by its `/mnt/...` path. A project hook refuses bare `wsl.exe` calls.

## Common jobs

- Linux tests against the live Windows checkout (uncommitted work included):
  `cd /mnt/d/PROJECTS/cuse && ~/cuse-test/.venv/bin/python -m pytest -q -p no:cacheprovider tests/harness/test_gate_linux.py tests/harness/test_ocr_engines.py`
- The installer (installs committed work only, so commit first):
  `bash /mnt/d/PROJECTS/cuse/scripts/install-linux.sh --no-system --dest ~/cuse-test`
  `--no-system` because `cuse` has no sudo. A second run is the update path.
- Baseline for "did I make it worse": many Windows-written tests fail under Linux (23 on 1 Dec,
  the same before and after the Linux gate work). Compare against HEAD in a temporary worktree,
  never by count from memory.

## Limits

- WSLg gives Wayland with XWayland and no desktop shell: no AT-SPI desktop, no portals. Desktop
  work (linux.md sections 5a-5c) needs the owner's real Ubuntu or Arch.
- The owner's Arch is a dual boot on the same NVMe disk as Windows: it cannot be mounted or
  installed into from here. Give the owner the commands to run from Arch instead.
