# -*- coding: utf-8 -*-
"""必测点 1：首次迎宾与重复进入。"""
from robot_application.application import RobotApplication
from robot_application.models import Event


def test_first_enter_greets_once():
    app = RobotApplication()
    effects = app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))

    assert len(effects) == 2
    assert (effects[0].effect_type, effects[0].value) == ("ROBOT_ACTION", "wave_hand")
    assert (effects[1].effect_type, effects[1].value) == ("SPEECH", "欢迎光临")
    # reason 必须可读，便于排查
    assert effects[0].reason


def test_repeated_enter_no_greet():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))

    # 同一次持续在场期间，不重复迎宾
    assert app.handle_event(Event("PERSON_ENTERED", 1.0, "p1")) == []
    assert app.handle_event(Event("PERSON_ENTERED", 2.5, "p1")) == []


def test_conversation_events_alone_produce_nothing():
    """对话/会议事件本身不产生任何效果。"""
    app = RobotApplication()
    for et in ("CONVERSATION_STARTED", "MEETING_STARTED", "MEETING_ENDED", "CONVERSATION_ENDED"):
        assert app.handle_event(Event(et, 1.0)) == []


def test_left_without_enter_is_ignored():
    """未在场时的 PERSON_LEFT 不产生效果、不崩溃。"""
    app = RobotApplication()
    assert app.handle_event(Event("PERSON_LEFT", 0.0, "p1")) == []
    assert app.handle_event(Event("TICK", 100.0, "p1")) == []


def test_unknown_event_raises():
    import pytest

    app = RobotApplication()
    with pytest.raises(ValueError):
        app.handle_event(Event("SOMETHING_ELSE", 0.0))
