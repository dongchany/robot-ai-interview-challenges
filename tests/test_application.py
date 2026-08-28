from robot_application.application import RobotApplication
from robot_application.models import Event


# 辅助函数：提取效果中的类型和值
def effect_pairs(effects):
    return [(e.effect_type, e.value) for e in effects]


# 测试：首次进入迎宾一次，重复进入不迎宾
def test_first_entry_greets_once():
    app = RobotApplication(10)

    effects = app.handle_event(Event("PERSON_ENTERED", 0.0))
    assert ("ROBOT_ACTION", "wave_hand") in effect_pairs(effects)
    assert ("SPEECH", "欢迎光临") in effect_pairs(effects)
    assert len(effects) == 2

    effects2 = app.handle_event(Event("PERSON_ENTERED", 1.0))
    assert effects2 == []


# 测试：对话和会议抑制迎宾和送客
def test_conversation_and_meeting_suppress_greeting_and_farewell():
    app = RobotApplication(10)

    app.handle_event(Event("CONVERSATION_STARTED", 0.0))
    assert app.handle_event(Event("PERSON_ENTERED", 1.0)) == []
    app.handle_event(Event("CONVERSATION_ENDED", 2.0))

    # 仍然处于同一次在场期间，不能补发迎宾
    assert app.handle_event(Event("PERSON_ENTERED", 3.0)) == []

    # 会议期间离开，离开时被抑制，之后 TICK 也不补发送客
    app.handle_event(Event("MEETING_STARTED", 4.0))
    assert app.handle_event(Event("PERSON_LEFT", 5.0)) == []
    app.handle_event(Event("MEETING_ENDED", 6.0))

    assert app.handle_event(Event("TICK", 15.0)) == []


# 测试：会议期间进入和离开都不输出
def test_meeting_suppresses_welcome_and_farewell():
    app = RobotApplication(10)

    app.handle_event(Event("MEETING_STARTED", 0.0))
    assert app.handle_event(Event("PERSON_ENTERED", 1.0)) == []
    assert app.handle_event(Event("PERSON_LEFT", 2.0)) == []
    app.handle_event(Event("MEETING_ENDED", 3.0))

    assert app.handle_event(Event("TICK", 13.0)) == []


# 测试：离开满 10 秒后 TICK 送客一次
def test_leave_timeout_and_single_farewell():
    app = RobotApplication(10)

    app.handle_event(Event("PERSON_ENTERED", 0.0))
    assert app.handle_event(Event("PERSON_LEFT", 5.0)) == []

    # 14 秒时还不够 10 秒
    assert app.handle_event(Event("TICK", 14.0)) == []

    effects = app.handle_event(Event("TICK", 15.0))
    assert len(effects) == 1
    assert effects[0].effect_type == "FAREWELL"

    # 后续 TICK 不再送客
    assert app.handle_event(Event("TICK", 16.0)) == []


# 测试：短暂离开后返回，不送客，不重复迎宾
def test_short_leave_return_no_farewell_no_regreet():
    app = RobotApplication(10)

    app.handle_event(Event("PERSON_ENTERED", 0.0))
    app.handle_event(Event("PERSON_LEFT", 5.0))

    # 离开不足 10 秒又返回
    assert app.handle_event(Event("PERSON_ENTERED", 8.0)) == []
    assert app.handle_event(Event("TICK", 20.0)) == []

    # 之后真正离开，仍可完成离场送客
    app.handle_event(Event("PERSON_LEFT", 21.0))
    effects = app.handle_event(Event("TICK", 31.0))
    assert len(effects) == 1


# 测试：完整离场确认后再次进入重新迎宾
def test_full_leave_confirmed_then_new_greeting():
    app = RobotApplication(10)

    app.handle_event(Event("PERSON_ENTERED", 0.0))
    app.handle_event(Event("PERSON_LEFT", 5.0))
    app.handle_event(Event("TICK", 15.0))

    effects = app.handle_event(Event("PERSON_ENTERED", 20.0))
    assert ("ROBOT_ACTION", "wave_hand") in effect_pairs(effects)
    assert ("SPEECH", "欢迎光临") in effect_pairs(effects)


# 测试：snapshot() 返回的副本不能被外部修改影响内部状态
def test_snapshot_isolation():
    app = RobotApplication(10)

    app.handle_event(Event("PERSON_ENTERED", 0.0))

    snap = app.snapshot()
    snap["persons"]["__default__"]["present"] = False
    snap["conversation_depth"] = 99

    snap2 = app.snapshot()
    assert snap2["persons"]["__default__"]["present"] is True
    assert snap2["conversation_depth"] == 0

    # 应用逻辑没有被外部修改影响
    assert app.handle_event(Event("PERSON_ENTERED", 1.0)) == []


# 测试：TICK 时如果正在对话/会议，不送客，结束后不补发
def test_tick_during_busy_does_not_farewell():
    app = RobotApplication(10)

    app.handle_event(Event("PERSON_ENTERED", 0.0))
    app.handle_event(Event("PERSON_LEFT", 5.0))

    # TICK 时正在开会
    app.handle_event(Event("MEETING_STARTED", 14.0))
    assert app.handle_event(Event("TICK", 15.0)) == []
    app.handle_event(Event("MEETING_ENDED", 16.0))

    # 结束后也不补发
    assert app.handle_event(Event("TICK", 17.0)) == []


# 测试：多人状态独立
def test_multiple_persons_are_tracked_separately():
    app = RobotApplication(10)

    app.handle_event(Event("PERSON_ENTERED", 0.0, person_id="a"))
    app.handle_event(Event("PERSON_ENTERED", 1.0, person_id="b"))

    app.handle_event(Event("PERSON_LEFT", 2.0, person_id="a"))
    effects = app.handle_event(Event("TICK", 12.0))

    assert len(effects) == 1
    assert "a" in effects[0].reason

    # b 仍在场，不应重复迎宾
    assert app.handle_event(Event("PERSON_ENTERED", 3.0, person_id="b")) == []
    