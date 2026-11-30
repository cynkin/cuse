"""cuse --bot-checks sets the same per-run option the app's new-task tick sets (captcha.md)."""
import json

import pytest

from cuse import cli
from cuse import config as config_module
from cuse.config import Config
from cuse.loop import Outcome


@pytest.fixture
def seen(monkeypatch, tmp_path):
    got = {}

    def fake_run(goal, *, config, approver, session, state, workdir, **kw):
        got["state"] = state
        return Outcome("done", "ok", 1, 0.1, {}, session.id, "")

    monkeypatch.setattr(cli.loop, "run", fake_run)
    monkeypatch.setattr(config_module, "load", lambda *a, **k: Config(root=tmp_path))
    return got


def test_flag_sets_bot_checks_auto(seen, capsys):
    cli.main(["--json", "--bot-checks", "goal"])
    assert seen["state"]["bot_checks_auto"] is True
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["status"] == "done"


def test_default_is_off(seen):
    cli.main(["--json", "goal"])
    assert "bot_checks_auto" not in seen["state"]
    assert callable(seen["state"]["ask_user"])


def test_sign_ins_and_admin_set_their_ticks(seen):
    cli.main(["--json", "--sign-ins", "--admin", "goal"])
    state = seen["state"]
    assert state["security_auto"] is True and state["admin_auto"] is True
    assert state["visible"] is True                 # the browser is not headless by default


def test_ticks_are_off_by_default(seen):
    cli.main(["--json", "goal"])
    assert not {"security_auto", "admin_auto", "visible"} & set(seen["state"])


def test_headless_browser_is_not_visible(seen):
    cli.main(["--json", "--sign-ins", "--browser", "headless", "goal"])
    assert seen["state"]["visible"] is False        # vault.may_use then refuses the sign-in


def test_yes_cannot_go_with_sign_ins_or_admin(seen):
    for flag in ("--sign-ins", "--admin"):
        with pytest.raises(SystemExit):
            cli.main(["--json", "--yes", flag, "goal"])
    assert "state" not in seen


def test_effort_sets_the_drivers_effort(monkeypatch, tmp_path):
    cfg = Config(root=tmp_path)
    monkeypatch.setattr(config_module, "load", lambda *a, **k: cfg)
    monkeypatch.setattr(cli.loop, "run", lambda goal, *, session, **kw:
                        Outcome("done", "ok", 1, 0.1, {}, session.id, ""))
    cli.main(["--json", "--effort", "high", "goal"])
    assert cfg.effort["driver"] == "high"
    cli.main(["--json", "--effort", "default", "goal"])
    assert "driver" not in cfg.effort


def test_terminal_view_gets_the_ticks(monkeypatch):
    from cuse.tui import app as tui
    seen = {}
    monkeypatch.setattr(tui.Conversation, "__init__", lambda self, cfg, **kw: seen.update(kw) or None)
    monkeypatch.setattr(tui.Conversation, "once", lambda self, goal, **kw: 0, raising=False)
    args = cli.argparse.Namespace(workdir=None, theme=None, verbose=False, no_banner=False, yes=False,
                                  goal=["x"], resume=None, sign_ins=False, admin=True, bot_checks=True)
    cli.terminal(args, Config(), None)
    assert seen["ticks"] == {"admin_auto": True, "bot_checks_auto": True, "visible": True}


@pytest.fixture(autouse=True)
def _a_key_is_set(monkeypatch):
    """These tests are about runs, not first run (test_cli_firstrun.py): a key counts as set."""
    from cuse.tui import firstrun
    monkeypatch.setattr(firstrun, "needs_key", lambda cfg: False)
