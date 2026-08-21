# -*- coding: utf-8 -*-
"""题目场景表逐行断言（端到端验收）。

| 时间 | 事件                | 输出            |
| ---- | ------------------- | --------------- |
| 0    | PERSON_ENTERED      | 挥手 + 欢迎光临 |
| 1    | PERSON_ENTERED      | 无              |
| 2    | CONVERSATION_STARTED| 无              |
| 3    | PERSON_ENTERED      | 无              |
| 4    | CONVERSATION_ENDED  | 无              |
| 5    | PERSON_LEFT         | 无              |
| 14   | TICK                | 无              |
| 15   | TICK                | 送客一次        |
| 16   | TICK                | 无              |
| 20   | PERSON_ENTERED      | 挥手 + 欢迎光临 |
"""
import pytest

from robot_application.application import RobotApplication
from robot_application.models import Effect, Event


def _run(app: RobotApplication, event: Event):
    return app.handle_event(event)


def _is_greet(effects):
    """迎宾 = ROBOT_ACTION wave_hand + SPEECH 欢迎光临。"""
    return (
        len(effects) == 2
        and effects[0].effect_type == "ROBOT_ACTION"
        and effects[0].value == "wave_hand"
        and effects[1].effect_type == "SPEECH"
        and effects[1].value == "欢迎光临"
    )


def _is_farewell(effects):
    """送客 = 一组送别效果（动作 + 话语）。"""
    return (
        len(effects) == 2
        and effects[0].effect_type == "ROBOT_ACTION"
        and effects[0].value == "wave_hand"
        and effects[1].effect_type == "SPEECH"
        and effects[1].value == "欢迎下次光临"
    )


@pytest.mark.parametrize("person_id", ["p1", None])
def test_scenario_table(person_id):
    app = RobotApplication(absence_timeout_s=10.0)

    # t=0 首次进入：挥手 + 欢迎光临
    effects = _run(app, Event("PERSON_ENTERED", 0.0, person_id))
    assert _is_greet(effects), effects

    # t=1 重复进入：无
    assert _run(app, Event("PERSON_ENTERED", 1.0, person_id)) == []

    # t=2 对话开始：无
    assert _run(app, Event("CONVERSATION_STARTED", 2.0, person_id)) == []

    # t=3 对话期间进入：无
    assert _run(app, Event("PERSON_ENTERED", 3.0, person_id)) == []

    # t=4 对话结束：无（不补发）
    assert _run(app, Event("CONVERSATION_ENDED", 4.0, person_id)) == []

    # t=5 离开：无
    assert _run(app, Event("PERSON_LEFT", 5.0, person_id)) == []

    # t=14 TICK（离开 9 秒）：无
    assert _run(app, Event("TICK", 14.0, person_id)) == []

    # t=15 TICK（离开满 10 秒）：送客一次
    effects = _run(app, Event("TICK", 15.0, person_id))
    assert _is_farewell(effects), effects

    # t=16 TICK：无（同一次离场只送客一次）
    assert _run(app, Event("TICK", 16.0, person_id)) == []

    # t=20 再次进入（离场确认已完成）：新接待，迎宾
    effects = _run(app, Event("PERSON_ENTERED", 20.0, person_id))
    assert _is_greet(effects), effects
