from dataclasses import dataclass, field
from typing import Any

from .models import Event, Effect


@dataclass
class _State:
    present: set = field(default_factory=set)
    session_active: bool = False
    greeted: bool = False
    conversation_active: bool = False
    meeting_active: bool = False
    absent_since: float | None = None
    farewell_sent: bool = False
    suppressed_departure: bool = False


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0):
        self._timeout = absence_timeout_s
        self._state = _State()

    def handle_event(self, event: Event) -> list[Effect]:
        handlers = {
            "PERSON_ENTERED": self._on_person_entered,
            "PERSON_LEFT": self._on_person_left,
            "CONVERSATION_STARTED": self._on_conversation_started,
            "CONVERSATION_ENDED": self._on_conversation_ended,
            "MEETING_STARTED": self._on_meeting_started,
            "MEETING_ENDED": self._on_meeting_ended,
            "TICK": self._on_tick,
        }
        handler = handlers.get(event.event_type)
        if handler:
            return handler(event)
        return []

    def snapshot(self) -> dict[str, Any]:
        s = self._state
        return {
            "present": set(s.present),
            "session_active": s.session_active,
            "greeted": s.greeted,
            "conversation_active": s.conversation_active,
            "meeting_active": s.meeting_active,
            "absent_since": s.absent_since,
            "farewell_sent": s.farewell_sent,
        }

    def _on_person_entered(self, event: Event) -> list[Effect]:
        s = self._state
        pid = event.person_id

        if pid in s.present:
            return []

        if s.conversation_active or s.meeting_active:
            return []

        s.present.add(pid)

        if s.session_active and s.greeted:
            return []

        if s.absent_since is not None:
            s.absent_since = None
            return []

        s.session_active = True
        s.greeted = True
        s.absent_since = None
        s.farewell_sent = False
        return [
            Effect("ROBOT_ACTION", "wave_hand", "person_entered"),
            Effect("SPEECH", "欢迎光临", "person_entered"),
        ]

    def _on_person_left(self, event: Event) -> list[Effect]:
        s = self._state
        pid = event.person_id

        if pid not in s.present:
            return []

        s.present.discard(pid)

        if s.conversation_active or s.meeting_active:
            s.suppressed_departure = True
        else:
            if s.absent_since is None:
                s.absent_since = event.timestamp

        if s.conversation_active:
            s.conversation_active = False

        return []

    def _on_conversation_started(self, event: Event) -> list[Effect]:
        self._state.conversation_active = True
        return []

    def _on_conversation_ended(self, event: Event) -> list[Effect]:
        self._state.conversation_active = False
        return []

    def _on_meeting_started(self, event: Event) -> list[Effect]:
        self._state.meeting_active = True
        return []

    def _on_meeting_ended(self, event: Event) -> list[Effect]:
        self._state.meeting_active = False
        return []

    def _on_tick(self, event: Event) -> list[Effect]:
        s = self._state

        if s.suppressed_departure:
            s.suppressed_departure = False
            return []

        if not s.present and s.absent_since is not None:
            elapsed = event.timestamp - s.absent_since
            if elapsed >= self._timeout and not s.farewell_sent:
                s.farewell_sent = True
                s.session_active = False
                s.greeted = False
                s.absent_since = None
                s.conversation_active = False
                s.meeting_active = False
                return [Effect("SPEECH", "送客", "absence_timeout")]

        return []
