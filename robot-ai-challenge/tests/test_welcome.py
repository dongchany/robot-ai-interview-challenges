"""迎宾相关测试：首次迎宾、重复进入、短暂离开返回、完整离场后新周期。"""

import pytest

from robot_application.application import FAREWELL_ACTION, WELCOME_ACTION
from robot_application.application import RobotApplication
from robot_application.models import Effect, Event


def _effects(effects):
    return [(e.value, e.reason) for e in effects]


def test_first_entrance_welcomes_once_and_only_once():
    app = RobotApplication()

    first = app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    assert [e.value for e in first] == [WELCOME_ACTION]
    assert first[0].reason == "欢迎光临"

    # 同一在场期间再次进入：不重复迎宾
    second = app.handle_event(Event("PERSON_ENTERED", 1.0, "p1"))
    assert second == []


def test_entrance_after_complete_departure_starts_new_cycle():
    app = RobotApplication()

    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))          # 迎宾
    app.handle_event(Event("PERSON_LEFT", 1.0, "p1"))
    app.handle_event(Event("TICK", 11.0))                          # 送客（10s 满）

    # 再次进入 = 新接待周期 → 再次迎宾
    again = app.handle_event(Event("PERSON_ENTERED", 20.0, "p1"))
    assert [e.value for e in again] == [WELCOME_ACTION]


def test_short_absence_returns_without_farewell_or_second_welcome():
    app = RobotApplication()

    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))  # 迎宾
    app.handle_event(Event("PERSON_LEFT", 1.0, "p1"))

    # 未满 10 秒前无送客
    ticks = app.handle_event(Event("TICK", 5.0))
    assert ticks == []

    # 不足 10 秒返回：不送客、不重复迎宾
    returned = app.handle_event(Event("PERSON_ENTERED", 9.0, "p1"))
    assert returned == []

    # 返回后状态恢复在场，离场计时已清除：后续 TICK 不会错误送客
    later = app.handle_event(Event("TICK", 20.0))
    assert later == []


def test_farewell_effect_format():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app.handle_event(Event("PERSON_LEFT", 1.0, "p1"))
    effects = app.handle_event(Event("TICK", 11.0))

    assert effects == [Effect("ROBOT_ACTION", FAREWELL_ACTION, "欢迎再来")]
