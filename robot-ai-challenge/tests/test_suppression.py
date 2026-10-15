"""对话 / 会议抑制测试：期间不迎宾/送客，结束后不补发。"""

import pytest

from robot_application.application import FAREWELL_ACTION, WELCOME_ACTION
from robot_application.application import RobotApplication
from robot_application.models import Event


def test_conversation_suppresses_welcome_and_no_compensation_after():
    app = RobotApplication()

    app.handle_event(Event("CONVERSATION_STARTED", 0.0))
    # 对话期间进入：不迎宾
    entered = app.handle_event(Event("PERSON_ENTERED", 1.0, "p1"))
    assert entered == []

    app.handle_event(Event("CONVERSATION_ENDED", 2.0))
    # 对话结束后：不补发迎宾
    after = app.handle_event(Event("TICK", 3.0))
    assert after == []


def test_conversation_suppresses_farewell_and_no_compensation_after():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))  # 空闲时迎宾
    app.handle_event(Event("PERSON_LEFT", 1.0, "p1"))

    app.handle_event(Event("CONVERSATION_STARTED", 8.0))
    # 已满 10 秒，但对话期间 TICK：不送客
    during = app.handle_event(Event("TICK", 11.0))
    assert during == []

    app.handle_event(Event("CONVERSATION_ENDED", 12.0))
    # 对话结束后：不补发送客
    after = app.handle_event(Event("TICK", 13.0))
    assert after == []


def test_meeting_suppresses_welcome_and_farewell():
    app = RobotApplication()

    app.handle_event(Event("MEETING_STARTED", 0.0))
    entered = app.handle_event(Event("PERSON_ENTERED", 1.0, "p1"))
    assert entered == []

    app.handle_event(Event("MEETING_ENDED", 2.0))
    assert app.handle_event(Event("TICK", 3.0)) == []


def test_farewell_in_busy_period_confirmed_not_compensated():
    """离场计时在忙碌期间到期：送客被抑制但离场被确认，之后不补发。"""
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app.handle_event(Event("PERSON_LEFT", 1.0, "p1"))

    app.handle_event(Event("MEETING_STARTED", 10.0))
    during = app.handle_event(Event("TICK", 11.0))
    assert during == []

    # 离场已在忙碌期被确认，会议结束后不再补发
    app.handle_event(Event("MEETING_ENDED", 12.0))
    after = app.handle_event(Event("TICK", 13.0))
    assert after == []


def test_conversation_and_meeting_independent():
    app = RobotApplication()

    # 对话进行中，会议开始：仍是忙碌
    app.handle_event(Event("CONVERSATION_STARTED", 0.0))
    app.handle_event(Event("MEETING_STARTED", 1.0))
    app.handle_event(Event("CONVERSATION_ENDED", 2.0))
    entered = app.handle_event(Event("PERSON_ENTERED", 3.0, "p1"))
    assert entered == []  # 会议仍在进行

    app.handle_event(Event("MEETING_ENDED", 4.0))
    assert app.handle_event(Event("TICK", 5.0)) == []  # 不补发
