# tests/test_application.py
"""覆盖题目要求的全部业务规则。"""
import pytest

from robot_application import RobotApplication, Event, Effect


# ----------------------------------------------------------------------
# 辅助断言
# ----------------------------------------------------------------------
def has_effect(effects, effect_type, value):
    return any(e.effect_type == effect_type and e.value == value for e in effects)


def assert_greeting(effects):
    assert len(effects) == 2
    assert has_effect(effects, "ROBOT_ACTION", "wave_hand")
    assert has_effect(effects, "SPEECH", "欢迎光临")


def assert_farewell(effects):
    assert len(effects) == 2
    assert has_effect(effects, "ROBOT_ACTION", "wave_hand")
    assert has_effect(effects, "SPEECH", "欢迎再来")


def ev(t, event_type, person_id=None):
    return Event(event_type=event_type, timestamp=float(t), person_id=person_id)


# ----------------------------------------------------------------------
# 1. 首次迎宾与重复进入
# ----------------------------------------------------------------------
def test_first_entry_greets():
    app = RobotApplication()
    out = app.handle_event(ev(0, "PERSON_ENTERED", "p1"))
    assert_greeting(out)


def test_repeat_entry_same_visit_does_not_greet_again():
    app = RobotApplication()
    assert_greeting(app.handle_event(ev(0, "PERSON_ENTERED", "p1")))
    assert app.handle_event(ev(1, "PERSON_ENTERED", "p1")) == []


# ----------------------------------------------------------------------
# 2. 对话和会议抑制（含“结束后不补发”）
# ----------------------------------------------------------------------
def test_conversation_suppresses_greeting_and_no_backfill():
    app = RobotApplication()
    app.handle_event(ev(0, "CONVERSATION_STARTED"))
    # 对话期间进入：不迎宾
    assert app.handle_event(ev(1, "PERSON_ENTERED", "p1")) == []
    # 对话结束：不补发迎宾
    app.handle_event(ev(2, "CONVERSATION_ENDED"))
    # 人在场且未迎宾，但也不补发；再次进入事件同样无输出
    assert app.handle_event(ev(3, "PERSON_ENTERED", "p1")) == []


def test_conversation_suppresses_farewell_and_no_backfill():
    app = RobotApplication()
    assert_greeting(app.handle_event(ev(0, "PERSON_ENTERED", "p1")))
    app.handle_event(ev(2, "CONVERSATION_STARTED"))
    # 对话期间离开：不送客
    assert app.handle_event(ev(3, "PERSON_LEFT", "p1")) == []
    app.handle_event(ev(4, "CONVERSATION_ENDED"))
    # 此后即使 TICK 超时也不补发送客
    assert app.handle_event(ev(20, "TICK")) == []


def test_meeting_suppresses_greeting():
    app = RobotApplication()
    app.handle_event(ev(0, "MEETING_STARTED"))
    assert app.handle_event(ev(1, "PERSON_ENTERED", "p1")) == []
    app.handle_event(ev(2, "MEETING_ENDED"))
    assert app.handle_event(ev(3, "PERSON_ENTERED", "p1")) == []


def test_tick_during_conversation_no_farewell_and_no_backfill():
    app = RobotApplication()
    assert_greeting(app.handle_event(ev(0, "PERSON_ENTERED", "p1")))
    app.handle_event(ev(1, "PERSON_LEFT", "p1"))
    app.handle_event(ev(9, "CONVERSATION_STARTED"))
    # 满 10 秒的 TICK 恰逢对话：不送客，也不补发
    assert app.handle_event(ev(11, "TICK")) == []
    app.handle_event(ev(12, "CONVERSATION_ENDED"))
    assert app.handle_event(ev(30, "TICK")) == []


# ----------------------------------------------------------------------
# 3. 离场 10 秒及只送客一次
# ----------------------------------------------------------------------
def test_farewell_after_10s_only_once():
    app = RobotApplication()
    assert_greeting(app.handle_event(ev(0, "PERSON_ENTERED", "p1")))
    app.handle_event(ev(1, "PERSON_LEFT", "p1"))
    # 9 秒：未到阈值
    assert app.handle_event(ev(10, "TICK")) == []
    # 10 秒：送客一次
    assert_farewell(app.handle_event(ev(11, "TICK")))
    # 再 TICK：不再送客
    assert app.handle_event(ev(12, "TICK")) == []
    assert app.handle_event(ev(30, "TICK")) == []


# ----------------------------------------------------------------------
# 4. 短暂离开后返回
# ----------------------------------------------------------------------
def test_short_absence_return_no_farewell_no_greet():
    app = RobotApplication()
    assert_greeting(app.handle_event(ev(0, "PERSON_ENTERED", "p1")))
    app.handle_event(ev(1, "PERSON_LEFT", "p1"))
    # 9 秒后返回：不送客
    assert app.handle_event(ev(10, "PERSON_ENTERED", "p1")) == []
    # 返回后仍在场，不再迎宾
    assert app.handle_event(ev(11, "PERSON_ENTERED", "p1")) == []
    # 返回后再离开，重新计时：满 10 秒才送客
    app.handle_event(ev(12, "PERSON_LEFT", "p1"))
    assert app.handle_event(ev(21, "TICK")) == []
    assert_farewell(app.handle_event(ev(22, "TICK")))


# ----------------------------------------------------------------------
# 5. 完整离场后再次进入
# ----------------------------------------------------------------------
def test_full_absence_then_reentry_is_new_visit():
    app = RobotApplication()
    assert_greeting(app.handle_event(ev(0, "PERSON_ENTERED", "p1")))
    app.handle_event(ev(1, "PERSON_LEFT", "p1"))
    assert_farewell(app.handle_event(ev(11, "TICK")))
    # 离场已确认后再次进入：视为新的接待过程，重新迎宾
    assert_greeting(app.handle_event(ev(20, "PERSON_ENTERED", "p1")))


# ----------------------------------------------------------------------
# 6. snapshot() 隔离
# ----------------------------------------------------------------------
def test_snapshot_isolation():
    app = RobotApplication()
    assert_greeting(app.handle_event(ev(0, "PERSON_ENTERED", "p1")))
    app.handle_event(ev(1, "PERSON_LEFT", "p1"))
    snap = app.snapshot()
    # 篡改快照
    snap["people"]["p1"].presence = "hacked"
    snap["people"]["p1"].left_since = 999.0
    snap["conversation_active"] = True
    # 内部状态不受影响：仍按原状态送出客
    assert_farewell(app.handle_event(ev(11, "TICK")))
    # 再次快照仍是干净数据
    snap2 = app.snapshot()
    assert snap2["conversation_active"] is False
    assert snap2["people"]["p1"].presence == "absent"


# ----------------------------------------------------------------------
# 题目给出的示例时序表
# ----------------------------------------------------------------------
def test_example_scenario():
    app = RobotApplication()
    assert_greeting(app.handle_event(ev(0, "PERSON_ENTERED", "p1")))
    assert app.handle_event(ev(1, "PERSON_ENTERED", "p1")) == []
    assert app.handle_event(ev(2, "CONVERSATION_STARTED")) == []
    assert app.handle_event(ev(3, "PERSON_ENTERED", "p1")) == []
    assert app.handle_event(ev(4, "CONVERSATION_ENDED")) == []
    assert app.handle_event(ev(5, "PERSON_LEFT", "p1")) == []
    assert app.handle_event(ev(14, "TICK")) == []
    assert_farewell(app.handle_event(ev(15, "TICK")))
    assert app.handle_event(ev(16, "TICK")) == []
    assert_greeting(app.handle_event(ev(20, "PERSON_ENTERED", "p1")))


# ----------------------------------------------------------------------
# 接口健壮性
# ----------------------------------------------------------------------
def test_handle_event_returns_only_new_effects():
    app = RobotApplication()
    assert_greeting(app.handle_event(ev(0, "PERSON_ENTERED", "p1")))
    # 该事件不产生新效果，返回空列表
    assert app.handle_event(ev(1, "TICK")) == []


def test_unknown_event_ignored():
    app = RobotApplication()
    assert app.handle_event(Event("UNKNOWN", 0.0)) == []


def test_custom_absence_timeout():
    app = RobotApplication(absence_timeout_s=5.0)
    assert_greeting(app.handle_event(ev(0, "PERSON_ENTERED", "p1")))
    app.handle_event(ev(1, "PERSON_LEFT", "p1"))
    assert app.handle_event(ev(5, "TICK")) == []
    assert_farewell(app.handle_event(ev(6, "TICK")))
