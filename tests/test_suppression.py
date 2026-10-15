# -*- coding: utf-8 -*-
"""必测点 2：对话和会议抑制。"""
from robot_application.application import RobotApplication
from robot_application.models import Event


def test_conversation_suppresses_greet():
    """对话期间进入：不迎宾，结束后也不补发。"""
    app = RobotApplication()
    app.handle_event(Event("CONVERSATION_STARTED", 0.0))

    assert app.handle_event(Event("PERSON_ENTERED", 1.0, "p1")) == []
    # 对话结束：不补发
    assert app.handle_event(Event("CONVERSATION_ENDED", 2.0)) == []
    # 该人已在场，后续事件也不会再触发迎宾
    assert app.handle_event(Event("TICK", 3.0)) == []


def test_meeting_suppresses_greet():
    """会议期间进入：不迎宾。"""
    app = RobotApplication()
    app.handle_event(Event("MEETING_STARTED", 0.0))
    assert app.handle_event(Event("PERSON_ENTERED", 1.0, "p1")) == []


def test_suppression_covers_farewell():
    """离开满 10 秒但恰逢对话期间：不送客，之后也不补发。"""
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app.handle_event(Event("PERSON_LEFT", 1.0, "p1"))
    app.handle_event(Event("CONVERSATION_STARTED", 2.0))

    # t=12：离开已满 11 秒，但在对话期间，不送客
    assert app.handle_event(Event("TICK", 12.0)) == []
    # 对话结束后也不补发
    app.handle_event(Event("CONVERSATION_ENDED", 13.0))
    assert app.handle_event(Event("TICK", 14.0)) == []


def test_farewell_after_conversation_left():
    """对话开始前离开、对话结束后 TICK：属于正常送客（非补发）。"""
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app.handle_event(Event("PERSON_LEFT", 1.0, "p1"))

    # 对话窗口（t=2..5）内没有 TICK 到达
    app.handle_event(Event("CONVERSATION_STARTED", 2.0))
    app.handle_event(Event("CONVERSATION_ENDED", 5.0))

    # 对话结束后第一个 TICK，离开已满 10 秒：正常送客一次
    effects = app.handle_event(Event("TICK", 11.0))
    assert len(effects) == 2
    assert effects[1].value == "欢迎下次光临"


def test_nested_meeting_and_conversation():
    """会议与对话嵌套：全部结束前持续抑制。"""
    app = RobotApplication()
    app.handle_event(Event("MEETING_STARTED", 0.0))
    assert app.handle_event(Event("PERSON_ENTERED", 1.0, "p1")) == []

    app.handle_event(Event("CONVERSATION_STARTED", 2.0))
    assert app.handle_event(Event("PERSON_ENTERED", 2.5, "p2")) == []

    # 内层结束，外层会议仍在进行：仍抑制
    app.handle_event(Event("CONVERSATION_ENDED", 3.0))
    assert app.handle_event(Event("PERSON_ENTERED", 3.5, "p3")) == []

    # 全部结束：恢复
    app.handle_event(Event("MEETING_ENDED", 4.0))
    effects = app.handle_event(Event("PERSON_ENTERED", 5.0, "p4"))
    assert len(effects) == 2
    assert effects[0].value == "wave_hand"


def test_unpaired_end_does_not_break_gate():
    """未配对的 END 不会让计数为负、永久打开抑制。"""
    app = RobotApplication()
    app.handle_event(Event("CONVERSATION_ENDED", 0.0))  # 没有对应 START
    effects = app.handle_event(Event("PERSON_ENTERED", 1.0, "p1"))
    assert len(effects) == 2  # 正常迎宾
