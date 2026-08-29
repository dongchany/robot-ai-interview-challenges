"""公共入口：RobotApplication。

持有当前接待状态，并把事件处理委托给纯规则层 ``rules.apply``。
- ``handle_event`` 只返回本次事件新产生的效果；
- ``snapshot`` 返回不可变的内部状态副本（冻结对象，外部无法改坏内部状态）。
"""

from typing import List

from .models import Effect, Event
from .rules import apply
from .state import ReceptionState


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0):
        self._absence_timeout_s = absence_timeout_s
        self._state = ReceptionState()

    def handle_event(self, event: Event) -> List[Effect]:
        new_state, effects = apply(self._state, event, self._absence_timeout_s)
        self._state = new_state
        return list(effects)

    def snapshot(self):
        # ReceptionState 是 frozen dataclass，返回后无法被外部修改，
        # 因此不会影响内部状态。
        return self._state
