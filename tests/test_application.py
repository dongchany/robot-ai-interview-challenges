"""机器人迎宾应用测试。

覆盖题目要求的全部场景：首次迎宾、重复进入、对话/会议抑制、
离场计时、短暂离开、完整离场、snapshot 隔离，以及核心时序。
"""
from robot_application.application import RobotApplication
from robot_application.models import Event


def pairs(effects):
    """把效果列表归一化为 (effect_type, value) 列表，便于断言。"""
    return [(e.effect_type, e.value) for e in effects]


GREETING = [("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")]
FAREWELL = [("ROBOT_ACTION", "wave_hand"), ("SPEECH", "谢谢光临")]


# 1. 首次迎宾与重复进入
def test_first_enter_greets():
    app = RobotApplication()
    assert pairs(app.handle_event(Event("PERSON_ENTERED", 0.0))) == GREETING


def test_repeat_enter_does_not_greet():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0))
    assert app.handle_event(Event("PERSON_ENTERED", 1.0)) == []
    assert app.handle_event(Event("PERSON_ENTERED", 2.0)) == []


# 2. 对话抑制
def test_conversation_suppresses_greeting_and_no_backfill():
    app = RobotApplication()
    app.handle_event(Event("CONVERSATION_STARTED", 0.0))
    assert app.handle_event(Event("PERSON_ENTERED", 1.0)) == []  # 对话期间不迎宾
    app.handle_event(Event("CONVERSATION_ENDED", 2.0))
    assert app.handle_event(Event("PERSON_ENTERED", 3.0)) == []  # 结束后不补发迎宾


def test_conversation_suppresses_farewell_and_no_backfill():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0))
    app.handle_event(Event("PERSON_LEFT", 5.0))
    app.handle_event(Event("CONVERSATION_STARTED", 6.0))
    assert app.handle_event(Event("TICK", 15.0)) == []  # 对话期间不送客（已满 10 秒）
    app.handle_event(Event("CONVERSATION_ENDED", 16.0))
    assert app.handle_event(Event("TICK", 17.0)) == []  # 结束后不补发送客


# 3. 会议抑制
def test_meeting_suppresses_actions():
    app = RobotApplication()
    app.handle_event(Event("MEETING_STARTED", 0.0))
    assert app.handle_event(Event("PERSON_ENTERED", 1.0)) == []  # 会议期间不迎宾
    app.handle_event(Event("MEETING_ENDED", 2.0))
    assert app.handle_event(Event("PERSON_ENTERED", 3.0)) == []  # 不补发


# 4. 离场 10 秒
def test_absence_less_than_timeout_no_farewell():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0))
    app.handle_event(Event("PERSON_LEFT", 5.0))
    assert app.handle_event(Event("TICK", 14.0)) == []  # 9 秒
    assert app.handle_event(Event("TICK", 14.9)) == []  # 9.9 秒


def test_absence_reaches_timeout_farewell_once():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0))
    app.handle_event(Event("PERSON_LEFT", 5.0))
    assert pairs(app.handle_event(Event("TICK", 15.0))) == FAREWELL  # 满 10 秒
    assert app.handle_event(Event("TICK", 16.0)) == []  # 只送客一次
    assert app.handle_event(Event("TICK", 17.0)) == []


# 5. 短暂离开后返回
def test_short_absence_return_no_farewell_no_regreet():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0))
    app.handle_event(Event("PERSON_LEFT", 5.0))
    assert app.handle_event(Event("PERSON_ENTERED", 8.0)) == []  # 返回不重复迎宾
    # 离场计时已取消：之后再次离场仍能正常送客
    app.handle_event(Event("PERSON_LEFT", 10.0))
    assert pairs(app.handle_event(Event("TICK", 20.0))) == FAREWELL


# 6. 完整离场后重新进入
def test_full_absence_then_reenter_greets_again():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0))
    app.handle_event(Event("PERSON_LEFT", 5.0))
    assert pairs(app.handle_event(Event("TICK", 15.0))) == FAREWELL
    assert pairs(app.handle_event(Event("PERSON_ENTERED", 20.0))) == GREETING


# 7. snapshot 隔离
def test_snapshot_isolation():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0))

    snap = app.snapshot()
    assert snap["person_present"] is True
    assert snap["greeted"] is True

    # 修改快照不应影响内部状态
    snap["person_present"] = False
    snap["greeted"] = False
    snap["absent_since"] = 999.0
    snap["extra"] = "x"

    fresh = app.snapshot()
    assert fresh["person_present"] is True
    assert fresh["greeted"] is True
    assert fresh["absent_since"] is None
    assert "extra" not in fresh


# 8. 核心时序（题目要求）
def test_required_sequence():
    app = RobotApplication()
    seq = [
        (0, "PERSON_ENTERED", GREETING),
        (1, "PERSON_ENTERED", []),
        (2, "CONVERSATION_STARTED", []),
        (3, "PERSON_ENTERED", []),
        (4, "CONVERSATION_ENDED", []),
        (5, "PERSON_LEFT", []),
        (14, "TICK", []),
        (15, "TICK", FAREWELL),
        (16, "TICK", []),
        (20, "PERSON_ENTERED", GREETING),
    ]
    for timestamp, event_type, expected in seq:
        got = pairs(app.handle_event(Event(event_type, float(timestamp))))
        assert got == expected, (
            f"事件 {event_type}@{timestamp} 输出不符：期望 {expected}，实际 {got}"
        )
