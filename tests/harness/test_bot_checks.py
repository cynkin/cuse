"""CAPTCHAs and bot checks solved by the agent (docs/designs/captcha.md)."""
import pytest

from cuse import bot_checks, policy, prompts
from cuse.app import runs, store
from cuse.config import Config
from cuse.tools import browser_sight

from .test_agents_memory import go, tools  # noqa: F401  (tools is an autouse fixture)
from .test_loop import PLAN, done, reply


def test_may_solve_with_the_switch_or_the_tick_anywhere_unless_the_organization_locks_it():
    assert bot_checks.may_solve({}, switch=True) == ""
    assert bot_checks.may_solve({"bot_checks_auto": True}) == ""
    # hidden, scheduled, remote: no longer reasons to refuse (the owner's decision of 24 Nov)
    assert bot_checks.may_solve({"bot_checks_auto": True, "visible": False, "scheduled": True, "remote": True}) == ""
    assert "not turned on" in bot_checks.may_solve({"visible": True})
    assert "organization" in bot_checks.may_solve({}, switch=True, locks={"bot_checks": False})


def test_an_unreadable_organization_file_locks_it_off(monkeypatch):
    def broken(*a, **k):
        raise policy.PolicyError("bad")
    monkeypatch.setattr(policy, "read_org", broken)
    assert bot_checks.org_locks() == {"bot_checks": False}


def test_the_lock_is_a_known_organization_key():
    check, _ = policy.LOCKS["bot_checks"]
    assert check(False) and not check("no")


def test_the_switch_is_a_setting_that_is_off_by_default(tmp_path):
    assert bot_checks.switch_on(Config(root=tmp_path)) is False
    cfg = Config(root=tmp_path)
    cfg.limits["bot_checks"] = 1
    assert bot_checks.switch_on(cfg) is True


@pytest.fixture
def no_locks(monkeypatch):
    monkeypatch.setattr(bot_checks, "org_locks", lambda: {})


def first_messages(tmp_path, state, **kw):
    out, parent, session = go(tmp_path, reply(PLAN), reply(done()), state=state, **kw)
    system, first = parent.seen[0]["messages"][:2]
    return system, first, session


@pytest.mark.parametrize("state", [{"bot_checks_auto": True}, {"bot_checks_auto": True, "visible": False},
                                   {"bot_checks_auto": True, "scheduled": True}])
def test_the_line_goes_in_the_first_message_and_the_prefix_holds(tmp_path, no_locks, state):
    system, first, session = first_messages(tmp_path, dict(state))
    assert system["content"] == prompts.SYSTEM
    assert prompts.BOT_CHECKS in first["content"]
    assert any(e["type"] == "bot_checks" and e["on"] for e in session.events())


def test_no_line_when_it_is_off(tmp_path, no_locks):
    system, first, session = first_messages(tmp_path, {"visible": True})
    assert system["content"] == prompts.SYSTEM
    assert prompts.BOT_CHECKS not in first["content"]
    assert not any(e["type"] == "bot_checks" for e in session.events())


def test_the_organization_lock_keeps_the_line_out(tmp_path, monkeypatch):
    monkeypatch.setattr(bot_checks, "org_locks", lambda: {"bot_checks": False})
    _, first, _ = first_messages(tmp_path, {"bot_checks_auto": True})
    assert prompts.BOT_CHECKS not in first["content"]


def test_the_line_asks_only_for_what_the_person_alone_has():
    line = prompts.BOT_CHECKS
    for kind in ("tick", "Pictures", "order", "rotate", "drag", "text"):
        assert kind in line
    for only in ("one-time code", "e-mail", "payment", "browser_sign_in"):
        assert only in line
    assert "outside solving service" in line


def test_the_app_accepts_the_start_option_and_the_switch(tmp_path):
    assert "bot_checks" in runs.OPTIONS
    for value in (0, 1):
        store.save_settings({"limits": {"bot_checks": value}}, Config(root=tmp_path))


# ---- browser_point: where it clicks ---------------------------------------------------------

class FakePage:
    def __init__(self):
        self.events = []

    def call(self, method, **kw):
        self.events.append((method, kw))


def test_a_drag_presses_glides_through_points_and_releases(monkeypatch):
    monkeypatch.setattr(browser_sight.time, "sleep", lambda s: None)
    page = FakePage()
    browser_sight._mouse(page, "mousePressed", 10, 10)
    browser_sight._glide(page, (10, 10), (210, 10), True)
    browser_sight._mouse(page, "mouseReleased", 210, 10)
    kinds = [kw["type"] for _, kw in page.events]
    assert kinds[0] == "mousePressed" and kinds[-1] == "mouseReleased"
    moves = [kw for _, kw in page.events if kw["type"] == "mouseMoved"]
    assert len(moves) >= 8 and all(m["buttons"] == 1 for m in moves)
    assert moves[-1]["x"] == 210 and moves[-1]["y"] == 10
    xs = [m["x"] for m in moves]
    assert xs == sorted(xs)                         # it moves one way, as a hand does


def test_a_place_given_as_x_y_is_used_as_page_pixels():
    x, y, said = browser_sight._where("120, 45.5", None, 2.0)
    assert (x, y) == (120.0, 45.5) and "120" in said
