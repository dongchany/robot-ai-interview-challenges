"""机器人迎宾应用测试。

覆盖 ROBOT_AI_APPLICATION_ENGINEER_ROUND1.md 要求的全部场景：
首次迎宾与重复进入、对话/会议抑制、离场 10 秒及只送客一次、
短暂离开后返回、完整离场后再次进入、snapshot() 隔离。
"""

import dataclasses

import pytest

from robot_application.application import RobotApplication
from robot_application.models import Effect, Event


# ---------- 构造辅助 ----------

def enter(t, person_id=None):
    return Event("PERSON_ENTERED", t, person_id)


def left(t, person_id=None):
    return Event("PERSON_LEFT", t, person_id)


def tick(t):
    return Event("TICK", t)


def conv(t, end=False):
    return Event("CONVERSATION_ENDED" if end else "CONVERSATION_STARTED", t)


def meet(t, end=False):
    return Event("MEETING_ENDED" if end else "MEETING_STARTED", t)


def welcome():
    return [
        Effect("ROBOT_ACTION", "wave_hand", "迎宾动作"),
        Effect("SPEECH", "欢迎光临", "迎宾语"),
    ]


def farewell():
    return [Effect("SPEECH", "谢谢光临", "送宾语")]


# ---------- 题目给出的示例表（回归测试） ----------

def test_exact_example_table_from_challenge():
    app = RobotApplication()
    assert app.handle_event(Event("PERSON_ENTERED", 0)) == welcome()
    assert app.handle_event(Event("PERSON_ENTERED", 1)) == []
    assert app.handle_event(Event("CONVERSATION_STARTED", 2)) == []
    assert app.handle_event(Event("PERSON_ENTERED", 3)) == []
    assert app.handle_event(Event("CONVERSATION_ENDED", 4)) == []
    assert app.handle_event(Event("PERSON_LEFT", 5)) == []
    assert app.handle_event(Event("TICK", 14)) == []
    assert app.handle_event(Event("TICK", 15)) == farewell()
    assert app.handle_event(Event("TICK", 16)) == []
    assert app.handle_event(Event("PERSON_ENTERED", 20)) == welcome()


# ---------- 1. 首次迎宾与重复进入 ----------

def test_first_arrival_greets():
    app = RobotApplication()
    assert app.handle_event(enter(0)) == welcome()


def test_repeated_enter_within_same_presence_does_not_regreet():
    app = RobotApplication()
    app.handle_event(enter(0))
    assert app.handle_event(enter(1)) == []


# ---------- 2. 对话和会议抑制 ----------

def test_greeting_suppressed_during_conversation():
    app = RobotApplication()
    app.handle_event(conv(0))
    assert app.handle_event(enter(1)) == []          # 对话中进入不迎宾
    app.handle_event(conv(2, end=True))
    assert app.handle_event(enter(3)) == []          # 仍在场且不补发


def test_greeting_suppressed_during_meeting():
    app = RobotApplication()
    app.handle_event(meet(0))
    assert app.handle_event(enter(1)) == []
    app.handle_event(meet(2, end=True))


def test_farewell_suppressed_during_conversation_no_compensation():
    app = RobotApplication()
    app.handle_event(enter(0))                       # 迎宾
    app.handle_event(conv(1))                        # 对话开始
    app.handle_event(left(2))                        # 对话中离开
    assert app.handle_event(tick(13)) == []          # 满 10 秒但在对话中 -> 不送客
    app.handle_event(conv(14, end=True))             # 对话结束
    assert app.handle_event(tick(20)) == []          # 结束后也不补发


# ---------- 3. 离场 10 秒及只送客一次 ----------

def test_farewell_after_10s_and_only_once():
    app = RobotApplication()
    app.handle_event(enter(0))
    app.handle_event(left(5))
    assert app.handle_event(tick(14)) == []          # 9 秒：未满 10 秒
    assert app.handle_event(tick(15)) == farewell()  # 10 秒：送客
    assert app.handle_event(tick(16)) == []          # 只送一次


# ---------- 4. 短暂离开后返回 ----------

def test_brief_departure_then_return_no_farewell_no_regreet():
    app = RobotApplication()
    assert app.handle_event(enter(0)) == welcome()
    app.handle_event(left(5))
    assert app.handle_event(tick(6)) == []           # 未满 10 秒，不送客
    assert app.handle_event(enter(9)) == []          # 返回：不送客也不重复迎宾


# ---------- 5. 完整离场后再次进入 ----------

def test_full_departure_then_new_arrival_greets_again():
    app = RobotApplication()
    app.handle_event(enter(0))
    app.handle_event(left(5))
    assert app.handle_event(tick(15)) == farewell()  # 完成离场确认
    assert app.handle_event(enter(20)) == welcome()  # 新的接待过程


# ---------- 6. snapshot() 隔离 ----------

def test_snapshot_is_isolated():
    app = RobotApplication()
    app.handle_event(enter(0))

    snap = app.snapshot()
    assert snap.person_present is True

    # 冻结对象不可被修改
    with pytest.raises(dataclasses.FrozenInstanceError):
        snap.person_present = False

    # 通过 replace 产生的副本也不会影响内部状态
    derived = dataclasses.replace(snap, person_present=False)
    assert derived.person_present is False
    assert app.snapshot().person_present is True

    # 内部状态未被破坏，后续事件行为仍正确
    assert app.handle_event(enter(1)) == []
