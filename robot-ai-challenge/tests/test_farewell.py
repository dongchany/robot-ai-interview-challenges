"""离场送客测试：10 秒计时、只送一次。"""

import pytest

from robot_application.application import FAREWELL_ACTION, WELCOME_ACTION
from robot_application.application import RobotApplication
from robot_application.models import Event


def test_farewell_after_exactly_timeout_and_only_once():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app.handle_event(Event("PERSON_LEFT", 5.0, "p1"))

    # 未满 10 秒（5 -> 14.99）：不送客
    before = app.handle_event(Event("TICK", 14.9))
    assert before == []

    # 恰好满 10 秒（5 -> 15）：送客
    at = app.handle_event(Event("TICK", 15.0))
    assert [e.value for e in at] == [FAREWELL_ACTION]

    # 再 TICK：只送一次
    after = app.handle_event(Event("TICK", 20.0))
    assert after == []


def test_leave_requires_timeout_tick():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app.handle_event(Event("PERSON_LEFT", 1.0, "p1"))

    # 无 TICK 事件则永不送客
    assert app.handle_event(Event("CONVERSATION_STARTED", 2.0)) == []


def test_tick_without_leaving_person_does_nothing():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    assert app.handle_event(Event("TICK", 5.0)) == []


def test_leave_before_any_entrance_does_nothing():
    app = RobotApplication()
    assert app.handle_event(Event("PERSON_LEFT", 0.0, "ghost")) == []
    assert app.handle_event(Event("TICK", 11.0)) == []
