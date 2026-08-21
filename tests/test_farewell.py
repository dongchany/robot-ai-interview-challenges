# -*- coding: utf-8 -*-
"""必测点 3/4/5：离场 10 秒送客、短暂离开返回、完整离场后再进入。"""
from robot_application.application import RobotApplication
from robot_application.models import Event


def _farewell_once(app, t):
    effects = app.handle_event(Event("TICK", t))
    assert len(effects) == 2
    assert effects[0].value == "wave_hand"
    assert effects[1].value == "欢迎下次光临"
    return effects


def test_farewell_exactly_at_timeout():
    """t=5 离开，t=15（恰好 10 秒）触发送客。"""
    app = RobotApplication(absence_timeout_s=10.0)
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app.handle_event(Event("PERSON_LEFT", 5.0, "p1"))

    assert app.handle_event(Event("TICK", 14.9)) == []
    _farewell_once(app, 15.0)


def test_farewell_only_once():
    """同一次离场只送客一次。"""
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app.handle_event(Event("PERSON_LEFT", 1.0, "p1"))

    _farewell_once(app, 12.0)
    assert app.handle_event(Event("TICK", 13.0)) == []
    assert app.handle_event(Event("TICK", 100.0)) == []


def test_short_absence_then_return():
    """离开不足 10 秒返回：不送客，也不重复迎宾。"""
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))     # 迎宾
    app.handle_event(Event("PERSON_LEFT", 5.0, "p1"))

    # t=8：只离开 3 秒，TICK 不送客
    assert app.handle_event(Event("TICK", 8.0)) == []

    # t=9 返回：不迎宾
    assert app.handle_event(Event("PERSON_ENTERED", 9.0, "p1")) == []
    # 返回后的 TICK 也不送客（人已回来）
    assert app.handle_event(Event("TICK", 20.0)) == []


def test_renewed_leave_restarts_timeout():
    """短暂返回后再次离开：从第二次离开重新计时。"""
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app.handle_event(Event("PERSON_LEFT", 5.0, "p1"))
    app.handle_event(Event("PERSON_ENTERED", 8.0, "p1"))     # 3 秒后返回
    app.handle_event(Event("PERSON_LEFT", 9.0, "p1"))        # 又离开，left_at=9

    # t=18（距第二次离开 9 秒）：不送
    assert app.handle_event(Event("TICK", 18.0)) == []
    # t=19（满 10 秒）：送客
    _farewell_once(app, 19.0)


def test_full_cycle_then_reenter_is_new_visit():
    """完整离场确认后再次进入：视为新接待，重新迎宾。"""
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app.handle_event(Event("PERSON_LEFT", 5.0, "p1"))
    _farewell_once(app, 15.0)

    effects = app.handle_event(Event("PERSON_ENTERED", 20.0, "p1"))
    assert len(effects) == 2
    assert effects[0].value == "wave_hand"
    assert effects[1].value == "欢迎光临"


def test_custom_timeout():
    """超时可配置。"""
    app = RobotApplication(absence_timeout_s=3.0)
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app.handle_event(Event("PERSON_LEFT", 0.0, "p1"))
    assert app.handle_event(Event("TICK", 2.9)) == []
    _farewell_once(app, 3.0)


def test_multi_person_independent():
    """多人互不干扰：各自迎宾、各自送客。"""
    app = RobotApplication()
    e1 = app.handle_event(Event("PERSON_ENTERED", 0.0, "A"))
    e2 = app.handle_event(Event("PERSON_ENTERED", 1.0, "B"))
    assert len(e1) == 2 and len(e2) == 2

    app.handle_event(Event("PERSON_LEFT", 2.0, "A"))  # 只有 A 离开
    # t=12：A 离开满 10 秒，只有 A 被送客
    effects = app.handle_event(Event("TICK", 12.0))
    assert len(effects) == 2
    assert "person=A" in effects[0].reason

    # B 仍在场，重复进入不迎宾
    assert app.handle_event(Event("PERSON_ENTERED", 13.0, "B")) == []
