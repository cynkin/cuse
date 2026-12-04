"""CAPTCHAs and bot checks solved by the agent (docs/designs/captcha.md).

On when the Settings switch is on (`[limits] bot_checks = 1`) or the task's start ticks it. It
then covers the whole run: hidden browser, sub-agents, scheduled and remote runs alike. Only the
organization's lock turns it off. With it off, a check goes to the person as before. Nothing here
solves anything: the model uses its ordinary tools (browser_look, browser_point, screen_*) once
it is told it may.
"""


def may_solve(state: dict, switch: bool = False, locks: dict | None = None) -> str:
    """"" when the agent may solve bot checks in this run, else the reason it may not."""
    if (locks or {}).get("bot_checks") is False:
        return "your organization does not allow the agent to solve bot checks"
    if not (switch or state.get("bot_checks_auto")):
        return 'the person has not turned on "Solve CAPTCHAs and bot checks"'
    return ""


def switch_on(config) -> bool:
    """The Settings switch: [limits] bot_checks = 1; or policy.toml [approval] captcha = "allow"
    (free mode included, docs/designs/free-mode.md)."""
    try:
        if int(config.limit("bot_checks") or 0) != 0:
            return True
    except Exception:
        pass
    try:
        from . import policy
        return policy.mode("captcha", config) == "allow"
    except Exception:
        return False


def org_locks() -> dict:
    """The organization's locks; a file that cannot be read locks it off."""
    from . import policy
    try:
        return dict(policy.read_org()[1])
    except Exception:
        return {"bot_checks": False}
