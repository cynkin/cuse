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
