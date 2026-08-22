import copy
import pytest

from robot_application.application import RobotApplication
from robot_application.models import Event, Effect


def test_case_spec_timeline():
    """题目给出的标准时间线用例
    0 PERSON_ENTERED →挥手+欢迎光临
    1 PERSON_ENTERED →无
    2 CONVERSATION_STARTED →无
    3 PERSON_ENTERED →无
    4 CONVERSATION_ENDED →无
    5 PERSON_LEFT →无
    14 TICK →无
    15 TICK →送客一次
    16 TICK →无
    20 PERSON_ENTERED →挥手+欢迎光临
    """
    app = RobotApplication(absence_timeout_s=10.0)
    pid = "p1"
    log = []

    seq = [
        Event("PERSON_ENTERED", timestamp=0.0, person_id=pid),
        Event("PERSON_ENTERED", timestamp=1.0, person_id=pid),
        Event("CONVERSATION_STARTED", timestamp=2.0),
        Event("PERSON_ENTERED", timestamp=3.0, person_id=pid),
        Event("CONVERSATION_ENDED", timestamp=4.0),
        Event("PERSON_LEFT", timestamp=5.0, person_id=pid),
        Event("TICK", timestamp=14.0, person_id=pid),
        Event("TICK", timestamp=15.0, person_id=pid),
        Event("TICK", timestamp=16.0, person_id=pid),
        Event("PERSON_ENTERED", timestamp=20.0, person_id=pid),
    ]
    for e in seq:
        res = app.handle_event(e)
        log.append((e.timestamp, [x.effect_type for x in res]))

    assert log[0][1] == ["wave_hand"]
    assert log[1][1] == []
    assert log[2][1] == []
    assert log[3][1] == []
    assert log[4][1] == []
    assert log[5][1] == []
    assert log[6][1] == []
    assert log[7][1] == ["say_goodbye"]
    assert log[8][1] == []
    assert log[9][1] == ["wave_hand"]


def test_first_greet_no_repeat():
    """首次进入迎宾，同在场不重复迎宾"""
    app = RobotApplication()
    pid = "p1"
    e1 = Event("PERSON_ENTERED", 0, pid)
    e2 = Event("PERSON_ENTERED", 1, pid)
    ef1 = app.handle_event(e1)
    ef2 = app.handle_event(e2)
    assert len(ef1) == 1
    assert ef1[0].effect_type == "wave_hand"
    assert len(ef2) == 0


def test_conversation_suppress():
    """对话期间抑制所有动作，结束不补发"""
    app = RobotApplication()
    pid = "p1"
    app.handle_event(Event("CONVERSATION_STARTED", 1))
    ef = app.handle_event(Event("PERSON_ENTERED", 2, pid))
    assert len(ef) == 0
    app.handle_event(Event("CONVERSATION_ENDED", 3))
    # 对话结束不补发迎宾
    ef2 = app.handle_event(Event("TICK", 4, pid))
    assert len(ef2) == 0


def test_meeting_suppress():
    """会议期间抑制动作"""
    app = RobotApplication()
    pid = "p1"
    app.handle_event(Event("MEETING_STARTED", 1))
    ef = app.handle_event(Event("PERSON_ENTERED", 2, pid))
    assert len(ef) == 0
    app.handle_event(Event("MEETING_ENDED", 3))
    assert len(app.handle_event(Event("TICK", 4))) == 0


def test_farewell_trigger_after_timeout():
    """离开满10秒TICK触发送客，仅一次"""
    app = RobotApplication(absence_timeout_s=10.0)
    pid = "p1"
    app.handle_event(Event("PERSON_ENTERED", 0, pid))
    app.handle_event(Event("PERSON_LEFT", 5, pid))
    ef_tick14 = app.handle_event(Event("TICK", 14, pid))
    ef_tick15 = app.handle_event(Event("TICK", 15, pid))
    ef_tick16 = app.handle_event(Event("TICK", 16, pid))
    assert len(ef_tick14) == 0
    assert len(ef_tick15) == 1
    assert ef_tick15[0].effect_type == "say_goodbye"
    assert len(ef_tick16) == 0


def test_short_leave_return_no_farewell_no_regreet():
    """离开不足超时就返回：不送客、不重复迎宾"""
    app = RobotApplication(absence_timeout_s=10.0)
    pid = "p1"
    app.handle_event(Event("PERSON_ENTERED", 0, pid))
    app.handle_event(Event("PERSON_LEFT", 2, pid))
    # 7秒就回来，离开只有5s，不足10s
    app.handle_event(Event("PERSON_ENTERED", 7, pid))
    ef_tick13 = app.handle_event(Event("TICK", 13, pid))
    assert len(ef_tick13) == 0


def test_full_left_then_reenter_fresh_greet():
    """完整离场送客完成后，再次进入重新迎宾"""
    app = RobotApplication(absence_timeout_s=10.0)
    pid = "p1"
    app.handle_event(Event("PERSON_ENTERED", 0, pid))
    app.handle_event(Event("PERSON_LEFT", 1, pid))
    app.handle_event(Event("TICK", 12, pid))
    # 已经送客完成，状态回到idle，再次进入重新迎宾
    ef = app.handle_event(Event("PERSON_ENTERED", 20, pid))
    assert len(ef) == 1
    assert ef[0].effect_type == "wave_hand"


def test_snapshot_isolation():
    """snapshot深拷贝，外部修改不影响内部状态"""
    app = RobotApplication()
    pid = "p1"
    app.handle_event(Event("PERSON_ENTERED", 0, pid))
    snap = app.snapshot()
    snap["person_states"][pid].greeted = False
    # 原app内部状态不受外部snapshot修改影响
    ef = app.handle_event(Event("PERSON_ENTERED", 5, pid))
    assert len(ef) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
