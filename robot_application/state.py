from typing import Any

from .models import Effect, Event


PERSON_ENTERED = "PERSON_ENTERED"
PERSON_LEFT = "PERSON_LEFT"
CONVERSATION_STARTED = "CONVERSATION_STARTED"
CONVERSATION_ENDED = "CONVERSATION_ENDED"
MEETING_STARTED = "MEETING_STARTED"
MEETING_ENDED = "MEETING_ENDED"
TICK = "TICK"

SUPPORTED_EVENT_TYPES = frozenset(
    {
        PERSON_ENTERED,
        PERSON_LEFT,
        CONVERSATION_STARTED,
        CONVERSATION_ENDED,
        MEETING_STARTED,
        MEETING_ENDED,
        TICK,
    }
)


def _greeting_effects() -> list[Effect]:
    return [
        Effect("ROBOT_ACTION", "wave_hand", "greeting"),
        Effect("SPEECH", "欢迎光临", "greeting"),
    ]


def _farewell_effects() -> list[Effect]:
    return [
        Effect("ROBOT_ACTION", "wave_hand", "farewell"),
        Effect("SPEECH", "欢迎再次光临", "farewell"),
    ]


class ReceptionState:
    """单人接待状态机；独占计时、忙碌状态和效果去重状态。"""

    def __init__(self, absence_timeout_s: float) -> None:
        self._person_present = False
        self._greeted = False
        self._conversation_active = False
        self._meeting_active = False
        self._left_at: float | None = None
        self._farewell_sent = False
        self._absence_timeout_s = absence_timeout_s

    def handle_event(self, event: Event) -> list[Effect]:
        if event.event_type not in SUPPORTED_EVENT_TYPES:
            raise ValueError(f"不支持的事件类型: {event.event_type!r}")

        if event.event_type == PERSON_ENTERED:
            return self._on_person_entered()
        if event.event_type == PERSON_LEFT:
            return self._on_person_left(event.timestamp)
        if event.event_type == CONVERSATION_STARTED:
            self._conversation_active = True
        elif event.event_type == CONVERSATION_ENDED:
            self._conversation_active = False
        elif event.event_type == MEETING_STARTED:
            self._meeting_active = True
        elif event.event_type == MEETING_ENDED:
            self._meeting_active = False
        elif event.event_type == TICK:
            return self._on_tick(event.timestamp)

        return []

    def snapshot(self) -> dict[str, Any]:
        # 每次构造只含不可变原语的新字典，调用方无法修改内部状态。
        return {
            "person_present": self._person_present,
            "greeted": self._greeted,
            "conversation_active": self._conversation_active,
            "meeting_active": self._meeting_active,
            "left_at": self._left_at,
            "farewell_sent": self._farewell_sent,
            "absence_timeout_s": self._absence_timeout_s,
        }

    def _on_person_entered(self) -> list[Effect]:
        if self._person_present:
            return []

        self._person_present = True
        self._left_at = None
        self._farewell_sent = False

        # greeted 为 True 表示同一接待周期的迎宾机会已经发出或被抑制。
        if self._greeted:
            return []

        self._greeted = True
        if self._busy:
            return []
        return _greeting_effects()

    def _on_person_left(self, timestamp: float) -> list[Effect]:
        if not self._person_present:
            return []

        self._person_present = False
        self._left_at = timestamp
        self._farewell_sent = False
        return []

    def _on_tick(self, timestamp: float) -> list[Effect]:
        if (
            self._person_present
            or self._left_at is None
            or self._farewell_sent
            or timestamp - self._left_at < self._absence_timeout_s
        ):
            return []

        # 无论效果实际发出还是被忙碌状态抑制，本轮离场都已经确认。
        self._farewell_sent = True
        self._greeted = False
        if self._busy:
            return []
        return _farewell_effects()

    @property
    def _busy(self) -> bool:
        return self._conversation_active or self._meeting_active
