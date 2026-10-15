"""对话 / 会议活动状态。

职责边界：
- 只负责维护"是否处于对话 / 会议中"；
- 不负责迎宾、送客或计时（那些在 application / sessions）。
"""

CONVERSATION = "conversation"
MEETING = "meeting"

_ACTIVITY_EVENTS = {
    "CONVERSATION_STARTED": (CONVERSATION, True),
    "CONVERSATION_ENDED": (CONVERSATION, False),
    "MEETING_STARTED": (MEETING, True),
    "MEETING_ENDED": (MEETING, False),
}


class ActivityState:
    """全局活动状态：对话与会议互不影响，任一激活即视为忙碌。"""

    def __init__(self) -> None:
        self._active: dict[str, bool] = {CONVERSATION: False, MEETING: False}

    def handle(self, event_type: str) -> None:
        if event_type in _ACTIVITY_EVENTS:
            kind, active = _ACTIVITY_EVENTS[event_type]
            self._active[kind] = active

    @property
    def any_active(self) -> bool:
        return any(self._active.values())

    def snapshot(self) -> dict:
        return dict(self._active)
