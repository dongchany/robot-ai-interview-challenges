"""题目示例事件表（0~20）全量断言。

| 时间 | 事件 | 输出 |
|---:|---|---|
| 0 | PERSON_ENTERED | 挥手 + 欢迎光临 |
| 1 | PERSON_ENTERED | 无 |
| 2 | CONVERSATION_STARTED | 无 |
| 3 | PERSON_ENTERED | 无 |
| 4 | CONVERSATION_ENDED | 无 |
| 5 | PERSON_LEFT | 无 |
| 14 | TICK | 无 |
| 15 | TICK | 送客一次 |
| 16 | TICK | 无 |
| 20 | PERSON_ENTERED | 挥手 + 欢迎光临 |
"""

import pytest

from robot_application.application import FAREWELL_ACTION, WELCOME_ACTION
from robot_application.application import RobotApplication
from robot_application.models import Event

CASES = [
    # (time, event_type, person_id, expected_effect_value or None)
    (0.0, "PERSON_ENTERED", "p1", WELCOME_ACTION),
    (1.0, "PERSON_ENTERED", "p1", None),
    (2.0, "CONVERSATION_STARTED", None, None),
    (3.0, "PERSON_ENTERED", "p1", None),
    (4.0, "CONVERSATION_ENDED", None, None),
    (5.0, "PERSON_LEFT", "p1", None),
    (14.0, "TICK", None, None),
    (15.0, "TICK", None, FAREWELL_ACTION),
    (16.0, "TICK", None, None),
    (20.0, "PERSON_ENTERED", "p1", WELCOME_ACTION),
]


def test_example_event_table():
    app = RobotApplication()
    for ts, etype, pid, expected in CASES:
        effects = app.handle_event(Event(etype, ts, pid))
        values = [e.value for e in effects]
        if expected is None:
            assert values == [], f"time={ts} {etype} 应无输出，实际={values}"
        else:
            assert values == [expected], f"time={ts} {etype} 输出不符: {values}"
