"""机器人迎宾应用公共入口。"""

import math
from numbers import Real

from .models import Effect, Event
from .state import ReceptionState


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0) -> None:
        timeout = self._finite_number(absence_timeout_s, "absence_timeout_s")
        if timeout < 0:
            raise ValueError("absence_timeout_s 不能为负数")
        self._state = ReceptionState(timeout)

    def handle_event(self, event: Event) -> list[Effect]:
        if not isinstance(event, Event):
            raise TypeError("event 必须是 Event 实例")
        timestamp = self._finite_number(event.timestamp, "event.timestamp")
        if timestamp != event.timestamp:
            # 仅在传入 int 等合法 Real 类型时标准化时间戳，不改变其他字段。
            event = Event(event.event_type, timestamp, event.person_id)
        return self._state.handle_event(event)

    def snapshot(self) -> dict[str, object]:
        return self._state.snapshot()

    @staticmethod
    def _finite_number(value: object, field_name: str) -> float:
        if isinstance(value, bool) or not isinstance(value, Real):
            raise TypeError(f"{field_name} 必须是有限数字")
        normalized = float(value)
        if not math.isfinite(normalized):
            raise ValueError(f"{field_name} 必须是有限数字")
        return normalized
